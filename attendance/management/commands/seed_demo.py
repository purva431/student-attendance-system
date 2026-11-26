from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from attendance.models import Student, Subject, Teacher


class Command(BaseCommand):
    help = "Seed demo superadmin, teacher, subjects, and students"

    def handle(self, *args, **kwargs):
        # 1. Superadmin
        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "admin@example.com", "admin123")

        # 2. Teacher User + Teacher Profile
        teacher_user, created = User.objects.get_or_create(
            username="teacher1",
            defaults={"email": "teacher1@example.com", "first_name": "Priya", "last_name": "Sharma"}
        )
        if created:
            teacher_user.set_password("teacher123")
            teacher_user.save()

        teacher_profile, _ = Teacher.objects.get_or_create(
            user=teacher_user,
            defaults={"full_name": "Prof. Priya Sharma", "email": "teacher1@example.com", "is_active": True}
        )

        # 3. 4 Subjects assigned to Teacher
        subjects_data = [
            ("Computer Networks", "CN301"),
            ("Database Management Systems", "DBMS302"),
            ("Operating Systems", "OS303"),
            ("Web Development", "WD304"),
        ]
        created_subjects = []
        for name, code in subjects_data:
            subj, _ = Subject.objects.get_or_create(
                code=code,
                defaults={"name": name, "teacher": teacher_user, "credits": 4}
            )
            created_subjects.append(subj)
        teacher_profile.subjects.set(created_subjects)

        # 4. 5 Students with login accounts
        students_data = [
            ("student1", "Aarav Patel", "101", "M"),
            ("student2", "Ananya Deshmukh", "102", "F"),
            ("student3", "Rohan Kulkarni", "103", "M"),
            ("student4", "Sneha Joshi", "104", "F"),
            ("student5", "Vikram Nair", "105", "M"),
        ]
        for uname, full_name, roll, gender in students_data:
            s_user, s_created = User.objects.get_or_create(
                username=uname,
                defaults={"email": f"{uname}@example.com"}
            )
            if s_created:
                s_user.set_password("student123")
                s_user.save()

            Student.objects.get_or_create(
                roll_number=roll,
                defaults={
                    "name": full_name,
                    "class_name": "TY-A",
                    "section": "A",
                    "gender": gender,
                    "email": f"{uname}@example.com",
                    "user": s_user,
                }
            )

        self.stdout.write(self.style.SUCCESS("Demo data seeded successfully."))