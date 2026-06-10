from classrooms.models import Enrollment
from attendance.models import AttendanceRecord


def safely_close_session(session):
    """Closes the session and automatically marks all missing students as ABSENT."""
    if not session.is_active:
        return

    # 1. Close it
    session.is_active = False
    session.save()

    # 2. Find everyone who already has a record
    recorded_student_ids = AttendanceRecord.objects.filter(
        session=session
    ).values_list('student_id', flat=True)

    # 3. Find the missing enrollments
    missing_enrollments = Enrollment.objects.filter(
        classroom=session.classroom
    ).exclude(
        student_id__in=recorded_student_ids
    )

    # 4. Bulk create ABSENT records
    absent_records_to_create = [
        AttendanceRecord(
            session=session,
            student=enrollment.student,
            status='ABSENT',
            verified_via='MANUAL_OVERRIDE' # Or 'SYSTEM_AUTO' if you add that choice
        )
        for enrollment in missing_enrollments
    ]

    if absent_records_to_create:
        AttendanceRecord.objects.bulk_create(absent_records_to_create)
        
    return len(absent_records_to_create)