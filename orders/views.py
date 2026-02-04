# from django.shortcuts import render
import csv
from django.http import HttpResponse
from rest_framework import viewsets, status
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import Sum
from django.utils.timezone import now
from django.db.models import F
from django.utils import timezone
from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import AllowAny
from rest_framework import generics, permissions
from django.shortcuts import get_object_or_404
from .models import Address, MenuItem, Order, OrderItem
from .serializers import AddressSerializer, MenuItemSerializer, OrderSerializer
from django.db import transaction
from datetime import datetime


# Menu CRUD (Admin Menu Management) - This automatically gives: create, read, update, delete
class MenuItemViewSet(viewsets.ModelViewSet):
    queryset = MenuItem.objects.all()
    serializer_class = MenuItemSerializer

# Place Order API
class PlaceOrderView(APIView):
    """
    API endpoint to place a new order.
    Expects payload:
    {
        "address_data": {...},
        "order_items": [{ "menu_item": 7, "quantity": 2 }]
    }
    """
    def post(self, request, *args, **kwargs):
        serializer = OrderSerializer(data=request.data, context={"request": request})
        
        try:
            # Use transaction to ensure atomic creation of order + items
            with transaction.atomic():
                if serializer.is_valid(raise_exception=True):
                    order = serializer.save()
                    return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)
        except Exception as e:
            # Catch any error and return JSON for frontend
            return Response(
                {"error": "Order creation failed", "details": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
# Order Status Workflow
VALID_TRANSITIONS = {
    'pending': ['cooking'],
    'cooking': ['ready'],
    'ready': ['delivered'],
}

class UpdateOrderStatusView(APIView):
    def patch(self, request, pk):
        order = Order.objects.get(pk=pk)
        new_status = request.data.get('status')

        if new_status not in VALID_TRANSITIONS.get(order.status, []):
            return Response(
                {"error": "Invalid status transition"},
                status=status.HTTP_400_BAD_REQUEST
            )

        order.status = new_status
        
        if new_status == 'delivered' and order.delivered_at is None:
            order.delivered_at = timezone.now()

        order.save()
        

        return Response(OrderSerializer(order).data)

# Dashboard API
class DashboardView(APIView):
    def get(self, request):
        today = now().date()

        delivered_today = Order.objects.filter(
            status='delivered',
            delivered_at__date=today
        )

        total_sales = delivered_today.aggregate(
            total=Sum('total_price')
        )['total'] or 0

        total_orders = Order.objects.filter(
            created_at__date=today
        ).count()

        most_ordered_item = (
            OrderItem.objects
            .filter(order__created_at__date=today)
            .values('menu_item__name')
            .annotate(total=Sum('quantity'))
            .order_by('-total')
            .first()
        )

        return Response({
            "total_sales": total_sales,
            "total_orders": total_orders,
            "most_ordered_item": most_ordered_item
        })

class OrderDetailView(APIView):
    def get(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        return Response(OrderSerializer(order).data)


class DailySalesReportView(APIView):
    def get(self, request):
        from datetime import timedelta
        today = now().date()
        days_back = 7  # last 7 days
        start_date = today - timedelta(days=days_back - 1)

        # Get all delivered orders in the last 7 days
        delivered_orders = Order.objects.filter(
            delivered_at__date__range=[start_date, today],
            status='delivered'
        )

        daily_reports = []

        for i in range(days_back):
            day = start_date + timedelta(days=i)
            orders_on_day = delivered_orders.filter(delivered_at__date=day)

            total_sales = orders_on_day.aggregate(total=Sum('total_price'))['total'] or 0
            total_orders = orders_on_day.count()

            items = (
                OrderItem.objects
                .filter(order__in=orders_on_day)
                .values('menu_item__name')
                .annotate(
                    total_quantity=Sum('quantity'),
                    revenue=Sum(F('menu_item__price') * F('quantity'))
                )
                .order_by('-revenue')
            )

            daily_reports.append({
                "date": str(day),
                "total_sales": total_sales,
                "total_orders": total_orders,
                "items": list(items),
            })

        return Response(daily_reports)


class DailySalesReportCSVExport(APIView):
    def get(self, request):
        date_param = request.GET.get("date")
        report_date = (
            date_param if date_param else now().date()
        )

        delivered_orders = Order.objects.filter(
            delivered_at__date=report_date,
            status="delivered"
        )

        items = (
            OrderItem.objects
            .filter(order__in=delivered_orders)
            .values("menu_item__name")
            .annotate(
                total_quantity=Sum("quantity"),
                revenue=Sum(F("menu_item__price") * F("quantity"))
            )
            .order_by("-revenue")
        )

        total_sales = delivered_orders.aggregate(
            total=Sum("total_price")
        )["total"] or 0

        total_orders = delivered_orders.count()

        # CSV response
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = (
            f'attachment; filename="daily_sales_{report_date}.csv"'
        )

        writer = csv.writer(response)

        # Header
        writer.writerow(["Date", report_date])
        writer.writerow(["Total Orders", total_orders])
        writer.writerow(["Total Sales", total_sales])
        writer.writerow([])

        # Table header
        writer.writerow([
            "Menu Item",
            "Quantity Sold",
            "Revenue"
        ])

        for item in items:
            writer.writerow([
                item["menu_item__name"],
                item["total_quantity"],
                item["revenue"]
            ])

        return response

class OrderCreateView(generics.CreateAPIView):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    permission_classes = [AllowAny]

    def get_serializer_context(self):
        return {"request": self.request}

class AddressListCreateView(generics.ListCreateAPIView):
    serializer_class = AddressSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class AddressDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = AddressSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)


class OrderViewSet(ModelViewSet):
    queryset = Order.objects.all().order_by("-created_at")
    serializer_class = OrderSerializer
    permission_classes = [AllowAny]


class OrderPaymentView(APIView):
    def patch(self, request, order_id):
        try:
            order = Order.objects.get(id=order_id)
        except Order.DoesNotExist:
            return Response(
                {"error": "Order not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        payment_method = request.data.get("payment_method")

        if not payment_method:
            return Response(
                {"error": "payment_method is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        order.payment_status = "paid"
        order.payment_method = payment_method
        order.save()

        return Response(
            {
                "message": "Payment successful",
                "order_id": order.id,
                "payment_status": order.payment_status,
                "payment_method": order.payment_method,
            },
            status=status.HTTP_200_OK
        )