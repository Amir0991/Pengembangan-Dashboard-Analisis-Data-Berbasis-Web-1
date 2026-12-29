from django.urls import path

from . import views

urlpatterns = [
    path('masuk/', views.masuk, name='login'),
    path('keluar/', views.keluar, name='logout'),
    path('daftar/', views.daftar, name='daftar'),
    path('akun/ganti-password/', views.ganti_password, name='ganti_password'),

    path('akun/persetujuan/', views.persetujuan, name='persetujuan'),
    path('akun/persetujuan/<int:pk>/setujui/', views.setujui, name='setujui'),
    path('akun/persetujuan/<int:pk>/tolak/', views.tolak, name='tolak'),
    path('akun/notifikasi/', views.notifikasi, name='notifikasi'),

    path('akun/pengguna/', views.pengguna, name='pengguna'),
    path('akun/pengguna/<int:pk>/ubah/', views.ubah_pengguna, name='ubah_pengguna'),
    path('akun/pengguna/<int:pk>/hapus/', views.hapus_pengguna, name='hapus_pengguna'),
]
