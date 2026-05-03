from rest_framework import serializers
from django.contrib.auth import get_user_model

User = get_user_model()

class CustomUserDetailsSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'email', 'name', 'role')
        read_only_fields = ('id', 'email')
        