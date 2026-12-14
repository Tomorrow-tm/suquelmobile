from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LogoutView
from django.urls import path
from django.views.generic import TemplateView
from showroom.views import catalog, customer, order, procurement, shipment, stock
from showroom.views.auth import AddEmployeeView, EmployeeLoginView
from showroom.views.home import HomeView

urlpatterns = [
    path('', login_required(TemplateView.as_view(
        template_name='showroom/mockups/catalog.html',
    )), name='home'),
    path('dashboard/', HomeView.as_view(), name='dashboard'),
    path('mockups/', login_required(TemplateView.as_view(
        template_name='showroom/mockups/catalog.html',
    )), name='mockup_home'),
    path('mockups/catalogo/', login_required(TemplateView.as_view(
        template_name='showroom/mockups/catalog.html',
    )), name='mockup_catalog'),
    path('mockups/articoli/<slug:slug>/', login_required(TemplateView.as_view(
        template_name='showroom/mockups/article_detail.html',
    )), name='mockup_article_detail'),
    path('mockups/carrello/', login_required(TemplateView.as_view(
        template_name='showroom/mockups/cart.html',
    )), name='mockup_cart'),
    path('mockups/checkout/', login_required(TemplateView.as_view(
        template_name='showroom/mockups/checkout.html',
    )), name='mockup_checkout'),
    path('mockups/dipendenti/', login_required(TemplateView.as_view(
        template_name='showroom/mockups/employees.html',
    )), name='mockup_employees'),
    path('mockups/produttori/', login_required(TemplateView.as_view(
        template_name='showroom/mockups/manufacturers.html',
    )), name='mockup_manufacturers'),
    path('mockups/clienti/', login_required(TemplateView.as_view(
        template_name='showroom/mockups/customers.html',
    )), name='mockup_customers'),
    path('mockups/ordini/', login_required(TemplateView.as_view(
        template_name='showroom/mockups/orders.html',
    )), name='mockup_orders'),
    path('mockups/ordini/<slug:order_code>/', login_required(TemplateView.as_view(
        template_name='showroom/mockups/order_detail.html',
    )), name='mockup_order_detail'),
    path('login/', EmployeeLoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('employees/new/', AddEmployeeView.as_view(), name='add_employee'),

    path('catalog/', catalog.CatalogView.as_view(), name='catalog'),
    path('catalog/new/', catalog.AddArticleView.as_view(), name='add_article'),
    path('catalog/<int:article_id>/', catalog.ArticleDetailView.as_view(), name='article_detail'),
    path('catalog/<int:article_id>/edit/', catalog.EditArticleView.as_view(), name='edit_article'),
    path('catalog/<int:article_id>/withdraw/', catalog.WithdrawArticleView.as_view(), name='withdraw_article'),
    path('catalog/<int:article_id>/options/associate/', catalog.AssociateOptionView.as_view(), name='associate_option'),
    path('catalog/<int:article_id>/options/<int:option_id>/edit/', catalog.EditCompatibilityView.as_view(), name='edit_compatibility'),
    path('manufacturers/new/', catalog.AddManufacturerView.as_view(), name='add_manufacturer'),
    path('options/new/', catalog.AddOptionView.as_view(), name='add_option'),

    path('customers/search/', customer.CustomerSearchView.as_view(), name='customer_search'),
    path('customers/new/', customer.RegisterCustomerView.as_view(), name='register_customer'),
    path('customers/<int:customer_id>/edit/', customer.EditCustomerView.as_view(), name='edit_customer'),

    path('customers/<int:customer_id>/orders/', order.CustomerOrdersView.as_view(), name='customer_orders'),
    path('customers/<int:customer_id>/orders/new/', order.CreateOrderView.as_view(), name='create_order'),
    path('orders/<int:order_id>/', order.OrderDetailView.as_view(), name='order_detail'),
    path('orders/<int:order_id>/lines/choose/', order.ChooseArticleView.as_view(), name='choose_article'),
    path('orders/<int:order_id>/lines/add/<int:article_id>/', order.AddOrderLineView.as_view(), name='add_order_line'),
    path('orders/<int:order_id>/lines/<int:line_id>/edit/', order.EditOrderLineView.as_view(), name='edit_order_line'),
    path('orders/<int:order_id>/lines/<int:line_id>/remove/', order.RemoveOrderLineView.as_view(), name='remove_order_line'),
    path('orders/<int:order_id>/confirm/', order.ConfirmOrderView.as_view(), name='confirm_order'),
    path('orders/<int:order_id>/cancel/', order.CancelOrderView.as_view(), name='cancel_order'),
    path('orders/<int:order_id>/complete/', order.CompleteOrderView.as_view(), name='complete_order'),

    path('orders/<int:order_id>/payments/new/', order.RegisterPaymentView.as_view(), name='register_payment'),
    path('orders/<int:order_id>/supply/', procurement.RequestSupplyView.as_view(), name='request_supply'),
    path('orders/<int:order_id>/arrival/', procurement.RegisterArrivalView.as_view(), name='register_arrival'),
    path('orders/<int:order_id>/shipment/plan/', shipment.PlanShipmentView.as_view(), name='plan_shipment'),
    path('orders/<int:order_id>/shipment/transit/', shipment.StartTransitView.as_view(), name='start_transit'),
    path('orders/<int:order_id>/shipment/deliver/', shipment.DeliverShipmentView.as_view(), name='deliver_shipment'),
    path('stock/low/', stock.LowStockView.as_view(), name='low_stock'),
    path('stock/<int:article_id>/update/', stock.UpdateStockView.as_view(), name='update_stock'),
]
