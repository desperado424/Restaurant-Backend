from rest_framework.generics import ListAPIView
from .models import MenuItem
from .serializers import MenuItemSerializer

class MenuItemListView(ListAPIView):
    """
    Optional: API endpoint to list menu items
    """
    queryset = MenuItem.objects.all()
    serializer_class = MenuItemSerializer


