from django.conf import settings
from django.db import models


class Profile(models.Model):
    """Peran dan status persetujuan setiap pengguna."""

    ROLE_SUPERADMIN = 'superadmin'
    ROLE_USER = 'user'
    ROLE_PIMPINAN = 'pimpinan'
    ROLE_CHOICES = [
        (ROLE_SUPERADMIN, 'Super Admin'),
        (ROLE_USER, 'User'),
        (ROLE_PIMPINAN, 'Operator Pimpinan'),
    ]

    STATUS_PENDING = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Menunggu persetujuan'),
        (STATUS_APPROVED, 'Disetujui'),
        (STATUS_REJECTED, 'Ditolak / nonaktif'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    nama_lengkap = models.CharField(max_length=150, blank=True)
    instansi = models.CharField('satuan kerja / jabatan', max_length=150, blank=True)
    alasan = models.TextField('alasan meminta akses', blank=True)
    role = models.CharField(max_length=12, choices=ROLE_CHOICES, default=ROLE_USER)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING)
    dibuat = models.DateTimeField(auto_now_add=True)
    diputuskan_pada = models.DateTimeField(null=True, blank=True)
    diputuskan_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='keputusan_akses',
    )
    catatan = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['-dibuat']

    def __str__(self):
        return f'{self.user} ({self.get_role_display()}, {self.get_status_display()})'

    @property
    def nama_tampil(self):
        return self.nama_lengkap or self.user.get_username()
