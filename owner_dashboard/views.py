# owner_dashboard/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse, HttpResponse
from django.db import models
from django.db.models import Sum, Value, DecimalField
from django.db.models.functions import Coalesce
from django.db.models import Sum, Count, Avg, Q, F
from django.utils import timezone
from datetime import timedelta, datetime
from decimal import Decimal
import json
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from .models import *
from .models import Vendor, EventPayment,EventLineItem


# Store notifications in session (or use a database model for persistence)
notifications_store = []

@login_required
@require_http_methods(["GET"])
def get_notifications(request):
    """Get all notifications for the current user"""
    try:
        # Get recent reservations (last 24 hours)
        recent_reservations = TableReservation.objects.filter(
            created_at__gte=datetime.now() - timedelta(hours=24)
        ).order_by('-created_at')[:10]
        
        # Get recent events (last 24 hours)
        recent_events = Event.objects.filter(
            created_at__gte=datetime.now() - timedelta(hours=24)
        ).order_by('-created_at')
        
        # Get recent orders (last hour)
        recent_orders = Order.objects.filter(
            created_at__gte=datetime.now() - timedelta(hours=1)
        ).order_by('-created_at')
        
        # Get low stock items
        low_stock_items = InventoryItem.objects.filter(
            current_stock__lte=models.F('minimum_stock')
        )
        
        notifications = []
        
        # Add reservation notifications
        for reservation in recent_reservations:
            notifications.append({
                'title': 'New Table Reservation',
                'message': f'{reservation.customer_name} booked Table {reservation.table.table_number} for {reservation.guests} guests on {reservation.date.strftime("%d %b")}',
                'type': 'success',
                'time': reservation.created_at.isoformat()
            })
        
        # Add event notifications
        for event in recent_events:
            notifications.append({
                'title': 'New Event Booking',
                'message': f'{event.customer_name} booked "{event.title}" for {event.guests} guests on {event.date.strftime("%d %b")}',
                'type': 'info',
                'time': event.created_at.isoformat()
            })
        
        # Add order notifications
        for order in recent_orders:
            notifications.append({
                'title': 'New Order',
                'message': f'Order #{order.order_id} - ₹{order.total_amount} ({order.get_order_type_display()})',
                'type': 'success',
                'time': order.created_at.isoformat()
            })
        
        # Add low stock notifications
        for item in low_stock_items:
            notifications.append({
                'title': 'Low Stock Alert',
                'message': f'{item.name} is running low (Current: {item.current_stock} {item.unit}, Min: {item.minimum_stock})',
                'type': 'warning',
                'time': timezone.now().isoformat()
            })
        
        return JsonResponse({
            'status': 'success',
            'notifications': notifications
        })
    
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)


# ===================== DASHBOARD VIEW =====================
# ADD THIS TO YOUR BOOKING VIEW
def create_table_reservation(request):
    """When creating a reservation, trigger notification"""
    if request.method == 'POST':
        # Your existing reservation creation code
        # ...
        
        # After successful creation, you can:
        # 1. Store in database
        # 2. Send via WebSocket
        # 3. Store in Redis
        # For now, we'll use session storage
        
        reservation = TableReservation.objects.create(
            customer_name=request.POST.get('customer_name'),
            customer_phone=request.POST.get('customer_phone'),
            table_id=request.POST.get('table'),
            date=request.POST.get('date'),
            time=request.POST.get('time'),
            guests=request.POST.get('guests'),
            status='pending'
        )
        
        # The notification will be picked up by the get_notifications API
        return redirect('owner_dashboard:bookings')


# ADD THIS TO YOUR EVENT VIEW
def create_event(request):
    """When creating an event, trigger notification"""
    if request.method == 'POST':
        # Your existing event creation code
        # ...
        
        event = Event.objects.create(
            title=request.POST.get('title'),
            customer_name=request.POST.get('customer_name'),
            customer_phone=request.POST.get('customer_phone'),
            date=request.POST.get('date'),
            start_time=request.POST.get('start_time'),
            end_time=request.POST.get('end_time'),
            guests=request.POST.get('guests'),
            event_type=request.POST.get('event_type'),
            status='inquiry'
        )
        
        # Notification will be picked up automatically
        return redirect('owner_dashboard:events')



@staff_member_required
def dashboard_view(request):
    """Enhanced Main Dashboard"""
    today = timezone.now().date()
    month_start = today.replace(day=1)
    
    # ===== TODAY'S METRICS =====
    today_income = Transaction.objects.filter(
        date__date=today,
        transaction_type='income'
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    today_expense = Transaction.objects.filter(
        date__date=today,
        transaction_type='expense'
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    today_net_profit = today_income - today_expense
    
    today_orders = Order.objects.filter(
        created_at__date=today,
        status='completed'
    ).count()
    
    pending_orders = Order.objects.filter(
        status__in=['pending', 'preparing']
    ).count()
    
    # ===== MONTHLY METRICS =====
    monthly_income = Transaction.objects.filter(
        date__date__gte=month_start,
        transaction_type='income'
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    monthly_expense = Transaction.objects.filter(
        date__date__gte=month_start,
        transaction_type='expense'
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    monthly_net_profit = monthly_income - monthly_expense
    
    monthly_orders = Order.objects.filter(
        created_at__date__gte=month_start,
        status='completed'
    ).count()
    
    # ===== CHARTS DATA =====
    last_7_days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    daily_sales_data = []
    daily_expense_data = []
    daily_labels = []
    
    for day in last_7_days:
        day_sales = Transaction.objects.filter(
            date__date=day,
            transaction_type='income'
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        day_expense = Transaction.objects.filter(
            date__date=day,
            transaction_type='expense'
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        daily_sales_data.append(float(day_sales))
        daily_expense_data.append(float(day_expense))
        daily_labels.append(day.strftime('%a'))
    
    # Category breakdown
    category_data = Order.objects.filter(
        created_at__date__gte=month_start,
        status='completed'
    ).values('order_type').annotate(
        total=Sum('total_amount')
    )
    
    category_labels = []
    category_values = []
    for cat in category_data:
        category_labels.append(cat['order_type'].replace('_', ' ').title())
        category_values.append(float(cat['total']))
    
    # ===== TABLE STATUS =====
    tables = Table.objects.all()
    table_stats = {
        'available': tables.filter(is_available=True, is_reserved=False).count(),
        'occupied': tables.filter(is_available=False).count(),
        'reserved': tables.filter(is_reserved=True).count(),
    }
    
    # ===== TODAY'S PLAN =====
    todays_tasks = TodaysPlan.objects.filter(date=today)
    
    # ===== NOTIFICATIONS =====
    notifications = Notification.objects.filter(is_read=False)[:5]
    
    # ===== UPCOMING EVENTS =====
    upcoming_events = Event.objects.filter(
        date__gte=today,
        status__in=['inquiry', 'confirmed']
    ).order_by('date')[:5]
    
    # ===== LOW STOCK ALERTS =====
    low_stock_items = InventoryItem.objects.filter(
        current_stock__lte=F('minimum_stock')
    )[:5]
    
    # ===== STAFF ATTENDANCE =====
    total_staff = Employee.objects.filter(is_active=True).count()
    present_today = Attendance.objects.filter(
        date=today,
        status='present'
    ).count()
    
    # ===== CASH FLOW =====
    cash_in_hand = Transaction.objects.filter(
        payment_method='cash',
        transaction_type='income'
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    cash_paid_out = Transaction.objects.filter(
        payment_method='cash',
        transaction_type__in=['expense', 'purchase']
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    cash_balance = cash_in_hand - cash_paid_out
    
    context = {
        'restaurant_name': Restaurant.objects.first().name if Restaurant.objects.exists() else 'My Restaurant',
        'today_income': today_income,
        'today_expense': today_expense,
        'today_net_profit': today_net_profit,
        'today_orders': today_orders,
        'pending_orders': pending_orders,
        'monthly_income': monthly_income,
        'monthly_expense': monthly_expense,
        'monthly_net_profit': monthly_net_profit,
        'monthly_orders': monthly_orders,
        'daily_sales_data': json.dumps(daily_sales_data),
        'daily_expense_data': json.dumps(daily_expense_data),
        'daily_labels': json.dumps(daily_labels),
        'category_labels': json.dumps(category_labels),
        'category_values': json.dumps(category_values),
        'table_stats': table_stats,
        'tables': tables,
        'todays_tasks': todays_tasks,
        'notifications': notifications,
        'upcoming_events': upcoming_events,
        'low_stock_items': low_stock_items,
        'total_staff': total_staff,
        'present_today': present_today,
        'cash_balance': cash_balance,
    }
    
    return render(request, 'admin/dashboard.html', context)


# Replace purchase_entry_view in views.py

@staff_member_required
def purchase_entry_view(request):
    """View to create purchase entries"""
    if request.method == 'POST':
        try:
            vendor_id = request.POST.get('vendor_id', '').strip()
            new_vendor_name = request.POST.get('new_vendor_name', '').strip()
            new_vendor_phone = request.POST.get('new_vendor_phone', '').strip()
 
            vendor = None
            vendor_name = ''
            vendor_phone = ''
 
            if vendor_id and vendor_id != 'new':
                try:
                    vendor = Vendor.objects.get(id=int(vendor_id))
                    vendor_name = vendor.name
                    vendor_phone = vendor.phone
                except (Vendor.DoesNotExist, ValueError):
                    pass
            elif new_vendor_name:
                vendor = Vendor.objects.create(
                    name=new_vendor_name,
                    phone=new_vendor_phone,
                )
                vendor_name = vendor.name
                vendor_phone = vendor.phone
 
 
            invoice_number = request.POST.get('invoice_number', '')
            purchase_date = request.POST.get('purchase_date')
            payment_method = request.POST.get('payment_method', 'cash')
            payment_status = request.POST.get('payment_status', 'paid')
            amount_paid = Decimal(request.POST.get('amount_paid', 0))
            notes = request.POST.get('notes', '')
            
            # NEW: Handle invoice image
            invoice_image = request.FILES.get('invoice_image', None)
            
            items_data = json.loads(request.POST.get('items', '[]'))
            
            # UPDATED: Make items optional - calculate total from either items or manual amount
            total_amount = Decimal(0)
            
            if items_data:
                # Calculate from items
                for item_data in items_data:
                    total_amount += Decimal(str(item_data['total']))
            else:
                # Manual amount entry (for bills without itemization)
                manual_amount = request.POST.get('manual_total_amount', '0').strip()
                if manual_amount:
                    total_amount = Decimal(manual_amount)
                else:
                    messages.error(request, 'Please add items or enter total amount')
                    return redirect('owner_dashboard:purchase-entry')
            
            # Create purchase
            purchase = Purchase.objects.create(
                vendor=vendor,
                vendor_name=vendor_name,
                vendor_phone=vendor_phone,
                invoice_number=invoice_number,
                purchase_date=purchase_date,
                total_amount=total_amount,
                payment_status=payment_status,
                amount_paid=amount_paid,
                notes=notes,
                invoice_image=invoice_image  # NEW
            )
            
            # Create purchase items (if provided)
            if items_data:
                for item_data in items_data:
                    inventory_item_id = item_data['inventory_item_id']
                    quantity = Decimal(str(item_data['quantity']))
                    unit_price = Decimal(str(item_data['unit_price']))
                    
                    # Get or create inventory item
                    if inventory_item_id.startswith('new_'):
                        # Create new inventory item
                        inventory_item = InventoryItem.objects.create(
                            name=item_data['item_name'],
                            category=item_data.get('category', 'General'),
                            unit=item_data.get('unit', 'kg'),
                            current_stock=0,
                            minimum_stock=0,
                            unit_price=unit_price
                        )
                    else:
                        inventory_item = InventoryItem.objects.get(id=inventory_item_id)
                    
                    # Create purchase item
                    PurchaseItem.objects.create(
                        purchase=purchase,
                        inventory_item=inventory_item,
                        quantity=quantity,
                        unit_price=unit_price,
                        total_price=quantity * unit_price
                    )
                    
                    # FIXED: Manually update inventory stock (no duplicate)
                    inventory_item.current_stock += quantity
                    inventory_item.unit_price = unit_price
                    inventory_item.last_purchase_date = purchase_date
                    inventory_item.save()
            
            # Create transaction if payment made
            if amount_paid > 0:
                Transaction.objects.create(
                    transaction_type='purchase',
                    amount=amount_paid,
                    payment_method=payment_method,
                    description=f'Purchase {purchase.purchase_id} - {vendor_name}',
                    paid_to=vendor_name,
                    related_purchase=purchase,
                    vendor=vendor,
                    created_by=request.user
                )
            
            messages.success(request, f'Purchase created successfully: {purchase.purchase_id}')
            return redirect('owner_dashboard:print-purchase', purchase_id=purchase.id)
            
        except Exception as e:
            print(f"Error creating purchase: {e}")
            import traceback
            traceback.print_exc()
            messages.error(request, f'Error creating purchase: {str(e)}')
            return redirect('owner_dashboard:purchase-entry')
    
    # GET request
    inventory_items = InventoryItem.objects.all().order_by('name')
    
    context = {
        'restaurant_name': Restaurant.objects.first().name if Restaurant.objects.exists() else 'My Restaurant',
        'inventory_items': inventory_items,
        'vendors': Vendor.objects.filter(is_active=True).order_by('name'),
    }
 
    
    return render(request, 'admin/purchase_entry.html', context)

@staff_member_required
def print_purchase_view(request, purchase_id):
    """Print purchase bill"""
    purchase = get_object_or_404(Purchase, id=purchase_id)
    restaurant = Restaurant.objects.first()
    
    context = {
        'purchase': purchase,
        'restaurant': restaurant,
    }
    
    return render(request, 'admin/print_purchase.html', context)

# ===================== BILL PRINTING VIEW =====================
@staff_member_required
def bill_printing_view(request):
    if request.method == 'POST':
        try:
            order_type     = request.POST.get('order_type')
            table_id       = request.POST.get('table', '').strip()
            event_id       = request.POST.get('event', '').strip()
            customer_name  = request.POST.get('customer_name', '').strip()
            customer_phone = request.POST.get('customer_phone', '').strip()
            payment_method = request.POST.get('payment_method')
            discount_type  = request.POST.get('discount_type', 'percent')
            discount_value = Decimal(request.POST.get('discount', 0) or 0)
            items_data     = json.loads(request.POST.get('items', '[]'))

            if not items_data:
                messages.error(request, 'Please add at least one item.')
                return redirect('owner_dashboard:bill-printing')

            subtotal = Decimal(0)
            for item in items_data:
                subtotal += Decimal(str(item.get('price', 0))) * int(item.get('quantity', 1))

            if discount_type == 'percent':
                discount_amount = (subtotal * discount_value) / 100
            else:
                discount_amount = min(discount_value, subtotal)

            total_amount = subtotal - discount_amount

            customer = None
            if customer_phone:
                customer, created = Customer.objects.get_or_create(
                    phone=customer_phone,
                    defaults={'name': customer_name or 'Walk-in Customer'}
                )
                if not created and customer_name:
                    customer.name = customer_name
                    customer.save()

            table_obj = None
            if table_id and table_id.isdigit():
                try:
                    table_obj = Table.objects.get(id=int(table_id))
                except Table.DoesNotExist:
                    pass

            event_obj = None
            if event_id and event_id.isdigit():
                try:
                    event_obj = Event.objects.get(id=int(event_id))
                except Event.DoesNotExist:
                    pass

            order = Order.objects.create(
                order_type=order_type,
                customer=customer,
                customer_name=customer_name or 'Walk-in Customer',
                customer_phone=customer_phone or '',
                table=table_obj,
                event=event_obj,
                subtotal=subtotal,
                discount_amount=discount_amount,
                tax_amount=Decimal('0'),
                service_charge=Decimal('0'),
                total_amount=total_amount,
                payment_method=payment_method,
                payment_status='paid',
                status='completed',
                completed_at=timezone.now(),
                created_by=request.user
            )

            # ---- THE BUG FIX: custom items now properly saved ----
            from userside.models import MenuCategory as MC
            custom_cat = None

            for item_data in items_data:
                qty        = int(item_data.get('quantity', 1))
                item_id    = str(item_data.get('id', ''))
                item_name  = item_data.get('name', 'Custom Item')
                item_price = Decimal(str(item_data.get('price', 0)))

                if item_id.startswith('custom_'):
                    if custom_cat is None:
                        custom_cat, _ = MC.objects.get_or_create(
                            name='Custom Items',
                            defaults={'slug': 'custom-items'}
                        )
                    menu_item = MenuItem.objects.create(
                        name=item_name,
                        category=custom_cat,
                        price=item_price,
                        description='One-time custom item',
                        is_available=False
                    )
                    OrderItem.objects.create(
                        order=order, menu_item=menu_item,
                        quantity=qty, unit_price=item_price,
                        subtotal=item_price * qty
                    )
                else:
                    try:
                        menu_item = MenuItem.objects.get(id=int(item_id))
                        OrderItem.objects.create(
                            order=order, menu_item=menu_item,
                            quantity=qty, unit_price=menu_item.price,
                            subtotal=menu_item.price * qty
                        )
                    except (MenuItem.DoesNotExist, ValueError):
                        continue
            # ---- END FIX ----

            if order_type == 'dine_in' and table_obj:
                table_obj.is_available = True
                table_obj.save()

            if customer:
                customer.total_orders += 1
                customer.total_spent  += order.total_amount
                customer.save()

            if payment_method != 'credit':
                Transaction.objects.create(
                    transaction_type='income',
                    amount=total_amount,
                    payment_method=payment_method,
                    description=f'Order {order.order_id}',
                    received_from=customer_name or 'Walk-in Customer',
                    related_order=order,
                    related_event=event_obj,
                    created_by=request.user
                )
                if event_obj:
                    EventPayment.objects.create(
                        event=event_obj,
                        amount=total_amount,
                        payment_method=payment_method,
                        payment_date=timezone.now().date(),
                        notes=f'From Bill {order.order_id}',
                        created_by=request.user,
                    )
                    event_obj.advance_paid += total_amount
                    event_obj.save()

            messages.success(request, f'Bill created: {order.order_id}')
            return redirect('owner_dashboard:print-bill', order_id=order.id)

        except Exception as e:
            import traceback; traceback.print_exc()
            messages.error(request, f'Error: {str(e)}')
            return redirect('owner_dashboard:bill-printing')

    from userside.models import MenuCategory
    menu_items      = MenuItem.objects.filter(is_available=True).order_by('category', 'name')
    menu_categories = MenuCategory.objects.all()
    tables          = Table.objects.all().order_by('table_number')
    events          = Event.objects.filter(
        date__gte=timezone.now().date() - timedelta(days=1),
        status__in=['confirmed', 'inquiry']
    ).order_by('date')
    occupied_tables = Order.objects.filter(
        status__in=['pending', 'preparing'], table__isnull=False
    ).values_list('table_id', flat=True)

    context = {
        'restaurant_name': Restaurant.objects.first().name if Restaurant.objects.exists() else 'My Restaurant',
        'menu_items': menu_items, 'menu_categories': menu_categories,
        'tables': tables, 'events': events,
        'occupied_tables': list(occupied_tables),
    }
    return render(request, 'admin/bill_printing.html', context)



@staff_member_required
def print_bill_view(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    restaurant = Restaurant.objects.first()
    
    context = {
        'order': order,
        'restaurant': restaurant,
    }
    
    return render(request, 'admin/print_bill.html', context)

# ===================== PAYMENT VOUCHER VIEW =====================

@staff_member_required
def payment_voucher_view(request):
    if request.method == 'POST':
        transaction_type = request.POST.get('transaction_type')
        amount = Decimal(request.POST.get('amount'))
        payment_method = request.POST.get('payment_method')
        category = request.POST.get('category', '')
        description = request.POST.get('description')
        paid_to = request.POST.get('paid_to', '')
        received_from = request.POST.get('received_from', '')
        
        cheque_number = request.POST.get('cheque_number', '')
        cheque_date = request.POST.get('cheque_date', None)
        cheque_bank = request.POST.get('cheque_bank', '')
        
        vendor_id = request.POST.get('vendor_id', '').strip()
        vendor = None
        if vendor_id:
            try:
                vendor = Vendor.objects.get(id=vendor_id)
                if not paid_to:
                    paid_to = vendor.name
            except Vendor.DoesNotExist:
                pass
 
        transaction = Transaction.objects.create(
            transaction_type=transaction_type,
            category=category if transaction_type == 'expense' else None,
            amount=amount,
            payment_method=payment_method,
            description=description,
            paid_to=paid_to,
            received_from=received_from,
            cheque_number=cheque_number,
            cheque_date=cheque_date if cheque_date else None,
            cheque_bank=cheque_bank,
            vendor=vendor,
            created_by=request.user
        )
 
        return redirect('owner_dashboard:print-voucher', transaction_id=transaction.id)
    
    context = {
    'restaurant_name': Restaurant.objects.first().name if Restaurant.objects.exists() else 'My Restaurant',
    'vendors': Vendor.objects.filter(is_active=True).order_by('name'),
}

    return render(request, 'admin/payment_voucher.html', context)

@staff_member_required
def print_voucher_view(request, transaction_id):
    transaction = get_object_or_404(Transaction, id=transaction_id)
    restaurant = Restaurant.objects.first()
    
    context = {
        'transaction': transaction,
        'restaurant': restaurant,
    }
    
    return render(request, 'admin/print_voucher.html', context)

# ===================== FINANCIAL RECORDS VIEW =====================
@staff_member_required
def financial_records_view(request, record_type):
    today = timezone.now().date()
    
    date_from = request.GET.get('date_from', str(today.replace(day=1)))
    date_to = request.GET.get('date_to', str(today))
    category = request.GET.get('category', '')
    payment_method = request.GET.get('payment_method', '')
    search_name = request.GET.get('search_name', '')
    
    if record_type == 'income':
        transactions = Transaction.objects.filter(transaction_type='income')
        title = 'Income Records'
    elif record_type == 'expense':
        transactions = Transaction.objects.filter(transaction_type='expense')
        title = 'Expense Records'
    else:
        transactions = Transaction.objects.filter(transaction_type='purchase')
        title = 'Purchase Records'
    
    # FIXED: Filter out transactions with null/invalid amounts
    transactions = transactions.exclude(amount__isnull=True).filter(
        date__date__gte=date_from,
        date__date__lte=date_to
    )
    
    if category:
        transactions = transactions.filter(category=category)
    
    if payment_method:
        transactions = transactions.filter(payment_method=payment_method)
    
    if search_name:
        transactions = transactions.filter(
            Q(paid_to__icontains=search_name) | Q(received_from__icontains=search_name)
        )
    
    # FIXED: Handle decimal conversion safely
    try:
        total_amount = transactions.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        # Ensure it's a Decimal
        if not isinstance(total_amount, Decimal):
            total_amount = Decimal(str(total_amount))
    except Exception as e:
        print(f"Error calculating total: {e}")
        total_amount = Decimal('0.00')
    
    # Calculate average safely
    count = transactions.count()
    try:
        average_amount = (total_amount / Decimal(str(count))) if count > 0 else Decimal('0.00')
    except Exception as e:
        print(f"Error calculating average: {e}")
        average_amount = Decimal('0.00')
    
    category_breakdown = transactions.values('category').annotate(
        total=Sum('amount')
    ).order_by('-total')
    
    context = {
        'restaurant_name': Restaurant.objects.first().name if Restaurant.objects.exists() else 'My Restaurant',
        'title': title,
        'record_type': record_type,
        'transactions': transactions.order_by('-date'),
        'total_amount': total_amount,
        'average_amount': average_amount,
        'category_breakdown': category_breakdown,
        'date_from': date_from,
        'date_to': date_to,
    }
    
    return render(request, 'admin/financial_records.html', context)

# ===================== BOOKINGS VIEW =====================
# Replace your bookings_view in views.py

@staff_member_required
def bookings_view(request):
    today = timezone.now().date()
    
    reservations = TableReservation.objects.filter(
        date__gte=today
    ).order_by('date', 'time')
    
    calendar_events = []
    for reservation in reservations:
        color = {
            'pending': '#f59e0b',
            'confirmed': '#10b981',
            'completed': '#3b82f6',
            'cancelled': '#ef4444',
            'no_show': '#9ca3af',
        }.get(reservation.status, '#6b7280')
        
        # FIXED: Check if table exists before accessing table_number
        table_display = ''
        if hasattr(reservation, 'table') and reservation.table:
            table_display = f"Table {reservation.table.table_number} - "
        
        calendar_events.append({
            'id': reservation.id,
            'title': f"{table_display}{reservation.customer_name}",
            'start': f"{reservation.date}T{reservation.time}",
            'backgroundColor': color,
            'extendedProps': {
                'customer': reservation.customer_name,
                'phone': reservation.customer_phone,
                'guests': reservation.guests,
                'status': reservation.status,
            }
        })
    
    today_reservations = TableReservation.objects.filter(
        date=today
    ).order_by('time')
    
    context = {
        'restaurant_name': Restaurant.objects.first().name if Restaurant.objects.exists() else 'My Restaurant',
        'reservations': reservations[:20],
        'today_reservations': today_reservations,
        'calendar_events': json.dumps(calendar_events),
        'tables': Table.objects.all(),
    }
    
    return render(request, 'admin/bookings.html', context)

# ===================== EVENT HISTORY VIEW =====================

@staff_member_required
def events_view(request):
    today         = timezone.now().date()
    status_filter = request.GET.get('status', '')
    search        = request.GET.get('search', '')
    events = Event.objects.all()
    if status_filter:
        events = events.filter(status=status_filter)
    if search:
        events = events.filter(
            Q(title__icontains=search) | Q(customer_name__icontains=search) |
            Q(customer_phone__icontains=search) | Q(event_id__icontains=search)
        )
    context = {
        'restaurant_name': Restaurant.objects.first().name if Restaurant.objects.exists() else 'My Restaurant',
        'upcoming':      events.filter(date__gte=today, status__in=['inquiry','confirmed']).order_by('date'),
        'ongoing':       events.filter(date=today, status='confirmed'),
        'completed':     events.filter(status='completed').order_by('-date'),
        'all_events':    events.order_by('-date'),
        'status_filter': status_filter,
        'search':        search,
        'today':         today,
    }
    return render(request, 'admin/event_history.html', context)


@staff_member_required
def event_add_view(request):
    if request.method == 'POST':
        try:
            data           = request.POST
            customer_name  = data.get('customer_name', '').strip()
            customer_phone = data.get('customer_phone', '').strip()
            event_type     = data.get('event_type')
            title          = data.get('title', '').strip() or f"{customer_name}'s {event_type.replace('_',' ').title()}"
            total_cost     = Decimal(data.get('total_cost', '0') or '0')
            advance_paid   = Decimal(data.get('advance_paid', '0') or '0')
            payment_method = data.get('payment_method', 'cash')
            venue          = data.get('venue', '')
            notes          = data.get('notes', '')

            customer = None
            if customer_phone:
                customer, _ = Customer.objects.get_or_create(
                    phone=customer_phone, defaults={'name': customer_name}
                )

            event = Event.objects.create(
                title=title, event_type=event_type,
                customer=customer,
                customer_name=customer_name, customer_phone=customer_phone,
                date=data.get('event_date'),
                start_time=data.get('start_time', '09:00'),
                end_time=data.get('end_time', '22:00'),
                guests=int(data.get('guests', 50) or 50),
                package_amount=total_cost,
                extra_charges=Decimal('0'), service_charge=Decimal('0'),
                advance_paid=advance_paid,
                requirements=f"Venue: {venue}\n\n{notes}",
                status='confirmed', created_by=request.user,
            )
            if advance_paid > 0:
                EventPayment.objects.create(
                    event=event, amount=advance_paid,
                    payment_method=payment_method,
                    payment_date=timezone.now().date(),
                    notes='Advance payment at booking',
                    created_by=request.user,
                )
            messages.success(request, f'Event "{event.title}" created!')
            return redirect('owner_dashboard:event-detail', event_id=event.id)
        except Exception as e:
            import traceback; traceback.print_exc()
            messages.error(request, f'Error: {str(e)}')

    context = {
        'restaurant_name': Restaurant.objects.first().name if Restaurant.objects.exists() else 'My Restaurant',
        'event_types': Event.EVENT_TYPES,
    }
    return render(request, 'admin/event_form.html', context)


@staff_member_required
def event_edit_view(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if request.method == 'POST':
        try:
            d = request.POST
            event.customer_name  = d.get('customer_name', event.customer_name)
            event.customer_phone = d.get('customer_phone', event.customer_phone)
            event.title          = d.get('title', event.title)
            event.event_type     = d.get('event_type', event.event_type)
            event.date           = d.get('event_date', str(event.date))
            event.start_time     = d.get('start_time', str(event.start_time))
            event.end_time       = d.get('end_time', str(event.end_time))
            event.guests         = int(d.get('guests', event.guests) or event.guests)
            event.package_amount = Decimal(d.get('total_cost', str(event.package_amount)) or str(event.package_amount))
            event.status         = d.get('status', event.status)
            event.requirements   = d.get('notes', event.requirements)
            event.save()
            messages.success(request, 'Event updated!')
            return redirect('owner_dashboard:event-detail', event_id=event.id)
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

    context = {
        'restaurant_name': Restaurant.objects.first().name if Restaurant.objects.exists() else 'My Restaurant',
        'event': event, 'event_types': Event.EVENT_TYPES,
        'status_choices': Event.STATUS_CHOICES, 'is_edit': True,
    }
    return render(request, 'admin/event_form.html', context)

@staff_member_required
def event_detail_view(request, event_id):
    """Full event ledger — items, payments, expenses, profit/loss."""
    event = get_object_or_404(Event, id=event_id)
 
    payments       = EventPayment.objects.filter(event=event).order_by('-payment_date')
    orders         = Order.objects.filter(event=event).order_by('-created_at')
    event_expenses = EventExpense.objects.filter(event=event).order_by('-id')
    line_items     = EventLineItem.objects.filter(event=event)
 
    # Items total = what customer should pay (from line items)
    items_total = line_items.aggregate(t=Sum('total'))['t'] or Decimal('0')
 
    # Payments received
    total_received = payments.aggregate(t=Sum('amount'))['t'] or Decimal('0')
 
    # Internal expenses (not shown to customer)
    total_expenses = event_expenses.aggregate(t=Sum('amount'))['t'] or Decimal('0')
 
    # Balance due to customer = items total - received
    total_due = items_total - total_received
 
    # Profit = items total - internal expenses
    profit = items_total - total_expenses
    profit_margin = (profit / items_total * 100) if items_total > 0 else Decimal('0')
 
    context = {
        'restaurant_name': Restaurant.objects.first().name if Restaurant.objects.exists() else 'My Restaurant',
        'event':           event,
        'payments':        payments,
        'orders':          orders,
        'event_expenses':  event_expenses,
        'line_items':      line_items,
        'items_total':     items_total,
        'total_received':  total_received,
        'total_due':       total_due,
        'total_expenses':  total_expenses,
        'profit':          profit,
        'profit_margin':   profit_margin,
        'today':           timezone.now().date(),
    }
    return render(request, 'admin/event_detail.html', context)

@staff_member_required
def event_add_payment(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if request.method == 'POST':
        try:
            amount = Decimal(request.POST.get('amount', '0') or '0')
            EventPayment.objects.create(
                event=event, amount=amount,
                payment_method=request.POST.get('payment_method', 'cash'),
                payment_date=request.POST.get('payment_date', str(timezone.now().date())),
                notes=request.POST.get('notes', ''),
                created_by=request.user,
            )
            event.advance_paid += amount
            event.save()
            messages.success(request, f'Payment of Rs.{amount} recorded!')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
    return redirect('owner_dashboard:event-detail', event_id=event_id)


@staff_member_required
def event_add_expense_view(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if request.method == 'POST':
        try:
            EventExpense.objects.create(
                event=event,
                category=request.POST.get('category', 'other'),
                description=request.POST.get('description', ''),
                amount=Decimal(request.POST.get('amount', '0') or '0'),
            )
            messages.success(request, 'Expense added!')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
    return redirect('owner_dashboard:event-detail', event_id=event_id)


@staff_member_required
def event_add_lineitem(request, event_id):
    """Add a chargeable line item to an event."""
    event = get_object_or_404(Event, id=event_id)
    if request.method == 'POST':
        try:
            category    = request.POST.get('category', 'other')
            description = request.POST.get('description', '').strip()
            quantity    = Decimal(request.POST.get('quantity', '1') or '1')
            unit        = request.POST.get('unit', 'pcs').strip()
            unit_price  = Decimal(request.POST.get('unit_price', '0') or '0')
            notes       = request.POST.get('notes', '').strip()
 
            if not description:
                messages.error(request, 'Description is required.')
                return redirect('owner_dashboard:event-detail', event_id=event_id)
 
            if unit_price <= 0:
                messages.error(request, 'Please enter a valid price.')
                return redirect('owner_dashboard:event-detail', event_id=event_id)
 
            EventLineItem.objects.create(
                event=event,
                category=category,
                description=description,
                quantity=quantity,
                unit=unit,
                unit_price=unit_price,
                notes=notes,
            )
            messages.success(request, f'Item "{description}" added successfully.')
 
        except Exception as e:
            messages.error(request, f'Error adding item: {str(e)}')
 
    return redirect('owner_dashboard:event-detail', event_id=event_id)
 
 
@staff_member_required
def event_lineitem_delete(request, event_id, item_id):
    """Delete a line item from an event."""
    item = get_object_or_404(EventLineItem, id=item_id, event_id=event_id)
    if request.method == 'POST':
        item.delete()
        messages.success(request, 'Item removed.')
    return redirect('owner_dashboard:event-detail', event_id=event_id)
 
 
@staff_member_required
def event_invoice_view(request, event_id):
    """Generate printable final invoice for an event."""
    event      = get_object_or_404(Event, id=event_id)
    line_items = EventLineItem.objects.filter(event=event)
    payments   = EventPayment.objects.filter(event=event).order_by('payment_date')
    restaurant = Restaurant.objects.first()
 
    items_total = line_items.aggregate(t=Sum('total'))['t'] or Decimal('0')
    total_received = payments.aggregate(t=Sum('amount'))['t'] or Decimal('0')
    balance_due = items_total - total_received
 
    context = {
        'event':          event,
        'line_items':     line_items,
        'payments':       payments,
        'restaurant':     restaurant,
        'items_total':    items_total,
        'total_received': total_received,
        'balance_due':    balance_due,
    }
    return render(request, 'admin/event_invoice.html', context)
 

@staff_member_required
def vendor_list_view(request):
    """List all active vendors with search."""
    search = request.GET.get('search', '')
    vendors = Vendor.objects.filter(is_active=True)
    if search:
        vendors = vendors.filter(
            Q(name__icontains=search) |
            Q(business_name__icontains=search) |
            Q(phone__icontains=search) |
            Q(phone2__icontains=search)
        )
    context = {
        'restaurant_name': Restaurant.objects.first().name if Restaurant.objects.exists() else 'My Restaurant',
        'vendors': vendors,
        'search': search,
    }
    return render(request, 'admin/vendor_list.html', context)
 
 
@staff_member_required
def vendor_add_view(request):
    """Add or edit a vendor — same form handles both."""
    vendor_id = request.GET.get('id') or request.POST.get('vendor_id_edit')
    vendor = get_object_or_404(Vendor, id=vendor_id) if vendor_id else None
 
    if request.method == 'POST':
        fields = ['name', 'business_name', 'phone', 'phone2',
                  'pan_number', 'bank_account', 'bank_name',
                  'address', 'notes']
        data = {f: request.POST.get(f, '').strip() for f in fields}
 
        if not data['name'] or not data['phone']:
            messages.error(request, 'Vendor name and phone are required.')
            return render(request, 'admin/vendor_form.html', {
                'vendor': vendor,
                'restaurant_name': Restaurant.objects.first().name if Restaurant.objects.exists() else 'My Restaurant',
            })
 
        if vendor:
            for key, value in data.items():
                setattr(vendor, key, value)
            vendor.save()
            messages.success(request, f'Vendor "{vendor.name}" updated successfully!')
        else:
            vendor = Vendor.objects.create(**data)
            messages.success(request, f'Vendor "{vendor.name}" added successfully!')
 
        return redirect('owner_dashboard:vendor-list')
 
    context = {
        'restaurant_name': Restaurant.objects.first().name if Restaurant.objects.exists() else 'My Restaurant',
        'vendor': vendor,
    }
    return render(request, 'admin/vendor_form.html', context)
 
 
@staff_member_required
def vendor_delete_view(request, vendor_id):
    """Soft-delete — keeps history intact, just hides from active list."""
    vendor = get_object_or_404(Vendor, id=vendor_id)
    if request.method == 'POST':
        vendor.is_active = False
        vendor.save()
        messages.success(request, f'Vendor "{vendor.name}" removed.')
    return redirect('owner_dashboard:vendor-list')
 
 
@staff_member_required
def vendor_detail_view(request, vendor_id):
    """
    Full vendor profile — shows EVERY transaction:
    purchases made from them + standalone payment vouchers
    paid to them.
    """
    vendor = get_object_or_404(Vendor, id=vendor_id)
 
    purchases = Purchase.objects.filter(vendor=vendor).order_by('-purchase_date')
 
    voucher_payments = Transaction.objects.filter(
        vendor=vendor, transaction_type='expense', related_purchase__isnull=True
    ).order_by('-date')
 
    context = {
        'restaurant_name': Restaurant.objects.first().name if Restaurant.objects.exists() else 'My Restaurant',
        'vendor': vendor,
        'purchases': purchases,
        'voucher_payments': voucher_payments,
    }
    return render(request, 'admin/vendor_detail.html', context)
 
 
@staff_member_required
def vendor_api(request):
    """JSON endpoint — used by dropdowns to fetch vendor list/details."""
    vendors = Vendor.objects.filter(is_active=True).values(
        'id', 'name', 'business_name', 'phone'
    )
    return JsonResponse({'vendors': list(vendors)})
 




# ===================== AI CHATBOT API =====================

@staff_member_required
def chatbot_api(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        user_message = data.get('message', '').lower()
        
        response = process_ai_query(user_message)
        
        return JsonResponse({'response': response})
    
    return JsonResponse({'error': 'Invalid request'}, status=400)

def process_ai_query(query):
    today = timezone.now().date()
    month_start = today.replace(day=1)
    
    if 'today' in query and 'sales' in query:
        sales = Transaction.objects.filter(
            date__date=today,
            transaction_type='income'
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        orders = Order.objects.filter(
            created_at__date=today,
            status='completed'
        ).count()
        
        return f"Today's sales: Rs. {sales:,.2f} from {orders} orders."
    
    elif 'monthly' in query and 'sales' in query:
        sales = Transaction.objects.filter(
            date__date__gte=month_start,
            transaction_type='income'
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        return f"This month's sales: Rs. {sales:,.2f}"
    
    elif 'profit' in query:
        if 'today' in query:
            income = Transaction.objects.filter(
                date__date=today, transaction_type='income'
            ).aggregate(total=Sum('amount'))['total'] or 0
            
            expense = Transaction.objects.filter(
                date__date=today, transaction_type='expense'
            ).aggregate(total=Sum('amount'))['total'] or 0
            
            profit = income - expense
            margin = (profit / income * 100) if income > 0 else 0
            
            return f"Today's profit: Rs. {profit:,.2f} ({margin:.1f}% margin)"
        
        elif 'monthly' in query or 'month' in query:
            income = Transaction.objects.filter(
                date__date__gte=month_start, transaction_type='income'
            ).aggregate(total=Sum('amount'))['total'] or 0
            
            expense = Transaction.objects.filter(
                date__date__gte=month_start, transaction_type='expense'
            ).aggregate(total=Sum('amount'))['total'] or 0
            
            profit = income - expense
            margin = (profit / income * 100) if income > 0 else 0
            
            return f"This month's profit: Rs. {profit:,.2f} ({margin:.1f}% margin)"
    
    elif 'expense' in query:
        if 'today' in query:
            expense = Transaction.objects.filter(
                date__date=today, transaction_type='expense'
            ).aggregate(total=Sum('amount'))['total'] or 0
            
            return f"Today's expenses: Rs. {expense:,.2f}"
        
        elif 'monthly' in query or 'month' in query:
            expense = Transaction.objects.filter(
                date__date__gte=month_start, transaction_type='expense'
            ).aggregate(total=Sum('amount'))['total'] or 0
            
            categories = Transaction.objects.filter(
                date__date__gte=month_start, transaction_type='expense'
            ).values('category').annotate(total=Sum('amount')).order_by('-total')[:3]
            
            breakdown = ', '.join([f"{c['category']}: Rs. {c['total']:,.2f}" for c in categories])
            
            return f"This month's expenses: Rs. {expense:,.2f}. Top categories: {breakdown}"
    
    elif 'stock' in query or 'inventory' in query:
        if 'low' in query:
            low_items = InventoryItem.objects.filter(
                current_stock__lte=F('minimum_stock')
            )[:5]
            
            if low_items:
                items_list = ', '.join([f"{item.name} ({item.current_stock} {item.unit})" for item in low_items])
                return f"Low stock items: {items_list}"
            else:
                return "All inventory items are well stocked!"
    
    elif 'table' in query:
        if 'available' in query or 'free' in query:
            available = Table.objects.filter(is_available=True, is_reserved=False).count()
            total = Table.objects.count()
            return f"{available} out of {total} tables are available right now."
    
    elif 'staff' in query or 'employee' in query:
        if 'present' in query or 'attendance' in query:
            present = Attendance.objects.filter(date=today, status='present').count()
            total = Employee.objects.filter(is_active=True).count()
            return f"{present} out of {total} staff members are present today."
    
    elif 'event' in query:
        if 'upcoming' in query or 'next' in query:
            upcoming = Event.objects.filter(
                date__gte=today,
                status__in=['inquiry', 'confirmed']
            ).count()
            return f"You have {upcoming} upcoming events."
        
        elif 'profit' in query:
            completed_events = Event.objects.filter(status='completed')[:5]
            profits = []
            for event in completed_events:
                profit_data = event.calculate_profit()
                profits.append(f"{event.title}: Rs. {profit_data['gross_profit']:,.2f}")
            
            return "Recent event profits: " + ', '.join(profits)
    
    elif 'popular' in query and 'item' in query:
        popular = OrderItem.objects.filter(
            order__status='completed'
        ).values('menu_item__name').annotate(
            total=Sum('quantity')
        ).order_by('-total')[:5]
        
        items_list = ', '.join([f"{item['menu_item__name']} ({item['total']} sold)" for item in popular])
        return f"Most popular items: {items_list}"
    
    elif 'cash' in query and 'balance' in query:
        cash_in = Transaction.objects.filter(
            payment_method='cash',
            transaction_type='income'
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        cash_out = Transaction.objects.filter(
            payment_method='cash',
            transaction_type__in=['expense', 'purchase']
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        balance = cash_in - cash_out
        return f"Cash balance: Rs. {balance:,.2f}"
    
    return """I can help you with:
    • Sales & revenue (today, monthly)
    • Profit & expenses
    • Inventory & stock levels
    • Table availability
    • Staff attendance
    • Event analytics
    • Popular menu items
    • Cash balance
    
    What would you like to know?"""

# ===================== UTILITY VIEWS =====================

@staff_member_required
def mark_notification_read(request, notification_id):
    notification = get_object_or_404(Notification, id=notification_id)
    notification.is_read = True
    notification.save()
    return JsonResponse({'status': 'success'})

@staff_member_required
def add_todays_task(request):
    if request.method == 'POST':
        task = request.POST.get('task')
        priority = request.POST.get('priority', 'medium')
        
        TodaysPlan.objects.create(
            date=timezone.now().date(),
            task=task,
            priority=priority,
            created_by=request.user
        )
        
        return JsonResponse({'status': 'success'})
    
    return JsonResponse({'error': 'Invalid request'}, status=400)

@staff_member_required
def toggle_task_complete(request, task_id):
    task = get_object_or_404(TodaysPlan, id=task_id)
    task.is_completed = not task.is_completed
    task.save()
    return JsonResponse({'status': 'success', 'is_completed': task.is_completed})