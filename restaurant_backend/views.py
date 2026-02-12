# restaurant_backend/views.py
from django.shortcuts import render
from orders.models import Order, MenuItem  # import your models
from django.shortcuts import redirect
from django.http import HttpResponse

def home(request):
    return render(request, 'landing/home.html')
    
def home(request):
    html_content = """
    <html>
        <head>
            <title>Restaurant Backend</title>
        </head>
        <body style="font-family: Arial; text-align: center; margin-top: 50px;">
            <h1>Welcome to the Restaurant Backend API</h1>
            <p>Use the following API endpoints:</p>
            <ul style="list-style: none;">
                <li><a href="/admin/">/admin/</a></li>
                <li><a href="/api/orders/">/api/orders/</a></li>
                <li><a href="/api/menu/">/api/menu/</a></li>
            </ul>
        </body>
    </html>
    """
    return HttpResponse(html_content)
