import uuid
from django.db import models
from django.conf import settings
from django.utils.crypto import get_random_string
import random


class Classroom(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # related_name allows you to do: teacher_user.teaching_classes.all()
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        limit_choices_to={'role': 'TEACHER'}, # Safety check!
        related_name='teaching_classes'
    )
    
    name = models.CharField(max_length=255)
    join_code = models.CharField(max_length=8, unique=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    color_code = models.CharField(max_length=7, blank=True)

    def save(self, *args, **kwargs):
        # Auto-generate a random 6-character alphanumeric join code if it doesn't exist
        if not self.join_code:
            self.join_code = get_random_string(length=6).upper()
            # Ensure it's perfectly unique
            while Classroom.objects.filter(join_code=self.join_code).exists():
                self.join_code = get_random_string(length=6).upper()
        if not self.color_code:
            colors = ['#1a73e8', '#188038', '#f29900', '#d93025', '#a142f4', '#5f6368']
            self.color_code = random.choice(colors)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.join_code})"


class Enrollment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='enrollments')
    
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, limit_choices_to={'role': 'STUDENT'}, related_name='enrolled_classes')
    
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Prevents a student from joining the exact same class twice
        unique_together = ('classroom', 'student')

    def __str__(self):
        return f"{self.student.name} enrolled in {self.classroom.name}"
    

