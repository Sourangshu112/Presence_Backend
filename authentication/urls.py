from django.urls import path
from .views import GoogleLogin
from .views import verify_session


urlpatterns = [
    # This URL will actually be accessible at: http://your-domain/auth/google/
    path('google/', GoogleLogin.as_view(), name='google_login'),
    path('verify_session/', verify_session, name='verify_session'),
]