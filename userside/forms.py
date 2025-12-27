from django import forms
from .models import ContactSubmission, TableReservation, EventRequest

class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactSubmission
        fields = ['name', 'email', 'subject', 'message']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Your Name'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Your Email'
            }),
            'subject': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Subject'
            }),
            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Message',
                'rows': 6
            }),
        }


class TableReservationForm(forms.ModelForm):
    class Meta:
        model = TableReservation
        fields = ['name', 'email', 'phone', 'date', 'time', 'number_of_people', 'message']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Your Name'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Your Email'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Your Phone'
            }),
            'date': forms.DateInput(attrs={
                'class': 'form-control',
                'placeholder': 'Date',
                'type': 'date'
            }),
            'time': forms.TimeInput(attrs={
                'class': 'form-control',
                'placeholder': 'Time',
                'type': 'time'
            }),
            'number_of_people': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '# of people'
            }),
            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Message',
                'rows': 5
            }),
        }


class EventRequestForm(forms.ModelForm):
    class Meta:
        model = EventRequest
        fields = ['name', 'email', 'phone', 'date', 'time', 'event_type', 'number_of_people', 'message']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Your Name'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Your Email'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Your Phone'
            }),
            'date': forms.DateInput(attrs={
                'class': 'form-control',
                'placeholder': 'Event Date',
                'type': 'date'
            }),
            'time': forms.TimeInput(attrs={
                'class': 'form-control',
                'placeholder': 'Event Time',
                'type': 'time'
            }),
            'event_type': forms.Select(attrs={
                'class': 'form-control'
            }),
            'number_of_people': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Number of People'
            }),
            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Special Requirements or Message',
                'rows': 5
            }),
        }