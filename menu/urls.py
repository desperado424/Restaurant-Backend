from django.urls import path
from .views import MenuItemListView

urlpatterns = [
    path('', MenuItemListView.as_view(), name='menu-list'),
    # path('', views.menu_list, name='menu-list'),
]
