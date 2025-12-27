from django.db import models

class GalleryImage(models.Model):
    title = models.CharField(max_length=200, help_text="Title for the image")
    image = models.ImageField(upload_to='media/gallery/', help_text="Upload gallery image")
    description = models.TextField(blank=True, null=True, help_text="Optional description")
    is_active = models.BooleanField(default=True, help_text="Show/Hide this image")
    order = models.IntegerField(default=0, help_text="Display order (lower numbers show first)")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', '-created_at']
        verbose_name = "Gallery Image"
        verbose_name_plural = "Gallery Images"

    def __str__(self):
        return self.title


class MenuCategory(models.Model):
    name = models.CharField(max_length=100, help_text="Category name (e.g., Starters, Salads)")
    slug = models.SlugField(unique=True, help_text="URL-friendly name")
    order = models.IntegerField(default=0, help_text="Display order")
    is_active = models.BooleanField(default=True, help_text="Show/Hide category")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'name']
        verbose_name = "Menu Category"
        verbose_name_plural = "Menu Categories"

    def __str__(self):
        return self.name


class MenuItem(models.Model):
    category = models.ForeignKey(MenuCategory, on_delete=models.CASCADE, related_name='items')
    name = models.CharField(max_length=200, help_text="Dish name")
    description = models.TextField(help_text="Dish description")
    price = models.DecimalField(max_digits=6, decimal_places=2, help_text="Price (e.g., 9.95)")
    image = models.ImageField(upload_to='media/menu/', help_text="Upload menu item image")
    is_available = models.BooleanField(default=True, help_text="Available/Sold out")
    is_featured = models.BooleanField(default=False, help_text="Show on homepage")
    order = models.IntegerField(default=0, help_text="Display order within category")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['category', 'order', 'name']
        verbose_name = "Menu Item"
        verbose_name_plural = "Menu Items"

    def __str__(self):
        return f"{self.name} - ${self.price}"


class ContactSubmission(models.Model):
    name = models.CharField(max_length=200)
    email = models.EmailField()
    subject = models.CharField(max_length=300)
    message = models.TextField()
    submitted_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False, help_text="Mark as read")

    class Meta:
        ordering = ['-submitted_at']
        verbose_name = "Contact Submission"
        verbose_name_plural = "Contact Submissions"

    def __str__(self):
        return f"{self.name} - {self.subject}"


class TableReservation(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    ]

    name = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    date = models.DateField()
    time = models.TimeField()
    number_of_people = models.IntegerField()
    message = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    

    class Meta:
        ordering = ['-date', '-time']
        verbose_name = "Table Reservation"
        verbose_name_plural = "Table Reservations"

    def __str__(self):
        return f"{self.name} - {self.date} at {self.time} ({self.number_of_people} people)"


class EventRequest(models.Model):
    EVENT_TYPE_CHOICES = [
        ('birthday', 'Birthday Party'),
        ('private', 'Private Party'),
        ('custom', 'Custom Event'),
        ('corporate', 'Corporate Event'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('completed', 'Completed'),
    ]

    name = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    date = models.DateField()
    time = models.TimeField()
    event_type = models.CharField(max_length=20, choices=EVENT_TYPE_CHOICES)
    number_of_people = models.IntegerField()
    message = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-time']
        verbose_name = "Event Request"
        verbose_name_plural = "Event Requests"

    def __str__(self):
        return f"{self.name} - {self.get_event_type_display()} on {self.date}"