"""Matriks hak akses: satu-satunya tempat yang menentukan siapa boleh apa."""

from .models import Profile

# kemampuan -> peran yang diizinkan
CAPABILITIES = {
    'slicer': {Profile.ROLE_SUPERADMIN, Profile.ROLE_USER, Profile.ROLE_PIMPINAN},
    'upload': {Profile.ROLE_SUPERADMIN, Profile.ROLE_USER},
    'edit': {Profile.ROLE_SUPERADMIN, Profile.ROLE_USER},
    'delete': {Profile.ROLE_SUPERADMIN, Profile.ROLE_USER},
    'download': {Profile.ROLE_SUPERADMIN, Profile.ROLE_USER, Profile.ROLE_PIMPINAN},
    'kelola_pengguna': {Profile.ROLE_SUPERADMIN},
}


def get_profile(user):
    """Ambil profil; buat otomatis bila belum ada (mis. akun dari createsuperuser).

    Superuser Django otomatis menjadi Super Admin. Akun lain tanpa profil
    mendapat hak paling kecil (Operator Pimpinan) supaya aman.
    """
    try:
        return user.profile
    except Profile.DoesNotExist:
        pass

    if user.is_superuser:
        role = Profile.ROLE_SUPERADMIN
    else:
        role = Profile.ROLE_PIMPINAN

    profile, _ = Profile.objects.get_or_create(
        user=user,
        defaults={
            'role': role,
            'status': Profile.STATUS_APPROVED,
            'nama_lengkap': user.get_full_name(),
        },
    )
    user.profile = profile
    return profile


def role_of(user):
    if not user.is_authenticated:
        return None
    if user.is_superuser:
        return Profile.ROLE_SUPERADMIN
    return get_profile(user).role


def is_approved(user):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return get_profile(user).status == Profile.STATUS_APPROVED


def has_cap(user, capability):
    if not is_approved(user):
        return False
    return role_of(user) in CAPABILITIES.get(capability, set())
