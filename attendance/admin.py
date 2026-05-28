from django.contrib import admin
from .models import AttendanceSession, AttendanceRecord


admin.site.register(AttendanceRecord)
admin.site.register(AttendanceSession)

# Register your models here.
