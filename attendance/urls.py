from django.urls import path
from .views import teacher_attendance_overview, update_attendance_status

urlpatterns = [
    path('<uuid:class_id>/overview/', teacher_attendance_overview, name='teacher_attendance_overview'),
    path('update-record/', update_attendance_status, name='update_attendance_status'),
]