from django.contrib import admin
# from django.utils.html import format_html
from .models import MenuItem, Order, OrderItem, Address


# @admin.register(MenuItem)
# class MenuItemAdmin(admin.ModelAdmin):
#     list_display = ("name", "price", "available", "image_preview")

#     def image_preview(self, obj):
#         if obj.image:
#             return format_html(
#                 '<img src="{}" width="80" height="80" style="object-fit:cover;" />',
#                 obj.image.url
#             )
#         return "No Image"

#     image_preview.short_description = "Image"


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "status", "total_price", "created_at")
    list_filter = ("status",)
    readonly_fields = ("created_at",)
    inlines = [OrderItemInline]


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ("order", "menu_item", "quantity")


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ("full_name", "phone", "city", "created_at")
