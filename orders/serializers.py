from rest_framework import serializers
from .models import Address, MenuItem, Order, OrderItem
from menu.models import MenuItem


class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = [
            "id",
            "full_name",
            "phone",
            "address",
            "city",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class MenuItemSerializer(serializers.ModelSerializer):
    image = serializers.ImageField(use_url=True)

    class Meta:
        model = MenuItem
        fields = ["id", "name", "price", "image"]


class OrderItemSerializer(serializers.ModelSerializer):
    menu_item_name = serializers.ReadOnlyField(source='menu_item.name')
    price = serializers.ReadOnlyField(source='menu_item.price')

    class Meta:
        model = OrderItem
        fields = ["menu_item", "menu_item_name", "price", "quantity"]


class OrderCreateItemSerializer(serializers.ModelSerializer):
    """Used only for creating orders (write-only)"""
    class Meta:
        model = OrderItem
        fields = ["menu_item", "quantity"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)  # reverse relation
    address = AddressSerializer(read_only=True)
    user = serializers.StringRelatedField(read_only=True)
    payment_status = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "id",
            "user",
            "address",
            "status",
            "payment_status",
            "payment_method",
            "total_price",
            "created_at",
            "delivered_at",
            "items",
        ]

    def get_payment_status(self, obj):
        # Ensure we always return a string
        if obj.status == "paid" or obj.payment_method:
            return "paid"
        return "pending"