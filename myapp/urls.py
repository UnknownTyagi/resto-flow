from django.contrib.auth.views import LogoutView
from django.urls import include, path

from . import api, customer, kitchen, owner_menu, views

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
    path('r/<slug:slug>/order/<int:number>/receipt.pdf', customer.receipt, name='receipt'),
    path('r/<slug:slug>/order/<int:number>/track/', customer.track, name='track'),
    path('r/<slug:slug>/order/<int:number>/cancel/', customer.cancel, name='cancel'),
    path('r/<slug:slug>/track/', customer.track_search, name='track_search'),
    path('r/<slug:slug>/orders/', customer.history, name='history'),
    path('r/<slug:slug>/api/order/<int:number>/', api.order_status, name='order_status'),
    path('r/<slug:slug>/api/order/<int:number>/status/', api.change_status, name='change_status'),
    path('r/<slug:slug>/contact/', customer.contact, name='contact'),
    path('r/<slug:slug>/owner/', views.owner, name='owner'),
    path('r/<slug:slug>/waiter/', views.waiter, name='waiter'),
    path('r/<slug:slug>/kitchen/', kitchen.kitchen, name='kitchen'),
    path('r/<slug:slug>/kitchen/data/', kitchen.kitchen_data, name='kitchen_data'),
    path('r/<slug:slug>/kitchen/dish/<int:pk>/', kitchen.sold_out, name='sold_out'),
    path('r/<slug:slug>/owner/menu/', owner_menu.menu, name='menu'),
    path('r/<slug:slug>/owner/dish/add/', owner_menu.dish, name='dish_add'),
    path('r/<slug:slug>/owner/dish/<int:pk>/', owner_menu.dish, name='dish_edit'),
    path('r/<slug:slug>/owner/dish/<int:pk>/delete/', owner_menu.dish_delete, name='dish_delete'),
    path('r/<slug:slug>/owner/dish/<int:pk>/toggle/', owner_menu.dish_toggle, name='dish_toggle'),
    path('r/<slug:slug>/owner/category/add/', owner_menu.category, name='category_add'),
    path('r/<slug:slug>/owner/category/<int:pk>/', owner_menu.category, name='category_edit'),
    path('r/<slug:slug>/owner/category/<int:pk>/delete/', owner_menu.category_delete, name='category_delete'),
]