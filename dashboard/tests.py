import io
import json

from django.test import TestCase
from django.urls import reverse
from openpyxl import load_workbook

from accounts.models import Profile
from accounts.tests import DasarAkun

from .models import Dataset
from .views import SEMUA_SHEET


class IzinPerPeranTest(DasarAkun):
    """Memastikan batas hak akses ditegakkan di SERVER, bukan hanya disembunyikan."""

    def test_pimpinan_hanya_boleh_melihat(self):
        # data dibuat oleh user, lalu pimpinan mencoba semua tindakan
        self.masuk('operator1')
        self.unggah()
        self.assertEqual(Dataset.objects.count(), 5)
        utama = Dataset.objects.get(nama_file__startswith='Kasus Perprovinsi - ')

        self.masuk('pimpinan1')

        home = self.client.get(reverse('home'))
        self.assertEqual(home.status_code, 200)
        self.assertNotContains(home, 'Upload File Dataset')
        self.assertNotContains(home, reverse('hapus_dataset', args=[utama.id]))
        self.assertNotContains(home, reverse('unduh_dataset', args=[utama.id]))
        self.assertContains(home, 'Operator Pimpinan')

        # unggah
        antar = Dataset.objects.count()
        self.unggah()
        self.assertEqual(Dataset.objects.count(), antar)
        # hapus
        self.client.post(reverse('hapus_dataset', args=[utama.id]))
        self.assertEqual(Dataset.objects.count(), 5)
        # edit (halaman, ubah baris, hapus baris, ganti nama)
        self.assertEqual(self.client.get(reverse('edit_dataset', args=[utama.id])).status_code, 302)
        r = self.client.post(reverse('ubah_baris', args=[utama.id, 0]),
                             json.dumps({'values': {'POLRI': '999'}}), content_type='application/json')
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.client.post(reverse('hapus_baris', args=[utama.id, 0])).status_code, 403)
        self.client.post(reverse('ganti_nama', args=[utama.id]), {'nama_baru': 'x.xlsx'})
        utama.refresh_from_db()
        self.assertEqual(utama.rows[0]['POLRI'], 100)
        self.assertTrue(utama.nama_file.endswith('data.xlsx'))
        # unduh
        r = self.client.get(reverse('unduh_dataset', args=[utama.id]))
        self.assertEqual(r.status_code, 302)

    def test_pimpinan_bisa_semua_dashboard_dan_download_dikunci(self):
        self.masuk('operator1')
        self.unggah()
        utama = Dataset.objects.get(nama_file__startswith='Kasus Perprovinsi - ')
        self.masuk('pimpinan1')
        for nama in ('detail', 'tersangka', 'tersangka_jenis', 'jenis_narkoba', 'tindak_pidana'):
            r = self.client.get(reverse(nama, args=[utama.id]))
            self.assertEqual(r.status_code, 200, nama)
            self.assertContains(r, 'role-pimpinan', msg_prefix=nama)
            self.assertContains(r, 'window.CAN_DOWNLOAD = false', msg_prefix=nama)
            self.assertContains(r, 'class="sb"', msg_prefix=nama)
            self.assertContains(r, 'dashboard/css/theme.css', msg_prefix=nama)

    def test_user_penuh_kecuali_administrasi(self):
        self.masuk('operator1')
        self.unggah()
        self.assertEqual(Dataset.objects.count(), 5)
        utama = Dataset.objects.get(nama_file__startswith='Kasus Perprovinsi - ')

        home = self.client.get(reverse('home'))
        self.assertContains(home, 'Upload File Dataset')
        self.assertContains(home, reverse('edit_dataset', args=[utama.id]))
        self.assertContains(home, reverse('unduh_dataset', args=[utama.id]))
        self.assertContains(home, reverse('hapus_dataset', args=[utama.id]))
        # hanya satu baris di tabel (sheet pendukung disembunyikan)
        self.assertEqual(home.context['jumlah_data'], 1)
        self.assertNotContains(home, 'Administrasi')

        r = self.client.get(reverse('detail', args=[utama.id]))
        self.assertContains(r, 'window.CAN_DOWNLOAD = true')

        # administrasi tertutup
        self.assertEqual(self.client.get(reverse('pengguna')).status_code, 302)
        self.assertEqual(self.client.get(reverse('persetujuan')).status_code, 302)

    def test_superadmin_melihat_menu_administrasi_dan_badge(self):
        self.masuk('admin')
        Profile.objects.create(
            user=__import__('django.contrib.auth', fromlist=['x']).get_user_model().objects.create_user('baru', password='x' * 12),
            status=Profile.STATUS_PENDING)
        home = self.client.get(reverse('home'))
        self.assertContains(home, 'Kelola Pengguna')
        self.assertContains(home, 'id="notifCount"')
        self.assertEqual(home.context['pending_count'], 1)


class FiturDataTest(DasarAkun):

    def setUp(self):
        super().setUp()
        self.masuk('operator1')
        self.unggah()
        self.utama = Dataset.objects.get(nama_file__startswith='Kasus Perprovinsi - ')

    def test_upload_menyimpan_lima_sheet(self):
        self.assertEqual(Dataset.objects.count(), 5)
        self.assertEqual(
            sorted(d.nama_file.split(' - ')[0] for d in Dataset.objects.all()),
            sorted(SEMUA_SHEET),
        )

    def test_upload_menolak_file_salah(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        self.client.post(reverse('upload'), {'file': SimpleUploadedFile('x.txt', b'hai')})
        self.assertEqual(Dataset.objects.count(), 5)

    def test_upload_excel_tanpa_semua_sheet_tidak_menyimpan_setengah(self):
        import pandas as pd
        from django.core.files.uploadedfile import SimpleUploadedFile
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine='openpyxl') as w:
            pd.DataFrame({'a': [1]}).to_excel(w, sheet_name='Kasus Perprovinsi', index=False)
        self.client.post(reverse('upload'), {'file': SimpleUploadedFile('rusak.xlsx', buf.getvalue())})
        self.assertFalse(Dataset.objects.filter(nama_file__endswith='rusak.xlsx').exists())

    def kirim(self, nama, args, data=None):
        return self.client.post(reverse(nama, args=args), json.dumps(data or {}),
                                content_type='application/json')

    def test_halaman_edit_dan_tab_sheet(self):
        r = self.client.get(reverse('edit_dataset', args=[self.utama.id]))
        self.assertContains(r, 'data.xlsx')
        for sheet in SEMUA_SHEET:
            self.assertContains(r, sheet)
        self.assertEqual(len(r.context['baris']), 3)
        r = self.client.get(reverse('edit_dataset', args=[self.utama.id]) + '?q=bali')
        self.assertEqual(len(r.context['baris']), 1)

    def test_ubah_baris_angka_dan_teks(self):
        r = self.kirim('ubah_baris', [self.utama.id, 0], {'values': {'POLRI': '1.234,5', 'Wilayah': ' Sumut ', 'BNN': ''}})
        self.assertEqual(r.status_code, 200)
        self.utama.refresh_from_db()
        row = self.utama.rows[0]
        self.assertEqual(row['POLRI'], 1234.5)
        self.assertEqual(row['Wilayah'], 'Sumut')
        self.assertIsNone(row['BNN'])
        self.assertEqual(r.json()['row'][1], 'Sumut')

    def test_ubah_baris_angka_tidak_valid_ditolak(self):
        r = self.kirim('ubah_baris', [self.utama.id, 0], {'values': {'POLRI': 'banyak'}})
        self.assertEqual(r.status_code, 400)
        self.assertIn('POLRI', r.json()['fields'])
        self.utama.refresh_from_db()
        self.assertEqual(self.utama.rows[0]['POLRI'], 100)

    def test_ubah_baris_di_luar_jangkauan(self):
        self.assertEqual(self.kirim('ubah_baris', [self.utama.id, 99], {'values': {}}).status_code, 404)

    def test_ubah_baris_harus_post(self):
        self.assertEqual(self.client.get(reverse('ubah_baris', args=[self.utama.id, 0])).status_code, 405)

    def test_hapus_baris(self):
        r = self.kirim('hapus_baris', [self.utama.id, 1])
        self.assertEqual(r.json()['sisa'], 2)
        self.utama.refresh_from_db()
        self.assertEqual([x['Wilayah'] for x in self.utama.rows], ['Aceh', 'Aceh'])

    def test_ganti_nama_mengubah_semua_sheet(self):
        self.client.post(reverse('ganti_nama', args=[self.utama.id]), {'nama_baru': 'baru.xlsx'})
        self.assertEqual(Dataset.objects.filter(nama_file__endswith=' - baru.xlsx').count(), 5)
        self.assertFalse(Dataset.objects.filter(nama_file__endswith=' - data.xlsx').exists())
        # sidebar/dashboard tetap bekerja dengan nama baru
        self.assertEqual(self.client.get(reverse('tersangka', args=[self.utama.id])).status_code, 200)

    def test_ganti_nama_ditolak_bila_kembar_atau_tidak_valid(self):
        self.client.post(reverse('upload'), {'file': __import__('accounts.tests', fromlist=['x']).buat_xlsx('lain.xlsx')})
        self.client.post(reverse('ganti_nama', args=[self.utama.id]), {'nama_baru': 'lain.xlsx'})
        self.assertTrue(Dataset.objects.filter(nama_file='Kasus Perprovinsi - data.xlsx').exists())
        self.client.post(reverse('ganti_nama', args=[self.utama.id]), {'nama_baru': 'a - b.xlsx'})
        self.assertTrue(Dataset.objects.filter(nama_file='Kasus Perprovinsi - data.xlsx').exists())

    def test_unduh_menghasilkan_excel_lima_sheet(self):
        r = self.client.get(reverse('unduh_dataset', args=[self.utama.id]))
        self.assertEqual(r.status_code, 200)
        self.assertIn('spreadsheetml', r['Content-Type'])
        self.assertIn('data.xlsx', r['Content-Disposition'])
        wb = load_workbook(io.BytesIO(b''.join(r.streaming_content)))
        self.assertEqual(wb.sheetnames, SEMUA_SHEET)
        ws = wb['Kasus Perprovinsi']
        self.assertEqual([c.value for c in ws[1]], ['Tahun', 'Wilayah', 'POLRI', 'BNN', 'JUMLAH'])
        self.assertEqual(ws.max_row, 4)

    def test_unduh_memakai_edit_terbaru(self):
        self.kirim('ubah_baris', [self.utama.id, 0], {'values': {'POLRI': '777'}})
        r = self.client.get(reverse('unduh_dataset', args=[self.utama.id]))
        wb = load_workbook(io.BytesIO(b''.join(r.streaming_content)))
        self.assertEqual(wb['Kasus Perprovinsi']['C2'].value, 777)

    def test_hapus_dataset_menghapus_semua_sheet_dan_harus_post(self):
        self.assertEqual(self.client.get(reverse('hapus_dataset', args=[self.utama.id])).status_code, 405)
        self.assertEqual(Dataset.objects.count(), 5)
        self.client.post(reverse('hapus_dataset', args=[self.utama.id]))
        self.assertEqual(Dataset.objects.count(), 0)

    def test_sidebar_memakai_file_yang_sedang_dibuka(self):
        # unggah file kedua; sidebar di halaman file pertama tetap menunjuk file pertama
        from accounts.tests import buat_xlsx
        self.client.post(reverse('upload'), {'file': buat_xlsx('kedua.xlsx')})
        kedua = Dataset.objects.get(nama_file='Kasus Perprovinsi - kedua.xlsx')
        sheet_tppu_pertama = Dataset.objects.get(nama_file='TPPU - data.xlsx')

        r = self.client.get(reverse('tindak_pidana', args=[sheet_tppu_pertama.id]))
        self.assertContains(r, reverse('tersangka', args=[self.utama.id]))
        self.assertNotContains(r, reverse('tersangka', args=[kedua.id]))

    def test_sidebar_tanpa_data(self):
        Dataset.objects.all().delete()
        r = self.client.get(reverse('home'))
        self.assertContains(r, 'Belum ada data')
