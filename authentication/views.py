from django.shortcuts import render
from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from allauth.socialaccount.providers.oauth2.client import OAuth2Client
from dj_rest_auth.registration.views import SocialLoginView
from rest_framework.decorators import api_view, permission_classes, parser_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework import status

from external_process.face_processing import register_new_face

#Google Login
class GoogleLogin(SocialLoginView):
    adapter_class = GoogleOAuth2Adapter
    client_class = OAuth2Client

#session verifier
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def verify_session(request):

    user = request.user
    
    return Response({
        "user": {
            "id": str(user.id),
            "email": user.email,
            "name": user.name,
            "role": user.role
        }
    })


# ---------------------------------------------------------
# STUDENT SETUP
# ---------------------------------------------------------
@api_view(['PUT'])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser]) # <--- This allows file uploads!
def add_student_data(request):
    user = request.user
    name = request.data.get('name')
    face_image = request.FILES.get('face_image')

    if not name:
        return Response({"error": "Name is required"}, status=status.HTTP_400_BAD_REQUEST)

    # 1. Process Face Image first! (Don't save the name/role if the face fails)
    if face_image:
        try:
            result = register_new_face(face_image)
            if result.get("status") == "success":
                user.face_embedding = result.get("encoding")
            else:
                return Response({
                    "error": "Could not detect a clear face. Please try again."
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as e:
            print(f"Face Processing Error: {e}")
            return Response({
                "error": "Failed to process face image due to a server error."
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    else:
        # If the frontend forgot to send the image
        return Response({
            "error": "Face image is required for students."
        }, status=status.HTTP_400_BAD_REQUEST)

    # 2. Only if the face was successful, update the rest of the profile
    user.name = name
    user.role = 'STUDENT'
    user.save() # This saves the name, role, AND the JSON encoding all at once!

    return Response({
        "message": "Student registered successfully",
        "user": {"name": user.name, "role": user.role}
    }, status=status.HTTP_200_OK)

# ---------------------------------------------------------
# TEACHER SETUP
# ---------------------------------------------------------
@api_view(['PUT'])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def add_teacher_data(request):
    user = request.user
    name = request.data.get('name')

    if not name:
        return Response({"error": "Name is required"}, status=status.HTTP_400_BAD_REQUEST)

    # Teachers don't upload face images in your current flow
    user.name = name
    user.role = 'TEACHER'
    user.save()

    return Response({
        "message": "Teacher registered successfully",
        "user": {"name": user.name, "role": user.role}
    }, status=status.HTTP_200_OK)