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
from menu.models import MenuItem
from orders.models import Order
from django.utils import timezone
from datetime import datetime


# Menu CRUD (Admin Menu Management) - This automatically gives: create, read, update, delete
# class MenuItemViewSet(viewsets.ModelViewSet):
#     queryset = MenuItem.objects.all()
#     serializer_class = MenuItemSerializer

class MenuItemViewSet(viewsets.ModelViewSet):
    """
    Full CRUD for MenuItems (Admin)
    """
    queryset = MenuItem.objects.all()
    serializer_class = MenuItemSerializer

# Place Order API
class PlaceOrderView(APIView):
    """
    API endpoint to place a new order.
    Expected payload:
    {
        "address_data": {
            "full_name": "...",
            "phone": "...",
            "address": "...",
            "city": "..."
        },
        "order_items": [
            { "menu_item": 1, "quantity": 2 },
            { "menu_item": 3, "quantity": 1 }
        ]
    }
    """
    
    def post(self, request, *args, **kwargs):
        data = request.data
        order_items_data = data.get("order_items")
        address_data = data.get("address_data")
        user = request.user if request.user.is_authenticated else None

        # Check required fields
        errors = {}
        if not order_items_data:
            errors["order_items"] = ["This field is required."]
        if not address_data:
            errors["address_data"] = ["This field is required."]

        if errors:
            return Response(
                {"error": "Invalid order data", "details": errors},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Start transaction
        try:
            with transaction.atomic():
                # Create address
                address = Address.objects.create(user=user, **address_data)

                # Create order
                order = Order.objects.create(user=user, address=address)

                total_price = 0

                # Validate menu items & create order items
                for item in order_items_data:
                    menu_item_id = item.get("menu_item")
                    quantity = item.get("quantity", 0)

                    # Check menu item exists
                    try:
                        menu_item = MenuItem.objects.get(id=menu_item_id)
                    except MenuItem.DoesNotExist:
                        transaction.set_rollback(True)
                        return Response(
                            {"error": f"MenuItem with ID {menu_item_id} does not exist."},
                            status=status.HTTP_400_BAD_REQUEST
                        )

                    if quantity <= 0:
                        transaction.set_rollback(True)
                        return Response(
                            {"error": f"Quantity must be > 0 for MenuItem {menu_item.name}."},
                            status=status.HTTP_400_BAD_REQUEST
                        )

                    # Create OrderItem
                    OrderItem.objects.create(
                        order=order,
                        menu_item=menu_item,
                        quantity=quantity
                    )

                    total_price += menu_item.price * quantity

                # Save total price
                order.total_price = total_price
                order.save()

                # Return full order
                return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response(
                {"error": "Order creation failed", "details": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

# ✅ Order Status Workflow
VALID_TRANSITIONS = {
    'pending': ['cooking'],
    'cooking': ['ready'],
    'ready': ['delivered'],
}


# ──────────────────────────────
# Update Order Status
# ──────────────────────────────
class UpdateOrderStatusView(APIView):
    """
    PATCH /api/orders/<int:pk>/status/
    Updates the status of a specific order and sets delivered_at if delivered.
    """

    VALID_STATUSES = ["pending", "cooking", "ready", "delivered"]

    def patch(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        new_status = request.data.get("status")

        if new_status not in self.VALID_STATUSES:
            return Response({"error": "Invalid status."}, status=400)

        # Set delivered_at automatically if moving to delivered
        if new_status == "delivered" and not order.delivered_at:
            order.delivered_at = timezone.localtime()

        order.status = new_status
        order.save(update_fields=["status", "delivered_at"])

        serializer = OrderSerializer(order)
        return Response(serializer.data, status=200)


# ──────────────────────────────
# Dashboard API
# ──────────────────────────────


class DashboardView(APIView):
    """
    Returns total sales, total orders, most ordered item, and latest orders (today only).
    Uses delivered_at for accurate sales tracking.
    """

    def get(self, request):
        now = timezone.localtime()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = now.replace(hour=23, minute=59, second=59, microsecond=999999)

        # ✅ Only delivered orders counted for sales
        delivered_today = Order.objects.filter(
            status="delivered",
            delivered_at__range=(today_start, today_end),
        )

        total_orders = delivered_today.count()

        total_sales = (
            delivered_today.aggregate(total=Sum("total_price"))["total"] or 0
        )

        # Most ordered item today
        most_ordered = (
            OrderItem.objects.filter(
                order__status="delivered",
                order__delivered_at__range=(today_start, today_end),
            )
            .values("menu_item__name")
            .annotate(total=Sum("quantity"))
            .order_by("-total")
            .first()
        )

        latest_orders = (
            delivered_today.order_by("-delivered_at")
            .values("id", "status")[:5]
        )

        return Response({
            "total_sales": float(total_sales),
            "total_orders": total_orders,
            "most_ordered_item": most_ordered,
            "latest_orders": list(latest_orders),
        })



class OrderListView(APIView):
    def get(self, request):
        orders = Order.objects.all().order_by("-created_at")  # latest first
        serializer = OrderSerializer(orders, many=True)
        return Response(serializer.data)
    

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
            return Response({"error": "Order not found"}, status=404)

        payment_method = request.data.get("payment_method")
        if not payment_method:
            return Response({"error": "Payment method required"}, status=400)

        order.payment_method = payment_method
        order.payment_status = "paid"   # ✅ NOT status
        order.save()

        return Response(
            {"message": "Payment successful", "id": order.id},
            status=200
        )
