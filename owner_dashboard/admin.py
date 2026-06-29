# owner_dashboard/admin.py

from django.contrib import admin
from django.utils.html import format_html
from django.db.models import Sum
from django.urls import reverse
from .models import *


admin.site.site_header = "Restaurant Owner Dashboard"
admin.site.site_title = "Owner Panel"
admin.site.index_title = "Management Dashboard"


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ['name', 'phone', 'email', 'gst_number']
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'logo', 'address', 'phone', 'email')
        }),
        ('Legal Details', {
            'fields': ('gst_number', 'fssai_number')
        }),
    )


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['transaction_id', 'date', 'transaction_type', 'amount', 'payment_method', 'status_badge']
    list_filter = ['transaction_type', 'payment_method', 'category', 'date']
    search_fields = ['transaction_id', 'description', 'paid_to', 'received_from']
    readonly_fields = ['transaction_id', 'created_at']
    date_hierarchy = 'date'
    
    fieldsets = (
        ('Transaction Details', {
            'fields': ('transaction_id', 'date', 'transaction_type', 'category', 'amount')
        }),
        ('Payment Information', {
            'fields': ('payment_method', 'cheque_number', 'cheque_date', 'cheque_bank', 'cheque_status')
        }),
        ('Additional Details', {
            'fields': ('description', 'paid_to', 'received_from', 'receipt_image')
        }),
        ('Relationships', {
            'fields': ('related_order', 'related_event', 'related_purchase'),
            'classes': ('collapse',)
        }),
    )
    
    def status_badge(self, obj):
        if obj.transaction_type == 'income':
            color = '#27ae60'
            icon = 'arrow-up'
        elif obj.transaction_type == 'expense':
            color = '#e74c3c'
            icon = 'arrow-down'
        else:
            color = '#f39c12'
            icon = 'shopping-cart'
        
        return format_html(
            '<span style="background-color: {}; color: white; padding: 5px 12px; '
            'border-radius: 15px; font-weight: bold; font-size: 11px;">'
            '<i class="fas fa-{}"></i> {}</span>',
            color, icon, obj.get_transaction_type_display()
        )
    status_badge.short_description = 'Type'



@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'current_stock_display', 'minimum_stock', 'stock_status', 'stock_value']
    list_filter = ['category', 'unit']
    search_fields = ['name', 'category']
    
    def current_stock_display(self, obj):
        # Convert Decimal to string properly
        stock = obj.current_stock
        unit = obj.unit
        return f"{stock} {unit}"
    current_stock_display.short_description = 'Current Stock'
    
    def stock_status(self, obj):
        if obj.is_low_stock():
            return format_html(
                '<span style="background-color: #e74c3c; color: white; padding: 5px 12px; '
                'border-radius: 15px; font-weight: bold; font-size: 11px;">'
                '<i class="fas fa-exclamation-triangle"></i> LOW STOCK</span>'
            )
        return format_html(
            '<span style="background-color: #27ae60; color: white; padding: 5px 12px; '
            'border-radius: 15px; font-weight: bold; font-size: 11px;">'
            '<i class="fas fa-check"></i> OK</span>'
        )
    stock_status.short_description = 'Status'
    
    def stock_value(self, obj):
        # Calculate value and convert to regular string
        try:
            value = obj.stock_value()
            # Convert to float then format
            formatted_value = "{:,.2f}".format(float(value))
            return format_html('<span>₹{}</span>', formatted_value)
        except Exception as e:
            return format_html('<span>₹0.00</span>')
    stock_value.short_description = 'Value'

class PurchaseItemInline(admin.TabularInline):
    model = PurchaseItem
    extra = 1
    fields = ['inventory_item', 'quantity', 'unit_price', 'total_price']
    readonly_fields = ['total_price']


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ['purchase_id', 'vendor_name', 'purchase_date', 'total_amount', 'payment_status', 'balance_display']
    list_filter = ['payment_status', 'purchase_date']
    search_fields = ['purchase_id', 'vendor_name', 'invoice_number']
    readonly_fields = ['purchase_id', 'created_at']
    date_hierarchy = 'purchase_date'
    inlines = [PurchaseItemInline]
    
    fieldsets = (
        ('Purchase Information', {
            'fields': ('purchase_id', 'vendor_name', 'vendor_phone', 'invoice_number', 'purchase_date')
        }),
        ('Financial Details', {
            'fields': ('total_amount', 'payment_status', 'amount_paid')
        }),
        ('Additional', {
            'fields': ('notes', 'invoice_image', 'created_at')
        }),
    )
    
    def balance_display(self, obj):
        try:
            balance = obj.balance_amount()
            if balance > 0:
                formatted_balance = "{:,.2f}".format(float(balance))
                return format_html('<span>₹{}</span>', formatted_balance)
            return format_html(
                '<span style="color: #27ae60; font-weight: bold;">PAID</span>'
            )
        except Exception as e:
            return format_html('<span>-</span>')
    balance_display.short_description = 'Balance'


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ['name', 'phone', 'email', 'total_orders', 'total_spent', 'date_joined']
    search_fields = ['name', 'phone', 'email']
    readonly_fields = ['total_orders', 'total_spent', 'date_joined']
    date_hierarchy = 'date_joined'


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    fields = ['menu_item', 'quantity', 'unit_price', 'subtotal']
    readonly_fields = ['subtotal']


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_id', 'order_type', 'customer_name', 'total_amount', 'payment_method', 'status_badge', 'created_at']
    list_filter = ['order_type', 'status', 'payment_status', 'created_at']
    search_fields = ['order_id', 'customer_name', 'customer_phone']
    readonly_fields = ['order_id', 'total_amount', 'created_at']
    date_hierarchy = 'created_at'
    inlines = [OrderItemInline]
    
    fieldsets = (
        ('Order Information', {
            'fields': ('order_id', 'order_type', 'table', 'event', 'status')
        }),
        ('Customer Details', {
            'fields': ('customer', 'customer_name', 'customer_phone')
        }),
        ('Financial Details', {
            'fields': ('subtotal', 'discount_amount', 'tax_amount', 'service_charge', 'total_amount')
        }),
        ('Payment', {
            'fields': ('payment_method', 'payment_status')
        }),
        ('Additional', {
            'fields': ('notes', 'created_at', 'completed_at', 'created_by')
        }),
    )
    
    def status_badge(self, obj):
        colors = {
            'pending': '#f39c12',
            'preparing': '#3498db',
            'completed': '#27ae60',
            'cancelled': '#e74c3c',
        }
        color = colors.get(obj.status, '#95a5a6')
        
        return format_html(
            '<span style="background-color: {}; color: white; padding: 5px 12px; '
            'border-radius: 15px; font-weight: bold; font-size: 11px;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Status'


# @admin.register(MenuItem)
# class MenuItemAdmin(admin.ModelAdmin):
#     list_display = ['name', 'category', 'price', 'cost_price', 'profit_margin_display', 'is_available', 'is_popular']
#     list_filter = ['category', 'is_available', 'is_popular']
#     search_fields = ['name', 'description']
#     list_editable = ['is_available', 'is_popular']
    
#     def profit_margin_display(self, obj):
#         margin = obj.profit_margin()
#         color = '#27ae60' if margin > 60 else '#f39c12' if margin > 40 else '#e74c3c'
        
#         return format_html(
#             '<span style="color: {}; font-weight: bold;">{:.1f}%</span>',
#             color, margin
#         )
#     profit_margin_display.short_description = 'Profit Margin'


@admin.register(Table)
class TableAdmin(admin.ModelAdmin):
    list_display = ['table_number', 'capacity', 'location', 'status_display']
    list_filter = ['location', 'is_available', 'is_reserved']
    ordering = ['table_number']
    
    def status_display(self, obj):
        if obj.is_available and not obj.is_reserved:
            color = '#27ae60'
            status = 'Available'
            icon = 'check'
        elif obj.is_reserved:
            color = '#f39c12'
            status = 'Reserved'
            icon = 'clock'
        else:
            color = '#e74c3c'
            status = 'Occupied'
            icon = 'times'
        
        return format_html(
            '<span style="background-color: {}; color: white; padding: 5px 12px; '
            'border-radius: 15px; font-weight: bold; font-size: 11px;">'
            '<i class="fas fa-{}"></i> {}</span>',
            color, icon, status
        )
    status_display.short_description = 'Status'


# @admin.register(TableReservation)
# class TableReservationAdmin(admin.ModelAdmin):
#     list_display = ['reservation_id', 'customer_name', 'table', 'date', 'time', 'guests', 'status_badge', 'source']
#     list_filter = ['status', 'source', 'date']
#     search_fields = ['reservation_id', 'customer_name', 'customer_phone']
#     readonly_fields = ['reservation_id', 'created_at']
#     date_hierarchy = 'date'
    
#     fieldsets = (
#         ('Reservation Details', {
#             'fields': ('reservation_id', 'table', 'date', 'time', 'duration', 'guests')
#         }),
#         ('Customer Information', {
#             'fields': ('customer', 'customer_name', 'customer_phone', 'customer_email')
#         }),
#         ('Additional', {
#             'fields': ('special_requests', 'status', 'source', 'created_at')
#         }),
#     )
    
#     def status_badge(self, obj):
#         colors = {
#             'pending': '#f39c12',
#             'confirmed': '#27ae60',
#             'completed': '#3498db',
#             'cancelled': '#e74c3c',
#             'no_show': '#95a5a6',
#         }
#         color = colors.get(obj.status, '#95a5a6')
        
#         return format_html(
#             '<span style="background-color: {}; color: white; padding: 5px 12px; '
#             'border-radius: 15px; font-weight: bold; font-size: 11px;">{}</span>',
#             color, obj.get_status_display()
#         )
#     status_badge.short_description = 'Status'


class EventExpenseInline(admin.TabularInline):
    model = EventExpense
    extra = 1
    fields = ['category', 'description', 'amount']


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ['event_id', 'title', 'event_type', 'customer_name', 'date', 'guests', 'total_revenue', 'status_badge']
    list_filter = ['event_type', 'status', 'date']
    search_fields = ['event_id', 'title', 'customer_name', 'customer_phone']
    readonly_fields = ['event_id', 'total_revenue', 'balance_amount', 'created_at']
    date_hierarchy = 'date'
    inlines = [EventExpenseInline]
    
    fieldsets = (
        ('Event Information', {
            'fields': ('event_id', 'title', 'event_type', 'date', 'start_time', 'end_time', 'guests')
        }),
        ('Customer Details', {
            'fields': ('customer', 'customer_name', 'customer_phone', 'customer_email')
        }),
        ('Financial Details', {
            'fields': ('package_amount', 'extra_charges', 'service_charge', 'total_revenue', 'advance_paid', 'balance_amount')
        }),
        ('Event Details', {
            'fields': ('requirements', 'menu_details', 'decoration_details')
        }),
        ('Status', {
            'fields': ('status', 'created_at', 'created_by')
        }),
    )
    
    def status_badge(self, obj):
        colors = {
            'inquiry': '#f39c12',
            'confirmed': '#27ae60',
            'completed': '#3498db',
            'cancelled': '#e74c3c',
        }
        color = colors.get(obj.status, '#95a5a6')
        
        return format_html(
            '<span style="background-color: {}; color: white; padding: 5px 12px; '
            'border-radius: 15px; font-weight: bold; font-size: 11px;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Status'


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ['get_full_name', 'role', 'phone', 'salary', 'is_active', 'date_joined']
    list_filter = ['role', 'is_active', 'date_joined']
    search_fields = ['user__first_name', 'user__last_name', 'phone']
    
    def get_full_name(self, obj):
        return obj.user.get_full_name()
    get_full_name.short_description = 'Name'


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ['employee', 'date', 'check_in', 'check_out', 'status_badge', 'duration']
    list_filter = ['status', 'date']
    date_hierarchy = 'date'
    
    def status_badge(self, obj):
        colors = {
            'present': '#27ae60',
            'absent': '#e74c3c',
            'half_day': '#f39c12',
            'leave': '#3498db',
        }
        color = colors.get(obj.status, '#95a5a6')
        
        return format_html(
            '<span style="background-color: {}; color: white; padding: 5px 12px; '
            'border-radius: 15px; font-weight: bold; font-size: 11px;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Status'
    
    def duration(self, obj):
        if obj.check_out:
            from datetime import datetime, timedelta
            check_in = datetime.combine(obj.date, obj.check_in)
            check_out = datetime.combine(obj.date, obj.check_out)
            duration = check_out - check_in
            hours = duration.seconds // 3600
            minutes = (duration.seconds % 3600) // 60
            return f"{hours}h {minutes}m"
        return "-"
    duration.short_description = 'Duration'


@admin.register(TodaysPlan)
class TodaysPlanAdmin(admin.ModelAdmin):
    list_display = ['date', 'task', 'priority', 'is_completed', 'assigned_to']
    list_filter = ['date', 'priority', 'is_completed']
    date_hierarchy = 'date'


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['notification_type', 'title', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read', 'created_at']
    readonly_fields = ['created_at']


 

@admin.register(EventPayment)
class EventPaymentAdmin(admin.ModelAdmin):
    list_display  = ['event', 'amount', 'payment_method', 'payment_date', 'created_by']
    list_filter   = ['payment_method', 'payment_date']
    search_fields = ['event__title', 'event__customer_name']
    date_hierarchy = 'payment_date'




@admin.register(Vendor)
class VendorAdmin(admin.ModelAdmin):
        list_display  = ['vendor_id', 'name', 'business_name', 'phone', 'is_active']
        search_fields = ['name', 'phone', 'phone2', 'business_name']
        list_filter   = ['is_active']
 