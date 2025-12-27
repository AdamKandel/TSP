from django.shortcuts import render, redirect
from django.contrib import messages
from .models import GalleryImage, ContactSubmission, TableReservation, EventRequest, MenuCategory, MenuItem
from .forms import ContactForm, TableReservationForm, EventRequestForm
from django.conf import settings
from django.core.mail import send_mail




def home(request):
    # Trying to show only first four images of database ok!
    gallery_images = GalleryImage.objects.filter(is_active=True)[:4]
    

    context = {
        'gallery_images': gallery_images,
    }
    return render(request, 'userside/home.html', context)

def menu(request):
    # Get all categories and menu items
    categories = MenuCategory.objects.filter(is_active=True)
    menu_items = MenuItem.objects.filter(is_available=True).select_related('category')
    
    context = {
        'categories': categories,
        'menu_items': menu_items
    }
    return render(request, 'userside/menu.html', context)

def about(request):
    return render(request, 'userside/about.html')

def events(request):
    # Handle Event Request Form Submission
    if request.method == 'POST':
        form = EventRequestForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your event request has been submitted successfully! We will contact you soon.')
            return redirect('events')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        # IMPORTANT: Create empty form for GET requests
        form = EventRequestForm()
    
    # Get all active gallery images for events page
    gallery_images = GalleryImage.objects.filter(is_active=True)
    
    # IMPORTANT: Pass both form and gallery_images to template
    context = {
        'form': form,
        'gallery_images': gallery_images
    }
    return render(request, 'userside/events.html', context)

def contact(request):
    # Handle Contact Form Submission
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your message has been sent successfully! We will get back to you soon.')
            return redirect('contact')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        # IMPORTANT: Create empty form for GET requests
        form = ContactForm()
    
    # IMPORTANT: Pass form to template
    context = {'form': form}
    return render(request, 'userside/contact.html', context)

def book(request):
    # Handle Table Reservation Form Submission
    if request.method == 'POST':
        form = TableReservationForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(request, 'Your table reservation has been submitted! We will call or email to confirm.')

            name = form.cleaned_data.get('name')
            phone = form.cleaned_data.get('phone')
            message = form.cleaned_data.get('message')
            date=form.cleaned_data.get('date')

            send_mail(
                subject=f"New Contact Form from {name}",
                message=f" Hey Congrats!! You have got an request for a program .  \n \n Name: {name}\nPhone: {phone}\n Event: Booking a Table \n Date of event:{date} \nMessage: {message}",
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=['adamkandel.py@gmail.com']
            )



            return redirect('book')
        else:
            messages.error(request, 'Please correct the errors below.')
        
       

    else:
        # IMPORTANT: Create empty form for GET requests
        form = TableReservationForm()
    
    # IMPORTANT: Pass form to template
    context = {'form': form}
    return render(request, 'userside/book.html', context)