from django.urls import path
from .views import (teacher_attendance_overview, 
                    update_attendance_status, 
                    create_session, stop_session, 
                    live_attendance_updates, 
                    upsert_attendance,
                    my_attendance_report,
                    check_active_session,
                    verify_and_mark_attendance
                    )

urlpatterns = [
    path('<uuid:class_id>/overview/', teacher_attendance_overview, name='teacher_attendance_overview'),
    path('update-record/', update_attendance_status, name='update_attendance_status'),
    path('<uuid:class_id>/create-session/', create_session, name='create_session'),
    path('<uuid:class_id>/stop-session/<uuid:session_id>/', stop_session, name='stop_session'),
    path('<uuid:class_id>/live-updates/<uuid:session_id>/', live_attendance_updates, name='live_attendance_updates'),
    path('upsert/', upsert_attendance, name='upsert_attendance'),
    path('<uuid:class_id>/my-report/', my_attendance_report, name='my_attendance_report'),
    path('<uuid:class_id>/active-session/', check_active_session, name='check_active_session'),
    path('verify/', verify_and_mark_attendance, name='verify_and_mark_attendance'),
]