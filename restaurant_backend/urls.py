"""
URL configuration for restaurant_backend project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
# Connect App URLs to Project
from django.http import HttpResponse
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from orders.views import DashboardView
from .views import home

def landing_page(request):
    return HttpResponse("""
        <h1>Restaurant Backend API</h1>
        <ul>
            <li><a href="/admin/">Admin</a></li>
            <li><a href="/api/menu/">Menu API</a></li>
            <li><a href="/api/orders/">Orders API</a></li>
        </ul>
    """)


urlpatterns = [
    
    path('', landing_page),
    path('admin/', admin.site.urls),
    path('api/dashboard/', DashboardView.as_view(), name='dashboard'),

    # path('', home),  # root URL now goes to the home page
    path('api/orders/', include('orders.urls')),
    # path('', include('restaurants.urls')),
    path('api/menu/', include('menu.urls')),  
    
]


if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)




