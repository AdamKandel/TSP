# owner_dashboard/urls.py

from django.urls import path
from . import views

app_name = 'owner_dashboard'

urlpatterns = [
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('bill-printing/', views.bill_printing_view, name='bill-printing'),
    path('payment-voucher/', views.payment_voucher_view, name='payment-voucher'),
    path('print-bill/<int:order_id>/', views.print_bill_view, name='print-bill'),
    path('print-voucher/<int:transaction_id>/', views.print_voucher_view, name='print-voucher'),
    path('records/<str:record_type>/', views.financial_records_view, name='financial-records'),
    path('bookings/', views.bookings_view, name='bookings'),
    path('events/', views.event_history_view, name='events'),
    path('event/<int:event_id>/', views.event_detail_view, name='event-detail'),
    path('api/chatbot/', views.chatbot_api, name='chatbot-api'),
    path('api/notification/<int:notification_id>/read/', views.mark_notification_read, name='mark-notification-read'),
    path('api/task/add/', views.add_todays_task, name='add-task'),
    path('api/task/<int:task_id>/toggle/', views.toggle_task_complete, name='toggle-task'),
    path('api/notifications/', views.get_notifications, name='get-notifications'),
    path('purchase-entry/', views.purchase_entry_view, name='purchase-entry'),
    path('purchase/<int:purchase_id>/print/', views.print_purchase_view, name='print-purchase'),
]