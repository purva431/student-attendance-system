from django.contrib import admin
from .models import Student, Subject, Teacher, Attendance, StudentAttendanceSummary, TimetableEntry


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('name', 'roll_number', 'class_name', 'section', 'gender', 'email', 'user')
    search_fields = ('name', 'roll_number')
    list_filter = ('class_name', 'section', 'gender')


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'teacher', 'credits')
    search_fields = ('name', 'code')


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('student', 'subject', 'date', 'status', 'marked_by')
    list_filter = ('status', 'date', 'subject')
    search_fields = ('student__name', 'student__roll_number')
    date_hierarchy = 'date'


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'user', 'email', 'is_active')
    search_fields = ('full_name', 'user__username', 'email')
    filter_horizontal = ('subjects',)


@admin.register(StudentAttendanceSummary)
class StudentAttendanceSummaryAdmin(admin.ModelAdmin):
    list_display = ('student', 'total_classes', 'present_count', 'absent_count', 'percentage')


@admin.register(TimetableEntry)
class TimetableEntryAdmin(admin.ModelAdmin):
    list_display = ('subject', 'class_name', 'day', 'start_time', 'end_time', 'teacher', 'room')
    list_filter = ('day', 'class_name')
    search_fields = ('subject__name', 'class_name', 'room')
