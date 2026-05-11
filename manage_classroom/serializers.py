from rest_framework import serializers
from .models import Announcement

class AnnouncementSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.name', read_only=True)
    author_role = serializers.CharField(source='author.role', read_only=True)
    
    class Meta:
        model = Announcement
        fields = ['id', 'classroom', 'author', 'author_name', 'author_role', 'content', 'created_at', 'updated_at']
        read_only_fields = ['id', 'classroom', 'author', 'created_at', 'updated_at']