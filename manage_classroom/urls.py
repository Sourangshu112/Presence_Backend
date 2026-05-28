from django.urls import path
from .views import list_announcements, create_announcement, classroom_roster, remove_student

urlpatterns = [
    # Example GET: /api/communications/f8a9-4b2c.../announcements/
    path('<uuid:class_id>/announcements/', list_announcements, name='list_announcements'),
    path('<uuid:class_id>/announcements/create/', create_announcement, name='create_announcement'),
    path('<uuid:class_id>/roster/', classroom_roster, name='classroom_roster'),
    path('<uuid:class_id>/remove/<uuid:student_id>/', remove_student, name='remove_student'),

]