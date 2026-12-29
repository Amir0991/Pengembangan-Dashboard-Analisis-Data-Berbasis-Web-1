from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm
from django.core.exceptions import ValidationError

from .models import Profile
from .permissions import get_profile

User = get_user_model()


def _beri_kelas(form):
    for field in form.fields.values():
        widget = field.widget
        if isinstance(widget, forms.Select):
            widget.attrs.setdefault('class', 'input')
        else:
            widget.attrs.setdefault('class', 'input')


class MasukForm(AuthenticationForm):
    error_messages = {
        'invalid_login': 'Nama pengguna atau kata sandi salah.',
        'inactive': 'Akun ini tidak aktif.',
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Nama pengguna'
        self.fields['username'].widget.attrs.update({
            'placeholder': 'Nama pengguna', 'autofocus': True, 'autocomplete': 'username',
        })
        self.fields['password'].label = 'Kata sandi'
        self.fields['password'].widget.attrs.update({
            'placeholder': 'Kata sandi', 'autocomplete': 'current-password',
        })
        _beri_kelas(self)

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)

        if user.is_superuser:
            return

        profile = get_profile(user)

        if profile.status == Profile.STATUS_PENDING:
            raise ValidationError(
                'Permintaan akses Anda masih menunggu persetujuan Super Admin.',
                code='pending',
            )

        if profile.status == Profile.STATUS_REJECTED:
            raise ValidationError(
                'Permintaan akses ditolak atau akun dinonaktifkan. Hubungi Super Admin.',
                code='rejected',
            )


class DaftarForm(UserCreationForm):
    """Permintaan akses: akun dibuat berstatus 'menunggu' sampai Super Admin setuju."""

    nama_lengkap = forms.CharField(label='Nama lengkap', max_length=150)
    email = forms.EmailField(label='Email')
    instansi = forms.CharField(label='Satuan kerja / jabatan', max_length=150)
    alasan = forms.CharField(
        label='Alasan meminta akses',
        widget=forms.Textarea(attrs={'rows': 3}),
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email')

    field_order = [
        'nama_lengkap', 'username', 'email', 'instansi',
        'alasan', 'password1', 'password2',
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Nama pengguna'
        self.fields['username'].help_text = 'Huruf, angka, dan @/./+/-/_ saja.'
        self.fields['password1'].label = 'Kata sandi'
        self.fields['password2'].label = 'Ulangi kata sandi'
        self.fields['password2'].help_text = ''
        _beri_kelas(self)

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['nama_lengkap'][:150]
        user.save()

        Profile.objects.create(
            user=user,
            nama_lengkap=self.cleaned_data['nama_lengkap'],
            instansi=self.cleaned_data['instansi'],
            alasan=self.cleaned_data['alasan'],
            role=Profile.ROLE_USER,
            status=Profile.STATUS_PENDING,
        )
        return user


class PenggunaBaruForm(UserCreationForm):
    """Dipakai Super Admin untuk membuat akun langsung (mis. Operator Pimpinan)."""

    nama_lengkap = forms.CharField(label='Nama lengkap', max_length=150)
    email = forms.EmailField(label='Email', required=False)
    instansi = forms.CharField(label='Satuan kerja / jabatan', max_length=150, required=False)
    role = forms.ChoiceField(
        label='Peran',
        choices=[
            (Profile.ROLE_PIMPINAN, 'Operator Pimpinan (slicer dan unduh)'),
            (Profile.ROLE_USER, 'User (slicer, upload, edit, hapus, unduh)'),
            (Profile.ROLE_SUPERADMIN, 'Super Admin (semua fungsi)'),
        ],
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email')

    field_order = ['nama_lengkap', 'username', 'email', 'instansi', 'role', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Nama pengguna'
        self.fields['username'].help_text = ''
        self.fields['password1'].label = 'Kata sandi'
        self.fields['password2'].label = 'Ulangi kata sandi'
        self.fields['password2'].help_text = ''
        _beri_kelas(self)

    def save(self, commit=True, dibuat_oleh=None):
        from django.utils import timezone

        user = super().save(commit=False)
        user.email = self.cleaned_data.get('email', '')
        user.first_name = self.cleaned_data['nama_lengkap'][:150]
        user.save()

        Profile.objects.create(
            user=user,
            nama_lengkap=self.cleaned_data['nama_lengkap'],
            instansi=self.cleaned_data.get('instansi', ''),
            role=self.cleaned_data['role'],
            status=Profile.STATUS_APPROVED,
            diputuskan_pada=timezone.now(),
            diputuskan_oleh=dibuat_oleh,
            catatan='Dibuat langsung oleh Super Admin',
        )
        return user


class GantiPasswordForm(PasswordChangeForm):
    """Ganti kata sandi sendiri: kata sandi lama wajib benar, kata sandi baru
    mengikuti aturan AUTH_PASSWORD_VALIDATORS di settings.py."""

    error_messages = {
        **PasswordChangeForm.error_messages,
        'password_incorrect': 'Kata sandi lama salah.',
        'password_mismatch': 'Kedua isian kata sandi baru tidak sama.',
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['old_password'].label = 'Kata sandi lama'
        self.fields['new_password1'].label = 'Kata sandi baru'
        self.fields['new_password2'].label = 'Ulangi kata sandi baru'
        self.fields['old_password'].widget.attrs.update({
            'autocomplete': 'current-password', 'autofocus': True,
        })
        self.fields['new_password1'].widget.attrs['autocomplete'] = 'new-password'
        self.fields['new_password2'].widget.attrs['autocomplete'] = 'new-password'
        self.fields['new_password2'].help_text = ''
        _beri_kelas(self)

    def clean_new_password1(self):
        baru = self.cleaned_data.get('new_password1')
        lama = self.cleaned_data.get('old_password')

        if baru and lama and baru == lama:
            raise ValidationError(
                'Kata sandi baru tidak boleh sama dengan kata sandi lama.',
                code='sama_dengan_lama',
            )

        return baru
