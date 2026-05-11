from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404

# Import from your other app
from classrooms.models import Classroom, Enrollment 
from .models import Announcement
from .serializers import AnnouncementSerializer

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_announcements(request, class_id):
    # 1. Fetch the classroom (will automatically return a 404 if the ID is invalid)
    classroom = get_object_or_404(Classroom, id=class_id)
    user = request.user

    # 2. Security Check: Does this user actually belong to this class?
    is_teacher = (classroom.teacher == user)
    is_enrolled_student = Enrollment.objects.filter(classroom=classroom, student=user).exists()

    if not (is_teacher or is_enrolled_student):
        return Response(
            {"error": "Unauthorized. You are not a member of this class."},
            status=status.HTTP_403_FORBIDDEN
        )

    # 3. Fetch the announcements
    # Pro-Tip: select_related('author') prevents the N+1 query problem by grabbing 
    # the user details (name, role) in the exact same database hit as the announcements.
    announcements = Announcement.objects.filter(
        classroom=classroom
    ).select_related('author')

    # 4. Serialize the data
    serializer = AnnouncementSerializer(announcements, many=True)

    # 5. Return the response
    return Response({
        "classroom_id": str(classroom.id),
        "classroom_name": classroom.name,
        "announcements": serializer.data
    }, status=status.HTTP_200_OK)

# Create your views here.
