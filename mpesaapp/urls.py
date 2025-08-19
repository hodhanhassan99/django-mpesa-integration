from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('stk-push/', views.stk_push, name='stk_push'),
    path('stk-push/api/', views.stk_push_api, name='stk_push_api'),
    path('mpesa-callback/', views.mpesa_callback, name='mpesa_callback'),
]