from django.urls import reverse
from datetime import date, timedelta
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone
from showroom.models import (
    Article, Compatibility, Customer, Employee, LineStatus, Manufacturer,
    Option, Order, OrderStatus, PaymentMethod, Shipment, ShipmentStatus,
)
from showroom.services import auth, catalog, customer, stock
from showroom.services import order as order_service
from showroom.services import shipment as shipment_service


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

    def new_company(self):
        return Customer.objects.create(
            type='COMPANY', company_name='Arredi Rossi', vat_number='12345678901',
            email='info@arredi.it', phone_number='0721')

    def new_article(self, name, *, manufacturer=None, room='LIVING_ROOM', article_type='SOFA'):
        return Article.objects.create(
            manufacturer=manufacturer or self.manufacturer, name=name, room=room, type=article_type,
            dimensions='100x80', material='Legno', color='Noce', finish='Opaco',
            base_price=Decimal('300.00'))


class EmployeeTestCase(TestCase):
    def test_login_preserves_password_spaces(self):
        employee = Employee.objects.create_user(
            email='a@a.it', password=' Segreta12345 ', first_name='Anna', last_name='Neri')
        response = self.client.post(reverse('login'), {
            'email': employee.email, 'password': ' Segreta12345 ',
        })
        self.assertRedirects(response, reverse('home'), fetch_redirect_response=False)
        self.assertEqual(self.client.session['_auth_user_id'], str(employee.pk))

    def test_password(self):
        employee = Employee.objects.create_user(
            email='a@a.it', password='Segreta12345', first_name='Anna', last_name='Neri')
        self.assertNotEqual(employee.password, 'Segreta12345')
        self.assertTrue(employee.check_password('Segreta12345'))

    def test_employee_roles(self):
        standard = Employee.objects.create_user(email='a@a.it', first_name='Anna', last_name='Neri')
        admin = Employee.objects.create_user(
            email='b@b.it', first_name='Ada', last_name='Verdi', role='ADMINISTRATOR')
        superuser = Employee.objects.create_superuser(
            email='c@c.it', password='Segreta12345', first_name='Boss', last_name='Capo')
        for employee, expected in [(standard, False), (admin, True), (superuser, True)]:
            with self.subTest(email=employee.email):
                self.assertEqual(employee.is_administrator(), expected)
        self.assertTrue(standard.is_active)
        self.assertFalse(standard.has_perm('showroom.change_article'))
        admin.is_active = False
        self.assertFalse(admin.is_administrator())


class AdminSiteTestCase(DatiDiProva):
    def setUp(self):
        self.admin_user = Employee.objects.create_user(
            email='ad@a.it', password='Segreta12345', first_name='Ada', last_name='Neri',
            role='ADMINISTRATOR')
        self.standard = Employee.objects.create_user(
            email='st@a.it', password='Segreta12345', first_name='Sara', last_name='Blu')

    def test_standard_cannot_manage_articles(self):
        self.client.force_login(self.standard)
        for url in (reverse('admin:showroom_article_changelist'),
                    reverse('admin:showroom_article_add'),
                    reverse('admin:showroom_article_change', args=[self.article.pk])):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)

    def test_standard_can_only_view_manufacturers(self):
        self.client.force_login(self.standard)
        changelist_url = reverse('admin:showroom_manufacturer_changelist')
        response = self.client.get(changelist_url)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Aggiungi produttore')

        change_url = reverse('admin:showroom_manufacturer_change', args=[self.manufacturer.pk])
        response = self.client.post(change_url, {
            'name': 'NomeModificato', 'phone_number': '999', 'email': 'nuovo@example.com',
        })
        self.assertEqual(response.status_code, 403)
        self.manufacturer.refresh_from_db()
        self.assertEqual(self.manufacturer.name, 'Test Srl')
        self.assertEqual(self.manufacturer.phone_number, '0721')
        self.assertEqual(self.manufacturer.email, 't@t.it')

    def test_duplicate_article_name_rejected_on_rename(self):
        self.client.force_login(self.admin_user)
        article = self.new_article('Divano Milano')
        url = reverse('admin:showroom_article_change', args=[article.pk])
        response = self.client.get(url)
        data = response.context['adminform'].form.initial.copy()
        inline = response.context['inline_admin_formsets'][0].formset
        for field in inline.management_form:
            data[field.html_name] = field.value()
        data['name'] = self.article.name

        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 200)
        self.assertFormError(response.context['adminform'].form, 'name',
                             'Esiste già un articolo con questo nome per lo stesso produttore.')
        article.refresh_from_db()
        self.assertEqual(article.name, 'Divano Milano')

    def test_existing_compatibility_cannot_be_reassigned(self):
        self.client.force_login(self.admin_user)
        url = reverse('admin:showroom_article_change', args=[self.article.pk])
        response = self.client.get(url)
        self.assertContains(response, 'compatibilities-TOTAL_FORMS')
        inline = response.context['inline_admin_formsets'][0].formset
        self.assertTrue(inline.initial_forms[0].fields['option'].disabled)
        self.assertFalse(inline.initial_forms[0].fields['surcharge'].disabled)
        self.assertFalse(inline.initial_forms[0].fields['is_available'].disabled)
        self.assertFalse(inline.empty_form.fields['option'].disabled)

        # Invia un'opzione diversa insieme a una modifica consentita del sovrapprezzo.
        replacement = Option.objects.create(characteristic='COLOR', value='Verde')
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


    def test_admin_associable_options(self):
        green = Option.objects.create(
            characteristic='COLOR', value='Verde'
        )

        self.client.force_login(self.admin_user)

        url = reverse('admin:showroom_article_change',
                      args=[self.article.pk])

        response = self.client.get(url)
        inline = response.context['inline_admin_formsets'][0].formset

        options = inline.empty_form.fields['option'].queryset

        self.assertIn(green, options)
        self.assertNotIn(self.red, options)
        self.assertNotIn(self.blue, options)


    def test_withdrawn_article_is_read_only(self):
        self.article.withdraw()
        self.client.force_login(self.admin_user)
        url = reverse('admin:showroom_article_change', args=[self.article.pk])
        response = self.client.get(url)
        self.assertNotContains(response, 'name="base_price"')
        self.assertEqual(self.client.post(url, {'base_price': '1.00'}).status_code, 403)
        self.article.refresh_from_db()
        self.assertEqual(self.article.base_price, Decimal('500.00'))
        self.assertFalse(self.article.is_active)

    def test_create_employee_hashes_password(self):
        self.client.force_login(self.admin_user)
        self.client.post(reverse('admin:showroom_employee_add'), {
            'first_name': 'Luca', 'last_name': 'Verdi', 'email': 'l@v.it', 'role': 'ADMINISTRATOR',
            'password1': 'Segreta12345', 'password2': 'Segreta12345',
        })
        employee = Employee.objects.get(email='l@v.it')
        self.assertNotEqual(employee.password, 'Segreta12345')
        self.assertTrue(employee.check_password('Segreta12345'))
        self.assertTrue(employee.is_staff)

    def test_administrator_cannot_demote_or_deactivate_himself(self):
        self.client.force_login(self.admin_user)
        url = reverse('admin:showroom_employee_change', args=[self.admin_user.pk])
        for role, active in [('STANDARD', 'on'), ('ADMINISTRATOR', ''), ('STANDARD', '')]:
            with self.subTest(role=role, active=active):
                response = self.client.post(url, {
                    'email': self.admin_user.email, 'first_name': 'Ada', 'last_name': 'Neri',
                    'role': role, 'is_active': active,
                })
                self.assertEqual(response.status_code, 302)
                self.admin_user.refresh_from_db()
                self.assertEqual(self.admin_user.role, 'ADMINISTRATOR')
                self.assertTrue(self.admin_user.is_active)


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

    def test_tax_code_unique(self):
        duplicate = Customer(type='PRIVATE', first_name='Altro', last_name='Rossi',
                             tax_code='RSSMRA80A01H501Z', email='x@x.it', phone_number='333')
        with self.assertRaises(ValidationError):
            duplicate.save()


class CustomerViewTestCase(DatiDiProva):
    def setUp(self):
        employee = Employee.objects.create_user(
            email='staff@example.com', first_name='Anna', last_name='Neri')
        self.client.force_login(employee)
        self.register_url = reverse('register_customer')
        self.search_url = reverse('customer_search')

    def test_register_search_and_edit_company(self):
        data = {
            'customer_type': 'COMPANY', 'company_name': 'Arredi Fano', 'vat_number': '12345678901',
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
        response = self.client.post(edit_url, {
            **data, 'email': 'ordini@arredi.it', 'phone_number': '0721999',
        })
        self.assertRedirects(response, self.search_url)
        company.refresh_from_db()
        self.assertEqual(company.email, 'ordini@arredi.it')
        self.assertEqual(company.phone_number, '0721999')
        self.assertEqual(company.vat_number, data['vat_number'])

    def test_duplicate_vat_number_rejected_on_registration_and_edit(self):
        company = self.new_company()
        other = Customer.objects.create(
            type='COMPANY', company_name='Altra Srl', vat_number='98765432109',
            email='info@altra.it', phone_number='333')
        data = {
            'customer_type': 'COMPANY', 'company_name': 'Nome modificato',
            'vat_number': company.vat_number, 'email': 'nuova@altra.it', 'phone_number': '999',
        }
        for url in (self.register_url, reverse('edit_customer', args=[other.pk])):
            with self.subTest(url=url):
                response = self.client.post(url, data)
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context['form'].non_field_errors())
                self.assertEqual(Customer.objects.filter(type='COMPANY').count(), 2)
                self.assertEqual(Customer.objects.get(vat_number=company.vat_number), company)
                other.refresh_from_db()
                self.assertEqual(other.vat_number, '98765432109')
                self.assertEqual(other.company_name, 'Altra Srl')
                self.assertEqual(other.email, 'info@altra.it')
                self.assertEqual(other.phone_number, '333')

    def test_register_and_edit_private_customer_preserves_type(self):
        data = {
            'customer_type': 'PRIVATE', 'first_name': 'Luca', 'last_name': 'Bianchi',
            'tax_code': '  bnclcu80a01h501z  ', 'email': 'luca@example.com', 'phone_number': '333',
        }
        self.assertRedirects(self.client.post(self.register_url, data), self.search_url)
        private = Customer.objects.get(email=data['email'])
        self.assertEqual(private.tax_code, 'BNCLCU80A01H501Z')
        self.assertIsNone(private.vat_number)
        # Il tipo non è modificabile, anche se inviato esplicitamente nel POST.
        response = self.client.post(reverse('edit_customer', args=[private.pk]), {
            **data, 'customer_type': 'COMPANY', 'phone_number': '444',
        })
        self.assertRedirects(response, self.search_url)
        private.refresh_from_db()
        self.assertEqual(private.type, 'PRIVATE')
        self.assertEqual(private.phone_number, '444')
        self.assertEqual(private.tax_code, 'BNCLCU80A01H501Z')

    def test_private_customer_rejects_company_fields(self):
        data = {
            'customer_type': 'PRIVATE', 'first_name': 'Luca', 'last_name': 'Bianchi',
            'tax_code': 'BNCLCU80A01H501Z', 'email': 'luca@example.com', 'phone_number': '333',
        }
        for field, value in [('company_name', 'Arredi Srl'), ('vat_number', '12345678901')]:
            with self.subTest(field=field):
                response = self.client.post(self.register_url, {**data, field: value})
                self.assertFormError(response.context['form'], None,
                                     'Un privato non può avere denominazione o partita IVA.')
                self.assertFalse(Customer.objects.filter(tax_code=data['tax_code']).exists())


class ArticleTestCase(DatiDiProva):
    def test_price(self):
        for options, price in [([], '500.00'), ([self.red], '550.00')]:
            with self.subTest(options=options):
                self.assertEqual(self.article.calculate_price(options), Decimal(price))

    def test_stock(self):
        self.article.decrease_stock(2)
        self.article.refresh_from_db()
        self.assertEqual(self.article.stock, 0)

    def test_stock_limit(self):
        with self.assertRaises(ValidationError):
            self.article.decrease_stock(3)

    def test_withdraw_preserves_confirmed_stock(self):
        order = self.new_order()
        order.add_line(self.article, 2, [])
        order.confirm()
        self.article.withdraw()
        self.article.refresh_from_db()
        self.assertEqual(self.article.stock, 0)

    def test_stale_stock_cannot_reactivate_withdrawn_article(self):
        Article.objects.get(pk=self.article.pk).withdraw()
        with self.assertRaises(ValidationError):
            self.article.set_stock(4)
        self.article.refresh_from_db()
        self.assertFalse(self.article.is_active)
        self.assertEqual(self.article.stock, 2)

    def test_withdraw(self):
        self.article.withdraw()
        self.article.refresh_from_db()
        self.assertFalse(self.article.is_active)

        with self.assertRaises(ValidationError):
            self.article.withdraw()

    def test_associable_options(self):
        extra = Option.objects.create(characteristic='MATERIAL', value='Pelle')
        self.assertEqual(list(self.article.get_associable_options()), [extra])

    def test_associate_twice(self):
        with self.assertRaises(ValidationError):
            catalog.associate_option(self.article.id, self.red.id, Decimal('10.00'), True)

    def test_option_unique(self):
        with self.assertRaises(ValidationError):
            catalog.add_option('COLOR', 'Rosso')

    def test_characteristic_not_allowed(self):
        with self.assertRaises(ValidationError):
            catalog.add_option('Ripiani', '3')


class OrderTestCase(DatiDiProva):
    def test_total(self):
        order = self.new_order()
        order.add_line(self.article, 3, [])
        order.add_line(self.article, 1, [self.red])
        self.assertEqual(order.get_total(), Decimal('2050.00'))

    def test_draft_price(self):
        order = self.new_order()
        line = order.add_line(self.article, 1, [])
        self.assertEqual(order.get_total(), Decimal('500.00'))
        self.article.base_price = Decimal('600.00')
        self.article.save()
        self.assertEqual(order.get_total(), Decimal('600.00'))
        order.confirm()
        line.refresh_from_db()
        self.assertEqual(line.unit_price, Decimal('600.00'))
        self.article.base_price = Decimal('700.00')
        self.article.save()
        self.assertEqual(order.get_total(), Decimal('600.00'))

    def test_surcharge(self):
        order = self.new_order()
        line = order.add_line(self.article, 1, [self.red])
        self.assertEqual(order.get_total(), Decimal('550.00'))
        compatibility = Compatibility.objects.get(
            article=self.article,
            option=self.red
        )
        compatibility.surcharge = Decimal('100.00')
        compatibility.save()
        self.assertEqual(order.get_total(), Decimal('600.00'))
        order.confirm()
        line.refresh_from_db()
        self.assertEqual(line.unit_price, Decimal('600.00'))
        compatibility.surcharge = Decimal('150.00')
        compatibility.save()
        self.assertEqual(order.get_total(), Decimal('600.00'))

    def test_cancelled_price(self):
        order = self.new_order()
        line = order.add_line(self.article, 1, [])
        self.article.base_price = Decimal('600.00')
        self.article.save()
        order.cancel()
        line.refresh_from_db()
        self.assertEqual(line.unit_price, Decimal('600.00'))
        self.article.base_price = Decimal('700.00')
        self.article.save()
        self.assertEqual(order.get_total(), Decimal('600.00'))

    def test_zero_quantity(self):
        with self.assertRaises(ValidationError):
            self.new_order().add_line(self.article, 0, [])

    def test_one_option_per_characteristic(self):
        with self.assertRaises(ValidationError):
            self.new_order().add_line(self.article, 1, [self.red, self.blue])

    def test_incompatible_option(self):
        other = Option.objects.create(characteristic='MATERIAL', value='Pelle')
        with self.assertRaises(ValidationError):
            self.new_order().add_line(self.article, 1, [other])

    def test_confirm_empty(self):
        with self.assertRaises(ValidationError):
            self.new_order().confirm()

    def test_confirm(self):
        order = self.new_order()
        standard = order.add_line(self.article, 3, [])
        custom = order.add_line(self.article, 1, [self.red])
        order.confirm()
        standard.refresh_from_db()
        custom.refresh_from_db()
        self.article.refresh_from_db()
        self.assertEqual(order.status, OrderStatus.CONFIRMED)
        self.assertEqual(standard.available_quantity, 2)
        self.assertEqual(standard.status, LineStatus.TO_ORDER)
        self.assertEqual(custom.available_quantity, 0)
        self.assertEqual(self.article.stock, 0)

    def test_withdrawn_available(self):
        order = self.new_order()
        line = order.add_line(self.article, 2, [])
        self.article.withdraw()
        order.confirm()
        line.refresh_from_db()
        self.article.refresh_from_db()
        self.assertEqual(order.status, OrderStatus.CONFIRMED)
        self.assertEqual(line.status, LineStatus.AVAILABLE)
        self.assertEqual(line.available_quantity, 2)
        self.assertEqual(self.article.stock, 0)

    def test_withdrawn_insufficient(self):
        order = self.new_order()
        order.add_line(self.article, 3, [])
        self.article.withdraw()
        with self.assertRaises(ValidationError):
            order.confirm()
        order.refresh_from_db()
        self.article.refresh_from_db()
        self.assertEqual(order.status, OrderStatus.DRAFT)
        self.assertEqual(self.article.stock, 2)

    def test_withdrawn_customized(self):
        order = self.new_order()
        order.add_line(self.article, 1, [self.red])
        self.article.withdraw()
        with self.assertRaises(ValidationError):
            order.confirm()
        order.refresh_from_db()
        self.assertEqual(order.status, OrderStatus.DRAFT)

    def test_withdrawn_multiple_lines(self):
        order = self.new_order()
        line1 = order.add_line(self.article, 1, [])
        line2 = order.add_line(self.article, 2, [])
        self.article.withdraw()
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

    def test_unavailable_option(self):
        order = self.new_order()
        line = order.add_line(self.article, 1, [self.red])

        compatibility = self.article.get_compatibility(self.red)
        compatibility.is_available = False
        compatibility.save()

        with self.assertRaises(ValidationError):
            order.confirm()

        order.refresh_from_db()
        line.refresh_from_db()
        self.assertEqual(order.status, OrderStatus.DRAFT)
        self.assertEqual(line.available_quantity, 0)

    def test_replace_unavailable_option(self):
        order = self.new_order()
        line = order.add_line(self.article, 1, [self.red])

        compatibility = self.article.get_compatibility(self.red)
        compatibility.is_available = False
        compatibility.save()

        order.change_line_options(line, [self.blue])
        order.confirm()

        self.assertEqual(order.status, OrderStatus.CONFIRMED)

    def test_confirmed_option(self):
        order = self.new_order()
        line = order.add_line(self.article, 1, [self.red])
        order.confirm()

        compatibility = self.article.get_compatibility(self.red)
        compatibility.is_available = False
        compatibility.save()

        order.refresh_from_db()
        line.refresh_from_db()

        self.assertEqual(order.status, OrderStatus.CONFIRMED)
        self.assertIn(self.red, line.options.all())
        self.assertEqual(line.unit_price, Decimal('550.00'))

    def test_edit_unavailable_option(self):
        order = self.new_order()
        line = order.add_line(self.article, 1, [self.red])

        compatibility = self.article.get_compatibility(self.red)
        compatibility.is_available = False
        compatibility.save()

        employee = Employee.objects.create_user(
            email='test@test.it', password='Segreta12345',
            first_name='Mario', last_name='Rossi'
        )
        self.client.force_login(employee)

        url = reverse('edit_order_line', args=[order.id, line.id])

        response = self.client.get(url)
        self.assertContains(
            response,
            '<strong>Rosso</strong><small>+ € 50,00</small><small>Non disponibile</small>',
            html=True,
        )
        self.assertEqual(response.context['form']['option_0'].value(), str(self.red.id))

        response = self.client.post(url, {
            'quantity': 2,
            'option_0': str(self.red.id)
        })
        self.assertFormError(
            response.context['form'], None, f'L\'opzione "{self.red}" non è disponibile.',
        )

        line.refresh_from_db()
        self.assertEqual(line.quantity, 1)
        self.assertIn(self.red, line.options.all())

        response = self.client.post(url, {
            'quantity': 2,
            'option_0': str(self.blue.id)
        })
        self.assertRedirects(response, reverse('order_detail', args=[order.id]))

        line.refresh_from_db()
        self.assertEqual(line.quantity, 2)
        self.assertIn(self.blue, line.options.all())
        self.assertNotIn(self.red, line.options.all())

    def test_missing_compatibility_keeps_draft_readable_but_blocks_confirmation(self):
        order = self.new_order()
        line = order.add_line(self.article, 1, [self.red])
        self.article.get_compatibility(self.red).delete()
        self.client.force_login(Employee.objects.create_user(email='staff@example.com'))
        self.client.raise_request_exception = False
        response = self.client.get(reverse('order_detail', args=[order.pk]))
        self.assertContains(response, 'Ultimo prezzo salvato')
        self.assertEqual(order.get_total(), Decimal('550.00'))
        with self.assertRaises(ValidationError):
            order.confirm()
        order.cancel()
        self.assertEqual(order.get_total(), line.unit_price)

    def test_option_disabled_while_form_open_cannot_be_silently_removed(self):
        self.client.force_login(Employee.objects.create_user(email='staff@example.com'))
        order = self.new_order()
        url = reverse('add_order_line', args=[order.pk, self.article.pk])
        group = self.client.get(url).context['option_groups'][0]
        self.article.compatibilities.update(is_available=False)
        response = self.client.post(url, {'quantity': 1, group['name']: self.red.pk})
        self.assertContains(response, 'Rivedi le opzioni')
        self.assertFalse(order.lines.exists())

    def test_lines_locked(self):
        order = self.new_order()
        line = order.add_line(self.article, 1, [])
        order.confirm()
        for operation, args in [
            (order.add_line, (self.article, 1, [])),
            (order.change_line_quantity, (line, 2)),
            (order.change_line_options, (line, [self.red])),
            (order.remove_line, (line,)),
        ]:
            with self.subTest(operation=operation.__name__):
                with self.assertRaises(ValidationError):
                    operation(*args)
                self.assertEqual(order.lines.get(), line)
                line.refresh_from_db()
                self.assertEqual(line.quantity, 1)
                self.assertFalse(line.options.exists())

    def test_cannot_cancel_confirmed_order(self):
        order = self.new_order()
        order.add_line(self.article, 1, [])
        order.confirm()
        with self.assertRaises(ValidationError):
            order.cancel()
        order.refresh_from_db()
        self.assertEqual(order.status, OrderStatus.CONFIRMED)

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

    def test_payment_info(self):
        order = self.new_order()
        order.add_line(self.article, 1, [])
        order.confirm()
        employee = Employee.objects.create_user(
            email='test@test.it', first_name='Mario', last_name='Rossi',
        )
        self.client.force_login(employee)
        url = reverse('register_payment', args=[order.id])
        detail_url = reverse('order_detail', args=[order.id])
        self.assertRedirects(self.client.get(url), detail_url, fetch_redirect_response=False)

        response = self.client.post(url, {'amount': '200.00', 'method': PaymentMethod.CASH}, follow=True)
        self.assertRedirects(response, detail_url)
        self.assertContains(response, '<span>Totale ordine</span><strong>€ 500,00</strong>', html=True)
        self.assertContains(response, '<span>Pagato</span><span>€ 200,00</span>', html=True)
        self.assertContains(response, '<span>Residuo</span><span>€ 300,00</span>', html=True)
        self.assertEqual(response.context['payment_form']['amount'].value(), Decimal('300.00'))

    def test_supply_manufacturers(self):
        other_manufacturer = Manufacturer.objects.create(
            name='Altra Srl', phone_number='0722', email='a@a.it')
        other_article = Article.objects.create(
            manufacturer=other_manufacturer, name='Tavolo', room='KITCHEN', type='TABLE',
            dimensions='100x100', material='Legno', color='Noce', finish='Lucido',
            base_price=Decimal('300.00'), stock=0, reorder_threshold=0)
        order = self.new_order()
        line_1 = order.add_line(self.article, 3, [])
        line_2 = order.add_line(other_article, 1, [])
        order.confirm()
        line_1.refresh_from_db()
        line_2.refresh_from_db()
        with self.assertRaises(ValidationError):
            order.request_supply([line_1, line_2], date.today() + timedelta(days=5))

    def test_store_pickup_without_shipment(self):
        order = self.new_order()
        order.add_line(self.article, 1, [])
        order.confirm()
        self.assertFalse(order.home_delivery_requested)
        with self.assertRaises(ValidationError):
            shipment_service.plan_shipment(order.id, 'Via Roma', '1', '61032', 'Fano', date.today())

        order.add_payment(order.get_total(), PaymentMethod.CASH)
        order.complete()
        self.assertEqual(order.status, OrderStatus.COMPLETED)
        self.assertFalse(Shipment.objects.filter(order=order).exists())
        with self.assertRaises(ValidationError):
            shipment_service.set_delivery_preference(order.id, True)

    def test_delivery_preference_switch(self):
        employee = Employee.objects.create_user(email='test@test.it', first_name='Mario', last_name='Rossi')
        self.client.force_login(employee)
        order = self.new_order()
        order.add_line(self.article, 1, [])
        order.confirm()
        order.add_payment(order.get_total(), PaymentMethod.CASH)
        url = reverse('set_delivery_preference', args=[order.id])
        plan_url = reverse('plan_shipment', args=[order.id])

        response = self.client.post(url, {'home_delivery_requested': 'on'}, follow=True)
        order.refresh_from_db()
        self.assertTrue(order.home_delivery_requested)
        self.assertContains(response, plan_url)
        self.assertFalse(Shipment.objects.filter(order=order).exists())
        with self.assertRaises(ValidationError):
            order.complete()

        response = self.client.post(url, {}, follow=True)
        order.refresh_from_db()
        self.assertFalse(order.home_delivery_requested)
        self.assertContains(response, 'name="home_delivery_requested"')
        self.assertContains(response, 'Ritiro in negozio')
        self.assertNotContains(response, 'pickup_date')
        self.assertNotContains(response, plan_url)
        self.assertFalse(Shipment.objects.filter(order=order).exists())
        self.assertTrue(order.can_be_completed())

    def test_delivery_preference_locked_after_planning(self):
        order = self.new_order()
        order.add_line(self.article, 1, [])
        order.set_delivery_preference(True)
        order.confirm()
        shipment_service.plan_shipment(order.id, 'Via Roma', '1', '61032', 'Fano', date.today())
        with self.assertRaises(ValidationError):
            shipment_service.set_delivery_preference(order.id, False)
        order.refresh_from_db()
        self.assertTrue(order.home_delivery_requested)
        self.assertEqual(order.shipment.status, ShipmentStatus.PLANNED)

    def test_shipment_date(self):
        order = self.new_order()
        order.set_delivery_preference(True)
        line = order.add_line(self.article, 1, [self.red])
        order.confirm()
        line.refresh_from_db()
        arrival = date.today() + timedelta(days=5)
        order.request_supply([line], arrival)
        with self.assertRaises(ValidationError):
            order.plan_shipment('Via Roma', '1', '61032', 'Fano', arrival - timedelta(days=1))
        shipment = order.plan_shipment('Via Roma', '1', '61032', 'Fano', arrival)
        self.assertEqual(shipment.order, order)

    def test_shipment_cycle(self):
        order = self.new_order()
        order.set_delivery_preference(True)
        order.add_line(self.article, 1, [])  # coperta dalla giacenza: riga subito disponibile
        order.confirm()
        order.add_payment(order.get_total(), PaymentMethod.CASH)
        shipment = order.plan_shipment('Via Roma', '1', '61032', 'Fano', date.today())

        with self.assertRaises(ValidationError):  # non si consegna senza il transito
            shipment.deliver(date.today())
        self.assertFalse(order.can_be_completed())  # spedizione non ancora consegnata

        shipment.start_transit()
        shipment.deliver(date.today())
        self.assertEqual(shipment.status, ShipmentStatus.DELIVERED)
        self.assertTrue(order.can_be_completed())


    def test_shipment_before_arrival(self):
        order = self.new_order()
        order.set_delivery_preference(True)
        line = order.add_line(self.article, 3, [])
        order.confirm()
        line.refresh_from_db()
        arrival = date.today() + timedelta(days=5)
        order.request_supply([line], arrival)
        shipment = order.plan_shipment('Via Roma', '1', '61032', 'Fano', arrival)
        with self.assertRaises(ValidationError):
            shipment.start_transit()
        shipment.refresh_from_db()
        self.assertEqual(shipment.status, ShipmentStatus.PLANNED)
        line.refresh_from_db()
        order.register_arrival([line])
        shipment.start_transit()
        shipment.refresh_from_db()
        self.assertEqual(shipment.status, ShipmentStatus.IN_TRANSIT)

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

    def test_complete_unpaid(self):
        order = self.new_order()
        order.add_line(self.article, 1, [])
        order.confirm()

        self.assertEqual(
            order.get_completion_errors(),
            ['Il pagamento non è stato saldato.']
        )
        with self.assertRaises(ValidationError):
            order.complete()
        self.assertEqual(order.status, OrderStatus.CONFIRMED)

    def test_complete_errors(self):
        order = self.new_order()
        order.add_line(self.article, 3, [])
        order.confirm()
        self.assertEqual(
            order.get_completion_errors(),['Non tutti gli articoli sono disponibili.','Il pagamento non è stato saldato.'])
        with self.assertRaises(ValidationError) as error:
            order.complete()
        self.assertIn('Non tutti gli articoli sono disponibili.',str(error.exception)
        )
        self.assertIn('Il pagamento non è stato saldato.',str(error.exception))
        self.assertEqual(order.status, OrderStatus.CONFIRMED)



class ServicesTestCase(DatiDiProva):
    def test_login(self):
        Employee.objects.create_user(
            email='a@a.it', password='Segreta12345', first_name='Anna', last_name='Neri')
        self.assertEqual(auth.login('a@a.it', 'Segreta12345').email, 'a@a.it')
        with self.assertRaises(ValidationError):
            auth.login('a@a.it', 'sbagliata')

    def test_add_employee(self):
        with self.assertRaises(ValidationError):
            auth.add_employee('Anna', 'Neri', 'a@a.it', '1234', 'STANDARD')
        employee = auth.add_employee('Anna', 'Neri', 'a@a.it', 'Segreta12345', 'STANDARD')
        with self.assertRaises(ValidationError):
            auth.add_employee('Anna', 'Neri', 'a@a.it', 'Segreta12345', 'STANDARD')

        admin = Employee.objects.create_user(email='admin@example.com', role='ADMINISTRATOR')
        self.client.force_login(admin)
        response = self.client.post(reverse('admin:showroom_employee_add'), {
            'first_name': 'Luca', 'last_name': 'Verdi', 'email': employee.email,
            'role': 'ADMINISTRATOR', 'password1': 'Segreta12345', 'password2': 'Segreta12345',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('email', response.context['adminform'].form.errors)
        self.assertEqual(Employee.objects.get(email=employee.email), employee)
        employee.refresh_from_db()
        self.assertEqual(employee.role, 'STANDARD')

    def test_filter_articles(self):
        self.assertEqual(list(catalog.filter_articles(room='LIVING_ROOM')), [self.article])
        self.assertEqual(list(catalog.filter_articles(room='KITCHEN')), [])
        other = catalog.add_manufacturer('Altro', '123', 'info@altro.it')
        self.new_article('Divano esterno', manufacturer=other)
        self.new_article('Divano da ufficio', room='OFFICE')
        self.new_article('Tavolo', article_type='TABLE')
        matches = catalog.filter_articles(
            manufacturer_id=self.manufacturer.pk, room='LIVING_ROOM', article_type='SOFA')
        self.assertEqual(list(matches), [self.article])

    def test_search_customers(self):
        self.assertEqual(list(customer.search_customers('rossi')), [self.customer])
        self.assertEqual(list(customer.search_customers('RSSMRA80')), [self.customer])
        with self.assertRaises(ValidationError):
            customer.search_customers('   ')
        company = self.new_company()
        for text, expected in [('Rossi Mario', self.customer), ('Arredi', company),
                               ('Rossi 12345678901', company), ('12345678901', company)]:
            with self.subTest(text=text):
                self.assertEqual(list(customer.search_customers(text)), [expected])
        self.assertFalse(customer.search_customers('Mario Arredi').exists())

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

        self.assertRedirects(self.client.post(reverse('confirm_order', args=[order.pk])), detail)
        order.refresh_from_db()
        self.article.refresh_from_db()
        self.assertEqual(order.status, OrderStatus.CONFIRMED)
        self.assertEqual(order.lines.get().status, LineStatus.AVAILABLE)
        self.assertEqual(self.article.stock, 1)
        self.assertFalse(Shipment.objects.filter(order=order).exists())

        response = self.client.post(reverse('register_payment', args=[order.pk]), {
            'amount': '500.00', 'method': PaymentMethod.CARD,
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
        self.assertRedirects(self.client.post(url), self.detail_url)
        self.assertEqual(self.order.lines.get(), remaining)
        self.assertEqual(self.order.get_total(), Decimal('500.00'))

        response = self.client.post(reverse('cancel_order', args=[self.order.pk]))
        self.assertRedirects(response, self.detail_url)
        self.order.refresh_from_db()
        self.article.refresh_from_db()
        self.assertEqual(self.order.status, OrderStatus.CANCELLED)
        self.assertEqual(self.article.stock, 2)

    def test_cannot_remove_line_from_another_order(self):
        own = self.order.add_line(self.article, 1, [])
        other = self.new_order()
        foreign = other.add_line(self.article, 2, [self.red])
        url = reverse('remove_order_line', args=[self.order.pk, foreign.pk])
        self.assertEqual(self.client.post(url).status_code, 404)
        self.assertEqual(self.order.lines.get(), own)
        self.assertEqual(other.lines.get(), foreign)
        self.assertEqual(self.order.get_total(), Decimal('500.00'))
        self.assertEqual(other.get_total(), Decimal('1100.00'))

    def test_home_delivery_waits_for_supply_before_transit(self):
        self.order.set_delivery_preference(True)
        line = self.order.add_line(self.article, 3, [])
        self.order.confirm()
        line.refresh_from_db()
        self.assertEqual(line.status, LineStatus.TO_ORDER)
        self.assertEqual(line.available_quantity, 2)

        today = timezone.localdate()
        response = self.client.post(reverse('request_supply', args=[self.order.pk]), {
            'lines': [line.pk], 'expected_arrival_date': today.isoformat(),
        })
        self.assertRedirects(response, self.detail_url)
        line.refresh_from_db()
        self.assertEqual(line.status, LineStatus.ORDERED)
        self.assertEqual(line.expected_arrival_date, today)

        response = self.client.post(reverse('plan_shipment', args=[self.order.pk]), {
            **self.address, 'expected_date': today.isoformat(),
        })
        self.assertRedirects(response, self.detail_url)
        shipment = Shipment.objects.get(order=self.order)
        self.assertEqual(shipment.status, ShipmentStatus.PLANNED)
        transit_url = reverse('start_transit', args=[self.order.pk])
        response = self.client.post(transit_url, follow=True)
        self.assertContains(response, 'Non tutti gli articoli sono disponibili.')
        shipment.refresh_from_db()
        self.assertEqual(shipment.status, ShipmentStatus.PLANNED)

        response = self.client.post(reverse('register_arrival', args=[self.order.pk]), {
            'lines': [line.pk],
        })
        self.assertRedirects(response, self.detail_url)
        line.refresh_from_db()
        self.assertEqual(line.status, LineStatus.AVAILABLE)
        self.assertEqual(line.available_quantity, 3)
        self.assertRedirects(self.client.post(transit_url), self.detail_url)
        shipment.refresh_from_db()
        self.assertEqual(shipment.status, ShipmentStatus.IN_TRANSIT)

        response = self.client.post(reverse('deliver_shipment', args=[self.order.pk]), {
            'actual_date': today.isoformat(),
        })
        self.assertRedirects(response, self.detail_url)
        shipment.refresh_from_db()
        self.assertEqual(shipment.status, ShipmentStatus.DELIVERED)
        self.assertEqual(shipment.actual_date, today)

    def test_cannot_plan_shipment_with_lines_still_to_order(self):
        self.order.set_delivery_preference(True)
        self.order.add_line(self.article, 3, [])
        self.order.confirm()
        response = self.client.post(reverse('plan_shipment', args=[self.order.pk]), {
            **self.address, 'expected_date': self.order.created_at.isoformat(),
        })
        self.assertFormError(response.context['shipment_plan_form'], None,
                             'Ci sono righe ancora da ordinare al produttore.')
        self.assertFalse(Shipment.objects.filter(order=self.order).exists())

    def test_second_shipment_cannot_replace_the_first(self):
        self.order.set_delivery_preference(True)
        self.order.add_line(self.article, 1, [])
        self.order.confirm()
        url = reverse('plan_shipment', args=[self.order.pk])
        data = {**self.address, 'expected_date': self.order.created_at.isoformat()}
        self.assertRedirects(self.client.post(url, data), self.detail_url)
        first = Shipment.objects.get(order=self.order)
        response = self.client.post(url, {**data, 'street': 'Via Milano'})
        self.assertFormError(response.context['shipment_plan_form'], None,
                             "L'ordine ha già una spedizione.")
        self.assertEqual(Shipment.objects.get(order=self.order), first)
        first.refresh_from_db()
        self.assertEqual(first.street, self.address['street'])

    def test_excessive_quantity_cannot_add_or_edit_line(self):
        line = self.order.add_line(self.article, 1, [self.red])
        for action, pk in [('add_order_line', self.article.pk), ('edit_order_line', line.pk)]:
            with self.subTest(action=action):
                response = self.client.post(reverse(action, args=[self.order.pk, pk]),
                                            {'quantity': '99999999999999999999'})
                self.assertEqual(response.status_code, 200)
                self.assertIn('quantity', response.context['form'].errors)
                self.assertContains(response, 'max="2147483647"')
        self.assertEqual(self.order.lines.get().quantity, 1)
        self.assertIn(self.red, line.options.all())

    def test_detail_shows_current_draft_price_and_frozen_unit_price_after_confirmation(self):
        self.order.add_line(self.article, 2, [self.red])
        self.article.base_price = Decimal('550.00')
        self.article.save(update_fields=['base_price'])
        response = self.client.get(self.detail_url)
        self.assertContains(response, 'Prezzo unitario: € 600,00')
        self.assertContains(response, '<div class="cart-line-total">€ 1200,00</div>', html=True)

        self.order.confirm()
        self.article.base_price = Decimal('700.00')
        self.article.save(update_fields=['base_price'])
        response = self.client.get(self.detail_url)
        self.assertContains(response, 'Prezzo unitario: € 600,00')
        self.assertContains(response, '<div class="cart-line-total">€ 1200,00</div>', html=True)

    def test_detail_distinguishes_pending_supply_from_pending_arrival(self):
        line = self.order.add_line(self.article, 3, [])
        self.order.confirm()
        response = self.client.get(self.detail_url)
        self.assertContains(response, 'Disponibili 2 · Da ordinare 1')
        line.refresh_from_db()
        arrival = date.today() + timedelta(days=3)
        self.order.request_supply([line], arrival)
        response = self.client.get(self.detail_url)
        self.assertContains(response, 'Disponibili 2 · Da ricevere 1')
        self.assertContains(response, f'Arrivo previsto: {arrival:%d/%m/%Y}')
        self.assertNotContains(response, 'Da ordinare 1')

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

    def test_supply_and_arrival_identify_similar_lines(self):
        standard = self.order.add_line(self.article, 3, [])
        red = self.order.add_line(self.article, 1, [self.red])
        other = self.order.add_line(self.article, 2, [self.red])
        self.order.confirm()
        response = self.client.get(self.detail_url)
        self.assertContains(response, f'Riga #{red.pk} · Divano (Test Srl) · Colore: Rosso · Da ordinare: 1')
        self.assertContains(response, f'Riga #{other.pk} · Divano (Test Srl) · Colore: Rosso · Da ordinare: 2')
        self.assertContains(response, f'Riga #{standard.pk} · Divano (Test Srl) · Standard · Da ordinare: 1')

        arrival = date.today() + timedelta(days=3)
        response = self.client.post(reverse('request_supply', args=[self.order.pk]), {
            'lines': [standard.pk, red.pk], 'expected_arrival_date': arrival.isoformat(),
        }, follow=True)
        for line, options in [(standard, 'Standard'), (red, 'Colore: Rosso')]:
            self.assertContains(response, f'Riga #{line.pk} · Divano (Test Srl) · {options} · '
                                          f'Da ricevere: 1 · Arrivo previsto: {arrival:%d/%m/%Y}')
        self.assertNotEqual(response.context['supply_form']['lines'].auto_id,
                            response.context['arrival_form']['lines'].auto_id)

    def test_planned_delivery_cannot_precede_order(self):
        self.order.add_line(self.article, 1, [])
        self.order.set_delivery_preference(True)
        self.order.confirm()
        url = reverse('plan_shipment', args=[self.order.pk])
        before = self.order.created_at - timedelta(days=1)
        response = self.client.post(url, {**self.address, 'expected_date': before.isoformat()})
        self.assertContains(response, 'non può precedere la data dell’ordine')
        self.assertFalse(Shipment.objects.filter(order=self.order).exists())
        response = self.client.post(url, {**self.address, 'expected_date': self.order.created_at.isoformat()})
        self.assertRedirects(response, self.detail_url)

    def test_actual_delivery_can_be_early_but_not_before_order_or_in_future(self):
        today = timezone.localdate()
        self.order.add_line(self.article, 1, [])
        self.order.set_delivery_preference(True)
        self.order.confirm()
        shipment = self.order.plan_shipment('Via Roma', '1', '61032', 'Fano', today + timedelta(days=2))
        shipment.start_transit()
        url = reverse('deliver_shipment', args=[self.order.pk])
        for invalid in [self.order.created_at - timedelta(days=1), today + timedelta(days=1)]:
            with self.subTest(invalid=invalid):
                response = self.client.post(url, {'actual_date': invalid.isoformat()})
                self.assertEqual(response.status_code, 200)
                shipment.refresh_from_db()
                self.assertEqual(shipment.status, ShipmentStatus.IN_TRANSIT)
                self.assertIsNone(shipment.actual_date)
        response = self.client.post(url, {'actual_date': today.isoformat()})
        self.assertRedirects(response, self.detail_url)
        shipment.refresh_from_db()
        self.assertEqual(shipment.actual_date, today)


class CatalogAndStockViewTestCase(DatiDiProva):
    def setUp(self):
        employee = Employee.objects.create_user(
            email='staff@example.com', first_name='Anna', last_name='Neri',
        )
        self.client.force_login(employee)
        self.update_url = reverse('update_stock', args=[self.article.pk])

    def test_catalog_and_order_use_filters_without_article_search(self):
        order = self.new_order()
        excluded = self.new_article('Divano da ufficio', room='OFFICE')
        for url in (reverse('catalog'), reverse('choose_article', args=[order.pk])):
            with self.subTest(url=url):
                response = self.client.get(url, {'q': 'inesistente', 'room': 'LIVING_ROOM'})
                self.assertNotContains(response, 'name="q"')
                self.assertContains(response, self.article.name)
                self.assertNotContains(response, excluded.name)
                self.assertEqual(list(response.context['articles']), [self.article])
                self.assertContains(response, 'name="manufacturer"')
                self.assertContains(response, 'name="article_type"')
        self.assertContains(response, f"{reverse('article_detail', args=[self.article.pk])}?ordine={order.pk}")

    def test_low_stock_only_active_below_threshold_ordered_by_manufacturer(self):
        other = catalog.add_manufacturer('Alfa', '123', 'info@alfa.it')
        table = catalog.add_article(
            other.pk, 'Tavolo', 'KITCHEN', 'TABLE', '120x80', 'Legno', 'Noce', 'Opaco',
            Decimal('300.00'), 0, 1,
        )
        url = reverse('catalog')
        stock.update_stock(self.article.pk, self.article.reorder_threshold)
        response = self.client.get(url, {'understock': 'on'})
        self.assertEqual(list(response.context['articles']), [table])
        stock.update_stock(self.article.pk, 0)
        response = self.client.get(url, {'understock': 'on'})
        self.assertEqual(list(response.context['articles']), [table, self.article])
        response = self.client.get(url, {'understock': 'on', 'room': 'KITCHEN'})
        self.assertEqual(list(response.context['articles']), [table])
        table.withdraw()
        response = self.client.get(url, {'understock': 'on', 'room': 'KITCHEN'})
        self.assertContains(response, 'Nessun articolo sottoscorta')

    def test_low_stock_form_replaces_total_and_preserves_filters(self):
        self.article.reorder_threshold = 3
        self.article.save()
        params = {
            'understock': 'on', 'room': 'LIVING_ROOM', 'article_type': 'SOFA',
            'manufacturer': self.manufacturer.pk, 'ordine': self.new_order().pk,
        }
        response = self.client.get(reverse('catalog'), params)
        self.assertContains(response, 'Nuova giacenza totale')
        self.assertContains(response, 'Soglia di riordino')
        self.assertContains(response, self.update_url)
        response = self.client.post(self.update_url, {**params, 'quantity': 3, 'expected_stock': 2}, follow=True)
        self.article.refresh_from_db()
        self.assertEqual(self.article.stock, 3)
        self.assertEqual(response.wsgi_request.GET.dict(), {k: str(v) for k, v in params.items()})
        self.assertContains(response, 'Nessun articolo sottoscorta')

    def test_stock_form_only_in_filtered_catalog(self):
        stock.update_stock(self.article.pk, 0)
        detail = self.client.get(reverse('article_detail', args=[self.article.pk]))
        self.assertContains(detail, 'Giacenza')
        self.assertNotContains(detail, 'Soglia di riordino')
        self.assertNotContains(detail, 'Aggiorna giacenza')
        self.assertNotContains(detail, self.update_url)
        self.assertNotContains(self.client.get(reverse('catalog')), self.update_url)
        self.assertEqual(self.client.get(self.update_url).status_code, 405)

    def test_stock_form_detects_order_confirmed_since_opening_catalog(self):
        self.article.reorder_threshold = 3
        self.article.save()
        order = self.new_order()
        order.add_line(self.article, 1, [])
        order.confirm()
        response = self.client.post(self.update_url, {'quantity': 4, 'expected_stock': 2}, follow=True)
        self.assertContains(response, 'La giacenza è cambiata')
        self.article.refresh_from_db()
        self.assertEqual(self.article.stock, 1)
        self.assertContains(response, 'name="expected_stock" value="1"')

    def test_stock_can_be_lowered_or_cleared_from_filtered_catalog(self):
        self.article.reorder_threshold = 3
        self.article.save()
        url = reverse('catalog', query={'understock': 'on'})
        article = self.client.get(url).context['articles'][0]
        self.assertEqual(article.stock_form['quantity'].value(), 2)
        for quantity in (1, 0):
            data = {'quantity': quantity, 'expected_stock': self.article.stock}
            self.assertRedirects(self.client.post(self.update_url, data), url)
            self.article.refresh_from_db()
            self.assertEqual(self.article.stock, quantity)

    def test_invalid_stock_or_withdrawn_article_cannot_be_saved(self):
        self.article.reorder_threshold = 3
        self.article.save()
        params = {'room': 'LIVING_ROOM', 'ordine': self.new_order().pk, 'expected_stock': 2}
        for quantity in ('', '-1', '1.5'):
            response = self.client.post(self.update_url, {**params, 'quantity': quantity})
            self.assertTemplateUsed(response, 'showroom/catalog.html')
            self.assertContains(response, 'name="room" value="LIVING_ROOM"')
            self.assertEqual(response.context['order_id'], params['ordine'])
            self.assertContains(response, f'id="stock-{self.article.pk}-quantity"')
            article = response.context['articles'][0]
            self.assertIn('quantity', article.stock_form.errors)
            self.assertContains(response, article.stock_form.errors['quantity'][0])
        self.article.refresh_from_db()
        self.assertEqual(self.article.stock, 2)
        self.article.withdraw()
        self.assertEqual(self.client.post(self.update_url, {**params, 'quantity': 1}).status_code, 404)

    def test_orders_menu_opens_customer_search_and_history(self):
        order = self.new_order()
        search_url = reverse('customer_search') + '?next=customer_orders'
        self.assertContains(self.client.get(reverse('home')), search_url)
        response = self.client.get(search_url + '&text=Rossi')
        self.assertContains(response, 'Cerca un cliente')
        history = reverse('customer_orders', args=[self.customer.pk])
        self.assertContains(response, history)
        self.assertContains(self.client.get(history), reverse('order_detail', args=[order.pk]))
