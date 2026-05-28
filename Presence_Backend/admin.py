from django.contrib import admin
from manage_classroom.models import Announcement
from classrooms.models import Classroom, Enrollment
from authentication.models import User
from attendance.models import AttendanceRecord, AttendanceSession


admin.site.register(Announcement)

admin.site.register(User)

