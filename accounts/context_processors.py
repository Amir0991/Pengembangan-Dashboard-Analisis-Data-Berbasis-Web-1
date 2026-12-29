from .models import Profile
from .permissions import get_profile, has_cap, role_of


def akses(request):
    """Variabel hak akses untuk semua template (menu, tombol, notifikasi)."""

    user = getattr(request, 'user', None)

    if user is None or not user.is_authenticated:
        return {}

    profile = get_profile(user)
    role = role_of(user)

    konteks = {
        'profile': profile,
        'role': role,
        'role_label': dict(Profile.ROLE_CHOICES).get(role, role),
        'can_upload': has_cap(user, 'upload'),
        'can_edit': has_cap(user, 'edit'),
        'can_delete': has_cap(user, 'delete'),
        'can_download': has_cap(user, 'download'),
        'is_superadmin': has_cap(user, 'kelola_pengguna'),
    }

    if konteks['is_superadmin']:
        menunggu = Profile.objects.filter(
            status=Profile.STATUS_PENDING
        ).select_related('user').order_by('-dibuat')
        konteks['pending_count'] = menunggu.count()
        konteks['pending_latest'] = list(menunggu[:5])

    return konteks
