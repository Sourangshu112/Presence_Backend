from rest_framework.decorators import api_view, permission_classes, parser_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from django.utils import timezone

# Cross-app imports
from classrooms.models import Classroom, Enrollment
from .models import AttendanceSession, AttendanceRecord

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def teacher_attendance_overview(request, class_id):
    classroom = get_object_or_404(Classroom, id=class_id)
    if classroom.teacher != request.user:
        return Response(
            {"error": "Unauthorized. Only the teacher can view the master attendance record."},
            status=status.HTTP_403_FORBIDDEN
        )

    sessions = AttendanceSession.objects.filter(classroom=classroom).order_by('session_date')
    enrollments = Enrollment.objects.filter(classroom=classroom).select_related('student')
    records = AttendanceRecord.objects.filter(session__in=sessions)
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


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_session(request, class_id):
    user = request.user
    
    # 1. Verify the classroom and the teacher
    classroom = get_object_or_404(Classroom, id=class_id)
    
    if classroom.teacher != user:
        return Response(
            {"error": "Unauthorized. Only the teacher can start an attendance session."},
            status=status.HTTP_403_FORBIDDEN
        )

    # 2. Get the BLE token from the React Native app
    ble_token = request.data.get('ble_token')

    if not ble_token:
        return Response(
            {"error": "A ble_token is required to start the session."},
            status=status.HTTP_400_BAD_REQUEST
        )

    # 3. PRO-TIP: Auto-close any lingering active sessions for this class
    AttendanceSession.objects.filter(classroom=classroom, is_active=True).update(is_active=False)

    # 4. Create the new session
    new_session = AttendanceSession.objects.create(
        classroom=classroom,
        ble_token=ble_token,
        is_active=True
    )

    # 5. Return the newly created session ID
    return Response({
        "message": "success",
        "session": {
            "session_id": str(new_session.id),
            "ble_token": new_session.ble_token,
            "is_active": new_session.is_active,
            "session_date": new_session.session_date
        }
    }, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def stop_session(request, class_id, session_id):
    user = request.user
    
    # 1. Verify the classroom and the teacher
    classroom = get_object_or_404(Classroom, id=class_id)
    
    if classroom.teacher != user:
        return Response(
            {"error": "Unauthorized. Only the teacher can stop this session."},
            status=status.HTTP_403_FORBIDDEN
        )

    # 2. Fetch the specific session, ensuring it actually belongs to this exact class
    session = get_object_or_404(AttendanceSession, id=session_id, classroom=classroom)

    # 3. Idempotency Check: Is it already closed?
    if not session.is_active:
        return Response({
            "message": "This session is already closed.",
            "session_id": str(session.id),
            "is_active": False
        }, status=status.HTTP_200_OK)

    # 4. Close the session
    session.is_active = False
    session.save()
    recorded_student_ids = AttendanceRecord.objects.filter(session=session
).values_list('student_id', flat=True)

    missing_enrollments = Enrollment.objects.filter(classroom=classroom).exclude(student_id__in=recorded_student_ids)

    absent_records_to_create = []
    for enrollment in missing_enrollments:
        absent_records_to_create.append(
            AttendanceRecord(
                session=session,
                student=enrollment.student,
                status='ABSENT',
                verified_via='MANUAL_OVERRIDE' 
            )
        )

    if absent_records_to_create:
        AttendanceRecord.objects.bulk_create(absent_records_to_create)


    # 5. Return success
    return Response({
        "message": "success",
        "session_id": str(session.id),
        "is_active": False
    }, status=status.HTTP_200_OK)



@api_view(['GET'])
@permission_classes([IsAuthenticated])
def live_attendance_updates(request, class_id, session_id):
    user = request.user
    
    # 1. Verify the classroom and the teacher
    classroom = get_object_or_404(Classroom, id=class_id)
    
    if classroom.teacher != user:
        return Response(
            {"error": "Unauthorized. Only the teacher can view the live feed."},
            status=status.HTTP_403_FORBIDDEN
        )

    # 2. Verify the session actually belongs to this class
    session = get_object_or_404(AttendanceSession, id=session_id, classroom=classroom)

    if session.is_active:
        session.last_heartbeat = timezone.now()
        session.save(update_fields=['last_heartbeat'])

    # 3. Fetch ONLY the students who have been successfully marked
    present_records = AttendanceRecord.objects.filter(
        session=session,
        status='PRESENT'
    ).select_related('student').order_by('-timestamp')

    # 4. Format into a lightweight, flat array
    present_students = [str(record.student.id) for record in present_records]

    # 5. Return the payload
    # We also return 'is_active' so the frontend knows if the session was auto-closed
    return Response({
        "session_id": str(session.id),
        "present_students": present_students
    }, status=status.HTTP_200_OK)



from django.contrib.auth import get_user_model
User = get_user_model()

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def upsert_attendance(request):
    user = request.user
    
    # 1. Extract data from the React Native payload
    class_id = request.data.get('class_id')
    session_id = request.data.get('session_id')
    student_id = request.data.get('student_id')
    new_status = request.data.get('status')
    
    # 2. Validation
    if not all([class_id ,session_id, student_id, new_status]):
        return Response(
            {"error": "session_id, student_id, and status are all required."},
            status=status.HTTP_400_BAD_REQUEST
        )
    

    classroom = get_object_or_404(Classroom, id=class_id)
    if classroom.teacher != user:
        return Response(
            {"error": "Unauthorized. Only the teacher can view the live feed."},
            status=status.HTTP_403_FORBIDDEN
        )

    # 2. Verify the session actually belongs to this class
    session = get_object_or_404(AttendanceSession, id=session_id, classroom=classroom)
        
    valid_statuses = ['PRESENT', 'ABSENT', 'EXCUSED']
    if new_status not in valid_statuses:
        return Response(
            {"error": f"Invalid status. Must be one of {valid_statuses}"}, 
            status=status.HTTP_400_BAD_REQUEST
        )

    # 3. Fetch the session to verify permissions
    session = get_object_or_404(AttendanceSession, id=session_id)
    
    # 4. Security Check: Only the teacher can manually override/create records arbitrarily
    if session.classroom.teacher != user:
        return Response(
            {"error": "Unauthorized. Only the teacher can modify attendance records."},
            status=status.HTTP_403_FORBIDDEN
        )
        
    # 5. Ensure the student actually exists and is a student
    student = get_object_or_404(User, id=student_id, role='STUDENT')

    # 6. The Magic Django Method: update_or_create
    record, created = AttendanceRecord.objects.update_or_create(
        session=session,
        student=student,
        defaults={
            'status': new_status,
            'verified_via': 'MANUAL_OVERRIDE' # Flagged as a teacher's manual action
        }
    )
    
    # 7. Return the response, letting the frontend know if it was newly created or just updated
    return Response({
        "message": "Record created." if created else "Record updated.",
        "action": "CREATED" if created else "UPDATED",
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_attendance_report(request, class_id):
    student = request.user
    
    # 1. Fetch the classroom
    classroom = get_object_or_404(Classroom, id=class_id)

    is_enrolled = Enrollment.objects.filter(classroom=classroom, student=student).exists()
    
    if not is_enrolled:
        return Response(
            {"error": "Unauthorized. You are not enrolled in this class."},
            status=status.HTTP_403_FORBIDDEN
        )
    
    # 2. Fetch sessions and records
    sessions = AttendanceSession.objects.filter(classroom=classroom).order_by('-session_date')
    records = AttendanceRecord.objects.filter(session__in=sessions, student=student)

    # 3. Create a simple map of { session_id: status } for instant lookup
    record_map = {record.session_id: record.status for record in records}

    attendance_record = []

    for session in sessions:
        status_val = record_map.get(session.id)
        
        if not status_val:
            status_val = "PENDING" if session.is_active else "ABSENT"

        attendance_record.append({
            "session_id": str(session.id),
            "date": session.session_date,
            "status": status_val
        })

    # 5. Return the clean, simple list
    return Response({
        "record": attendance_record
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def check_active_session(request, class_id):
    user = request.user
    
    # 1. Fetch the classroom
    classroom = get_object_or_404(Classroom, id=class_id)

    # 2. Security Check: Are they the teacher or an enrolled student?
    is_teacher = (classroom.teacher == user)
    is_enrolled = Enrollment.objects.filter(classroom=classroom, student=user).exists()

    if not (is_teacher or is_enrolled):
        return Response(
            {"error": "Unauthorized. You must be a member of this class to view its status."},
            status=status.HTTP_403_FORBIDDEN
        )

    # 3. Look for any session that is currently active for this specific class
    active_session = AttendanceSession.objects.filter(
        classroom=classroom, 
        is_active=True
    ).first()

    # 4. Return the state
    if active_session:
        has_marked_attendance = False
        attendance_status = None

        # Step 4a: If it's a student, check if they already submitted attendance
        if not is_teacher:
            # Look for an existing record for this exact session and student
            student_record = AttendanceRecord.objects.filter(
                session=active_session, 
                student=user
            ).first()

            if student_record:
                has_marked_attendance = True
                attendance_status = student_record.status # e.g., 'PRESENT'

        return Response({
            "is_active": True,
            "session_id": str(active_session.id),
            "session_date": active_session.session_date,
            "marked_attendance": has_marked_attendance,
            "attendance_status": attendance_status
        }, status=status.HTTP_200_OK)
        
    else:
        # No active session found
        return Response({
            "is_active": False,
            "session_id": None,
            "marked_attendance": False,
            "attendance_status": None
        }, status=status.HTTP_200_OK)
    


from utils.face_processing import verify_face


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def verify_and_mark_attendance(request):
    # Infer student identity directly from the decoded secure JWT token
    student = request.user
    
    # 1. Extract data from the multipart form body
    session_id = request.data.get('session_id')
    token = request.data.get('token')
    face_image = request.FILES.get('face_image') # Files are stored in request.FILES

    # Basic presence validation
    if not all([session_id, token, face_image]):
        return Response(
            {"error": "session_id, token, and faceImage are all required form fields."},
            status=status.HTTP_400_BAD_REQUEST
        )

    # 2. Lookup the attendance session
    try:
        session = AttendanceSession.objects.get(id=session_id)
    except (AttendanceSession.DoesNotExist, ValueError):
        return Response(
            {"error": "Invalid Session"},
            status=status.HTTP_400_BAD_REQUEST
        )

    # 3. Validate active status and BLE token authenticity matching
    if not session.is_active:
        return Response(
            {
                "message": "Inactive session",
                "status": "failed",
            },
            status=status.HTTP_200_OK
        )
    if session.ble_token != token:
        return Response(
            {
                'message':'Incorrect token',
                "status": "failed",
            },
            status=status.HTTP_200_OK
        )

    # 4. Pull the student's registered face embedding matrix from the database
    # (Assumes your custom User model has an attribute containing the baseline face matrix)
    registered_embeddings = getattr(student, 'face_embedding', None)

    # 5. Execute biometric verification check
    is_face_valid = verify_face(face_image, registered_embeddings)

    if not is_face_valid:
        return Response(
            {
                "message": "Face is not matching properly... pls try again",
                "status": "failed",
            },
            status=status.HTTP_200_OK
        )

    # 6. Execution point: Both proximity (BLE) and identity (Face) match perfectly
    # Use update_or_create to smoothly overwrite any existing 'ABSENT' placeholders or duplicate attempts
    AttendanceRecord.objects.update_or_create(
        session=session,
        student=student,
        defaults={
            'status': 'PRESENT',
            'verified_via': 'BLE_AND_FACE'
        }
    )

    return Response({
        "message": "Successfully marked Present",
        "status" : "success"
    }, status=status.HTTP_200_OK)