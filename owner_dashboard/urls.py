from django.urls import path
from . import views

app_name = 'owner_dashboard'

urlpatterns = [
    # Dashboard
    path('dashboard/',                          views.dashboard_view,           name='dashboard'),

    # Billing
    path('bill-printing/',                      views.bill_printing_view,       name='bill-printing'),
    path('print-bill/<int:order_id>/',          views.print_bill_view,          name='print-bill'),

    # Payment Voucher
    path('payment-voucher/',                    views.payment_voucher_view,     name='payment-voucher'),
    path('print-voucher/<int:transaction_id>/', views.print_voucher_view,       name='print-voucher'),

    # Financial Records
    path('records/<str:record_type>/',          views.financial_records_view,   name='financial-records'),

    # Reservations
    path('bookings/',                           views.bookings_view,            name='bookings'),

    # Events
    path('events/',                             views.events_view,              name='events'),
    path('events/add/',                         views.event_add_view,           name='event-add'),
    path('events/<int:event_id>/',              views.event_detail_view,        name='event-detail'),
    path('events/<int:event_id>/edit/',         views.event_edit_view,          name='event-edit'),
    path('events/<int:event_id>/payment/',      views.event_add_payment,        name='event-payment'),
    path('events/<int:event_id>/expense/',      views.event_add_expense_view,   name='event-expense'),
     path('events/<int:event_id>/lineitem/', views.event_add_lineitem, name='event-lineitem'),
    path('events/<int:event_id>/lineitem/<int:item_id>/delete/',views.event_lineitem_delete, name='event-lineitem-delete'),
    path('events/<int:event_id>/invoice/',views.event_invoice_view, name='event-invoice'),

    # Vendors
    path('vendors/',                        views.vendor_list_view,   name='vendor-list'),
    path('vendors/add/',                    views.vendor_add_view,    name='vendor-add'),
    path('vendors/<int:vendor_id>/',        views.vendor_detail_view, name='vendor-detail'),
    path('vendors/<int:vendor_id>/delete/', views.vendor_delete_view, name='vendor-delete'),
    path('api/vendors/',                    views.vendor_api,         name='vendor-api'),
 
    # Purchase
    path('purchase-entry/',                     views.purchase_entry_view,      name='purchase-entry'),
    path('purchase/<int:purchase_id>/print/',   views.print_purchase_view,      name='print-purchase'),

    # APIs
    path('api/chatbot/',                        views.chatbot_api,              name='chatbot-api'),
    path('api/notifications/',                  views.get_notifications,        name='get-notifications'),
    path('api/notification/<int:notification_id>/read/', views.mark_notification_read, name='mark-notification-read'),
    path('api/task/add/',                       views.add_todays_task,          name='add-task'),
    path('api/task/<int:task_id>/toggle/',      views.toggle_task_complete,     name='toggle-task'),
    path('api/vendors/',                        views.vendor_api,               name='vendor-api'),
]