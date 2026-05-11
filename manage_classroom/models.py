import uuid
from django.db import models
from django.conf import settings


from classrooms.models import Classroom


class Announcement(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE, related_name='announcements')
    
    # We track the author because, eventually, you might want 
    # to allow students to comment or post their own announcements.
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,related_name='authored_announcements')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True) 

    class Meta:
        # Automatically sort by newest first when fetching from the database
        ordering = ['-created_at']

    def __str__(self):
        # Truncate content to 30 chars for a cleaner Django Admin panel
        return f"{self.author.name} in {self.classroom.name}: {self.content[:30]}..."