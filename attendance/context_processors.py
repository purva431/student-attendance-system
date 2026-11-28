def user_roles(request):
    """Expose role helpers to all templates: can_edit, is_admin, user_role."""
    user = request.user
    if not user.is_authenticated:
        return {'can_edit': False, 'is_admin': False, 'user_role': ''}
    is_admin = user.is_superuser
    is_teacher = hasattr(user, 'teacher_profile') and user.teacher_profile.is_active
    return {
        'can_edit': is_admin or is_teacher,
        'is_admin': is_admin,
        'is_teacher': is_teacher,
        'user_role': 'Admin' if is_admin else ('Teacher' if is_teacher else 'Student'),
    }
