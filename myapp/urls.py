from django.contrib.auth.views import LogoutView
from django.urls import include, path

from . import customer, owner_menu, views

urlpatterns = [
    path('', views.home, name='home'),
    path('go/', views.go, name='go'),
    path('restaurants/', views.restaurants, name='restaurants'),
    path('accounts/login/', views.LoginPage.as_view(), name='login'),
    path('accounts/logout/', LogoutView.as_view(), name='logout'),
    path('accounts/', include('allauth.urls')),  # Google pages
    path('r/<slug:slug>/', customer.menu, name='restaurant'),
    path('r/<slug:slug>/cart/', customer.cart_change, name='cart_change'),
    path('r/<slug:slug>/checkout/', customer.checkout, name='checkout'),
    path('r/<slug:slug>/order/<int:number>/', customer.order_done, name='order_done'),
    path('r/<slug:slug>/contact/', customer.contact, name='contact'),
    path('r/<slug:slug>/owner/', views.owner, name='owner'),
    path('r/<slug:slug>/waiter/', views.waiter, name='waiter'),
    path('r/<slug:slug>/kitchen/', views.kitchen, name='kitchen'),
    path('r/<slug:slug>/owner/menu/', owner_menu.menu, name='menu'),
    path('r/<slug:slug>/owner/dish/add/', owner_menu.dish, name='dish_add'),
    path('r/<slug:slug>/owner/dish/<int:pk>/', owner_menu.dish, name='dish_edit'),
    path('r/<slug:slug>/owner/dish/<int:pk>/delete/', owner_menu.dish_delete, name='dish_delete'),
    path('r/<slug:slug>/owner/dish/<int:pk>/toggle/', owner_menu.dish_toggle, name='dish_toggle'),
    path('r/<slug:slug>/owner/category/add/', owner_menu.category, name='category_add'),
    path('r/<slug:slug>/owner/category/<int:pk>/', owner_menu.category, name='category_edit'),
    path('r/<slug:slug>/owner/category/<int:pk>/delete/', owner_menu.category_delete, name='category_delete'),
]