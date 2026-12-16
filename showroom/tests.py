from django.urls import reverse
from datetime import date, timedelta
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.test import TestCase
from showroom.models import (
    Article, Compatibility, Customer, Employee, LineStatus, Manufacturer,
    Option, Order, OrderStatus, PaymentMethod, ShipmentStatus,
)
from showroom.services import auth, catalog, customer, stock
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


class EmployeeTestCase(TestCase):
    def test_password(self):
        employee = Employee.objects.create_user(
            email='a@a.it', password='Segreta12345', first_name='Anna', last_name='Neri')
        self.assertNotEqual(employee.password, 'Segreta12345')
        self.assertTrue(employee.check_password('Segreta12345'))

    def test_standard_role(self):
        employee = Employee.objects.create_user(
            email='a@a.it', password='Segreta12345', first_name='Anna', last_name='Neri')
        self.assertFalse(employee.is_administrator())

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
            email='st@a.it', password='Segreta12345', first_name='Sara', last_name='Blu')

    def test_standard_cannot_enter(self):
        self.client.force_login(self.standard)
        response = self.client.get(reverse('admin:showroom_article_changelist'))
        self.assertEqual(response.status_code, 403)

    def test_standard_can_only_view_manufacturers(self):
        self.client.force_login(self.standard)
        changelist_url = reverse('admin:showroom_manufacturer_changelist')
        response = self.client.get(changelist_url)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Aggiungi produttore')

        manufacturer = Manufacturer.objects.first()
        if manufacturer:
            change_url = reverse('admin:showroom_manufacturer_change', args=[manufacturer.id])
            post_response = self.client.post(change_url, {
                'name': 'NomeModificato',
                'phone_number': manufacturer.phone_number,
                'email': manufacturer.email,
            })
            self.assertEqual(post_response.status_code, 403)

    def test_administrator_sees_compatibilities(self):
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('admin:showroom_article_change', args=[self.article.id]))
        self.assertContains(response, 'compatibilities-TOTAL_FORMS')

    def test_withdrawn_article_is_read_only(self):
        self.article.withdraw()
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('admin:showroom_article_change', args=[self.article.id]))
        self.assertNotContains(response, 'name="base_price"')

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

    def test_administrator_cannot_deactivate_himself(self):
        self.client.force_login(self.admin_user)
        self.client.post(reverse('admin:showroom_employee_change', args=[self.admin_user.id]), {
            'email': 'ad@a.it', 'first_name': 'Ada', 'last_name': 'Neri',
            'role': 'STANDARD', 'is_active': '',
        })
        self.admin_user.refresh_from_db()
        self.assertEqual(self.admin_user.role, 'ADMINISTRATOR')
        self.assertTrue(self.admin_user.is_active)

class CustomerTestCase(DatiDiProva):
    def test_display_name(self):
        self.assertEqual(self.customer.get_display_name(), 'Mario Rossi')
        self.assertEqual(self.customer.get_fiscal_code(), 'RSSMRA80A01H501Z')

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


class ArticleTestCase(DatiDiProva):
    def test_price(self):
        self.assertEqual(self.article.calculate_price([self.red]), Decimal('550.00'))

    def test_base_price(self):
        self.assertEqual(self.article.calculate_price([]), Decimal('500.00'))

    def test_stock(self):
        self.article.decrease_stock(2)
        self.article.refresh_from_db()
        self.assertEqual(self.article.stock, 0)

    def test_stock_limit(self):
        with self.assertRaises(ValidationError):
            self.article.decrease_stock(3)

    def test_withdraw(self):
        self.article.withdraw()
        self.article.refresh_from_db()
        self.assertFalse(self.article.is_active)

    def test_withdraw_twice(self):
        self.article.withdraw()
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
        self.assertContains(response, 'Rosso (+50.00 €) (non disponibile)')
        self.assertEqual(
            response.context['form'].fields['option_0'].initial,
            str(self.red.id)
        )

        self.client.post(url, {
            'quantity': 2,
            'option_0': str(self.red.id)
        })

        line.refresh_from_db()
        self.assertEqual(line.quantity, 1)
        self.assertIn(self.red, line.options.all())

        self.client.post(url, {
            'quantity': 2,
            'option_0': str(self.blue.id)
        })

        line.refresh_from_db()
        self.assertEqual(line.quantity, 2)
        self.assertIn(self.blue, line.options.all())
        self.assertNotIn(self.red, line.options.all())

    def test_lines_locked(self):
        order = self.new_order()
        order.add_line(self.article, 1, [])
        order.confirm()
        with self.assertRaises(ValidationError):
            order.add_line(self.article, 1, [])

    def test_cancel(self):
        order = self.new_order()
        order.add_line(self.article, 1, [])
        order.confirm()
        with self.assertRaises(ValidationError):
            order.cancel()

    def test_payment_limit(self):
        order = self.new_order()
        order.add_line(self.article, 1, [])
        order.confirm()
        order.add_payment(Decimal('200.00'), PaymentMethod.CARD)
        self.assertEqual(order.get_residual(), Decimal('300.00'))
        with self.assertRaises(ValidationError):
            order.add_payment(Decimal('300.01'), PaymentMethod.CASH)
        
    def test_payment_info(self):
        order = self.new_order()
        order.add_line(self.article, 1, [])
        order.confirm()
        order.add_payment(Decimal('200.00'), PaymentMethod.CASH)
        employee = Employee.objects.create_user(email='test@test.it', password='Segreta12345',first_name='Mario', last_name='Rossi')
        self.client.force_login(employee)
        url = reverse('register_payment', args=[order.id])
        response = self.client.get(url)
        self.assertContains(response, 'totale 500.00')
        self.assertContains(response, 'pagato 200.00')
        self.assertContains(response, 'residuo 300.00')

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

    def test_shipment_date(self):
        order = self.new_order()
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
        order.register_arrival([standard, custom])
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
        auth.add_employee('Anna', 'Neri', 'a@a.it', 'Segreta12345', 'STANDARD')
        with self.assertRaises(ValidationError):
            auth.add_employee('Anna', 'Neri', 'a@a.it', 'Segreta12345', 'STANDARD')

    def test_filter_articles(self):
        self.assertEqual(list(catalog.filter_articles(room='LIVING_ROOM')), [self.article])
        self.assertEqual(list(catalog.filter_articles(room='KITCHEN')), [])

    def test_search_customers(self):
        self.assertEqual(list(customer.search_customers('rossi')), [self.customer])
        self.assertEqual(list(customer.search_customers('RSSMRA80')), [self.customer])
        with self.assertRaises(ValidationError):
            customer.search_customers('   ')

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