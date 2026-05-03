from django.urls import path
from .views import GoogleLogin


urlpatterns = [
    # This URL will actually be accessible at: http://your-domain/auth/google/
    path('google/', GoogleLogin.as_view(), name='google_login'),
]