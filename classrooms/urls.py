from django.urls import path
from .views import student_dashboard
from .views import teacher_dashboard
from .views import create_classroom
from .views import join_classroom 

urlpatterns = [
    path('student/dashboard/', student_dashboard, name='student_dashboard'),
    path('teacher/dashboard/', teacher_dashboard, name='teacher_dashboard'),
    path('create/', create_classroom, name='create_classroom'),
    path('join/', join_classroom, name='join_classroom'),
]