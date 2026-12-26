from datetime import date, timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from showroom.models import (
    Article, Compatibility, Customer, Employee, LineStatus, Manufacturer,
    Option, Order, OrderStatus, PaymentMethod, Shipment, ShipmentStatus,
)
from showroom.services import auth, stock
from showroom.services import order as order_service


class DatiDiProva(TestCase):
    """Dati comuni: un produttore, un articolo, due opzioni di colore e un cliente."""

    @classmethod
    def setUpTestData(cls):
        cls.manufacturer = Manufacturer.objects.create(
            name='Test Srl', phone_number='0721', email='t@t.it')
        cls.article = Article.objects.create(
            manufacturer=cls.manufacturer, name='Divano', room='LIVING_ROOM', type='SOFA',
            dimensions='200x90', material='Tessuto', color='Grigio', finish='Opaco',
            base_price=Decimal('500.00'), stock=2, reorder_threshold=1)
        cls.red = Option.objects.create(characteristic='COLOR', value='Rosso')
        cls.blue = Option.objects.create(characteristic='COLOR', value='Blu')
        Compatibility.objects.create(article=cls.article, option=cls.red, surcharge=Decimal('50.00'))
        Compatibility.objects.create(article=cls.article, option=cls.blue, surcharge=Decimal('70.00'))
        cls.customer = Customer(
            type='PRIVATE', first_name='Mario', last_name='Rossi',
            tax_code='RSSMRA80A01H501Z', email='m@r.it', phone_number='333')
        cls.customer.save()

    def new_order(self):
        return Order.objects.create(customer=self.customer)

    @staticmethod
    def new_company():
        return Customer.objects.create(
            type='COMPANY', company_name='Arredi Rossi', vat_number='12345678901',
            email='info@arredi.it', phone_number='0721')

    def new_article(self, name, *, manufacturer=None, room='LIVING_ROOM', article_type='SOFA',
                    reorder_threshold=0):
        return Article.objects.create(
            manufacturer=manufacturer or self.manufacturer, name=name, room=room, type=article_type,
            dimensions='100x80', material='Legno', color='Noce', finish='Opaco',
            base_price=Decimal('300.00'), reorder_threshold=reorder_threshold)


class EmployeeTestCase(TestCase):
    def test_password(self):
        employee = Employee.objects.create_user(
            email='a@a.it', password='Segreta12345', first_name='Anna', last_name='Neri')
        self.assertNotEqual(employee.password, 'Segreta12345')
        self.assertTrue(employee.check_password('Segreta12345'))

    def test_admin_role(self):
        admin = Employee.objects.create_superuser(
            email='b@b.it', password='Segreta12345', first_name='Boss', last_name='Capo')
        self.assertTrue(admin.is_administrator())


class AdminSiteTestCase(DatiDiProva):
    def setUp(self):
        self.admin_user = Employee.objects.create_user(
            email='ad@a.it', password='Segreta12345', first_name='Ada', last_name='Neri',
            role='ADMINISTRATOR')
        self.standard = Employee.objects.create_user(
            email='st@a.it', password=' Segreta12345 ', first_name='Sara', last_name='Blu')

    def test_standard_employee_access(self):
        response = self.client.post(reverse('login'), {
            'email': self.standard.email, 'password': ' Segreta12345 ',
        })
        self.assertRedirects(response, reverse('home'))
        self.assertFalse(self.standard.is_administrator())
        self.assertEqual(self.client.get(reverse('admin:showroom_manufacturer_changelist')).status_code, 200)
        url = reverse('admin:showroom_manufacturer_change', args=[self.manufacturer.pk])
        response = self.client.post(url, {
            'name': 'Modificato', 'phone_number': '999', 'email': 'nuovo@example.com',
        })
        self.assertEqual(response.status_code, 403)
        self.manufacturer.refresh_from_db()
        self.assertEqual(self.manufacturer.name, 'Test Srl')
        for action in ('employee_add', 'article_changelist', 'article_add', 'option_add'):
            with self.subTest(action=action):
                url = reverse(f'admin:showroom_{action}')
                self.assertEqual(self.client.get(url).status_code, 403)
        self.assertRedirects(self.client.post(reverse('logout')), reverse('login'))
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertEqual(self.client.get(reverse('catalog')).status_code, 302)

    def test_add_employee(self):
        self.client.force_login(self.admin_user)
        url = reverse('admin:showroom_employee_add')
        data = {'first_name': 'Anna', 'last_name': 'Neri', 'email': 'a@a.it', 'role': 'STANDARD'}
        response = self.client.post(url, {**data, 'password1': '1234', 'password2': '1234'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('password2', response.context['adminform'].form.errors)
        self.assertFalse(Employee.objects.filter(email=data['email']).exists())

        data.update(password1='Segreta12345', password2='Segreta12345')
        self.assertEqual(self.client.post(url, data).status_code, 302)
        employee = Employee.objects.get(email=data['email'])
        self.assertTrue(employee.check_password('Segreta12345'))
        self.assertNotEqual(employee.password, 'Segreta12345')
        response = self.client.post(url, {**data, 'role': 'ADMINISTRATOR'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('email', response.context['adminform'].form.errors)
        self.assertEqual(Employee.objects.get(email=data['email']), employee)
        employee.refresh_from_db()
        self.assertEqual(employee.role, 'STANDARD')

    def test_superuser_cannot_be_labelled_standard(self):
        boss = Employee.objects.create_superuser(
            email='boss@example.com', first_name='Ada', last_name='Blu')
        self.client.force_login(self.admin_user)
        url = reverse('admin:showroom_employee_change', args=[boss.pk])
        response = self.client.post(url, {
            'email': boss.email, 'first_name': 'Ada', 'last_name': 'Blu',
            'role': 'STANDARD', 'is_active': 'on',
        })
        self.assertEqual(response.status_code, 302)
        boss.refresh_from_db()
        self.assertTrue(boss.is_administrator())
        self.assertEqual(boss.role, 'ADMINISTRATOR')

    def test_article_admin_validation(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(reverse('admin:showroom_manufacturer_add'), {
            'name': 'Arredi', 'phone_number': '0721', 'email': 'info@arredi.it',
        })
        self.assertEqual(response.status_code, 302)
        manufacturer = Manufacturer.objects.get(name='Arredi')
        url = reverse('admin:showroom_article_add')
        data = {
            'manufacturer': manufacturer.pk, 'name': 'Tavolo', 'room': 'KITCHEN', 'type': 'TABLE',
            'dimensions': '120x80', 'material': 'Legno', 'color': 'Noce', 'finish': 'Opaco',
            'base_price': '300.00', 'stock': 0, 'reorder_threshold': 1,
            'compatibilities-INITIAL_FORMS': 0, 'compatibilities-TOTAL_FORMS': 1,
            'compatibilities-0-option': self.red.pk, 'compatibilities-0-surcharge': '10.00',
            'compatibilities-0-is_available': 'on',
        }
        response = self.client.post(url, {
            **data, 'compatibilities-TOTAL_FORMS': 2,
            'compatibilities-1-option': self.red.pk, 'compatibilities-1-surcharge': '15.00',
        })
        self.assertEqual(response.status_code, 200)
        inline = response.context['inline_admin_formsets'][0].formset
        self.assertTrue(inline.non_form_errors())
        self.assertFalse(manufacturer.articles.exists())

        self.assertEqual(self.client.post(url, data).status_code, 302)
        article = manufacturer.articles.get()
        self.assertEqual(article.compatibilities.get().option, self.red)
        self.assertEqual(article.calculate_price([self.red]), Decimal('310.00'))

        other = self.new_article('Altro articolo', manufacturer=manufacturer)
        original_name = other.name
        url = reverse('admin:showroom_article_change', args=[other.pk])
        response = self.client.get(url)
        data = response.context['adminform'].form.initial.copy()
        inline = response.context['inline_admin_formsets'][0].formset

        for field in inline.management_form:
            data[field.html_name] = field.value()

        data['name'] = article.name

        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context['adminform'].form, 'name',
            'Esiste già un articolo con questo nome per lo stesso produttore.'
        )
        other.refresh_from_db()
        self.assertEqual(other.name, original_name)

    def test_existing_compatibility_cannot_be_reassigned(self):
        self.client.force_login(self.admin_user)
        response = self.client.post(reverse('admin:showroom_option_add'), {
            'characteristic': 'COLOR', 'value': 'Verde',
        })
        self.assertEqual(response.status_code, 302)
        replacement = Option.objects.get(characteristic='COLOR', value='Verde')
        url = reverse('admin:showroom_article_change', args=[self.article.pk])
        response = self.client.get(url)
        self.assertContains(response, 'compatibilities-TOTAL_FORMS')
        inline = response.context['inline_admin_formsets'][0].formset
        self.assertTrue(inline.initial_forms[0].fields['option'].disabled)
        self.assertFalse(inline.initial_forms[0].fields['surcharge'].disabled)
        self.assertFalse(inline.initial_forms[0].fields['is_available'].disabled)
        self.assertFalse(inline.empty_form.fields['option'].disabled)

        options = inline.empty_form.fields['option'].queryset
        self.assertIn(replacement, options)
        self.assertNotIn(self.red, options)

        # Invia un'opzione diversa insieme a una modifica consentita del sovrapprezzo.
        data = response.context['adminform'].form.initial.copy()
        for field in inline.management_form:
            data[field.html_name] = field.value()
        for form in inline.initial_forms:
            comp = form.instance
            is_red = comp.option_id == self.red.pk
            data[form.add_prefix('id')] = comp.pk
            data[form.add_prefix('option')] = replacement.pk if is_red else comp.option_id
            data[form.add_prefix('surcharge')] = '65.00' if is_red else str(comp.surcharge)
            data[form.add_prefix('is_available')] = 'on'
        original = self.article.get_compatibility(self.red)
        self.assertEqual(self.client.post(url, data).status_code, 302)
        original.refresh_from_db()
        self.assertEqual(original.option_id, self.red.pk)
        self.assertEqual(original.surcharge, Decimal('65.00'))
        self.assertFalse(self.article.compatibilities.filter(option=replacement).exists())


class CustomerTestCase(DatiDiProva):
    def test_display_name(self):
        self.assertEqual(self.customer.get_display_name(), 'Mario Rossi')
        self.assertEqual(self.customer.get_fiscal_code(), 'RSSMRA80A01H501Z')
        company = self.new_company()
        self.assertEqual(company.get_display_name(), 'Arredi Rossi')
        self.assertEqual(company.get_fiscal_code(), '12345678901')

    def test_private_fields(self):
        wrong = Customer(type='PRIVATE', first_name='Luca', last_name='Bianchi',
                         tax_code='BNCLCU80A01H501Z', vat_number='12345678901',
                         email='l@b.it', phone_number='333')
        with self.assertRaises(ValidationError):
            wrong.save()


class CustomerViewTestCase(DatiDiProva):
    def setUp(self):
        employee = Employee.objects.create_user(
            email='staff@example.com', first_name='Anna', last_name='Neri')
        self.client.force_login(employee)
        self.register_url = reverse('register_customer')
        self.search_url = reverse('customer_search')

    def test_register_search_and_edit_company(self):
        data = {
            'customer_type': 'COMPANY', 'company_name': 'Arredi Fano', 'vat_number': '98765432109',
            'email': 'info@arredi.it', 'phone_number': '0721',
        }
        self.assertRedirects(self.client.post(self.register_url, data), self.search_url)
        company = Customer.objects.get(vat_number=data['vat_number'])
        self.assertEqual(company.type, 'COMPANY')
        self.assertIsNone(company.tax_code)
        for text in (data['company_name'], data['vat_number']):
            with self.subTest(text=text):
                response = self.client.get(self.search_url, {'text': text})
                self.assertEqual(list(response.context['results']), [company])
                self.assertContains(response, data['company_name'])

        edit_url = reverse('edit_customer', args=[company.pk])
        other = self.new_company()
        response = self.client.post(edit_url, {**data, 'vat_number': other.vat_number})
        self.assertTrue(response.context['form'].non_field_errors())
        company.refresh_from_db()
        self.assertEqual(company.vat_number, data['vat_number'])

        response = self.client.post(edit_url, {
            **data, 'email': 'ordini@arredi.it', 'phone_number': '0721999',
        })
        self.assertRedirects(response, self.search_url)
        company.refresh_from_db()
        self.assertEqual(company.email, 'ordini@arredi.it')
        self.assertEqual(company.phone_number, '0721999')
        self.assertEqual(company.vat_number, data['vat_number'])

    def test_registration_rejects_invalid_or_duplicate_customer_data(self):
        company = self.new_company()
        private_data = {
            'customer_type': 'PRIVATE', 'first_name': 'Luca', 'last_name': 'Blu',
            'tax_code': 'BNCLCU80A01H501Z', 'email': 'luca@example.com', 'phone_number': '333',
        }
        company_data = {
            'customer_type': 'COMPANY', 'company_name': 'Ditta', 'vat_number': '98765432109',
            'email': 'ditta@example.com', 'phone_number': '0721',
        }
        for data, field, value, error in [
            (private_data, 'tax_code', 'A', 'tax_code'),
            (company_data, 'vat_number', 'CIAO', 'vat_number'),
            (private_data, 'phone_number', 'zzz', 'phone_number'),
            (private_data, 'tax_code', self.customer.tax_code.lower(), '__all__'),
            (company_data, 'vat_number', company.vat_number, '__all__'),
        ]:
            with self.subTest(field=field, value=value):
                response = self.client.post(self.register_url, {**data, field: value})
                self.assertEqual(response.status_code, 200)
                self.assertIn(error, response.context['form'].errors)
                self.assertEqual(Customer.objects.count(), 2)


class ArticleTestCase(DatiDiProva):
    def test_price(self):
        for options, price in [([], '500.00'), ([self.red], '550.00')]:
            with self.subTest(options=options):
                self.assertEqual(self.article.calculate_price(options), Decimal(price))

    def test_stock_limit(self):
        with self.assertRaises(ValidationError):
            self.article.decrease_stock(3)

    def test_withdraw(self):
        self.article.withdraw()
        self.article.refresh_from_db()
        self.assertFalse(self.article.is_active)

        with self.assertRaises(ValidationError):
            self.article.withdraw()


class OrderTestCase(DatiDiProva):
    def test_total(self):
        order = self.new_order()
        order.add_line(self.article, 3, [])
        order.add_line(self.article, 1, [self.red])
        self.assertEqual(order.get_total(), Decimal('2050.00'))

    def test_confirm(self):
        # Un ordine vuoto non può essere confermato.
        empty_order = self.new_order()
        with self.assertRaises(ValidationError):
            empty_order.confirm()
        empty_order.refresh_from_db()
        self.assertEqual(empty_order.status, OrderStatus.DRAFT)

        # La riga personalizzata deve lasciare intatta la scorta, anche se basta.
        custom_order = self.new_order()
        custom = custom_order.add_line(self.article, 1, [self.red])
        custom_order.confirm()
        custom.refresh_from_db()
        self.article.refresh_from_db()
        self.assertEqual(custom.available_quantity, 0)
        self.assertEqual(custom.status, LineStatus.TO_ORDER)
        self.assertEqual(self.article.stock, 2)

        order = self.new_order()
        standard = order.add_line(self.article, 3, [])
        order.confirm()
        standard.refresh_from_db()
        self.article.refresh_from_db()
        self.assertEqual(order.status, OrderStatus.CONFIRMED)
        self.assertEqual(standard.available_quantity, 2)
        self.assertEqual(standard.status, LineStatus.TO_ORDER)
        self.assertEqual(self.article.stock, 0)
        
    def test_payment_limit(self):
        order = self.new_order()
        order.add_line(self.article, 1, [])
        order.confirm()
        order.add_payment(Decimal('200.00'), PaymentMethod.CARD)
        self.assertEqual(order.get_residual(), Decimal('300.00'))
        for amount in ('0.00', '-0.01', '300.01'):
            with self.subTest(amount=amount):
                with self.assertRaises(ValidationError):
                    order.add_payment(Decimal(amount), PaymentMethod.CASH)
                self.assertEqual(order.payments.count(), 1)
                self.assertEqual(order.get_residual(), Decimal('300.00'))

    def test_order_flow(self):
        order = self.new_order()
        standard = order.add_line(self.article, 3, [])
        custom = order.add_line(self.article, 1, [self.red])
        order.confirm()
        self.assertFalse(order.can_be_completed())

        standard.refresh_from_db()
        custom.refresh_from_db()
        order.request_supply([standard, custom], date.today() + timedelta(days=5))
        standard.refresh_from_db()
        custom.refresh_from_db()
        self.article.refresh_from_db()
        self.assertEqual(self.article.stock, 0)
        order.register_arrival([standard, custom])
        self.article.refresh_from_db()
        self.assertEqual(self.article.stock, 0)
        order.add_payment(order.get_total(), PaymentMethod.BANK_TRANSFER)
        self.assertTrue(order.can_be_completed())

        order.complete()
        self.assertEqual(order.status, OrderStatus.COMPLETED)

    def test_withdrawn_articles(self):
        order = self.new_order()
        line1 = order.add_line(self.article, 1, [])
        line2 = order.add_line(self.article, 2, [])

        custom_order = self.new_order()
        custom_order.add_line(self.article, 1, [self.red])

        self.article.withdraw()

        # Un articolo ritirato non può essere venduto personalizzato.
        with self.assertRaises(ValidationError):
            custom_order.confirm()
        custom_order.refresh_from_db()
        self.assertEqual(custom_order.status, OrderStatus.DRAFT)

        with self.assertRaises(ValidationError):
            order.confirm()
        order.refresh_from_db()
        self.article.refresh_from_db()
        line1.refresh_from_db()
        line2.refresh_from_db()
        self.assertEqual(order.status, OrderStatus.DRAFT)
        self.assertEqual(self.article.stock, 2)
        self.assertEqual(line1.available_quantity, 0)
        self.assertEqual(line2.available_quantity, 0)

        # Rimossa la riga in eccesso, la scorta basta per il pezzo standard.
        order.remove_line(line2)
        order.confirm()
        line1.refresh_from_db()
        self.assertEqual(line1.status, LineStatus.AVAILABLE)
        self.article.refresh_from_db()
        self.assertEqual(self.article.stock, 1)

    def test_supply_manufacturers(self):
        other = Manufacturer.objects.create(name='Altra Srl', phone_number='0722', email='a@a.it')
        order = self.new_order()
        order.add_line(self.article, 3, [])
        order.add_line(self.new_article('Tavolo', manufacturer=other), 1, [])
        order.confirm()
        lines = list(order.get_lines_to_order())
        self.assertEqual(len(lines), 2)
        with self.assertRaises(ValidationError):
            order.request_supply(lines, date.today() + timedelta(days=5))
        self.assertEqual(order.get_lines_to_order().count(), 2)


class ServicesTestCase(DatiDiProva):
    def test_login(self):
        Employee.objects.create_user(
            email='a@a.it', password='Segreta12345', first_name='Anna', last_name='Neri')
        self.assertEqual(auth.login('a@a.it', 'Segreta12345').email, 'a@a.it')
        with self.assertRaises(ValidationError):
            auth.login('a@a.it', 'sbagliata')

    def test_confirm_order(self):
        order = order_service.create_order(self.customer.id)
        order_service.add_line(order.id, self.article.id, 1, [])
        order_service.confirm_order(order.id)
        order.refresh_from_db()
        self.assertEqual(order.status, OrderStatus.CONFIRMED)

    def test_low_stock(self):
        self.assertEqual(list(stock.get_low_stock_articles()), [])
        stock.update_stock(self.article.id, 0)
        self.assertEqual(list(stock.get_low_stock_articles()), [self.article])


class OrderViewTestCase(DatiDiProva):
    address = {'street': 'Via Roma', 'street_number': '1', 'postal_code': '61032', 'city': 'Fano'}

    def setUp(self):
        employee = Employee.objects.create_user(
            email='staff@example.com', first_name='Anna', last_name='Neri')
        self.client.force_login(employee)
        self.order = self.new_order()
        self.detail_url = reverse('order_detail', args=[self.order.pk])

    def test_stale_draft_cannot_be_confirmed(self):
        line = self.order.add_line(self.article, 1, [])
        url = reverse('confirm_order', args=[self.order.pk])
        for change in ('quantity', 'price', 'options', 'delivery'):
            with self.subTest(change=change):
                detail = self.client.get(self.detail_url)
                version = detail.context['draft_version']
                self.assertContains(detail, f'name="draft_version" value="{version}"')
                if change == 'quantity':
                    order_service.change_line_quantity(self.order.pk, line.pk, 2)
                elif change == 'price':
                    self.article.base_price = Decimal('600.00')
                    self.article.save(update_fields=['base_price'])
                elif change == 'options':
                    order_service.change_line_options(self.order.pk, line.pk, [self.red.pk])
                else:
                    self.order.set_delivery_preference(True)
                response = self.client.post(url, {'draft_version': version}, follow=True)
                self.assertContains(response, 'La bozza è cambiata')
                self.order.refresh_from_db()
                self.article.refresh_from_db()
                self.assertEqual(self.order.status, OrderStatus.DRAFT)
                self.assertEqual(self.article.stock, 2)

        # La conferma è consentita dopo aver riletto il prezzo aggiornato.
        detail = self.client.get(self.detail_url)
        self.assertEqual(detail.context['total'], Decimal('1300.00'))
        self.assertRedirects(self.client.post(url, {
            'draft_version': detail.context['draft_version'],
        }), self.detail_url)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, OrderStatus.CONFIRMED)
        self.article.base_price = Decimal('700.00')
        self.article.save(update_fields=['base_price'])
        line.refresh_from_db()
        self.assertEqual(line.unit_price, Decimal('650.00'))
        self.assertEqual(self.client.get(self.detail_url).context['total'], Decimal('1300.00'))

    def test_stale_line_cannot_overwrite_another_edit(self):
        line = self.order.add_line(self.article, 1, [])
        url = reverse('edit_order_line', args=[self.order.pk, line.pk])
        version = self.client.get(url).context['line_version']
        incompatible = Option.objects.create(characteristic='MATERIAL', value='Pelle')
        for choices in ([self.red.pk, self.blue.pk], [incompatible.pk]):
            with self.subTest(choices=choices):
                with self.assertRaises(ValidationError):
                    order_service.change_line_options(self.order.pk, line.pk, choices)
                self.assertFalse(line.options.exists())

        order_service.change_line_options(self.order.pk, line.pk, [self.red.pk])
        response = self.client.post(url, {'quantity': 2, 'line_version': version}, follow=True)
        self.assertContains(response, 'La riga è cambiata')
        line.refresh_from_db()
        self.assertEqual(line.quantity, 1)
        self.assertEqual(list(line.options.all()), [self.red])

        # La scelta del collega non è più disponibile. Va sostituita esplicitamente.
        self.article.compatibilities.filter(option=self.red).update(is_available=False)
        with self.assertRaises(ValidationError):
            self.order.confirm()
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, OrderStatus.DRAFT)
        page = self.client.get(url)
        self.assertContains(page, 'Non disponibile')
        data = {'quantity': 2, 'line_version': page.context['line_version']}
        response = self.client.post(url, {**data, 'option_0': self.red.pk})
        self.assertFormError(response.context['form'], None, f'L\'opzione "{self.red}" non è disponibile.')
        line.refresh_from_db()
        self.assertEqual(line.quantity, 1)
        self.assertEqual(line.options.get(), self.red)

        response = self.client.post(url, {**data, 'option_0': self.blue.pk})
        self.assertRedirects(response, self.detail_url)
        line.refresh_from_db()
        self.assertEqual(line.quantity, 2)
        self.assertEqual(line.options.get(), self.blue)

    def test_repeated_payment_submission_is_idempotent(self):
        self.order.add_line(self.article, 1, [])
        self.order.confirm()
        url = reverse('register_payment', args=[self.order.pk])
        data = {'amount': '100.00', 'method': PaymentMethod.CARD}
        for n in (1, 2):
            page = self.client.get(self.detail_url)
            data['payment_version'] = page.context['payment_version']
            self.assertContains(page, f'name="payment_version" value="{data["payment_version"]}"')
            self.assertRedirects(self.client.post(url, data), self.detail_url)
            retry = self.client.post(url, data, follow=True)
            self.assertContains(retry, 'I pagamenti sono cambiati')
            self.assertEqual(self.order.payments.count(), n)
            self.assertEqual(self.order.get_paid_amount(), Decimal('100.00') * n)

    def test_store_pickup_from_creation_to_completion(self):
        company = self.new_company()
        response = self.client.post(reverse('create_order', args=[company.pk]))
        order = Order.objects.get(customer=company)
        detail = reverse('order_detail', args=[order.pk])
        self.assertRedirects(response, detail)
        self.assertEqual(order.status, OrderStatus.DRAFT)
        self.assertFalse(order.home_delivery_requested)

        add_url = reverse('add_order_line', args=[order.pk, self.article.pk])
        self.assertRedirects(self.client.post(add_url, {'quantity': 1}), detail)
        self.assertEqual(order.lines.get().article, self.article)
        self.article.refresh_from_db()
        self.assertEqual(self.article.stock, 2)

        response = self.client.post(reverse('confirm_order', args=[order.pk]), {
            'draft_version': self.client.get(detail).context['draft_version'],
        })
        self.assertRedirects(response, detail)
        order.refresh_from_db()
        self.article.refresh_from_db()
        self.assertEqual(order.status, OrderStatus.CONFIRMED)
        self.assertEqual(order.lines.get().status, LineStatus.AVAILABLE)
        self.assertEqual(self.article.stock, 1)
        self.assertFalse(Shipment.objects.filter(order=order).exists())

        with self.assertRaises(ValidationError):
            order.plan_shipment(**self.address, expected_date=order.created_at)
        with self.assertRaises(ValidationError):
            order.complete()
        with self.assertRaises(ValidationError):
            order.change_line_quantity(order.lines.get(), 2)
        with self.assertRaises(ValidationError):
            order.cancel()

        response = self.client.post(reverse('register_payment', args=[order.pk]), {
            'amount': '500.00', 'method': PaymentMethod.CARD,
            'payment_version': self.client.get(detail).context['payment_version'],
        })
        self.assertRedirects(response, detail)
        self.assertEqual(order.get_residual(), Decimal('0.00'))
        self.assertRedirects(self.client.post(reverse('complete_order', args=[order.pk])), detail)
        order.refresh_from_db()
        self.article.refresh_from_db()
        self.assertEqual(order.status, OrderStatus.COMPLETED)
        self.assertEqual(self.article.stock, 1)
        self.assertFalse(Shipment.objects.filter(order=order).exists())

    def test_remove_line_updates_total_then_cancel_draft(self):
        remaining = self.order.add_line(self.article, 1, [])
        removed = self.order.add_line(self.article, 2, [self.red])
        self.assertEqual(self.order.get_total(), Decimal('1600.00'))
        url = reverse('remove_order_line', args=[self.order.pk, removed.pk])
        foreign = self.new_order().add_line(self.article, 1, [])
        version = self.client.get(self.detail_url).context['draft_version']
        other_url = reverse('remove_order_line', args=[self.order.pk, foreign.pk])
        self.assertEqual(self.client.post(other_url, {'draft_version': version}).status_code, 404)
        self.assertTrue(foreign.order.lines.filter(pk=foreign.pk).exists())
        self.assertRedirects(self.client.post(url, {'draft_version': version}), self.detail_url)
        self.assertEqual(self.order.lines.get(), remaining)
        self.assertEqual(self.order.get_total(), Decimal('500.00'))

        self.order.set_delivery_preference(True)
        response = self.client.post(reverse('cancel_order', args=[self.order.pk]), {
            'draft_version': self.client.get(self.detail_url).context['draft_version'],
        }, follow=True)
        self.assertRedirects(response, self.detail_url)
        self.assertNotContains(response, 'Da programmare')
        self.order.refresh_from_db()
        self.article.refresh_from_db()
        self.assertEqual(self.order.status, OrderStatus.CANCELLED)
        self.assertEqual(self.article.stock, 2)
        self.article.base_price = Decimal('650.00')
        self.article.save(update_fields=['base_price'])
        self.assertEqual(self.order.get_total(), Decimal('500.00'))

    def test_home_delivery_waits_for_supply_before_transit(self):
        line = self.order.add_line(self.article, 3, [])
        self.order.confirm()
        self.order.add_payment(self.order.get_total(), PaymentMethod.CARD)
        preference = reverse('set_delivery_preference', args=[self.order.pk])
        response = self.client.post(preference, {'home_delivery_requested': 'on'})
        self.assertRedirects(response, self.detail_url)
        self.order.refresh_from_db()
        self.assertTrue(self.order.home_delivery_requested)
        self.assertFalse(self.order.can_be_completed())

        today = timezone.localdate()
        plan = reverse('plan_shipment', args=[self.order.pk])
        self.assertNotContains(self.client.get(self.detail_url), plan)
        data = {**self.address, 'expected_date': today.isoformat()}
        response = self.client.post(plan, data)
        self.assertTrue(response.context['shipment_plan_form'].non_field_errors())
        self.assertFalse(Shipment.objects.filter(order=self.order).exists())

        response = self.client.post(reverse('request_supply', args=[self.order.pk]), {
            'lines': [line.pk], 'expected_arrival_date': today.isoformat(),
        })
        self.assertRedirects(response, self.detail_url)
        line.refresh_from_db()
        self.assertEqual(line.status, LineStatus.ORDERED)
        self.assertEqual(line.expected_arrival_date, today)
        self.assertContains(self.client.get(self.detail_url), plan)
        self.assertRedirects(self.client.post(plan, data), self.detail_url)
        shipment = Shipment.objects.get(order=self.order)
        self.assertEqual(shipment.status, ShipmentStatus.PLANNED)

        transit = reverse('start_transit', args=[self.order.pk])
        self.assertRedirects(self.client.post(transit), self.detail_url)
        shipment.refresh_from_db()
        self.assertEqual(shipment.status, ShipmentStatus.PLANNED)

        response = self.client.post(reverse('register_arrival', args=[self.order.pk]), {
            'lines': [line.pk],
        }, follow=True)
        line.refresh_from_db()
        self.assertEqual(line.status, LineStatus.AVAILABLE)
        self.assertEqual(line.available_quantity, 3)
        self.assertContains(response, f'Arrivo previsto inizialmente: {today:%d/%m/%Y}')
        self.assertRedirects(self.client.post(transit), self.detail_url)
        shipment.refresh_from_db()
        self.assertEqual(shipment.status, ShipmentStatus.IN_TRANSIT)
        with self.assertRaises(ValidationError):
            self.order.complete()

        response = self.client.post(reverse('deliver_shipment', args=[self.order.pk]), {
            'actual_date': today.isoformat(),
        })
        self.assertRedirects(response, self.detail_url)
        shipment.refresh_from_db()
        self.assertEqual(shipment.status, ShipmentStatus.DELIVERED)
        self.assertEqual(shipment.actual_date, today)
        self.assertTrue(self.order.can_be_completed())

    def test_shipment_dates_and_planning_constraints(self):
        today = timezone.localdate()
        before_order = self.order.created_at - timedelta(days=1)
        arrival = today + timedelta(days=3)
        self.order.set_delivery_preference(True)
        line = self.order.add_line(self.article, 1, [self.red])
        self.order.confirm()
        line.refresh_from_db()
        self.order.request_supply([line], arrival)

        plan = reverse('plan_shipment', args=[self.order.pk])
        response = self.client.post(plan, {**self.address, 'expected_date': before_order.isoformat()})
        self.assertIn('expected_date', response.context['shipment_plan_form'].errors)
        response = self.client.post(plan, {**self.address, 'expected_date': today.isoformat()})
        self.assertTrue(response.context['shipment_plan_form'].non_field_errors())
        self.assertFalse(Shipment.objects.filter(order=self.order).exists())

        data = {**self.address, 'expected_date': arrival.isoformat()}
        self.assertRedirects(self.client.post(plan, data), self.detail_url)
        shipment = Shipment.objects.get(order=self.order)
        self.assertEqual(shipment.expected_date, arrival)
        response = self.client.post(plan, {**data, 'street': 'Via Milano'})
        self.assertFormError(response.context['shipment_plan_form'], None, "L'ordine ha già una spedizione.")
        self.assertEqual(Shipment.objects.get(order=self.order).street, self.address['street'])
        with self.assertRaises(ValidationError):
            self.order.set_delivery_preference(False)

        # La ricezione anticipata consente di consegnare prima della previsione.
        self.order.register_arrival([line])
        shipment.start_transit()
        url = reverse('deliver_shipment', args=[self.order.pk])
        for invalid in [before_order, today + timedelta(days=1)]:
            with self.subTest(invalid=invalid):
                response = self.client.post(url, {'actual_date': invalid.isoformat()})
                self.assertEqual(response.status_code, 200)
                shipment.refresh_from_db()
                self.assertEqual(shipment.status, ShipmentStatus.IN_TRANSIT)
                self.assertIsNone(shipment.actual_date)
        self.assertRedirects(self.client.post(url, {'actual_date': today.isoformat()}), self.detail_url)
        shipment.refresh_from_db()
        self.assertEqual(shipment.actual_date, today)

    def test_completed_order_keeps_payment_history_read_only(self):
        self.order.add_line(self.article, 1, [])
        self.order.confirm()
        payment_url = reverse('register_payment', args=[self.order.pk])
        first = self.order.add_payment(Decimal('100.00'), PaymentMethod.CASH)
        self.assertContains(self.client.get(self.detail_url), payment_url)

        second = self.order.add_payment(Decimal('400.00'), PaymentMethod.CARD)
        response = self.client.get(self.detail_url)
        self.assertNotContains(response, payment_url)
        self.assertNotContains(response, 'Registra pagamento')
        self.assertContains(response, 'order-payment-entry', count=2)
        self.assertContains(response, 'Completa ordine')
        self.order.complete()
        draft = self.new_order()
        other_order = Order.objects.create(customer=self.new_company())
        history = self.client.get(reverse('customer_orders', args=[self.customer.pk]))
        self.assertContains(history, reverse('order_detail', args=[draft.pk]))
        self.assertContains(history, self.detail_url)
        self.assertNotContains(history, reverse('order_detail', args=[other_order.pk]))
        self.assertEqual(list(history.context['orders']), [draft, self.order])
        response = self.client.get(self.detail_url)
        self.assertNotContains(response, payment_url)
        self.assertContains(response, 'order-payment-entry', count=2)
        self.assertContains(response, f'{first.paid_at:%d/%m/%Y} · € 100,00 · Contanti')
        self.assertContains(response, f'{second.paid_at:%d/%m/%Y} · € 400,00 · Carta')


class CatalogAndStockViewTestCase(DatiDiProva):
    def setUp(self):
        employee = Employee.objects.create_user(
            email='staff@example.com', first_name='Anna', last_name='Neri',
        )
        self.client.force_login(employee)
        self.update_url = reverse('update_stock', args=[self.article.pk])

    def test_catalog_filters_and_article_selection_for_order(self):
        order = self.new_order()
        other = Manufacturer.objects.create(name='Altro', phone_number='123', email='info@altro.it')
        self.new_article('Divano esterno', manufacturer=other)
        self.new_article('Divano da ufficio', room='OFFICE')
        self.new_article('Tavolo', article_type='TABLE')
        filters = {'room': 'LIVING_ROOM', 'article_type': 'SOFA', 'manufacturer': self.manufacturer.pk}
        url = reverse('choose_article', args=[order.pk])
        response = self.client.get(url, filters)
        self.assertEqual(list(response.context['articles']), [self.article])
        detail = reverse('article_detail', args=[self.article.pk], query={'ordine': order.pk})
        self.assertContains(response, detail)
        response = self.client.get(detail)
        self.assertContains(response, self.manufacturer.name)
        self.assertContains(response, self.red.value)
        self.assertContains(response, reverse('add_order_line', args=[order.pk, self.article.pk]))
        self.assertNotContains(response, self.update_url)

    def test_stock_form_detects_order_confirmed_since_opening_catalog(self):
        url = reverse('catalog')
        params = {'understock': 'on', 'room': 'LIVING_ROOM'}
        self.assertNotContains(self.client.get(url, params), self.update_url)
        response = self.client.post(self.update_url, {'quantity': 8, 'expected_stock': 2})
        self.assertContains(response, 'non è più sottoscorta')
        self.article.refresh_from_db()
        self.assertEqual(self.article.stock, 2)

        self.article.reorder_threshold = 3
        self.article.save(update_fields=['reorder_threshold'])
        self.new_article('Articolo ritirato', reorder_threshold=2).withdraw()
        self.assertNotContains(self.client.get(url), self.update_url)
        page = self.client.get(url, params)
        self.assertEqual(list(page.context['articles']), [self.article])
        self.assertContains(page, self.update_url)
        expected = page.context['articles'][0].stock_form['expected_stock'].value()

        order = self.new_order()
        order.add_line(self.article, 1, [])
        order.confirm()
        data = {**params, 'quantity': 3, 'expected_stock': expected}
        response = self.client.post(self.update_url, data)
        self.assertContains(response, 'La giacenza è cambiata')
        self.article.refresh_from_db()
        self.assertEqual(self.article.stock, 1)

        data['expected_stock'] = response.context['articles'][0].stock_form['expected_stock'].value()
        response = self.client.post(self.update_url, data, follow=True)
        self.article.refresh_from_db()
        self.assertEqual(self.article.stock, 3)
        self.assertEqual(response.wsgi_request.GET.dict(), params)
        self.assertContains(response, 'Nessun articolo sottoscorta')
        self.assertNotContains(response, self.update_url)
