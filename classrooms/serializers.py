from rest_framework import serializers
from .models import Classroom, Enrollment
from django.contrib.auth import get_user_model

User = get_user_model()

class ClassroomSerializer(serializers.ModelSerializer):
    # This will return the teacher's name instead of just their UUID
    teacher_name = serializers.CharField(source='teacher.name', read_only=True)
    classroom_name = serializers.CharField(source='name')

    class Meta:
        model = Classroom
        fields = ['id', 'teacher', 'teacher_name', 'classroom_name', 'join_code', 'color_code','created_at']
        read_only_fields = ['id', 'join_code', 'created_at', 'teacher'] 
        # 'teacher' is read-only because we will assign it automatically in the view based on who is logged in

class EnrollmentSerializer(serializers.ModelSerializer):
    # This provides frontend convenience: returning class and student info nested
    classroom_name = serializers.CharField(source='classroom.name', read_only=True)
    student_name = serializers.CharField(source='student.name', read_only=True)

    color_code = serializers.CharField(source='classroom.color_code', read_only=True)
    teacher_name = serializers.CharField(source='classroom.teacher.name', read_only=True)

    join_code = serializers.CharField(source='classroom.join_code', read_only=True)

    class Meta:
        model = Enrollment
        fields = ['id', 'classroom', 'classroom_name','color_code','teacher_name', 'student', 'student_name', 'joined_at', 'join_code']
        read_only_fields = ['id', 'joined_at', 'student'] 
