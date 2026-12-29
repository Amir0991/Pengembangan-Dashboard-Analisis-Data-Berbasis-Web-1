import io

import pandas as pd
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile

from dashboard.models import Dataset
from dashboard.views import SEMUA_SHEET

from .models import Profile

User = get_user_model()
PASS = 'Sandi-Uji-12345'


def buat_xlsx(nama='data.xlsx'):
    """Excel kecil dengan kelima sheet yang dibutuhkan dashboard."""
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine='openpyxl') as w:
        for sheet in SEMUA_SHEET:
            pd.DataFrame({
                'Tahun': [2018, 2018, 2019],
                'Wilayah': ['Aceh', 'Bali', 'Aceh'],
                'POLRI': [100, 50, 80],
                'BNN': [5, 2, None],
                'JUMLAH': [105, 52, 80],
            }).to_excel(w, sheet_name=sheet, index=False)
    return SimpleUploadedFile(
        nama, buf.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )


def buat_akun(username, role, status=Profile.STATUS_APPROVED):
    user = User.objects.create_user(username, f'{username}@bnn.go.id', PASS)
    Profile.objects.create(user=user, role=role, status=status, nama_lengkap=username.title())
    return user


class DasarAkun(TestCase):

    def setUp(self):
        self.admin = User.objects.create_superuser('admin', 'a@bnn.go.id', PASS)
        self.pimpinan = buat_akun('pimpinan1', Profile.ROLE_PIMPINAN)
        self.user = buat_akun('operator1', Profile.ROLE_USER)

    def masuk(self, username):
        self.client.logout()
        assert self.client.login(username=username, password=PASS)

    def unggah(self):
        return self.client.post(reverse('upload'), {'file': buat_xlsx()})


class AutentikasiTest(DasarAkun):

    def test_anonim_diarahkan_ke_login(self):
        for nama, args in [('home', []), ('detail', [1]), ('tersangka', [1]), ('chart_data', [1])]:
            r = self.client.get(reverse(nama, args=args))
            self.assertEqual(r.status_code, 302, nama)
            self.assertIn('/masuk/', r['Location'], nama)

    def test_halaman_publik_dan_admin_django_terbuka(self):
        self.assertEqual(self.client.get(reverse('login')).status_code, 200)
        self.assertEqual(self.client.get(reverse('daftar')).status_code, 200)
        r = self.client.get('/admin/login/')
        self.assertEqual(r.status_code, 200)

    def test_login_salah_sandi(self):
        r = self.client.post(reverse('login'), {'username': 'operator1', 'password': 'salah'})
        self.assertContains(r, 'Nama pengguna atau kata sandi salah')

    def test_login_berhasil_dan_keluar(self):
        r = self.client.post(reverse('login'), {'username': 'operator1', 'password': PASS})
        self.assertRedirects(r, reverse('home'))
        self.assertEqual(self.client.post(reverse('logout')).status_code, 302)
        self.assertEqual(self.client.get(reverse('home')).status_code, 302)

    def test_logout_harus_post(self):
        self.masuk('operator1')
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)

    def test_next_aman(self):
        r = self.client.post(reverse('login') + '?next=https://evil.example/', {
            'username': 'operator1', 'password': PASS})
        self.assertRedirects(r, reverse('home'))


class PendaftaranTest(DasarAkun):

    DATA = {
        'nama_lengkap': 'Budi Santoso', 'username': 'budi', 'email': 'budi@bnn.go.id',
        'instansi': 'Bidang Pemberantasan', 'alasan': 'Perlu mengunggah data bulanan',
        'password1': PASS, 'password2': PASS,
    }

    def test_alur_daftar_setujui_masuk(self):
        r = self.client.post(reverse('daftar'), self.DATA)
        self.assertRedirects(r, reverse('login'))

        p = Profile.objects.get(user__username='budi')
        self.assertEqual((p.status, p.role), (Profile.STATUS_PENDING, Profile.ROLE_USER))

        # belum bisa masuk
        r = self.client.post(reverse('login'), {'username': 'budi', 'password': PASS})
        self.assertContains(r, 'menunggu persetujuan Super Admin')
        self.assertNotIn('_auth_user_id', self.client.session)

        # notifikasi muncul di Super Admin
        self.masuk('admin')
        data = self.client.get(reverse('notifikasi')).json()
        self.assertEqual(data['count'], 1)
        self.assertEqual(data['items'][0]['username'], 'budi')
        self.assertContains(self.client.get(reverse('home')), 'permintaan akses menunggu')
        self.assertContains(self.client.get(reverse('persetujuan')), 'Budi Santoso')

        # setujui sebagai Operator Pimpinan
        r = self.client.post(reverse('setujui', args=[p.pk]), {'role': 'pimpinan'})
        self.assertRedirects(r, reverse('persetujuan'))
        p.refresh_from_db()
        self.assertEqual((p.status, p.role, p.diputuskan_oleh), (Profile.STATUS_APPROVED, Profile.ROLE_PIMPINAN, self.admin))
        self.assertEqual(self.client.get(reverse('notifikasi')).json()['count'], 0)

        # sekarang bisa masuk
        self.client.logout()
        r = self.client.post(reverse('login'), {'username': 'budi', 'password': PASS})
        self.assertRedirects(r, reverse('home'))

    def test_tolak(self):
        self.client.post(reverse('daftar'), self.DATA)
        p = Profile.objects.get(user__username='budi')
        self.masuk('admin')
        self.client.post(reverse('tolak', args=[p.pk]), {'catatan': 'Tidak sesuai'})
        self.client.logout()
        r = self.client.post(reverse('login'), {'username': 'budi', 'password': PASS})
        self.assertContains(r, 'ditolak atau akun dinonaktifkan')

    def test_peran_tidak_bisa_dipilih_sendiri_saat_daftar(self):
        self.client.post(reverse('daftar'), {**self.DATA, 'role': 'superadmin'})
        self.assertEqual(Profile.objects.get(user__username='budi').role, Profile.ROLE_USER)

    def test_username_kembar_ditolak(self):
        r = self.client.post(reverse('daftar'), {**self.DATA, 'username': 'operator1'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(User.objects.filter(username='operator1').count(), 1)

    def test_hanya_superadmin_boleh_menyetujui(self):
        self.client.post(reverse('daftar'), self.DATA)
        p = Profile.objects.get(user__username='budi')
        for username in ('operator1', 'pimpinan1'):
            self.masuk(username)
            self.client.post(reverse('setujui', args=[p.pk]), {'role': 'user'})
            p.refresh_from_db()
            self.assertEqual(p.status, Profile.STATUS_PENDING, username)
            self.assertEqual(self.client.get(reverse('notifikasi')).status_code, 403)
            self.assertEqual(self.client.get(reverse('persetujuan')).status_code, 302)

    def test_sesi_aktif_dicabut_saat_akses_dibatalkan(self):
        self.masuk('operator1')
        self.assertEqual(self.client.get(reverse('home')).status_code, 200)
        Profile.objects.filter(user=self.user).update(status=Profile.STATUS_REJECTED)
        r = self.client.get(reverse('home'))
        self.assertEqual(r.status_code, 302)
        self.assertIn('/masuk/', r['Location'])


class KelolaPenggunaTest(DasarAkun):

    def test_superadmin_membuat_pimpinan(self):
        self.masuk('admin')
        r = self.client.post(reverse('pengguna'), {
            'nama_lengkap': 'Kepala Biro', 'username': 'kabiro', 'email': '',
            'instansi': 'Pimpinan', 'role': 'pimpinan', 'password1': PASS, 'password2': PASS,
        })
        self.assertRedirects(r, reverse('pengguna'))
        p = Profile.objects.get(user__username='kabiro')
        self.assertEqual((p.role, p.status), (Profile.ROLE_PIMPINAN, Profile.STATUS_APPROVED))

    def test_ubah_peran_dan_hapus(self):
        self.masuk('admin')
        pk = self.user.profile.pk
        self.client.post(reverse('ubah_pengguna', args=[pk]), {'role': 'pimpinan', 'status': 'approved'})
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.role, Profile.ROLE_PIMPINAN)
        self.client.post(reverse('hapus_pengguna', args=[pk]))
        self.assertFalse(User.objects.filter(username='operator1').exists())

    def test_tidak_bisa_mengubah_atau_menghapus_diri_sendiri(self):
        self.masuk('admin')
        pk = self.admin.profile.pk if hasattr(self.admin, 'profile') else None
        self.client.get(reverse('home'))   # memicu pembuatan profil otomatis superuser
        pk = Profile.objects.get(user=self.admin).pk
        self.client.post(reverse('ubah_pengguna', args=[pk]), {'role': 'pimpinan', 'status': 'rejected'})
        self.client.post(reverse('hapus_pengguna', args=[pk]))
        self.assertTrue(User.objects.filter(username='admin').exists())
        self.assertEqual(Profile.objects.get(user=self.admin).role, Profile.ROLE_SUPERADMIN)

    def test_non_superadmin_tidak_bisa_membuka(self):
        for username in ('operator1', 'pimpinan1'):
            self.masuk(username)
            self.assertEqual(self.client.get(reverse('pengguna')).status_code, 302)
            r = self.client.post(reverse('hapus_pengguna', args=[self.admin.pk]))
            self.assertEqual(r.status_code, 302)
        self.assertTrue(User.objects.filter(username='admin').exists())

    def test_superuser_tanpa_profil_otomatis_superadmin(self):
        u = User.objects.create_superuser('root2', 'r@x.id', PASS)
        self.assertFalse(Profile.objects.filter(user=u).exists())
        self.masuk('root2')
        self.client.get(reverse('home'))
        self.assertEqual(Profile.objects.get(user=u).role, Profile.ROLE_SUPERADMIN)


class GantiPasswordTest(DasarAkun):

    BARU = 'Sandi-Baru-98765!'

    def kirim(self, lama=PASS, baru=BARU, ulang=None, **kw):
        return self.client.post(reverse('ganti_password'), {
            'old_password': lama,
            'new_password1': baru,
            'new_password2': baru if ulang is None else ulang,
        }, **kw)

    def test_anonim_diarahkan_ke_login(self):
        r = self.client.get(reverse('ganti_password'))
        self.assertEqual(r.status_code, 302)
        self.assertIn('/masuk/', r['Location'])

    def test_halaman_terbuka_untuk_semua_peran_dan_menu_ada(self):
        for username in ('pimpinan1', 'operator1', 'admin'):
            self.masuk(username)
            r = self.client.get(reverse('ganti_password'))
            self.assertEqual(r.status_code, 200, username)
            self.assertContains(r, 'Kata sandi lama')
            self.assertContains(r, 'Kata sandi baru')
            self.assertContains(r, reverse('ganti_password'))        # menu di sidebar
            # aturan kekuatan sandi ditampilkan sebagai petunjuk
            self.assertContains(r, 'setidaknya 8 karakter')

    def test_berhasil_tetap_masuk_dan_sandi_berganti(self):
        for username in ('pimpinan1', 'operator1', 'admin'):
            self.masuk(username)
            r = self.kirim(follow=True)
            self.assertRedirects(r, reverse('ganti_password'))
            self.assertContains(r, 'Kata sandi berhasil diganti')      # pesan tampil sekali
            # tetap masuk di sesi ini
            self.assertEqual(self.client.get(reverse('home')).status_code, 200, username)
            # sandi lama tidak berlaku lagi, sandi baru berlaku
            self.client.logout()
            self.assertFalse(self.client.login(username=username, password=PASS))
            self.assertTrue(self.client.login(username=username, password=self.BARU))

    def test_sandi_lama_salah_ditolak(self):
        self.masuk('operator1')
        r = self.kirim(lama='salah-total')
        self.assertContains(r, 'Kata sandi lama salah')
        self.client.logout()
        self.assertTrue(self.client.login(username='operator1', password=PASS))   # tidak berubah

    def test_konfirmasi_tidak_sama_ditolak(self):
        self.masuk('operator1')
        r = self.kirim(ulang='Sandi-Beda-11111!')
        self.assertContains(r, 'Kedua isian kata sandi baru tidak sama')
        self.client.logout()
        self.assertTrue(self.client.login(username='operator1', password=PASS))

    def test_sandi_lemah_ditolak(self):
        self.masuk('operator1')
        for lemah, potongan in (('abc12', 'terlalu pendek'), ('1234567890', 'seluruhnya terdiri dari angka'), ('password', 'terlalu umum')):
            r = self.kirim(baru=lemah)
            self.assertEqual(r.status_code, 200, lemah)
            self.assertContains(r, potongan, msg_prefix=lemah)
        self.client.logout()
        self.assertTrue(self.client.login(username='operator1', password=PASS))

    def test_sama_dengan_sandi_lama_ditolak(self):
        self.masuk('operator1')
        r = self.kirim(baru=PASS)
        self.assertContains(r, 'tidak boleh sama dengan kata sandi lama')

    def test_perangkat_lain_keluar_setelah_sandi_diganti(self):
        from django.test import Client
        lain = Client()
        assert lain.login(username='operator1', password=PASS)
        self.assertEqual(lain.get(reverse('home')).status_code, 200)

        self.masuk('operator1')
        self.kirim()

        self.assertEqual(lain.get(reverse('home')).status_code, 302)      # sesi lama dicabut
        self.assertEqual(self.client.get(reverse('home')).status_code, 200)

    def test_hanya_post_yang_mengubah(self):
        self.masuk('operator1')
        self.client.get(reverse('ganti_password'))
        self.client.logout()
        self.assertTrue(self.client.login(username='operator1', password=PASS))


class MenuProfilTest(DasarAkun):

    def test_menu_profil_ada_untuk_semua_peran(self):
        for username in ('pimpinan1', 'operator1', 'admin'):
            self.masuk(username)
            html = self.client.get(reverse('home')).content.decode()
            menu = html[html.index('id="profileMenu"'):]
            menu = menu[:menu.index('<form method="post" action="%s">' % reverse('logout')) + 600]
            self.assertIn('id="profileBtn"', html, username)
            self.assertIn('aria-haspopup="menu"', html, username)
            self.assertIn(reverse('ganti_password'), menu, username)
            self.assertIn('Keluar', menu, username)
            self.assertIn('@' + username, menu, username)

    def test_nama_lengkap_dan_peran_tampil_di_menu(self):
        self.masuk('operator1')
        self.user.profile.nama_lengkap = 'Amir Ali Labib Rahmat Santoso'
        self.user.profile.save()
        html = self.client.get(reverse('home')).content.decode()
        menu = html[html.index('class="profile-head"'):html.index('class="profile-head"') + 500]
        self.assertIn('Amir Ali Labib Rahmat Santoso', menu)
        self.assertIn('User', menu)

    def test_halaman_ganti_password_menandai_item_menu(self):
        self.masuk('operator1')
        html = self.client.get(reverse('ganti_password')).content.decode()
        menu = html[html.index('id="profileMenu"'):]
        self.assertRegex(menu[:900], r'ganti-password/" role="menuitem" aria-current="page"')
        html = self.client.get(reverse('home')).content.decode()
        self.assertNotIn('role="menuitem" aria-current="page"', html)

    def test_logout_lewat_menu_berfungsi(self):
        self.masuk('operator1')
        self.assertEqual(self.client.post(reverse('logout')).status_code, 302)
        self.assertEqual(self.client.get(reverse('home')).status_code, 302)

    def test_halaman_masuk_tidak_memuat_menu_profil(self):
        self.assertNotContains(self.client.get(reverse('login')), 'profileMenu')
