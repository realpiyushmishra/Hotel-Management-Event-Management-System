# urls.py

from django.urls import path
from . import views

urlpatterns = [
    path('', views.spa, name='spa'),
    path('book/', views.book_spa, name='book_spa'),
  path('slots/', views.get_available_slots, name='spa_slots'),
    path('admin-spa/', views.admin_spa, name='Adminspa'),
 path('spa/payment/success/', views.spa_payment_success, name='spa_payment_success'),

]
