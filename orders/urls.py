from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    MenuItemViewSet,
    OrderViewSet,
    OrderListView,
    UpdateOrderStatusView,
    DashboardView,
    DailySalesReportView,
    DailySalesReportCSVExport,
    AddressListCreateView,
    AddressDetailView,
    OrderPaymentView,
    PlaceOrderView,
)

router = DefaultRouter()
router.register(r'menu', MenuItemViewSet)  # Menu management via orders app
router.register(r'orders', OrderViewSet, basename='orders')

urlpatterns = [
    path('', include(router.urls)),

    # Extra endpoints
    path('orders/<int:pk>/status/', UpdateOrderStatusView.as_view(), name='update-order-status'),
    # path("dashboard-stats/", DashboardView.as_view(), name="dashboard-stats"),
    path('api/dashboard/', DashboardView.as_view(), name="dashboard"),
    path('reports/daily-sales/', DailySalesReportView.as_view()),
    path(
        'reports/daily-sales/export/',
        DailySalesReportCSVExport.as_view(),
        name='daily-sales-csv'
    ),
    path("addresses/", AddressListCreateView.as_view()),
    path("addresses/<int:pk>/", AddressDetailView.as_view()),
    path("orders/<int:order_id>/pay/", OrderPaymentView.as_view()),
    path("place/", PlaceOrderView.as_view(), name="place-order"),
    path("", OrderListView.as_view()),
    # path("orders/<int:order_id>/", OrderDetailView.as_view()),

]
