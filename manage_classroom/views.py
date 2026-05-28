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


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_announcement(request, class_id):
    # 1. Find the classroom
    classroom = get_object_or_404(Classroom, id=class_id)
    user = request.user

    # 2. Strict Security Check: Are you the teacher of THIS specific class?
    if classroom.teacher != user:
        return Response(
            {"error": "Unauthorized. Only the teacher of this class can post announcements."},
            status=status.HTTP_403_FORBIDDEN
        )

    # 3. Extract and validate the data
    content = request.data.get('content')

    if not content or not content.strip():
        return Response(
            {"error": "Announcement content cannot be empty."},
            status=status.HTTP_400_BAD_REQUEST
        )

    # 4. Create the announcement
    # Notice we don't need to ask the frontend for the author ID; 
    # the JWT token guarantees `request.user` is accurate.
    new_announcement = Announcement.objects.create(
        classroom=classroom,
        author=user,
        content=content.strip()
    )

    # 5. Serialize the new object to return it
    serializer = AnnouncementSerializer(new_announcement)

    return Response({
        "message": "Announcement posted successfully",
        "announcement": serializer.data
    }, status=status.HTTP_201_CREATED)



@api_view(['GET'])
@permission_classes([IsAuthenticated])
def classroom_roster(request, class_id):
    # 1. Fetch the classroom
    classroom = get_object_or_404(Classroom, id=class_id)
    user = request.user

    # 2. Security Check: Only the teacher or enrolled students can view the roster
    is_teacher = (classroom.teacher == user)
    is_enrolled = Enrollment.objects.filter(classroom=classroom, student=user).exists()

    if not (is_teacher or is_enrolled):
        return Response(
            {"error": "Unauthorized. You must be a member of this class to view its roster."},
            status=status.HTTP_403_FORBIDDEN
        )

    # 3. Fetch all enrollments for this class
    # select_related('student') fetches the student's User data in the same query
    enrollments = Enrollment.objects.filter(classroom=classroom).select_related('student')

    # 4. Format the list of students
    students_list = []
    for enrollment in enrollments:
        students_list.append({
            "enrollment_id": str(enrollment.id), # The ID needed if you want to 'kick' or 'drop' a student
            "student_id": str(enrollment.student.id),
            "name": enrollment.student.name,
            "email": enrollment.student.email,
            "joined_at": enrollment.joined_at
        })

    # 5. Format the teacher data
    teacher_data = [
        {
        "user_id": str(classroom.teacher.id),
        "name": classroom.teacher.name,
        "email": classroom.teacher.email,
        "role": "TEACHER"
    }
    ]

    # 6. Return the combined JSON
    return Response({
        "classroom_id": str(classroom.id),
        "classroom_name": classroom.name,
        "teachers": teacher_data,
        "students": students_list,
        "total_students": len(students_list)
    }, status=status.HTTP_200_OK)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def remove_student(request, class_id, student_id):
    user = request.user

    # 1. Fetch the classroom
    classroom = get_object_or_404(Classroom, id=class_id)

    # 2. Strict Security Check: 
    # Are you the Teacher of this class? OR Are you the Student trying to remove yourself?
    is_teacher = (classroom.teacher == user)
    is_self_dropping = (str(user.id) == str(student_id))

    if not (is_teacher or is_self_dropping):
        return Response(
            {"error": "Unauthorized. You do not have permission to remove this student."},
            status=status.HTTP_403_FORBIDDEN
        )

    # 3. Find the specific enrollment link
    # We use filter().first() instead of get_object_or_404 so we can return a custom error message
    enrollment = Enrollment.objects.filter(classroom=classroom, student_id=student_id).first()

    if not enrollment:
        return Response(
            {"error": "This student is not currently enrolled in this class."},
            status=status.HTTP_404_NOT_FOUND
        )

    # 4. Destroy the enrollment record
    enrollment.delete()

    # 5. Return success (204 No Content is the standard HTTP status for a successful DELETE)
    # Alternatively, returning 200 OK with a JSON message is easier to handle in React Native
    return Response({
        "message": "Successfully removed from the class."
    }, status=status.HTTP_200_OK)