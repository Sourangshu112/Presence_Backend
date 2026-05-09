from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Count
from django.db import IntegrityError
from django.core.exceptions import ObjectDoesNotExist

from .models import Enrollment
from .serializers import EnrollmentSerializer
from .models import Classroom
from .serializers import ClassroomSerializer

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def student_dashboard(request):
    user = request.user

    # 1. Security Check: Are they actually a student?
    if user.role != 'STUDENT':
        return Response(
            {"error": "Unauthorized. Only students can access this dashboard."}, 
            status=status.HTTP_403_FORBIDDEN
        )

    # 2. Account Check: Is the student active?
    if not user.is_active:
        return Response(
            {"error": "Your account has been deactivated. Please contact administration."}, 
            status=status.HTTP_403_FORBIDDEN
        )

    # 3. Fetch Data: Get all enrollments for this specific student
    # Pro-Tip: select_related fetches the classroom and teacher data in the same 
    # database hit, preventing the "N+1 query" performance problem!
    enrollments = Enrollment.objects.filter(student=user).select_related('classroom', 'classroom__teacher')

    # 4. Serialize the enrollments
    serializer = EnrollmentSerializer(enrollments, many=True)

    # 5. Return the structured JSON response
    return Response({
        "student": {
            "id": str(user.id),
            "name": user.name,
            "is_active": user.is_active,
        },
        "enrolled_classes": serializer.data
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def teacher_dashboard(request):
    user = request.user

    # 1. Security Check
    if user.role != 'TEACHER':
        return Response(
            {"error": "Unauthorized. Only teachers can access this dashboard."}, 
            status=status.HTTP_403_FORBIDDEN
        )

    if not user.is_active:
        return Response(
            {"error": "Your account has been deactivated."}, 
            status=status.HTTP_403_FORBIDDEN
        )

    # 2. Fetch Data with Annotation
    # We ask Django to grab all classes for this teacher, AND count how many 
    # enrollments are tied to each class in a single database trip.
    classes = Classroom.objects.filter(teacher=user).annotate(
        student_count=Count('enrollments')
    ).order_by('-created_at') # Newest classes first

    # 3. Serialize the classes
    serializer = ClassroomSerializer(classes, many=True)
    
    # 4. Inject the student count into our serialized JSON data
    class_data = serializer.data
    for i, c in enumerate(classes):
        class_data[i]['student_count'] = c.student_count

    return Response({
        "teacher": {
            "id": str(user.id),
            "name": user.name,
            "is_active": user.is_active,
        },
        "teaching_classes": class_data
    }, status=status.HTTP_200_OK)




@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_classroom(request):
    user = request.user

    # 1. Security Check: Only teachers can create classes
    if user.role != 'TEACHER':
        return Response(
            {"error": "Unauthorized. Only teachers can create classrooms."}, 
            status=status.HTTP_403_FORBIDDEN
        )

    # 2. Extract the data
    class_name = request.data.get('name')

    # 3. Validation
    if not class_name:
        return Response(
            {"error": "Class name is required."}, 
            status=status.HTTP_400_BAD_REQUEST
        )

    # 4. Create the Classroom
    # Notice we don't pass a join_code. The model's save() method handles that!
    new_class = Classroom.objects.create(
        teacher=user,
        name=class_name
    )

    # 5. Serialize and return the newly created class
    serializer = ClassroomSerializer(new_class)
    
    return Response({
        "message": "Classroom created successfully!",
        "classroom": serializer.data
    }, status=status.HTTP_201_CREATED)



@api_view(['POST'])
@permission_classes([IsAuthenticated])
def join_classroom(request):
    user = request.user

    # 1. Security Check
    if user.role != 'STUDENT':
        return Response({"error": "Only students can join classes."}, status=status.HTTP_403_FORBIDDEN)

    join_code = request.data.get('join_code')

    if not join_code:
        return Response({"error": "Join code is required."}, status=status.HTTP_400_BAD_REQUEST)

    try:
        # 2. Find the class
        classroom = Classroom.objects.get(join_code=join_code.upper())
        
        # 3. Create the enrollment
        Enrollment.objects.create(student=user, classroom=classroom)

        return Response({
            "message": "Successfully joined the class!",
            "classroom": {
                "id": str(classroom.id),
                "name": classroom.name,
                "teacher_name": classroom.teacher.name
            }
        }, status=status.HTTP_201_CREATED)

    except ObjectDoesNotExist:
        return Response({"error": "Invalid join code. Class not found."}, status=status.HTTP_404_NOT_FOUND)
        
    except IntegrityError:
        # This triggers if the unique_together constraint fails (they are already in the class)
        return Response({"error": "You are already enrolled in this class."}, status=status.HTTP_400_BAD_REQUEST)