import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone

# Importing the Classroom model from your core app
from classrooms.models import Classroom

class AttendanceSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='attendance_sessions')
    
    ble_token = models.CharField(max_length=255, unique=True)
    
    is_active = models.BooleanField(default=True)
    
    session_date = models.DateTimeField(auto_now_add=True)

    last_heartbeat = models.DateTimeField(default=timezone.now)

    def __str__(self):
        # Displays like: "Analog Electronics - 2026-05-11"
        return f"{self.classroom.name} - {self.session_date.strftime('%Y-%m-%d')}"


class AttendanceRecord(models.Model):
    STATUS_CHOICES = [
        ('PRESENT', 'Present'),
        ('ABSENT', 'Absent'),
        ('EXCUSED', 'Excused'),
    ]

    VERIFICATION_CHOICES = [
        ('BLE_AND_FACE', 'BLE and Face'),
        ('MANUAL_OVERRIDE', 'Manual Override'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    session = models.ForeignKey(AttendanceSession, on_delete=models.CASCADE, related_name='records')
    
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, limit_choices_to={'role': 'STUDENT'},related_name='attendance_history')
    
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PRESENT')
    
    verified_via = models.CharField(max_length=20, choices=VERIFICATION_CHOICES)
    
    # Exact moment the system verified the face and BLE token
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        # CRITICAL: Ensures a student can only have ONE record per session
        unique_together = ('session', 'student')

    def __str__(self):
        return f"{self.student.name} - {self.status} ({self.verified_via})"