from rest_framework import serializers
from .models import Address, MenuItem, Order, OrderItem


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
    order_items = OrderCreateItemSerializer(many=True, write_only=True)  # incoming items
    address_data = AddressSerializer(write_only=True)
    address = AddressSerializer(read_only=True)
    user = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "user",
            "address",
            "address_data",
            "status",
            "total_price",
            "created_at",
            "delivered_at",
            "items",
            "order_items",
            "payment_status",
            "payment_method",
        ]
        read_only_fields = ["id", "total_price", "created_at"]

    def create(self, validated_data):
        order_items_data = validated_data.pop("order_items", [])
        address_data = validated_data.pop("address_data", None)

        request = self.context.get("request")
        user = request.user if request and request.user.is_authenticated else None

        # Create address if provided
        address = None
        if address_data:
            address = Address.objects.create(user=user, **address_data)

        # Create the order
        order = Order.objects.create(user=user, address=address, **validated_data)

        # Create OrderItems and calculate total
        total_price = 0
        for item_data in order_items_data:
            menu_item = item_data["menu_item"]
            quantity = item_data["quantity"]

            OrderItem.objects.create(
                order=order,
                menu_item=menu_item,
                quantity=quantity
            )

            total_price += menu_item.price * quantity

        order.total_price = total_price
        order.save()

        return order
