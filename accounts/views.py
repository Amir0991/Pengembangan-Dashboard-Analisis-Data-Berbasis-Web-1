from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_not_required
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST

from .decorators import izin_required
from .forms import DaftarForm, GantiPasswordForm, MasukForm, PenggunaBaruForm
from .models import Profile
from .permissions import get_profile

User = get_user_model()


# ============================================================
# MASUK / KELUAR / DAFTAR
# ============================================================

@login_not_required
def masuk(request):

    if request.user.is_authenticated:
        return redirect('home')

    form = MasukForm(request, data=request.POST or None)

    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())

        tujuan = request.POST.get('next') or request.GET.get('next') or ''

        if tujuan and url_has_allowed_host_and_scheme(
            tujuan, allowed_hosts={request.get_host()}
        ):
            return redirect(tujuan)

        return redirect('home')

    return render(request, 'accounts/login.html', {
        'form': form,
        'next': request.GET.get('next', ''),
    })


@require_POST
def keluar(request):
    logout(request)
    messages.success(request, 'Anda sudah keluar.')
    return redirect('login')


@login_not_required
def daftar(request):

    if request.user.is_authenticated:
        return redirect('home')

    form = DaftarForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request,
            'Permintaan akses terkirim. Anda bisa masuk setelah Super Admin menyetujui.',
        )
        return redirect('login')

    return render(request, 'accounts/daftar.html', {'form': form})


def ganti_password(request):
    """Semua peran yang sudah masuk boleh mengganti kata sandinya sendiri."""

    form = GantiPasswordForm(request.user, request.POST or None)

    if request.method == 'POST' and form.is_valid():
        user = form.save()

        # Tetap masuk di sesi ini; sesi lain milik akun yang sama otomatis berakhir.
        update_session_auth_hash(request, user)

        messages.success(request, 'Kata sandi berhasil diganti.')
        return redirect('ganti_password')

    return render(request, 'accounts/ganti_password.html', {'form': form})


# ============================================================
# PERSETUJUAN AKSES (SUPER ADMIN)
# ============================================================

@izin_required('kelola_pengguna')
def persetujuan(request):

    menunggu = Profile.objects.filter(
        status=Profile.STATUS_PENDING
    ).select_related('user').order_by('dibuat')

    riwayat = Profile.objects.exclude(
        status=Profile.STATUS_PENDING
    ).exclude(
        diputuskan_pada__isnull=True
    ).select_related('user', 'diputuskan_oleh').order_by('-diputuskan_pada')[:15]

    return render(request, 'accounts/persetujuan.html', {
        'menunggu': menunggu,
        'riwayat': riwayat,
        'role_pilihan': [
            (Profile.ROLE_USER, 'User (slicer, upload, edit, hapus, unduh)'),
            (Profile.ROLE_PIMPINAN, 'Operator Pimpinan (slicer dan unduh)'),
        ],
    })


@izin_required('kelola_pengguna')
@require_POST
def setujui(request, pk):

    profile = get_object_or_404(Profile, pk=pk, status=Profile.STATUS_PENDING)
    role = request.POST.get('role', Profile.ROLE_USER)

    if role not in (Profile.ROLE_USER, Profile.ROLE_PIMPINAN):
        role = Profile.ROLE_USER

    profile.status = Profile.STATUS_APPROVED
    profile.role = role
    profile.diputuskan_pada = timezone.now()
    profile.diputuskan_oleh = request.user
    profile.catatan = request.POST.get('catatan', '')[:255]
    profile.save()

    messages.success(
        request,
        f'Akses {profile.nama_tampil} disetujui sebagai {profile.get_role_display()}.',
    )
    return redirect('persetujuan')


@izin_required('kelola_pengguna')
@require_POST
def tolak(request, pk):

    profile = get_object_or_404(Profile, pk=pk, status=Profile.STATUS_PENDING)

    profile.status = Profile.STATUS_REJECTED
    profile.diputuskan_pada = timezone.now()
    profile.diputuskan_oleh = request.user
    profile.catatan = request.POST.get('catatan', '')[:255]
    profile.save()

    messages.success(request, f'Permintaan akses {profile.nama_tampil} ditolak.')
    return redirect('persetujuan')


@require_GET
@izin_required('kelola_pengguna', ajax=True)
def notifikasi(request):
    """Dipakai lonceng notifikasi Super Admin (dicek berkala dari sidebar)."""

    menunggu = Profile.objects.filter(
        status=Profile.STATUS_PENDING
    ).select_related('user').order_by('-dibuat')

    return JsonResponse({
        'count': menunggu.count(),
        'items': [
            {
                'nama': p.nama_tampil,
                'username': p.user.get_username(),
                'instansi': p.instansi,
                'waktu': timezone.localtime(p.dibuat).strftime('%d-%m-%Y %H:%M'),
            }
            for p in menunggu[:5]
        ],
    })


# ============================================================
# KELOLA PENGGUNA (SUPER ADMIN)
# ============================================================

@izin_required('kelola_pengguna')
def pengguna(request):

    form = PenggunaBaruForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        user = form.save(dibuat_oleh=request.user)
        messages.success(request, f'Akun {user.get_username()} berhasil dibuat.')
        return redirect('pengguna')

    daftar_akun = Profile.objects.select_related('user').order_by('user__username')

    return render(request, 'accounts/pengguna.html', {
        'form': form,
        'daftar_akun': daftar_akun,
        'role_choices': Profile.ROLE_CHOICES,
        'status_choices': Profile.STATUS_CHOICES,
    })


def _jumlah_superadmin_aktif():
    return User.objects.filter(
        Q(is_superuser=True) |
        Q(profile__role=Profile.ROLE_SUPERADMIN, profile__status=Profile.STATUS_APPROVED)
    ).filter(is_active=True).distinct().count()


@izin_required('kelola_pengguna')
@require_POST
def ubah_pengguna(request, pk):

    profile = get_object_or_404(Profile.objects.select_related('user'), pk=pk)

    if profile.user_id == request.user.id:
        messages.error(request, 'Anda tidak bisa mengubah peran atau status akun sendiri.')
        return redirect('pengguna')

    role = request.POST.get('role')
    status = request.POST.get('status')

    if role in dict(Profile.ROLE_CHOICES):
        profile.role = role

    if status in dict(Profile.STATUS_CHOICES):
        profile.status = status
        profile.diputuskan_pada = timezone.now()
        profile.diputuskan_oleh = request.user

    profile.save()

    if profile.role != Profile.ROLE_SUPERADMIN and _jumlah_superadmin_aktif() == 0:
        messages.error(request, 'Minimal harus ada satu Super Admin aktif.')
        profile.role = Profile.ROLE_SUPERADMIN
        profile.status = Profile.STATUS_APPROVED
        profile.save()
        return redirect('pengguna')

    messages.success(request, f'Akun {profile.user.get_username()} diperbarui.')
    return redirect('pengguna')


@izin_required('kelola_pengguna')
@require_POST
def hapus_pengguna(request, pk):

    profile = get_object_or_404(Profile.objects.select_related('user'), pk=pk)

    if profile.user_id == request.user.id:
        messages.error(request, 'Anda tidak bisa menghapus akun sendiri.')
        return redirect('pengguna')

    nama = profile.user.get_username()
    profile.user.delete()

    messages.success(request, f'Akun {nama} dihapus.')
    return redirect('pengguna')
