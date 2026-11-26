from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import datetime, timedelta
from attendance.models import TimetableEntry


class Command(BaseCommand):
    help = "Print lectures starting within the next N minutes (for scheduled alerts)."

    def add_arguments(self, parser):
        parser.add_argument('--minutes', type=int, default=10,
                            help='Look-ahead window in minutes (default: 10)')

    def handle(self, *args, **options):
        window = timedelta(minutes=options['minutes'])
        now = timezone.localtime().replace(tzinfo=None)
        entries = TimetableEntry.objects.filter(
            day=now.weekday()
        ).select_related('subject', 'teacher').order_by('start_time')

        found = False
        for e in entries:
            start_dt = datetime.combine(now.date(), e.start_time)
            delta = start_dt - now
            if timedelta(0) <= delta <= window:
                found = True
                mins = int(delta.total_seconds() // 60)
                teacher = (e.teacher.get_full_name() or e.teacher.username) if e.teacher else 'TBD'
                self.stdout.write(
                    f"NOTIFICATION: {e.subject.name} for class {e.class_name} "
                    f"starts at {e.start_time:%H:%M} (in {mins} min) "
                    f"- Room: {e.room or 'TBD'} - Teacher: {teacher}"
                )
        if not found:
            self.stdout.write("No lectures starting soon.")
