from django.db import migrations
from django.contrib.auth import get_user_model


def create_superadmin(apps, schema_editor):
    """Ensure a superadmin account exists (fresh deploys start with an empty DB)."""
    User = get_user_model()
    if not User.objects.filter(is_superuser=True).exists():
        User.objects.create_superuser('superadmin', 'admin@example.com', 'Super@123')


def remove_superadmin(apps, schema_editor):
    User = get_user_model()
    User.objects.filter(username='superadmin', is_superuser=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
        ('attendance', '0004_student_user'),
    ]

    operations = [
        migrations.RunPython(create_superadmin, remove_superadmin),
    ]
