from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import OrderPaymentView
from .views import (
    MenuItemViewSet,
    OrderViewSet,
    OrderDetailView,
    UpdateOrderStatusView,
    DashboardView,
    DailySalesReportView,
    DailySalesReportCSVExport,
    AddressListCreateView,
    AddressDetailView,
)

router = DefaultRouter()
router.register(r'menu', MenuItemViewSet)
router.register(r'orders', OrderViewSet, basename='orders')

urlpatterns = [
    path('', include(router.urls)),

    # Extra endpoints
    path('orders/<int:pk>/status/', UpdateOrderStatusView.as_view()),
    path('dashboard/', DashboardView.as_view()),
    path('reports/daily-sales/', DailySalesReportView.as_view()),
    path(
        'reports/daily-sales/export/',
        DailySalesReportCSVExport.as_view(),
        name='daily-sales-csv'
    ),

    path("addresses/", AddressListCreateView.as_view()),
    path("addresses/<int:pk>/", AddressDetailView.as_view()),
    path("orders/<int:order_id>/pay/", OrderPaymentView.as_view()),
]
