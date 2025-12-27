from django.urls import path
from userside.views import about,book,contact,events,home,menu


urlpatterns = [

    path('',home,name='home'),
    path('about/',about,name='about'),
    path('book',book,name='book'),
    path('cnt',contact,name='contact'),
    path('evt/',events,name='events'),
    path('menu/',menu,name='menu'),
  
    
    

]
