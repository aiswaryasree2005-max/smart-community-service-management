from django.urls import path
from . import views

urlpatterns = [
    path('', views.request_list_view, name='request_list'),
    path('submit/', views.submit_request_view, name='submit_request'),
    path('detail/<str:request_id>/', views.request_detail_view, name='request_detail'),
    path('detail/<str:request_id>/feedback/', views.submit_feedback_view, name='submit_feedback'),
    path('review/<str:request_id>/', views.admin_review_request_view, name='admin_review_request'),
    path('close/<str:request_id>/', views.close_request_view, name='close_request'),
    path('feedback/', views.admin_feedback_list_view, name='admin_feedback_list'),
    path('sms-logs/', views.admin_sms_logs_view, name='admin_sms_logs'),
    path('sms-config/', views.admin_sms_config_view, name='admin_sms_config'),
    path('categories/', views.manage_categories_view, name='manage_categories'),
    path('categories/<int:category_id>/toggle/', views.toggle_category_view, name='toggle_category'),
]
