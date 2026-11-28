from functools import wraps

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.contrib.auth import login as auth_login
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.utils import timezone
from datetime import date, timedelta, datetime

from .models import (Student, Subject, Teacher, Attendance, StudentAttendanceSummary,
                     TimetableEntry, DAY_CHOICES)
from .forms import (StudentForm, SubjectForm, AttendanceForm, BulkAttendanceForm,
                    TeacherForm, TimetableForm)


def superuser_required(view_func):
    decorator = user_passes_test(lambda u: u.is_superuser)
    return decorator(view_func)


def is_teacher(user):
    return hasattr(user, 'teacher_profile') and user.teacher_profile.is_active


def staff_required(view_func):
    """Only admins and teachers may use this view; students get 403."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not (request.user.is_superuser or is_teacher(request.user)):
            raise PermissionDenied
        return view_func(request, *args, **kwargs)
    return wrapper


# ---------- Auth ----------

class CustomLoginView(LoginView):
    template_name = 'attendance/login.html'


def forgot_password(request):
    """Simple password reset by username (no email backend configured)."""
    error = None
    username = ''
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        password_confirm = request.POST.get('password_confirm', '')
        user = User.objects.filter(username=username).first()
        if not user:
            error = 'No account found with that username.'
        elif len(password) < 8:
            error = 'Password must be at least 8 characters.'
        elif password != password_confirm:
            error = 'Passwords do not match.'
        else:
            user.set_password(password)
            user.save()
            messages.success(request, 'Password updated. Please log in.')
            return redirect('login')
    return render(request, 'attendance/forgot_password.html',
                  {'error': error, 'username': username})


def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            messages.success(request, f'Welcome, {user.username}! Your account was created.')
            return redirect('dashboard')
    else:
        form = UserCreationForm()
    return render(request, 'attendance/register.html', {'form': form})


# ---------- Home / Dashboard ----------

def home(request):
    """Landing page: welcome screen for guests, dashboard for logged-in users."""
    if request.user.is_authenticated:
        return redirect('dashboard')
    today = timezone.localdate()
    today_records = Attendance.objects.filter(date=today)
    today_total = today_records.count()
    today_present = today_records.filter(status__in=['P', 'L']).count()
    all_records = Attendance.objects.all()
    all_total = all_records.count()
    all_present = all_records.filter(status__in=['P', 'L']).count()
    return render(request, 'attendance/welcome.html', {
        'total_students': Student.objects.count(),
        'total_subjects': Subject.objects.count(),
        'today_pct': round((today_present / today_total) * 100, 1) if today_total else 0,
        'overall_pct': round((all_present / all_total) * 100, 1) if all_total else 0,
    })


@login_required
def dashboard(request):
    today = timezone.localdate()
    total_students = Student.objects.count()
    total_subjects = Subject.objects.count()
    today_records = Attendance.objects.filter(date=today)
    today_present = today_records.filter(status__in=['P', 'L']).count()
    today_total = today_records.count()
    today_pct = round((today_present / today_total) * 100, 1) if today_total else 0

    # Overall attendance percentage across all records
    all_records = Attendance.objects.all()
    all_total = all_records.count()
    all_present = all_records.filter(status__in=['P', 'L']).count()
    overall_pct = round((all_present / all_total) * 100, 1) if all_total else 0

    # Attendance trend: last 7 days
    trend = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        recs = Attendance.objects.filter(date=d)
        tot = recs.count()
        pres = recs.filter(status__in=['P', 'L']).count()
        trend.append({
            'date': d,
            'label': d.strftime('%a'),
            'pct': round((pres / tot) * 100, 1) if tot else None,
        })

    # Class-wise stats
    class_stats = (Student.objects.values('class_name')
                   .annotate(total=Count('id'))
                   .order_by('class_name'))

    context = {
        'total_students': total_students,
        'total_subjects': total_subjects,
        'today_present': today_present,
        'today_total': today_total,
        'today_pct': today_pct,
        'overall_pct': overall_pct,
        'all_total': all_total,
        'trend': trend,
        'class_stats': class_stats,
    }
    return render(request, 'attendance/dashboard.html', context)


# ---------- Students CRUD ----------

@staff_required
def student_list(request):
    students = Student.objects.all()
    q = request.GET.get('q', '')
    class_filter = request.GET.get('class_name', '')
    if q:
        students = students.filter(Q(name__icontains=q) | Q(roll_number__icontains=q))
    if class_filter:
        students = students.filter(class_name=class_filter)
    classes = Student.objects.values_list('class_name', flat=True).distinct().order_by('class_name')
    return render(request, 'attendance/student_list.html', {
        'students': students, 'q': q, 'class_filter': class_filter, 'classes': classes,
    })


@staff_required
def student_add(request):
    if request.method == 'POST':
        form = StudentForm(request.POST, for_admin=request.user.is_superuser)
        if form.is_valid():
            form.save()
            messages.success(request, 'Student added successfully.')
            return redirect('student_list')
    else:
        form = StudentForm(for_admin=request.user.is_superuser)
    return render(request, 'attendance/student_form.html', {'form': form, 'title': 'Add Student'})


@staff_required
def student_edit(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == 'POST':
        form = StudentForm(request.POST, instance=student, for_admin=request.user.is_superuser)
        if form.is_valid():
            form.save()
            messages.success(request, 'Student updated successfully.')
            return redirect('student_list')
    else:
        form = StudentForm(instance=student, for_admin=request.user.is_superuser)
    return render(request, 'attendance/student_form.html', {'form': form, 'title': f'Edit {student.name}', 'student': student})


@staff_required
def student_delete(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == 'POST':
        student.delete()
        messages.success(request, 'Student deleted.')
        return redirect('student_list')
    return render(request, 'attendance/student_confirm_delete.html', {'student': student})


# ---------- Subjects CRUD ----------

@login_required
def subject_list(request):
    subjects = Subject.objects.select_related('teacher').all()
    return render(request, 'attendance/subject_list.html', {'subjects': subjects})


@staff_required
def subject_add(request):
    if request.method == 'POST':
        form = SubjectForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Subject added successfully.')
            return redirect('subject_list')
    else:
        form = SubjectForm()
    return render(request, 'attendance/subject_form.html', {'form': form, 'title': 'Add Subject'})


@staff_required
def subject_edit(request, pk):
    subject = get_object_or_404(Subject, pk=pk)
    if request.method == 'POST':
        form = SubjectForm(request.POST, instance=subject)
        if form.is_valid():
            form.save()
            messages.success(request, 'Subject updated successfully.')
            return redirect('subject_list')
    else:
        form = SubjectForm(instance=subject)
    return render(request, 'attendance/subject_form.html', {'form': form, 'title': f'Edit {subject.name}', 'subject': subject})


@staff_required
def subject_delete(request, pk):
    subject = get_object_or_404(Subject, pk=pk)
    if request.method == 'POST':
        subject.delete()
        messages.success(request, 'Subject deleted.')
        return redirect('subject_list')
    return render(request, 'attendance/subject_confirm_delete.html', {'subject': subject})


# ---------- Attendance ----------

@staff_required
def mark_attendance(request):
    """Bulk-mark attendance for a date + subject."""
    form = BulkAttendanceForm(request.POST or None)
    rows = []

    if request.method == 'POST' and form.is_valid():
        d = form.cleaned_data['date']
        subject = form.cleaned_data['subject']
        class_name = form.cleaned_data.get('class_name')

        # Save attendance statuses submitted via checkboxes/selects
        statuses = request.POST.getlist('status')
        ids = request.POST.getlist('student_id')
        saved = 0
        for sid, st in zip(ids, statuses):
            Attendance.objects.update_or_create(
                student_id=sid, subject=subject, date=d,
                defaults={'status': st, 'marked_by': request.user}
            )
            saved += 1
        messages.success(request, f'Attendance saved for {saved} students.')
        return redirect('mark_attendance')

    # GET or invalid POST: load students for chosen date/subject if provided
    if form.is_bound and form.is_valid():
        d = form.cleaned_data['date']
        subject = form.cleaned_data['subject']
        class_name = form.cleaned_data.get('class_name')
    else:
        d = timezone.localdate()
        subject = Subject.objects.first()
        class_name = ''
        form.initial.update({'date': d, 'subject': subject, 'class_name': class_name})

    if subject:
        students = Student.objects.all().order_by('class_name', 'roll_number')
        if class_name:
            students = students.filter(class_name=class_name)
        existing = {
            r.student_id: r.status
            for r in Attendance.objects.filter(subject=subject, date=d, student__in=students)
        }
        rows = [{'student': s, 'status': existing.get(s.pk, 'P')} for s in students]

    return render(request, 'attendance/mark_attendance.html', {
        'form': form, 'rows': rows,
        'selected_date': d, 'selected_subject': subject,
        'status_choices': Attendance.STATUS_CHOICES,
    })


@staff_required
def attendance_list(request):
    records = Attendance.objects.select_related('student', 'subject', 'marked_by').all()
    date_filter = request.GET.get('date', '')
    subject_filter = request.GET.get('subject', '')
    class_filter = request.GET.get('class_name', '')
    if date_filter:
        records = records.filter(date=date_filter)
    if subject_filter:
        records = records.filter(subject_id=subject_filter)
    if class_filter:
        records = records.filter(student__class_name=class_filter)
    return render(request, 'attendance/attendance_list.html', {
        'records': records[:500],
        'subjects': Subject.objects.all(),
        'classes': Student.objects.values_list('class_name', flat=True).distinct().order_by('class_name'),
        'date_filter': date_filter, 'subject_filter': subject_filter, 'class_filter': class_filter,
    })


# ---------- Reports ----------

@staff_required
def report(request):
    students = Student.objects.all().order_by('class_name', 'roll_number')
    class_filter = request.GET.get('class_name', '')
    if class_filter:
        students = students.filter(class_name=class_filter)

    rows = []
    for s in students:
        recs = Attendance.objects.filter(student=s)
        total = recs.count()
        present = recs.filter(status__in=['P', 'L']).count()
        absent = recs.filter(status='A').count()
        pct = round((present / total) * 100, 1) if total else 0
        rows.append({'student': s, 'total': total, 'present': present,
                     'absent': absent, 'pct': pct})
    rows.sort(key=lambda r: r['pct'])

    classes = Student.objects.values_list('class_name', flat=True).distinct().order_by('class_name')
    return render(request, 'attendance/report.html', {
        'rows': rows, 'classes': classes, 'class_filter': class_filter,
    })


@login_required
def student_report(request, pk):
    student = get_object_or_404(Student, pk=pk)
    records = Attendance.objects.filter(student=student).select_related('subject').order_by('-date')
    total = records.count()
    present = records.filter(status__in=['P', 'L']).count()
    pct = round((present / total) * 100, 1) if total else 0
    # subject-wise breakdown
    subject_stats = {}
    for r in records:
        st = subject_stats.setdefault(r.subject.code, {'name': r.subject.name, 'total': 0, 'present': 0})
        st['total'] += 1
        if r.status in ('P', 'L'):
            st['present'] += 1
    for st in subject_stats.values():
        st['pct'] = round((st['present'] / st['total']) * 100, 1) if st['total'] else 0
    return render(request, 'attendance/student_report.html', {
        'student': student, 'records': records[:100], 'total': total,
        'present': present, 'pct': pct, 'subject_stats': subject_stats.values(),
    })


# ---------- Teachers (admin only) ----------

@superuser_required
def teacher_list(request):
    teachers = Teacher.objects.select_related('user').prefetch_related('subjects').all()
    return render(request, 'attendance/teacher_list.html', {'teachers': teachers})


@superuser_required
def teacher_add(request):
    if request.method == 'POST':
        form = TeacherForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Teacher account created.')
            return redirect('teacher_list')
    else:
        form = TeacherForm()
    return render(request, 'attendance/teacher_form.html', {'form': form, 'title': 'Add Teacher'})


@superuser_required
def teacher_edit(request, pk):
    teacher = get_object_or_404(Teacher, pk=pk)
    if request.method == 'POST':
        form = TeacherForm(request.POST, instance=teacher)
        if form.is_valid():
            form.save()
            messages.success(request, 'Teacher updated.')
            return redirect('teacher_list')
    else:
        form = TeacherForm(instance=teacher)
    return render(request, 'attendance/teacher_form.html', {'form': form, 'title': f'Edit {teacher.full_name}', 'teacher': teacher})


@superuser_required
def teacher_delete(request, pk):
    teacher = get_object_or_404(Teacher, pk=pk)
    if request.method == 'POST':
        teacher.user.delete()
        messages.success(request, 'Teacher account deleted.')
        return redirect('teacher_list')
    return render(request, 'attendance/teacher_confirm_delete.html', {'teacher': teacher})


@login_required
def export_csv(request):
    """Simple CSV export of all attendance records."""
    import csv
    from django.http import HttpResponse
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="attendance.csv"'
    writer = csv.writer(response)
    writer.writerow(['Roll No', 'Student', 'Class', 'Subject', 'Date', 'Status', 'Remarks'])
    for r in Attendance.objects.select_related('student', 'subject').order_by('date'):
        writer.writerow([r.student.roll_number, r.student.name, r.student.class_name,
                         r.subject.name, r.date, r.get_status_display(), r.remarks])
    return response


# ---------- Timetable ----------

def _visible_timetable(user):
    """Timetable entries a user is allowed to see, based on their role."""
    qs = TimetableEntry.objects.select_related('subject', 'teacher')
    if user.is_superuser:
        return qs
    if is_teacher(user):
        return qs.filter(Q(teacher=user) | Q(subject__teacher=user))
    student = getattr(user, 'student_profile', None)
    if student is not None:
        return qs.filter(class_name=student.class_name)
    return qs


@login_required
def timetable(request):
    class_filter = request.GET.get('class_name', '')
    can_add = request.user.is_superuser or is_teacher(request.user)

    if request.method == 'POST':
        if not can_add:
            raise PermissionDenied
        form = TimetableForm(request.POST)
        if form.is_valid():
            entry = form.save(commit=False)
            if not request.user.is_superuser and entry.teacher_id is None:
                entry.teacher = request.user
            entry.save()
            messages.success(request, 'Timetable entry added.')
            return redirect('timetable')
    else:
        form = TimetableForm()

    base_qs = _visible_timetable(request.user)
    classes = list(base_qs.values_list('class_name', flat=True).distinct().order_by('class_name'))

    entries = base_qs
    if class_filter:
        entries = entries.filter(class_name=class_filter)

    day_names = [name for _, name in DAY_CHOICES]
    days_list = [{'name': name, 'entries': [e for e in entries if e.day == i]}
                 for i, name in enumerate(day_names)]

    return render(request, 'attendance/timetable.html', {
        'form': form, 'days_list': days_list, 'classes': classes,
        'class_filter': class_filter, 'can_add': can_add,
    })


@login_required
def timetable_delete(request, pk):
    entry = get_object_or_404(TimetableEntry, pk=pk)
    if request.method == 'POST':
        user = request.user
        teacher_profile = getattr(user, 'teacher_profile', None)
        teaches_subject = (
            entry.subject.teacher_id == user.id
            or (teacher_profile is not None and entry.subject.teachers.filter(pk=teacher_profile.pk).exists())
        )
        if not (user.is_superuser or entry.teacher_id == user.id or teaches_subject):
            raise PermissionDenied
        entry.delete()
        messages.success(request, 'Timetable entry deleted.')
    return redirect('timetable')


# ---------- Lecture reminders ----------

@login_required
def notifications(request):
    """Shows lectures starting soon today — auto-refreshing reminder page."""
    now = timezone.localtime()
    today = now.date()
    now_naive = now.replace(tzinfo=None)

    entries = (_visible_timetable(request.user)
               .filter(day=today.weekday())
               .order_by('start_time'))

    starting_soon, upcoming = [], []
    for e in entries:
        start_dt = datetime.combine(today, e.start_time)
        end_dt = datetime.combine(today, e.end_time)
        if end_dt <= now_naive:
            continue  # already finished
        delta_min = (start_dt - now_naive).total_seconds() / 60
        if 0 <= delta_min <= 10:
            starting_soon.append({'entry': e, 'minutes': max(0, int(delta_min))})
        else:
            upcoming.append({'entry': e, 'mins': max(0, int(delta_min))})

    return render(request, 'attendance/notifications.html', {
        'starting_soon': starting_soon,
        'upcoming': upcoming,
        'now': now.strftime('%A, %d %B %Y — %H:%M'),
    })


# ---------- Profile ----------

@login_required
def profile(request):
    user = request.user
    student = getattr(user, 'student_profile', None)
    teacher_profile = getattr(user, 'teacher_profile', None)

    attendance_pct = None
    if student is not None:
        recs = Attendance.objects.filter(student=student)
        total = recs.count()
        present = recs.filter(status__in=['P', 'L']).count()
        attendance_pct = round((present / total) * 100, 1) if total else 0.0

    subjects_count = teacher_profile.subjects.count() if teacher_profile else 0
    today_entries = _visible_timetable(user).filter(day=timezone.localtime().weekday()).count()

    return render(request, 'attendance/profile.html', {
        'student': student,
        'teacher_profile': teacher_profile,
        'attendance_pct': attendance_pct,
        'subjects_count': subjects_count,
        'today_entries': today_entries,
        'user_role': ('Admin' if user.is_superuser
                      else ('Teacher' if teacher_profile else 'Student')),
    })
