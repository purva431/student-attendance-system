from django import forms
from django.forms import inlineformset_factory
from django.contrib.auth.models import User
from django.core.validators import RegexValidator
from .models import Student, Subject, Teacher, Attendance, TimetableEntry


class StudentForm(forms.ModelForm):
    name = forms.CharField(
        min_length=1, max_length=30,
        validators=[RegexValidator(r'^[A-Za-z ]+$', 'Please enter only alphabets.')],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Full name',
                                      'pattern': '[A-Za-z ]{1,30}', 'maxlength': '30',
                                      'title': 'Only alphabets and spaces allowed (max 30 characters)'}),
    )
    roll_number = forms.CharField(
        min_length=1, max_length=7,
        validators=[RegexValidator(r'^\d{1,7}$', 'Please enter only numbers.')],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 101',
                                      'pattern': '[0-9]{1,7}', 'maxlength': '7',
                                      'inputmode': 'numeric',
                                      'title': 'Numbers only, up to 7 digits'}),
    )
    phone = forms.CharField(
        required=False, max_length=15,
        validators=[RegexValidator(r'^[0-9+\-()\s]*$', 'Please enter a valid phone number.')],
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )

    class Meta:
        model = Student
        fields = '__all__'
        widgets = {
            'class_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 10-A'}),
            'section': forms.TextInput(attrs={'class': 'form-control'}),
            'gender': forms.Select(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'user': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, for_admin=False, **kwargs):
        super().__init__(*args, **kwargs)
        if not for_admin:
            self.fields.pop('user', None)


class TimetableForm(forms.ModelForm):
    class Meta:
        model = TimetableEntry
        fields = ['subject', 'class_name', 'teacher', 'day', 'start_time', 'end_time', 'room']
        widgets = {
            'subject': forms.Select(attrs={'class': 'form-control'}),
            'class_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 10-A'}),
            'teacher': forms.Select(attrs={'class': 'form-control'}),
            'day': forms.Select(attrs={'class': 'form-control'}),
            'start_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'room': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Room 12'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['teacher'].queryset = User.objects.filter(teacher_profile__isnull=False)
        self.fields['teacher'].required = False
        self.fields['teacher'].empty_label = '— No teacher —'

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get('start_time')
        end = cleaned.get('end_time')
        if start and end and end <= start:
            self.add_error('end_time', 'End time must be after start time.')
        return cleaned


class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = '__all__'
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'code': forms.TextInput(attrs={'class': 'form-control'}),
            'teacher': forms.Select(attrs={'class': 'form-control'}),
            'credits': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
        }


class AttendanceForm(forms.ModelForm):
    class Meta:
        model = Attendance
        fields = ['date', 'subject', 'status', 'remarks']
        widgets = {
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'subject': forms.Select(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'remarks': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Optional'}),
        }


class BulkAttendanceForm(forms.Form):
    """Form used on the bulk-marking page: date + subject, then a checkbox per student."""
    date = forms.DateField(widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}))
    subject = forms.ModelChoiceField(queryset=Subject.objects.all(),
                                     widget=forms.Select(attrs={'class': 'form-control'}))
    class_name = forms.CharField(required=False,
                                  widget=forms.TextInput(attrs={'class': 'form-control',
                                                                'placeholder': 'Filter by class (e.g. 10-A)'}))


class TeacherForm(forms.ModelForm):
    username = forms.CharField(max_length=150,
                               widget=forms.TextInput(attrs={'class': 'form-control'}))
    password = forms.CharField(required=False, widget=forms.PasswordInput(attrs={'class': 'form-control'}),
                               help_text="Leave blank to keep current password (edit only).")
    password_confirm = forms.CharField(required=False,
                                       widget=forms.PasswordInput(attrs={'class': 'form-control'}))

    class Meta:
        model = Teacher
        fields = ['full_name', 'email', 'phone', 'subjects', 'is_active']
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'subjects': forms.SelectMultiple(attrs={'class': 'form-control', 'size': 6}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.user:
            self.fields['username'].initial = self.instance.user.username

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get('password')
        if password and password != cleaned.get('password_confirm'):
            self.add_error('password_confirm', 'Passwords do not match.')
        if not self.instance.pk and not password:
            self.add_error('password', 'Password is required for new teachers.')
        return cleaned

    def save(self, commit=True):
        teacher = super().save(commit=False)
        if not teacher.pk:
            user = User.objects.create_user(
                username=self.cleaned_data['username'],
                password=self.cleaned_data['password'],
            )
            teacher.user = user
        else:
            user = teacher.user
            user.username = self.cleaned_data['username']
            if self.cleaned_data.get('password'):
                user.set_password(self.cleaned_data['password'])
            user.save()
        if commit:
            teacher.save()
            self.save_m2m()
        return teacher
