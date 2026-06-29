from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from decimal import Decimal
from django.db.models import Sum

from userside.models import (
    MenuItem,
    TableReservation,
    
)






# ===================== MASTER MODELS =====================

class Restaurant(models.Model):
    name = models.CharField(max_length=200)
    address = models.TextField()
    phone = models.CharField(max_length=20)
    email = models.EmailField()
    logo = models.ImageField(upload_to='restaurant/', blank=True)
    gst_number = models.CharField(max_length=50, blank=True)
    fssai_number = models.CharField(max_length=50, blank=True)
    
    def __str__(self):
        return self.name

# ===================== FINANCIAL MODELS (DOUBLE-ENTRY) ======================= #

class Transaction(models.Model):
    """Master Ledger - All financial transactions"""
    TRANSACTION_TYPES = [
        ('income', 'Income'),
        ('expense', 'Expense'),
        ('purchase', 'Purchase'),
    ]
    
    PAYMENT_METHODS = [
        ('cash', 'Cash'),
        ('card', 'Card'),
        ('upi', 'UPI'),
        ('bank_transfer', 'Bank Transfer'),
        ('cheque', 'Cheque'),
    ]
    
    EXPENSE_CATEGORIES = [
        ('salary', 'Salary'),
        ('rent', 'Rent'),
        ('utilities', 'Utilities'),
        ('maintenance', 'Maintenance'),
        ('marketing', 'Marketing'),
        ('transport', 'Transport'),
        ('vendor_payment', 'Vendor Payment'),
        ('other', 'Other'),
    ]
    
    transaction_id = models.CharField(max_length=50, unique=True, editable=False)
    date = models.DateTimeField(default=timezone.now)
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    category = models.CharField(max_length=50, choices=EXPENSE_CATEGORIES, blank=True, null=True)
    amount = models.DecimalField(
    max_digits=12,
    decimal_places=2,
    default=Decimal('0.00')  # Changed to Decimal
    )

    
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS)
    
    # For Cheque
    cheque_number = models.CharField(max_length=50, blank=True)
    cheque_date = models.DateField(blank=True, null=True)
    cheque_bank = models.CharField(max_length=100, blank=True)
    cheque_status = models.CharField(max_length=20, choices=[
        ('pending', 'Pending'),
        ('cleared', 'Cleared'),
        ('bounced', 'Bounced')
    ], default='pending', blank=True)
    
    description = models.TextField()
    paid_to = models.CharField(max_length=200, blank=True)
    received_from = models.CharField(max_length=200, blank=True)
    
    # Relationships
    related_order = models.ForeignKey('Order', on_delete=models.SET_NULL, null=True, blank=True)
    related_event = models.ForeignKey('Event', on_delete=models.SET_NULL, null=True, blank=True)
    related_purchase = models.ForeignKey('Purchase', on_delete=models.SET_NULL, null=True, blank=True)
    
    vendor = models.ForeignKey(
        'Vendor', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='transactions'
    )


    receipt_image = models.ImageField(upload_to='receipts/', blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-date']
    
    def save(self, *args, **kwargs):
        if not self.transaction_id:
            last_txn = Transaction.objects.filter(
                transaction_id__startswith=f'TXN-{timezone.now().year}'
            ).order_by('-transaction_id').first()
            
            if last_txn:
                last_num = int(last_txn.transaction_id.split('-')[-1])
                new_num = last_num + 1
            else:
                new_num = 1
            
            self.transaction_id = f'TXN-{timezone.now().year}-{new_num:04d}'
        
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.transaction_id} - {self.transaction_type} - Rs. {self.amount}"

# ===================== INVENTORY MODELS =====================

class InventoryItem(models.Model):
    """Stock/Inventory Management"""
    UNITS = [
        ('kg', 'Kilogram'),
        ('ltr', 'Liter'),
        ('pcs', 'Pieces'),
        ('dozen', 'Dozen'),
        ('packet', 'Packet'),
    ]
    
    name = models.CharField(max_length=200)
    category = models.CharField(max_length=100)
    unit = models.CharField(max_length=20, choices=UNITS)
    current_stock = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    minimum_stock = models.DecimalField(max_digits=10, decimal_places=2)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    last_purchase_date = models.DateField(blank=True, null=True)
    
    def is_low_stock(self):
        return self.current_stock <= self.minimum_stock
    
    def stock_value(self):
        return self.current_stock * self.unit_price
    
    def __str__(self):
        return f"{self.name} ({self.current_stock} {self.unit})"


class Vendor(models.Model):
    """
    Vendor / Supplier profile.
    Connected to Purchase Entry and Payment Voucher —
    any money paid out to this vendor from either page
    shows up in their transaction history.
    """
    vendor_id     = models.CharField(max_length=50, unique=True, editable=False)
    name          = models.CharField(max_length=200, verbose_name="Vendor Name")
    business_name = models.CharField(max_length=200, blank=True, verbose_name="Business / Shop Name")
    phone         = models.CharField(max_length=20, verbose_name="Phone Number 1")
    phone2        = models.CharField(max_length=20, blank=True, verbose_name="Phone Number 2")
    pan_number    = models.CharField(max_length=20, blank=True, verbose_name="PAN Number")
    bank_account  = models.CharField(max_length=50, blank=True, verbose_name="Bank Account Number")
    bank_name     = models.CharField(max_length=100, blank=True, verbose_name="Bank Name")
    address       = models.TextField(blank=True)
    notes         = models.TextField(blank=True)
    is_active     = models.BooleanField(default=True)
    created_at    = models.DateTimeField(auto_now_add=True)
 
    def save(self, *args, **kwargs):
        if not self.vendor_id:
            last = Vendor.objects.filter(
                vendor_id__startswith=f'VND-{timezone.now().year}'
            ).order_by('-vendor_id').first()
            new_num = (int(last.vendor_id.split('-')[-1]) + 1) if last else 1
            self.vendor_id = f'VND-{timezone.now().year}-{new_num:04d}'
        super().save(*args, **kwargs)
 
    def total_purchases(self):
        """Total value of all purchases from this vendor."""
        return Purchase.objects.filter(vendor=self).aggregate(
            t=Sum('total_amount'))['t'] or Decimal('0.00')
 
    def total_paid(self):
        """
        Total amount actually paid to this vendor —
        combines money paid during Purchase Entry AND
        any standalone Payment Voucher payments (not
        linked to a specific purchase, e.g. paying off
        old dues or advance payments).
        """
        via_purchase = Purchase.objects.filter(vendor=self).aggregate(
            t=Sum('amount_paid'))['t'] or Decimal('0.00')
        via_voucher = Transaction.objects.filter(
            vendor=self, transaction_type='expense', related_purchase__isnull=True
        ).aggregate(t=Sum('amount'))['t'] or Decimal('0.00')
        return via_purchase + via_voucher
 
    def outstanding_balance(self):
        """What you still owe this vendor."""
        return self.total_purchases() - self.total_paid()
 
    class Meta:
        ordering = ['name']
 
    def __str__(self):
        return f"{self.name} ({self.phone})"
 
 

class Purchase(models.Model):
    purchase_id    = models.CharField(max_length=50, unique=True, editable=False)
    vendor         = models.ForeignKey(
        'Vendor', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='purchases'
    )
    vendor_name    = models.CharField(max_length=200)
    vendor_phone   = models.CharField(max_length=20, blank=True)
    invoice_number = models.CharField(max_length=100, blank=True)
    purchase_date  = models.DateField(default=timezone.now)
    total_amount   = models.DecimalField(max_digits=12, decimal_places=2)
    payment_status = models.CharField(max_length=20, choices=[
        ('paid', 'Paid'), ('pending', 'Pending'), ('partial', 'Partial'),
    ], default='pending')
    amount_paid    = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    notes          = models.TextField(blank=True)
    invoice_image  = models.ImageField(upload_to='invoices/', blank=True)
    related_event  = models.ForeignKey(
        'Event', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='purchases'
    )
    created_at     = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.vendor and not self.vendor_name:
            self.vendor_name = self.vendor.name
        if not self.purchase_id:
            last = Purchase.objects.filter(
                purchase_id__startswith=f'PUR-{timezone.now().year}'
            ).order_by('-purchase_id').first()
            new_num = (int(last.purchase_id.split('-')[-1]) + 1) if last else 1
            self.purchase_id = f'PUR-{timezone.now().year}-{new_num:04d}'
        super().save(*args, **kwargs)

    def balance_amount(self):
        return self.total_amount - self.amount_paid

    def __str__(self):
        return f"{self.purchase_id} - {self.vendor_name}"


class PurchaseItem(models.Model):
    """Individual items in a purchase"""
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name='items')
    inventory_item = models.ForeignKey(InventoryItem, on_delete=models.CASCADE)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    
    def save(self, *args, **kwargs):
        self.total_price = self.quantity * self.unit_price
        
        # REMOVED: Automatic inventory update
        # Let the view handle inventory updates to avoid duplicates
        
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.inventory_item.name} x {self.quantity}"

# ===================== CUSTOMER & ORDER MODELS =====================

class Customer(models.Model):
    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=20, unique=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    date_joined = models.DateField(auto_now_add=True)
    total_orders = models.IntegerField(default=0)
    total_spent = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    def __str__(self):
        return f"{self.name} ({self.phone})"

class Table(models.Model):
    table_number = models.IntegerField(unique=True)
    capacity = models.IntegerField()
    location = models.CharField(max_length=100, choices=[
        ('indoor', 'Indoor'),
        ('outdoor', 'Outdoor'),
        ('vip', 'VIP'),
    ])
    is_available = models.BooleanField(default=True)
    is_reserved = models.BooleanField(default=False)
    
    def __str__(self):
        return f"Table {self.table_number}"

class Order(models.Model):
    """Sales/Orders"""
    ORDER_TYPES = [
        ('dine_in', 'Dine In'),
        ('takeaway', 'Takeaway'),
        ('delivery', 'Delivery'),
        ('event', 'Event'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('preparing', 'Preparing'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    order_id = models.CharField(max_length=50, unique=True, editable=False)
    order_type = models.CharField(max_length=20, choices=ORDER_TYPES)
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True)
    customer_name = models.CharField(max_length=200, blank=True)
    customer_phone = models.CharField(max_length=20, blank=True)
    
    table = models.ForeignKey(Table, on_delete=models.SET_NULL, null=True, blank=True)
    event = models.ForeignKey('Event', on_delete=models.SET_NULL, null=True, blank=True)
    
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    service_charge = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    
    payment_method = models.CharField(max_length=20, choices=Transaction.PAYMENT_METHODS)
    payment_status = models.CharField(max_length=20, choices=[
        ('paid', 'Paid'),
        ('pending', 'Pending'),
    ], default='paid')
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def save(self, *args, **kwargs):
        if not self.order_id:
            last_order = Order.objects.filter(
                order_id__startswith=f'ORD-{timezone.now().year}'
            ).order_by('-order_id').first()
            
            if last_order:
                last_num = int(last_order.order_id.split('-')[-1])
                new_num = last_num + 1
            else:
                new_num = 1
            
            self.order_id = f'ORD-{timezone.now().year}-{new_num:04d}'
        
        # Calculate total
        self.total_amount = self.subtotal - self.discount_amount + self.tax_amount + self.service_charge
        
        # REMOVED: Automatic transaction creation
        # Let the view handle transaction creation to avoid duplicates
        
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.order_id} - Rs. {self.total_amount}"
    

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    
    def save(self, *args, **kwargs):
        self.subtotal = self.quantity * self.unit_price
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.menu_item.name} x {self.quantity}"

# ===================== EVENT MODELS =====================

class Event(models.Model):
    EVENT_TYPES = [
        ('birthday', 'Birthday'),
        ('wedding', 'Wedding'),
        ('corporate', 'Corporate'),
        ('anniversary', 'Anniversary'),
        ('kitty_party', 'Kitty Party'),
        ('other', 'Other'),
    ]
    
    STATUS_CHOICES = [
        ('inquiry', 'Inquiry'),
        ('confirmed', 'Confirmed'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    event_id = models.CharField(max_length=50, unique=True, editable=False)
    title = models.CharField(max_length=200)
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES)
    
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True)
    customer_name = models.CharField(max_length=200)
    customer_phone = models.CharField(max_length=20)
    customer_email = models.EmailField(blank=True)
    
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    guests = models.IntegerField()
    
    package_amount = models.DecimalField(max_digits=12, decimal_places=2)
    extra_charges = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    service_charge = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_revenue = models.DecimalField(max_digits=12, decimal_places=2)
    
    advance_paid = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    balance_amount = models.DecimalField(max_digits=12, decimal_places=2)
    
    requirements = models.TextField()
    menu_details = models.TextField(blank=True)
    decoration_details = models.TextField(blank=True)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='inquiry')
    
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        ordering = ['-date']
    
    def save(self, *args, **kwargs):
        if not self.event_id:
            last_event = Event.objects.filter(
                event_id__startswith=f'EVT-{timezone.now().year}'
            ).order_by('-event_id').first()
            
            if last_event:
                last_num = int(last_event.event_id.split('-')[-1])
                new_num = last_num + 1
            else:
                new_num = 1
            
            self.event_id = f'EVT-{timezone.now().year}-{new_num:04d}'
        
        self.total_revenue = self.package_amount + self.extra_charges + self.service_charge
        self.balance_amount = self.total_revenue - self.advance_paid
        
        super().save(*args, **kwargs)
    
    def calculate_profit(self):
        expenses = Transaction.objects.filter(
            related_event=self,
            transaction_type__in=['expense', 'purchase']
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        income = Transaction.objects.filter(
            related_event=self,
            transaction_type='income'
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        gross_profit = income - expenses
        gross_margin = (gross_profit / income * 100) if income > 0 else 0
        
        return {
            'revenue': income,
            'cogs': expenses,
            'gross_profit': gross_profit,
            'gross_margin': gross_margin,
        }
    
    def __str__(self):
        return f"{self.event_id} - {self.title}"

class EventExpense(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='expenses')
    category = models.CharField(max_length=100, choices=[
        ('food', 'Food & Beverages'),
        ('decoration', 'Decoration'),
        ('entertainment', 'Entertainment'),
        ('staff', 'Extra Staff'),
        ('equipment', 'Equipment Rental'),
        ('other', 'Other'),
    ])
    description = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    transaction = models.ForeignKey(Transaction, on_delete=models.SET_NULL, null=True, blank=True)
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        
        if not self.transaction:
            self.transaction = Transaction.objects.create(
                transaction_type='expense',
                category='other',
                amount=self.amount,
                description=f'{self.event.event_id} - {self.description}',
                payment_method='cash',
                related_event=self.event
            )
            self.save()
    
    def __str__(self):
        return f"{self.event.event_id} - {self.description}"

class EventLineItem(models.Model):
    """
    Individual chargeable items for an event.
    e.g. Food Per Plate, Hall Charges, Decoration, DJ etc.
    These form the basis of the final customer invoice.
    """
    CATEGORY_CHOICES = [
        ('food',          'Food & Beverages'),
        ('venue',         'Venue / Hall Charges'),
        ('decoration',    'Decoration'),
        ('entertainment', 'Entertainment / DJ'),
        ('staff',         'Extra Staff'),
        ('equipment',     'Equipment'),
        ('other',         'Other'),
    ]
 
    event       = models.ForeignKey(
        'Event', on_delete=models.CASCADE, related_name='line_items'
    )
    category    = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='other')
    description = models.CharField(max_length=200)
    quantity    = models.DecimalField(max_digits=10, decimal_places=2, default=1)
    unit        = models.CharField(max_length=50, default='pcs',
                                   help_text='e.g. plates, hours, days, persons')
    unit_price  = models.DecimalField(max_digits=12, decimal_places=2)
    total       = models.DecimalField(max_digits=12, decimal_places=2, editable=False)
    notes       = models.CharField(max_length=300, blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)
 
    def save(self, *args, **kwargs):
        self.total = self.quantity * self.unit_price
        super().save(*args, **kwargs)
 
    def __str__(self):
        return f"{self.event.event_id} — {self.description}"
 
    class Meta:
        ordering = ['category', 'created_at']
 

class EventPayment(models.Model):
    PAYMENT_METHODS = [
        ('cash', 'Cash'), ('card', 'Card'), ('upi', 'UPI'),
        ('bank_transfer', 'Bank Transfer'), ('cheque', 'Cheque'),
    ]
    event          = models.ForeignKey('Event', on_delete=models.CASCADE, related_name='payments')
    amount         = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='cash')
    payment_date   = models.DateField(default=timezone.now)
    notes          = models.CharField(max_length=300, blank=True)
    transaction    = models.ForeignKey(
        'Transaction', on_delete=models.SET_NULL, null=True, blank=True
    )
    created_by     = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at     = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.transaction_id:
            txn = Transaction.objects.create(
                transaction_type='income',
                amount=self.amount,
                payment_method=self.payment_method,
                description=f'Event Payment — {self.event.event_id}: {self.event.title}',
                received_from=self.event.customer_name,
                related_event=self.event,
                created_by=self.created_by,
            )
            EventPayment.objects.filter(pk=self.pk).update(transaction=txn)

    def __str__(self):
        return f"{self.event.event_id} — Rs.{self.amount}"



# ===================== ADDITIONAL MODELS =====================

class Employee(models.Model):
    ROLE_CHOICES = [
        ('manager', 'Manager'),
        ('chef', 'Chef'),
        ('waiter', 'Waiter'),
        ('cashier', 'Cashier'),
        ('cleaner', 'Cleaner'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    phone = models.CharField(max_length=20)
    address = models.TextField()
    date_joined = models.DateField(auto_now_add=True)
    salary = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)
    profile_picture = models.ImageField(upload_to='employees/', blank=True)
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.role}"

class Attendance(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    date = models.DateField(default=timezone.now)
    check_in = models.TimeField()
    check_out = models.TimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=[
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('half_day', 'Half Day'),
        ('leave', 'Leave'),
    ], default='present')
    
    class Meta:
        unique_together = ['employee', 'date']
    
    def __str__(self):
        return f"{self.employee.user.get_full_name()} - {self.date}"

class TodaysPlan(models.Model):
    date = models.DateField(default=timezone.now)
    task = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    priority = models.CharField(max_length=20, choices=[
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
    ], default='medium')
    is_completed = models.BooleanField(default=False)
    assigned_to = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        ordering = ['-priority', 'is_completed']
    
    def __str__(self):
        return f"{self.date} - {self.task}"

class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('order', 'New Order'),
        ('reservation', 'New Reservation'),
        ('event', 'New Event Booking'),
        ('low_stock', 'Low Stock Alert'),
        ('payment', 'Payment Received'),
    ]
    
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    related_order = models.ForeignKey(Order, on_delete=models.CASCADE, null=True, blank=True)
    related_reservation = models.ForeignKey(TableReservation, on_delete=models.CASCADE, null=True, blank=True)
    related_event = models.ForeignKey(Event, on_delete=models.CASCADE, null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.notification_type} - {self.title}"