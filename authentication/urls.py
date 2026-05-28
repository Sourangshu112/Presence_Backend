from django.urls import path
from .views import GoogleLogin
from .views import verify_session
from .views import add_student_data
from .views import add_teacher_data

from rest_framework_simplejwt.views import TokenRefreshView


urlpatterns = [
    # This URL will actually be accessible at: http://your-domain/auth/google/
    path('google/', GoogleLogin.as_view(), name='google_login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('verify_session/', verify_session, name='verify_session'),
    path('add_student_data', add_student_data, name='add_student_data'),
    path('add_teacher_data', add_teacher_data, name='add_teacher_data'),
]