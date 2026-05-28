from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404

# Cross-app imports
from classrooms.models import Classroom, Enrollment
from .models import AttendanceSession, AttendanceRecord

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def teacher_attendance_overview(request, class_id):
    # 1. Fetch classroom and verify the user is the teacher
    classroom = get_object_or_404(Classroom, id=class_id)
    
    if classroom.teacher != request.user:
        return Response(
            {"error": "Unauthorized. Only the teacher can view the master attendance record."},
            status=status.HTTP_403_FORBIDDEN
        )

    # 2. Fetch all sessions (dates) for this class, newest first
    sessions = AttendanceSession.objects.filter(classroom=classroom).order_by('session_date')
    
    # 3. Fetch the enrolled students
    enrollments = Enrollment.objects.filter(classroom=classroom).select_related('student')
    
    # 4. Fetch all attendance records tied to these sessions
    records = AttendanceRecord.objects.filter(session__in=sessions)

    # 5. Format the data into flat, clean arrays
    sessions_data = [
        {
            "session_id": str(s.id),
            "date": s.session_date,
            "is_active": s.is_active
        }
        for s in sessions
    ]

    roster_data = [
        {
            "student_id": str(e.student.id),
            "name": e.student.name,
        }
        for e in enrollments
    ]

    records_data = [
        {
            "session_id": str(r.session_id),
            "student_id": str(r.student_id),
            "status": r.status,
            "timestamp": r.timestamp
        }
        for r in records
    ]

    return Response({
        "classroom_id": str(classroom.id),
        "classroom_name": classroom.name,
        "sessions": sessions_data,
        "roster": roster_data,
        "records": records_data
    }, status=status.HTTP_200_OK)


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def update_attendance_status(request):
    user = request.user
    
    # 1. Extract the data from the React Native payload
    session_id = request.data.get('session_id')
    student_id = request.data.get('student_id')
    expected_current_status = request.data.get('current_status')
    new_status = request.data.get('new_status')
    
    # 2. Basic Validation: Ensure all fields were sent
    if not all([session_id, student_id, expected_current_status, new_status]):
        return Response(
            {"error": "session_id, student_id, current_status, and new_status are all required."},
            status=status.HTTP_400_BAD_REQUEST
        )
        
    # Optional: Validate the new_status is actually a legal choice
    valid_statuses = ['PRESENT', 'ABSENT', 'EXCUSED']
    if new_status not in valid_statuses:
        return Response(
            {"error": f"Invalid status. Must be one of {valid_statuses}"}, 
            status=status.HTTP_400_BAD_REQUEST
        )

    # 3. Fetch the exact attendance record
    record = get_object_or_404(AttendanceRecord, session_id=session_id, student_id=student_id)
    
    # 4. Strict Security Check: Is the user modifying this the actual teacher?
    if record.session.classroom.teacher != user:
        return Response(
            {"error": "Unauthorized. Only the teacher can manually override attendance."},
            status=status.HTTP_403_FORBIDDEN
        )
        
    # 5. The State Match Check (Optimistic Concurrency)
    if record.status != expected_current_status:
        # 409 Conflict is the standard HTTP code for "the state of the data doesn't match"
        return Response(
            {"error": f"Update failed. The database shows the student is currently '{record.status}', not '{expected_current_status}'."},
            status=status.HTTP_409_CONFLICT 
        )
        
    # 6. Perform the update!
    record.status = new_status
    # CRITICAL: Since a human is bypassing the BLE/Face scanner, we flag this as a manual override
    record.verified_via = 'MANUAL_OVERRIDE' 
    record.save()
    
    return Response({
        "message": "Attendance successfully updated."
    }, status=status.HTTP_200_OK)