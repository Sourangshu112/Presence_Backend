from django.urls import path
from .views import list_announcements

urlpatterns = [
    # Example GET: /api/communications/f8a9-4b2c.../announcements/
    path('<uuid:class_id>/announcements/', list_announcements, name='list_announcements'),
]