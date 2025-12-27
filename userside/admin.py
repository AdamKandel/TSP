from django.contrib import admin
from .models import GalleryImage, ContactSubmission, TableReservation, EventRequest, MenuCategory, MenuItem

@admin.register(GalleryImage)
class GalleryImageAdmin(admin.ModelAdmin):
    list_display = ('title', 'image_preview', 'is_active', 'order', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('title', 'description')
    list_editable = ('is_active', 'order')
    readonly_fields = ('image_preview', 'created_at', 'updated_at')
    
    fieldsets = (
        ('Image Information', {
            'fields': ('title', 'image', 'image_preview', 'description')
        }),
        ('Display Settings', {
            'fields': ('is_active', 'order')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def image_preview(self, obj):
        if obj.image:
            return f'<img src="{obj.image.url}" width="100" height="100" style="object-fit: cover;" />'
        return "No Image"
    image_preview.short_description = 'Preview'
    image_preview.allow_tags = True


@admin.register(MenuCategory)
class MenuCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'order', 'is_active', 'item_count')
    list_filter = ('is_active',)
    search_fields = ('name',)
    list_editable = ('order', 'is_active')
    prepopulated_fields = {'slug': ('name',)}
    
    def item_count(self, obj):
        return obj.items.count()
    item_count.short_description = 'Items'


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'image_preview', 'is_available', 'is_featured', 'order')
    list_filter = ('category', 'is_available', 'is_featured', 'created_at')
    search_fields = ('name', 'description')
    list_editable = ('price', 'is_available', 'is_featured', 'order')
    readonly_fields = ('image_preview', 'created_at', 'updated_at')
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('category', 'name', 'description', 'price')
        }),
        ('Image', {
            'fields': ('image', 'image_preview')
        }),
        ('Settings', {
            'fields': ('is_available', 'is_featured', 'order')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def image_preview(self, obj):
        if obj.image:
            return f'<img src="/{obj.image}" width="100" height="100" style="object-fit: cover;" />'
        return "No Image"
    image_preview.short_description = 'Preview'
    image_preview.allow_tags = True


@admin.register(ContactSubmission)
class ContactSubmissionAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'subject', 'is_read', 'submitted_at')
    list_filter = ('is_read', 'submitted_at')
    search_fields = ('name', 'email', 'subject', 'message')
    list_editable = ('is_read',)
    readonly_fields = ('submitted_at',)
    
    fieldsets = (
        ('Contact Information', {
            'fields': ('name', 'email', 'subject')
        }),
        ('Message', {
            'fields': ('message',)
        }),
        ('Status', {
            'fields': ('is_read', 'submitted_at')
        }),
    )


@admin.register(TableReservation)
class TableReservationAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone', 'date', 'time', 'number_of_people', 'status', 'submitted_at')
    list_filter = ('status', 'date', 'submitted_at')
    search_fields = ('name', 'email', 'phone')
    list_editable = ('status',)
    readonly_fields = ('submitted_at', 'updated_at')
    date_hierarchy = 'date'
    
    fieldsets = (
        ('Customer Information', {
            'fields': ('name', 'email', 'phone')
        }),
        ('Reservation Details', {
            'fields': ('date', 'time', 'number_of_people', 'message')
        }),
        ('Status', {
            'fields': ('status', 'submitted_at', 'updated_at')
        }),
    )
    
    actions = ['mark_as_confirmed', 'mark_as_cancelled']
    
    def mark_as_confirmed(self, request, queryset):
        queryset.update(status='confirmed')
        self.message_user(request, f"{queryset.count()} reservation(s) marked as confirmed.")
    mark_as_confirmed.short_description = "Mark selected as Confirmed"
    
    def mark_as_cancelled(self, request, queryset):
        queryset.update(status='cancelled')
        self.message_user(request, f"{queryset.count()} reservation(s) marked as cancelled.")
    mark_as_cancelled.short_description = "Mark selected as Cancelled"


@admin.register(EventRequest)
class EventRequestAdmin(admin.ModelAdmin):
    list_display = ('name', 'event_type', 'date', 'time', 'number_of_people', 'status', 'submitted_at')
    list_filter = ('status', 'event_type', 'date', 'submitted_at')
    search_fields = ('name', 'email', 'phone')
    list_editable = ('status',)
    readonly_fields = ('submitted_at', 'updated_at')
    date_hierarchy = 'date'
    
    fieldsets = (
        ('Customer Information', {
            'fields': ('name', 'email', 'phone')
        }),
        ('Event Details', {
            'fields': ('event_type', 'date', 'time', 'number_of_people', 'message')
        }),
        ('Status', {
            'fields': ('status', 'submitted_at', 'updated_at')
        }),
    )
    
    actions = ['mark_as_approved', 'mark_as_rejected']
    
    def mark_as_approved(self, request, queryset):
        queryset.update(status='approved')
        self.message_user(request, f"{queryset.count()} event request(s) marked as approved.")
    mark_as_approved.short_description = "Mark selected as Approved"
    
    def mark_as_rejected(self, request, queryset):
        queryset.update(status='rejected')
        self.message_user(request, f"{queryset.count()} event request(s) marked as rejected.")
    mark_as_rejected.short_description = "Mark selected as Rejected"