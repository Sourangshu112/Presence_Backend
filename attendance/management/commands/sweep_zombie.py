from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from attendance.models import AttendanceSession
from utils.session_closing_helper import safely_close_session

class Command(BaseCommand):
    help = 'Sweeps the database every minute to close disconnected attendance sessions.'

    def handle(self, *args, **kwargs):
        # Find the exact cutoff time (e.g., 15 seconds ago)
        cutoff_time = timezone.now() - timedelta(seconds=15)
        
        # Query the database for ANY active session whose heartbeat is older than the cutoff
        zombie_sessions = AttendanceSession.objects.filter(
            is_active=True, 
            last_heartbeat__lt=cutoff_time
        )
        
        count = 0
        for session in zombie_sessions:
            # This is your utility function that marks missing students absent!
            safely_close_session(session) 
            count += 1
            
        if count > 0:
            self.stdout.write(self.style.SUCCESS(f'Successfully killed {count} zombie session(s).'))
        else:
            self.stdout.write('No zombie sessions found.')