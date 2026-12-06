from django.contrib.auth.views import LogoutView
from django.urls import path
from showroom.views import catalog
from showroom.views import customer
from showroom.views.auth import AddEmployeeView, EmployeeLoginView
from showroom.views.home import HomeView

urlpatterns = [
    path('', HomeView.as_view(), name='home'),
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
]