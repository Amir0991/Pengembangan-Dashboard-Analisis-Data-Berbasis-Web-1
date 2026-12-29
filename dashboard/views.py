import io
import json
import os
import unicodedata

import pandas as pd
import pdfplumber

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import FileResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.formats import localize
from django.views.decorators.http import require_POST

from accounts.decorators import izin_required

from .models import Dataset


# ============================================================
# KONFIGURASI SHEET
# ============================================================

SHEET_UTAMA = 'Kasus Perprovinsi'

# Sheet pendukung: tetap tersimpan di database, tetapi tidak ditampilkan di tabel home
SHEET_PENDUKUNG = [
    'Kasus Berdasarkan Jenis',
    'TPPU',
    'Tersangka Perprovinsi',
    'Tersangka Berdasarkan Jenis',
    'Tersangka Perkategori',
    'Peran',
    'Jenis Kelamin',
    'Kelompok Umur',
    'Kewarganegaraan',
    'Pekerjaan',
    'Tingkat Pendidikan',
    'Tahanan per Wilayah',
    'TAT per Wilayah'
    
]

# Sheet barang bukti bersifat opsional: file Excel lama tanpa sheet ini
# tetap bisa diunggah. Ubah nama di sini bila nama sheet di Excel berbeda.
SHEET_BARANG_BUKTI = 'Barang Bukti'

# Sheet napi & tahanan juga opsional. Ubah nama di sini bila nama sheet
# di Excel berbeda. Kolom yang dibaca halaman: Tahun, Kantor Wilayah,
# Narapidana, Tahanan, JUMLAH.
SHEET_NAPI_TAHANAN = 'Napi dan Tahanan per Kanwil'

SHEET_PENCEGAHAN = 'KIE Keliling P4GN'

SHEET_DISEMINASI_MEDIA = 'Diseminasi Informasi Media'

SHEET_RELAWAN_ANTI = 'Relawan Anti Narkoba'

# Bidang Pemberdayaan Masyarakat. Ubah nama di sini bila nama sheet di Excel
# berbeda. Kolom yang dibaca halaman: Tahun, Provinsi/Wilayah, dan kolom
# angka apa pun (jumlah kegiatan, peserta, dan sebagainya).
SHEET_PEMBERDAYAAN = 'Kawasan Rawan Narkoba'

SHEET_BIMTEK = 'Bimtek Penggiat Narkoba'

SHEET_BANGPAS = 'Bangpas Penggiat Narkoba'

SHEET_URIN = 'Tes Urin per Wilayah'

SHEET_PETANI = 'Petani Diberdayakan'

SHEET_PROFESI_PERKOTAAN = 'Alih Profesi Perkotaan'

SHEET_INTERVENSI = 'Kawasan Diintervensi'

SHEET_REHABILITASI = 'Pasien Rehab per Provinsi'

SHEET_REHAB_JENIS = 'Berdasarkan Jenis Narkoba'

SHEET_REHAB_KELAMIN = 'Berdasarkan Jenis Kelamin'

SHEET_REHAB_USIA = 'Berdasarkan Kelompok Usia'

SHEET_REHAB_PENDIDIKAN = 'Berdasarkan Pendidikan'

SHEET_REHAB_PEKERJAAN = 'Berdasarkan Pekerjaan'

SHEET_REHAB_KAWIN = 'Berdasarkan Status Perkawinan'

SHEET_REHAB_FASILITAS = 'Pasien Perfasilitas'

SHEET_REHAB_RUJUKAN = 'Berdasarkan Status Rujukan'

SHEET_AGEN_PEMULIHAN = 'Agen Pemulihan'

SHEET_HIV_AIDS = 'HIV-AIDS Kemenkes'

SHEET_REHABILITASI_SOSIAL = 'Kemensos - Rehabilitasi Sosial'

SHEET_OPSIONAL = [
    SHEET_BARANG_BUKTI, 
    SHEET_NAPI_TAHANAN, 
    SHEET_PENCEGAHAN,
    SHEET_DISEMINASI_MEDIA,
    SHEET_RELAWAN_ANTI,
    SHEET_PEMBERDAYAAN,
    SHEET_BIMTEK,
    SHEET_BANGPAS,
    SHEET_URIN,
    SHEET_PETANI,
    SHEET_PROFESI_PERKOTAAN,
    SHEET_INTERVENSI,
    SHEET_REHABILITASI,
    SHEET_REHAB_JENIS,
    SHEET_REHAB_KELAMIN,
    SHEET_REHAB_USIA,
    SHEET_REHAB_PENDIDIKAN,
    SHEET_REHAB_PEKERJAAN,
    SHEET_REHAB_KAWIN,
    SHEET_REHAB_FASILITAS,
    SHEET_REHAB_RUJUKAN,
    SHEET_AGEN_PEMULIHAN,
    SHEET_HIV_AIDS,
    SHEET_REHABILITASI_SOSIAL,
]

# ------------------------------------------------------------
# DATA TRIWULANAN
# Satu sheet utama per bidang. Nama sheet harus SAMA PERSIS dengan nama sheet
# di file Excel triwulanan (huruf besar/kecil dan spasi tidak dipersoalkan).
# Sesuaikan empat nama di bawah bila nama di file Anda berbeda.
# ------------------------------------------------------------
SHEET_TW_PEMBERANTASAN = 'Kasus Perprovinsi TW'
SHEET_PENCEGAHAN_TW = 'KIE per Provinsi TW'
SHEET_TW_PEMBERDAYAAN = 'Kawasan Rawan Narkoba TW'
SHEET_BARANG_BUKTI_TW = 'Barang Bukti TW'
SHEET_JENIS_TW = 'Kasus Berdasarkan Jenis TW'
SHEET_TERSANGKA_TW = 'Tersangka perprovinsi TW'
SHEET_TERSANGKA_JENIS_TW = 'Tersangka Berdasarkan Jenis TW'
SHEET_JENIS_KELAMIN_TW = 'Jenis Kelamin TW'
SHEET_KEWARGANEGARAAN_TW = 'Kewarganegaraan TW'
SHEET_TINGKAT_PENDIDIKAN_TW = 'Tingkat Pendidikan TW'
SHEET_KELOMPOK_USIA_TW = 'Kelompok Usia TW'
SHEET_PEKERJAAN_TW = 'Pekerjaan TW'
SHEET_PERAN_TW = 'Peran TW'
SHEET_TAHANAN_TW = 'Tahanan per Provinsi TW'
SHEET_NAPI_TAHANAN_TW = 'Napi dan Tahanan TW'
SHEET_URIN_TW = 'Tes Urin TW'
SHEET_BANGPAS_TW = 'Bangpas TW'
SHEET_REHABILITASI_TW = 'Pasien per Provinsi TW'
SHEET_REHAB_KELAMIN_TW = 'Rehab Jenis Kelamin TW'
SHEET_REHAB_USIA_TW = 'Rehab Kelompok Usia TW'
SHEET_REHAB_PENDIDIKAN_TW = 'Rehab Pendidikan TW'
SHEET_REHAB_PEKERJAAN_TW = 'Rehab Pekerjaan TW'

SHEET_TRIWULAN = [
    SHEET_TW_PEMBERANTASAN,
    SHEET_PENCEGAHAN_TW,
    SHEET_JENIS_TW,
    SHEET_TERSANGKA_TW,
    SHEET_TERSANGKA_JENIS_TW,
    SHEET_JENIS_KELAMIN_TW,
    SHEET_KEWARGANEGARAAN_TW,
    SHEET_TINGKAT_PENDIDIKAN_TW,
    SHEET_PEKERJAAN_TW,
    SHEET_KELOMPOK_USIA_TW,
    SHEET_PERAN_TW,
    SHEET_BARANG_BUKTI_TW,
    SHEET_TAHANAN_TW,
    SHEET_NAPI_TAHANAN_TW,
    SHEET_URIN_TW,
    SHEET_BANGPAS_TW,
    SHEET_REHABILITASI_TW,
    SHEET_REHAB_KELAMIN_TW,
    SHEET_REHAB_USIA_TW,
    SHEET_REHAB_PENDIDIKAN_TW,
    SHEET_REHAB_PEKERJAAN_TW
    
    
    
   
]

SEMUA_SHEET = [SHEET_UTAMA] + SHEET_PENDUKUNG + SHEET_OPSIONAL + SHEET_TRIWULAN


# ============================================================
# BIDANG
# Setiap bidang punya sheet utama (satu baris di tabel home), sheet wajib,
# dan sheet opsional. Saat upload, pengguna memilih bidangnya.
# ============================================================

BIDANG = {
    'pemberantasan': {
        'nama': 'Bidang Pemberantasan',
        'utama': SHEET_UTAMA,
        'wajib': [SHEET_UTAMA] + SHEET_PENDUKUNG,
        'opsional': [SHEET_BARANG_BUKTI, SHEET_NAPI_TAHANAN],
    },
    'pencegahan': {
        'nama': 'Bidang Pencegahan',
        'utama': SHEET_PENCEGAHAN,
        'wajib': [SHEET_PENCEGAHAN],
        'opsional': [SHEET_DISEMINASI_MEDIA, SHEET_RELAWAN_ANTI],
    },
    'pemberdayaan': {
        'nama': 'Bidang Pemberdayaan Masyarakat',
        'utama': SHEET_PEMBERDAYAAN,
        'wajib': [SHEET_PEMBERDAYAAN],
        'opsional': [SHEET_BIMTEK, SHEET_BANGPAS, SHEET_URIN, SHEET_PETANI, SHEET_PROFESI_PERKOTAAN ,SHEET_INTERVENSI],
    },
    'rehabilitasi': {
        'nama': 'Bidang Rehabilitasi',
        'utama': SHEET_REHABILITASI,
        'wajib': [SHEET_REHABILITASI],
        'opsional': [SHEET_REHAB_JENIS, SHEET_REHAB_KELAMIN, SHEET_REHAB_USIA, SHEET_REHAB_PENDIDIKAN, 
                     SHEET_REHAB_PEKERJAAN, SHEET_REHAB_KAWIN, SHEET_REHAB_FASILITAS, SHEET_REHAB_RUJUKAN, SHEET_AGEN_PEMULIHAN,
                     SHEET_HIV_AIDS,SHEET_REHABILITASI_SOSIAL],
    },
}

# Bidang triwulanan: dipilih di form upload halaman Portal Triwulanan.
BIDANG_TRIWULAN = {
    'pemberantasan_tw': {
        'nama': 'Bidang Pemberantasan (Triwulanan)',
        'utama': SHEET_TW_PEMBERANTASAN,
        'wajib': [SHEET_TW_PEMBERANTASAN],
        'opsional': [SHEET_BARANG_BUKTI_TW,SHEET_JENIS_TW,SHEET_TERSANGKA_TW,SHEET_TERSANGKA_JENIS_TW,SHEET_KEWARGANEGARAAN_TW,
                     SHEET_TINGKAT_PENDIDIKAN_TW,SHEET_KELOMPOK_USIA_TW,SHEET_PEKERJAAN_TW,SHEET_PERAN_TW,SHEET_JENIS_KELAMIN_TW,
                     SHEET_TAHANAN_TW,SHEET_NAPI_TAHANAN_TW],
        'periode': 'triwulan',
    },
    'rehabilitasi_tw': {
        'nama': 'Bidang Rehabilitasi (Triwulanan)',
        'utama': SHEET_REHABILITASI_TW,
        'wajib': [SHEET_REHABILITASI_TW],
        'opsional': [SHEET_REHAB_KELAMIN_TW,SHEET_REHAB_USIA_TW,SHEET_REHAB_PENDIDIKAN_TW,SHEET_REHAB_PEKERJAAN_TW],
        'periode': 'triwulan',
    },
    'pencegahan_tw': {
        'nama': 'Bidang Pencegahan (Triwulanan)',
        'utama': SHEET_PENCEGAHAN_TW,
        'wajib': [SHEET_PENCEGAHAN_TW],
        'opsional': [],
        'periode': 'triwulan',
    },
    'pemberdayaan_tw': {
        'nama': 'Bidang Pemberdayaan Masyarakat (Triwulanan)',
        'utama': SHEET_URIN_TW,
        'wajib': [SHEET_URIN_TW,SHEET_BANGPAS_TW],
        'opsional': [],
        'periode': 'triwulan',
    },
}

BIDANG.update(BIDANG_TRIWULAN)

# Nama URL dashboard tujuan tiap kartu di Portal Triwulanan (menerima id dataset).
# Selama belum diisi, tombol "Buka Dashboard" di kartu itu nonaktif.
# Contoh: {'pencegahan_tw': 'pencegahan_triwulan', ...}
URL_DASHBOARD_TW = {
    'pemberantasan_tw': 'detail_triwulan',
    'rehabilitasi_tw': 'rehabilitasi_triwulan',
    'pencegahan_tw': 'pencegahan_triwulan',
    'pemberdayaan_tw': 'pemberdayaan_triwulan',
}

SHEET_UTAMA_SEMUA = [b['utama'] for b in BIDANG.values()]


def _bidang_periode(periode):
    """BIDANG yang periodenya 'tahunan' (bawaan) atau 'triwulan'."""
    return {
        kode: b for kode, b in BIDANG.items()
        if b.get('periode', 'tahunan') == periode
    }


def bidang_dari_nama(nama_file):
    """'KIE Keliling P4GN - data.xlsx' -> 'Bidang Pencegahan' ('' bila bukan sheet utama)."""
    for b in BIDANG.values():
        if nama_file.startswith(f"{b['utama']} - "):
            return b['nama']
    return ''

def _bidang_dari_sheet(nama_sheet):
    """Bidang pemilik sheet ini, baik sheet utama maupun bukan (None bila tidak ada)."""
    return next(
        (b for b in BIDANG.values()
         if nama_sheet in b['wajib'] + b['opsional']),
        None,
    )


def _sheet_terbaru(nama_sheet):
    """Unggahan terbaru untuk satu sheet, dari file mana pun."""
    return Dataset.objects.filter(
        nama_file__startswith=f'{nama_sheet} - '
    ).order_by('-tanggal_upload').first()


def _file_punya_sheet_utama(dataset):
    """False bila dataset berasal dari file yang diunggah tanpa sheet utama."""
    bidang = _bidang_dari_sheet(_sheet_dari_nama(dataset.nama_file))

    if bidang is None:
        return True

    return Dataset.objects.filter(
        nama_file=f"{bidang['utama']} - {nama_file_asli(dataset)}"
    ).exists()


UKURAN_HALAMAN_EDIT = 50


def _sheet_dari_nama(nama_file):
    """Nama sheet dari awalan nama_file, atau None bila bukan sheet Excel yang dikenal.

    Dicocokkan dengan daftar SEMUA_SHEET (bukan dengan memotong di ' - ') karena ada
    nama sheet yang mengandung ' - ' sendiri, mis. 'Kemensos - Rehabilitasi Sosial'.
    Bila ada dua awalan yang cocok, yang terpanjang menang.
    """
    cocok = [s for s in SEMUA_SHEET if nama_file.startswith(f'{s} - ')]
    return max(cocok, key=len) if cocok else None


def nama_file_asli(dataset):
    """'Kasus Perprovinsi - data.xlsx' -> 'data.xlsx' (PDF tanpa awalan tetap utuh).

    'Kemensos - Rehabilitasi Sosial - data.xlsx' -> 'data.xlsx' (bukan
    'Rehabilitasi Sosial - data.xlsx').
    """
    sheet = _sheet_dari_nama(dataset.nama_file)

    if sheet is not None:
        return dataset.nama_file[len(sheet) + len(' - '):]

    return dataset.nama_file.split(' - ', 1)[-1]


def _adalah_sheet_excel(dataset):
    return _sheet_dari_nama(dataset.nama_file) is not None


def nama_semua_sheet(dataset):
    """Nama_file semua sheet yang berasal dari file Excel yang sama."""
    asli = nama_file_asli(dataset)
    return [f'{s} - {asli}' for s in SEMUA_SHEET]


def _nama_sheet(dataset):
    """'Kasus Perprovinsi - data.xlsx' -> 'Kasus Perprovinsi' (PDF -> 'Data')."""
    sheet = _sheet_dari_nama(dataset.nama_file)
    return sheet if sheet is not None else 'Data'


def sheet_terbaru_file(dataset):
    """[(nama_sheet, Dataset terbaru)] untuk file yang sama, urut sesuai SEMUA_SHEET."""
    if not _adalah_sheet_excel(dataset):
        return [('Data', dataset)]

    asli = nama_file_asli(dataset)
    hasil = []

    for sheet in SEMUA_SHEET:
        ds = Dataset.objects.filter(
            nama_file=f'{sheet} - {asli}'
        ).order_by('-tanggal_upload').first()

        if ds is not None:
            hasil.append((sheet, ds))

    return hasil


# ============================================================
# HOME
# ============================================================

def _baris_tabel(datasets):
    """Satu baris per file: sheet utamanya, atau satu sheet lain bila file
    itu diunggah tanpa sheet utama."""
    hasil = []
    sudah = set()

    for data in datasets:
        sheet = _sheet_dari_nama(data.nama_file)

        if sheet is not None and sheet not in SHEET_UTAMA_SEMUA:
            bidang = _bidang_dari_sheet(sheet)
            kunci = (bidang['nama'], nama_file_asli(data))

            if kunci in sudah or _file_punya_sheet_utama(data):
                continue

            sudah.add(kunci)

        hasil.append(data)

    return hasil


def home(request):

    datasets = Dataset.objects.all()

    # Data triwulanan ditampilkan di Portal Triwulanan, bukan di sini
    for nama_sheet in SHEET_TRIWULAN:
        datasets = datasets.exclude(
            nama_file__startswith=f'{nama_sheet} - '
        )

    datasets = _baris_tabel(datasets.order_by('-tanggal_upload'))

    for data in datasets:
        bidang = _bidang_dari_sheet(_sheet_dari_nama(data.nama_file))
        data.bidang_nama = bidang['nama'] if bidang else ''

        # Nama untuk tampilan: awalan nama sheet disembunyikan
        # ("Kasus Perprovinsi - data.xlsx" -> "data.xlsx")
        data.nama_tampil = (
            nama_file_asli(data) if _adalah_sheet_excel(data) else data.nama_file
        )

    # Data terbaru tiap bidang (untuk tombol Buka Dashboard)
    dataset_utama = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_UTAMA} - '
    ).order_by('-tanggal_upload').first()

    dataset_pencegahan = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_PENCEGAHAN} - '
    ).order_by('-tanggal_upload').first()

    dataset_pemberdayaan = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_PEMBERDAYAAN} - '
    ).order_by('-tanggal_upload').first()

    dataset_rehabilitasi = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_REHABILITASI} - '
    ).order_by('-tanggal_upload').first()

    bidang_list = [
        {
            'kode': kode,
            'nama': b['nama'],
            'wajib': ', '.join(b['wajib']),
            'opsional': ', '.join(b['opsional']),
        }
        for kode, b in _bidang_periode('tahunan').items()
    ]

    return render(request, 'dashboard/home.html', {
        'datasets': datasets,
        'jumlah_data': len(datasets),
        'dataset_utama': dataset_utama,
        'dataset_pencegahan': dataset_pencegahan,
        'dataset_pemberdayaan': dataset_pemberdayaan,
        'dataset_rehabilitasi': dataset_rehabilitasi,
        'bidang_list': bidang_list,
    })


# ============================================================
# HOME TRIWULANAN
# ============================================================

def _periode_dataset(dataset):
    """Ringkasan periode, mis. '2024-2025 · I, II, III' ('' bila kolomnya tidak terbaca).

    Memakai kolom Tahun dan, bila ada, kolom yang namanya memuat 'triwulan' atau 'tw'.
    """
    try:
        bagian = []

        kolom_tahun = _kolom_tahun(dataset.headers)

        if kolom_tahun:
            tahun = sorted(
                {_teks_tahun(r.get(kolom_tahun)) for r in dataset.rows} - {''}
            )
            if tahun:
                bagian.append(
                    tahun[0] if len(tahun) == 1 else f'{tahun[0]}-{tahun[-1]}'
                )

        kolom_tw = next(
            (h for h in dataset.headers
             if 'triwulan' in str(h).lower() or str(h).strip().lower() == 'tw'),
            None,
        )

        if kolom_tw:
            tw = sorted({
                str(r.get(kolom_tw)).strip()
                for r in dataset.rows
                if r.get(kolom_tw) not in (None, '')
            })
            if tw:
                bagian.append(', '.join(tw))

        return ' · '.join(bagian)

    except Exception:
        return ''


def home_triwulan(request):

    bidang_tw = _bidang_periode('triwulan')

    filter_tw = Q(pk__in=[])
    for nama_sheet in SHEET_TRIWULAN:
        filter_tw |= Q(nama_file__startswith=f'{nama_sheet} - ')

    datasets = _baris_tabel(
        Dataset.objects.filter(filter_tw).order_by('-tanggal_upload')
    )

    for data in datasets:
        bidang = _bidang_dari_sheet(_sheet_dari_nama(data.nama_file))
        data.bidang_nama = bidang['nama'] if bidang else ''
        data.nama_tampil = nama_file_asli(data)
        data.periode = _periode_dataset(data)

    # Kartu bidang: tombol aktif bila sudah ada data DAN nama URL dashboard-nya diisi
    kartu_bidang = []

    for kode, b in bidang_tw.items():

        terbaru = Dataset.objects.filter(
            nama_file__startswith=f"{b['utama']} - "
        ).order_by('-tanggal_upload').first()

        nama_url = URL_DASHBOARD_TW.get(kode)

        kartu_bidang.append({
            'kode': kode.replace('_tw', ''),
            'nama': b['nama'],
            'url': reverse(nama_url, args=[terbaru.id]) if (terbaru and nama_url) else '',
        })

    bidang_list = [
        {
            'kode': kode,
            'nama': b['nama'],
            'wajib': ', '.join(b['wajib']),
            'opsional': ', '.join(b['opsional']),
        }
        for kode, b in bidang_tw.items()
    ]

    return render(request, 'dashboard/home_triwulan.html', {
        'datasets': datasets,
        'jumlah_data': len(datasets),
        'kartu_bidang': kartu_bidang,
        'bidang_list': bidang_list,
    })


# ============================================================
# UPLOAD (User, Super Admin)
# ============================================================

# Halaman yang boleh dituju setelah upload (daftar putih, bukan alamat bebas)
HALAMAN_KEMBALI_UPLOAD = {'home', 'home_triwulan'}


def _kembali_upload(request):
    """Kembali ke halaman asal upload (portal tahunan atau triwulanan)."""
    tujuan = request.POST.get('kembali_ke', 'home')
    return redirect(tujuan if tujuan in HALAMAN_KEMBALI_UPLOAD else 'home')

@izin_required('upload')
def upload_file(request):

    if request.method == 'POST':

        file = request.FILES.get('file')

        if not file:
            messages.error(request, 'Silakan pilih file.')
            return _kembali_upload(request)

        ext = os.path.splitext(file.name)[1].lower()

        if ext not in ['.xlsx', '.xls', '.pdf']:
            messages.error(request, 'Format file tidak didukung.')
            return _kembali_upload(request)

        if file.size > 10 * 1024 * 1024:
            messages.error(request, 'Ukuran maksimal file adalah 10 MB.')
            return _kembali_upload(request)

        bidang = BIDANG.get(request.POST.get('bidang', 'pemberantasan'))

        if bidang is None:
            messages.error(request, 'Silakan pilih bidang terlebih dahulu.')
            return _kembali_upload(request)

        try:

            # ==============================
            # UPLOAD FILE EXCEL
            # ==============================
            if ext in ['.xlsx', '.xls']:

                excel_file = pd.ExcelFile(file)

                # Baca semua sheet dulu; simpan hanya jika semuanya valid,
                # supaya tidak ada file yang tersimpan setengah-setengah.
                hasil_sheet = []

                # Pencocokan nama sheet tidak peduli huruf besar/kecil dan spasi
                peta_sheet = {
                    str(s).strip().lower(): s
                    for s in excel_file.sheet_names
                }

                # File tanpa sheet utama = unggahan susulan: sheet bidang ini
                # yang ada saja yang disimpan, tidak ada yang diwajibkan.
                ada_utama = bidang['utama'].strip().lower() in peta_sheet
                wajib = bidang['wajib'] if ada_utama else []

                for nama_sheet in bidang['wajib'] + bidang['opsional']:

                    sheet_di_file = peta_sheet.get(nama_sheet.strip().lower())

                    if sheet_di_file is None:

                        # Sheet opsional boleh tidak ada di file
                        if nama_sheet not in wajib:
                            continue

                        pesan = (
                            f'Sheet "{nama_sheet}" tidak ditemukan untuk '
                            f'{bidang["nama"]}. Sheet yang ada di file: '
                            f'{", ".join(str(s) for s in excel_file.sheet_names)}.'
                        )

                        raise ValueError(pesan)

                    df = pd.read_excel(
                        excel_file,
                        sheet_name=sheet_di_file
                    )

                    df = df.dropna(how='all')

                    df.columns = [
                        str(col).strip()
                        for col in df.columns
                    ]

                    df = df.where(pd.notna(df), None)

                    headers = list(df.columns)

                    rows = json.loads(
                        df.to_json(
                            orient='records',
                            force_ascii=False
                        )
                    )

                    if not headers or not rows:
                        if nama_sheet not in wajib:
                            continue
                        raise ValueError(
                            f'Data pada sheet {nama_sheet} kosong.'
                        )

                    hasil_sheet.append((nama_sheet, headers, rows))

                if not hasil_sheet:
                    pesan = (
                        f'Tidak ada sheet berisi data untuk {bidang["nama"]}. '
                        'Sheet yang ada di file: '
                        f'{", ".join(str(s) for s in excel_file.sheet_names)}.'
                    )

                    # Petunjuk bila ternyata file milik bidang lain
                    for b in BIDANG.values():
                        dikenal = {n.lower() for n in b['wajib'] + b['opsional']}
                        if b is not bidang and dikenal & set(peta_sheet):
                            pesan += (
                                f' File ini tampaknya untuk {b["nama"]}; '
                                'pilih bidang tersebut lalu upload ulang.'
                            )
                            break

                    raise ValueError(pesan)

                # Beri tahu sheet yang tidak dikenali (mis. salah ketik nama)
                dikenal = {
                    n.strip().lower()
                    for n in bidang['wajib'] + bidang['opsional']
                }
                diabaikan = [
                    str(asli) for kunci, asli in peta_sheet.items()
                    if kunci not in dikenal
                ]
                if diabaikan:
                    messages.warning(
                        request,
                        'Sheet berikut tidak ditampilkan di dashboard: '
                        f'{", ".join(diabaikan)}.'
                    )

                for nama_sheet, headers, rows in hasil_sheet:
                    Dataset.objects.create(
                        nama_file=f'{nama_sheet} - {file.name}',
                        tipe_file='XLSX',
                        headers=headers,
                        rows=rows
                    )

            # ==============================
            # UPLOAD FILE PDF
            # ==============================
            else:

                tables = []

                with pdfplumber.open(file) as pdf:
                    for page in pdf.pages:
                        extracted = page.extract_tables()

                        for table in extracted:
                            if table:
                                tables.extend(table)

                if not tables:
                    raise ValueError(
                        'Tidak ditemukan tabel pada PDF.'
                    )

                df = pd.DataFrame(
                    tables[1:],
                    columns=tables[0]
                )

                df = df.dropna(how='all')

                df.columns = [
                    str(col).strip()
                    for col in df.columns
                ]

                df = df.where(pd.notna(df), None)

                headers = list(df.columns)

                rows = json.loads(
                    df.to_json(
                        orient='records',
                        force_ascii=False
                    )
                )

                if not headers or not rows:
                    raise ValueError('Data dalam file kosong.')

                Dataset.objects.create(
                    nama_file=file.name,
                    tipe_file='PDF',
                    headers=headers,
                    rows=rows
                )

            messages.success(
                request,
                'Data berhasil diimpor ke database!'
            )

        except Exception as e:
            messages.error(
                request,
                f'Gagal memproses file: {str(e)}'
            )

        return _kembali_upload(request)

    return _kembali_upload(request)


# ============================================================
# BIDANG PEMBERANTASAN
# ============================================================

def detail_dataset(request, pk):
    dataset_awal = get_object_or_404(Dataset, pk=pk)

    if dataset_awal.nama_file.startswith(f'{SHEET_UTAMA} - '):
        dataset = dataset_awal
    elif not _adalah_sheet_excel(dataset_awal):
        dataset = dataset_awal  # PDF
    else:
        dataset = cari_dataset_sheet(dataset_awal, SHEET_UTAMA)

    if dataset is None:
        messages.error(request, f'Belum ada data sheet {SHEET_UTAMA}.')
        return redirect('home')

    return render(request, 'dashboard/detail.html', {
        'dataset': dataset
    })


def cari_dataset_sheet(dataset_awal, nama_sheet):

    # Mengambil nama file Excel asli
    nama_asli = nama_file_asli(dataset_awal)

    # Mencari Sheet berdasarkan nama file yang sama
    se_file = Dataset.objects.filter(
        nama_file=f'{nama_sheet} - {nama_asli}'
    ).order_by('-tanggal_upload').first()

    terbaru = _sheet_terbaru(nama_sheet)

    # File yang dibuka tidak memuat sheet ini: pakai unggahan terbaru
    if se_file is None:
        return terbaru

    # Ada unggahan susulan (file tanpa sheet utama) yang lebih baru: pakai itu
    if (terbaru.tanggal_upload > se_file.tanggal_upload
            and not _file_punya_sheet_utama(terbaru)):
        return terbaru

    return se_file


def jenis_narkoba(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        'Kasus Berdasarkan Jenis'
    )

    if dataset is None:
        messages.error(request, 'Sheet Kasus Berdasarkan Jenis tidak ditemukan.')
        return redirect('home')

    return render(request, 'dashboard/jenis_narkoba.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def barang_bukti(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_BARANG_BUKTI
    )

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_BARANG_BUKTI} tidak ditemukan. '
            'Unggah ulang file Excel yang memuat sheet tersebut.'
        )
        return redirect('home')

    return render(request, 'dashboard/barang_bukti.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def napi_tahanan(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_NAPI_TAHANAN
    )

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_NAPI_TAHANAN} tidak ditemukan. '
            'Unggah ulang file Excel yang memuat sheet tersebut.'
        )
        return redirect('home')

    return render(request, 'dashboard/napi_tahanan.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })

def tindak_pidana(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset_tppu = cari_dataset_sheet(dataset_awal, 'TPPU')

    if dataset_tppu is None:
        messages.error(
            request,
            'Data Sheet TPPU tidak ditemukan.'
        )
        return redirect('home')

    return render(request, 'dashboard/tindak_pidana.html', {
        'dataset': dataset_tppu,
        'dataset_awal': dataset_awal
    })


def tersangka(request, dataset_id):

    dataset_awal = get_object_or_404(Dataset, pk=dataset_id)

    dataset_tersangka = cari_dataset_sheet(dataset_awal, 'Tersangka Perprovinsi')

    if dataset_tersangka is None:
        messages.error(
            request,
            'Data Sheet Tersangka tidak ditemukan.'
        )
        return redirect('home')

    return render(request, 'dashboard/tersangka.html', {
        'dataset': dataset_tersangka,
        'dataset_awal': dataset_awal
    })


def tersangka_jenis(request, dataset_id):

    dataset_awal = get_object_or_404(Dataset, pk=dataset_id)

    dataset = cari_dataset_sheet(
        dataset_awal,
        'Tersangka Berdasarkan Jenis'
    )

    if dataset is None:
        messages.error(request, 'Sheet Tersangka Berdasarkan Jenis tidak ditemukan.')
        return redirect('home')

    return render(request, 'dashboard/tersangka_jenis.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })

def tersangka_kategori(request, dataset_id):

    dataset_awal = get_object_or_404(Dataset, pk=dataset_id)

    dataset = cari_dataset_sheet(
        dataset_awal,
        'Tersangka Perkategori'
    )

    if dataset is None:
        messages.error(request, 'Sheet Tersangka Perkategori tidak ditemukan.')
        return redirect('home')

    return render(request, 'dashboard/tersangka_kategori.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })

def peran(request, dataset_id):

    dataset_awal = get_object_or_404(Dataset, pk=dataset_id)

    dataset = cari_dataset_sheet(
        dataset_awal,
        'Peran'
    )

    if dataset is None:
        messages.error(request, 'Sheet Peran tidak ditemukan.')
        return redirect('home')

    return render(request, 'dashboard/peran.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })

def jenis_kelamin(request, dataset_id):

    dataset_awal = get_object_or_404(Dataset, pk=dataset_id)

    dataset = cari_dataset_sheet(
        dataset_awal,
        'Jenis Kelamin'
    )

    if dataset is None:
        messages.error(request, 'Sheet Jenis Kelamin tidak ditemukan.')
        return redirect('home')

    return render(request, 'dashboard/jenis_kelamin.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })

def kelompok_umur(request, dataset_id):

    dataset_awal = get_object_or_404(Dataset, pk=dataset_id)

    dataset = cari_dataset_sheet(
        dataset_awal,
        'Kelompok Umur'
    )

    if dataset is None:
        messages.error(request, 'Sheet Kelompok Umur tidak ditemukan.')
        return redirect('home')

    return render(request, 'dashboard/kelompok_umur.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })

def kewarganegaraan(request, dataset_id):

    dataset_awal = get_object_or_404(Dataset, pk=dataset_id)

    dataset = cari_dataset_sheet(
        dataset_awal,
        'Kewarganegaraan'
    )

    if dataset is None:
        messages.error(request, 'Sheet Kewarganegaraan tidak ditemukan.')
        return redirect('home')

    return render(request, 'dashboard/kewarganegaraan.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })

def pekerjaan(request, dataset_id):

    dataset_awal = get_object_or_404(Dataset, pk=dataset_id)

    dataset = cari_dataset_sheet(
        dataset_awal,
        'Pekerjaan'
    )

    if dataset is None:
        messages.error(request, 'Sheet Pekerjaan tidak ditemukan.')
        return redirect('home')

    return render(request, 'dashboard/pekerjaan.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })

def tingkat_pendidikan(request, dataset_id):

    dataset_awal = get_object_or_404(Dataset, pk=dataset_id)

    dataset = cari_dataset_sheet(
        dataset_awal,
        'Tingkat Pendidikan'
    )

    if dataset is None:
        messages.error(request, 'Sheet Tingkat Pendidikan tidak ditemukan.')
        return redirect('home')

    return render(request, 'dashboard/tingkat_pendidikan.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })

def tahanan_bnn(request, dataset_id):

    dataset_awal = get_object_or_404(Dataset, pk=dataset_id)

    dataset = cari_dataset_sheet(
        dataset_awal,
        'Tahanan per Wilayah'
    )

    if dataset is None:
        messages.error(request, 'Sheet Tahanan per Wilayah tidak ditemukan.')
        return redirect('home')

    return render(request, 'dashboard/tahanan_bnn.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })

def tat(request, dataset_id):

    dataset_awal = get_object_or_404(Dataset, pk=dataset_id)

    dataset = cari_dataset_sheet(
        dataset_awal,
        'TAT per Wilayah'
    )

    if dataset is None:
        messages.error(request, 'Sheet TAT per Wilayah tidak ditemukan.')
        return redirect('home')

    return render(request, 'dashboard/tat.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


# ============================================================
# BIDANG PENCEGAHAN
# ============================================================




def pencegahan(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_PENCEGAHAN
    )

    # Bidang Pencegahan diunggah sebagai file tersendiri. Bila id yang dibuka
    # milik file bidang lain (mis. link lama dari sidebar), pakai data
    # Pencegahan terbaru.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_PENCEGAHAN} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_PENCEGAHAN} tidak ditemukan. '
            'Upload file Excel Bidang Pencegahan di Halaman Utama '
            '(pilih Bidang Pencegahan).'
        )
        return redirect('home')

    return render(request, 'dashboard/pencegahan.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def pencegahan_terbaru(request):
    """Menu sidebar: buka dashboard Pencegahan dari data terbaru bidang ini."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_PENCEGAHAN} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Bidang Pencegahan. '
            'Upload file Excel-nya di Halaman Utama (pilih Bidang Pencegahan).'
        )
        return redirect('home')

    return redirect('pencegahan', pk=dataset.id)

def diseminasi_media(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_DISEMINASI_MEDIA
    )

    # Sheet ini berada di file Excel Bidang Pencegahan. Bila id yang dibuka
    # milik file bidang lain, pakai file Pencegahan terbaru lalu cari sheet-nya.
    if dataset is None:
        file_pencegahan = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_PENCEGAHAN} - '
        ).order_by('-tanggal_upload').first()

        if file_pencegahan is not None:
            dataset = cari_dataset_sheet(file_pencegahan, SHEET_DISEMINASI_MEDIA)

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_DISEMINASI_MEDIA} tidak ditemukan. '
            'Upload file Excel Bidang Pencegahan di Halaman Utama '
            '(pilih Bidang Pencegahan).'
        )
        return redirect('home')

    return render(request, 'dashboard/diseminasi_media.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def diseminasi_media_terbaru(request):
    """Menu sidebar: buka dashboard Diseminasi Informasi Media dari data terbaru."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_DISEMINASI_MEDIA} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Bidang Pencegahan. '
            'Upload file Excel-nya di Halaman Utama (pilih Bidang Pencegahan).'
        )
        return redirect('home')

    return redirect('diseminasi_media', pk=dataset.id)

def relawan_anti(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_RELAWAN_ANTI
    )

    # Sheet ini berada di file Excel Bidang Pencegahan. Bila id yang dibuka
    # milik file bidang lain, pakai file Pencegahan terbaru lalu cari sheet-nya.
    if dataset is None:
        file_pencegahan = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_PENCEGAHAN} - '
        ).order_by('-tanggal_upload').first()

        if file_pencegahan is not None:
            dataset = cari_dataset_sheet(file_pencegahan, SHEET_RELAWAN_ANTI)

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_RELAWAN_ANTI} tidak ditemukan. '
            'Upload file Excel Bidang Pencegahan di Halaman Utama '
            '(pilih Bidang Pencegahan).'
        )
        return redirect('home')

    return render(request, 'dashboard/relawan_anti.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def relawan_anti_terbaru(request):
    """Menu sidebar: buka dashboard Relawan Anti dari data terbaru bidang ini."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_RELAWAN_ANTI} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Bidang Pencegahan. '
            'Upload file Excel-nya di Halaman Utama (pilih Bidang Pencegahan).'
        )
        return redirect('home')

    return redirect('relawan_anti', pk=dataset.id)

# ============================================================
# BIDANG PEMBERDAYAAN
# ============================================================

def pemberdayaan(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_PEMBERDAYAAN
    )

    # Bidang Pemberdayaan Masyarakat diunggah sebagai file tersendiri. Bila id
    # yang dibuka milik file bidang lain, pakai data terbaru bidang ini.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_PEMBERDAYAAN} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_PEMBERDAYAAN} tidak ditemukan. '
            'Upload file Excel Bidang Pemberdayaan Masyarakat di Halaman Utama '
            '(pilih Bidang Pemberdayaan Masyarakat).'
        )
        return redirect('home')

    return render(request, 'dashboard/pemberdayaan.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def pemberdayaan_terbaru(request):
    """Menu sidebar: buka dashboard Pemberdayaan Masyarakat dari data terbaru."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_PEMBERDAYAAN} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Bidang Pemberdayaan Masyarakat. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Pemberdayaan Masyarakat).'
        )
        return redirect('home')

    return redirect('pemberdayaan', pk=dataset.id)


def bimtek(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_BIMTEK
    )

    # Bidang Pemberdayaan Masyarakat diunggah sebagai file tersendiri. Bila id
    # yang dibuka milik file bidang lain, pakai data terbaru bidang ini.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_BIMTEK} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_BIMTEK} tidak ditemukan. '
            'Upload file Excel Bidang Pemberdayaan Masyarakat di Halaman Utama '
            '(pilih Bidang Pemberdayaan Masyarakat).'
        )
        return redirect('home')

    return render(request, 'dashboard/bimtek.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def bimtek_terbaru(request):
    """Menu sidebar: buka dashboard Pemberdayaan Masyarakat dari data terbaru."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_BIMTEK} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Bidang Pemberdayaan Masyarakat. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Pemberdayaan Masyarakat).'
        )
        return redirect('home')

    return redirect('bimtek', pk=dataset.id)

def bangpas(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_BANGPAS
    )

    # Bidang Pemberdayaan Masyarakat diunggah sebagai file tersendiri. Bila id
    # yang dibuka milik file bidang lain, pakai data terbaru bidang ini.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_BANGPAS} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_BANGPAS} tidak ditemukan. '
            'Upload file Excel Bidang Pemberdayaan Masyarakat di Halaman Utama '
            '(pilih Bidang Pemberdayaan Masyarakat).'
        )
        return redirect('home')

    return render(request, 'dashboard/bangpas.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def bangpas_terbaru(request):
    """Menu sidebar: buka dashboard Pemberdayaan Masyarakat dari data terbaru."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_BANGPAS} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Bidang Pemberdayaan Masyarakat. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Pemberdayaan Masyarakat).'
        )
        return redirect('home')

    return redirect('bangpas', pk=dataset.id)

def urin(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_URIN
    )

    # Bidang Pemberdayaan Masyarakat diunggah sebagai file tersendiri. Bila id
    # yang dibuka milik file bidang lain, pakai data terbaru bidang ini.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_URIN} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_URIN} tidak ditemukan. '
            'Upload file Excel Bidang Pemberdayaan Masyarakat di Halaman Utama '
            '(pilih Bidang Pemberdayaan Masyarakat).'
        )
        return redirect('home')

    return render(request, 'dashboard/urin.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def urin_terbaru(request):
    """Menu sidebar: buka dashboard Pemberdayaan Masyarakat dari data terbaru."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_URIN} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Bidang Pemberdayaan Masyarakat. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Pemberdayaan Masyarakat).'
        )
        return redirect('home')

    return redirect('urin', pk=dataset.id)

def petani(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_PETANI
    )

    # Bidang Pemberdayaan Masyarakat diunggah sebagai file tersendiri. Bila id
    # yang dibuka milik file bidang lain, pakai data terbaru bidang ini.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_PETANI} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_PETANI} tidak ditemukan. '
            'Upload file Excel Bidang Pemberdayaan Masyarakat di Halaman Utama '
            '(pilih Bidang Pemberdayaan Masyarakat).'
        )
        return redirect('home')

    return render(request, 'dashboard/petani.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def petani_terbaru(request):
    """Menu sidebar: buka dashboard Pemberdayaan Masyarakat dari data terbaru."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_PETANI} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Bidang Pemberdayaan Masyarakat. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Pemberdayaan Masyarakat).'
        )
        return redirect('home')

    return redirect('petani', pk=dataset.id)

def profesi_perkotaan(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_PROFESI_PERKOTAAN
    )

    # Bidang Pemberdayaan Masyarakat diunggah sebagai file tersendiri. Bila id
    # yang dibuka milik file bidang lain, pakai data terbaru bidang ini.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_PROFESI_PERKOTAAN} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_PROFESI_PERKOTAAN} tidak ditemukan. '
            'Upload file Excel Bidang Pemberdayaan Masyarakat di Halaman Utama '
            '(pilih Bidang Pemberdayaan Masyarakat).'
        )
        return redirect('home')

    return render(request, 'dashboard/profesi_perkotaan.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def profesi_perkotaan_terbaru(request):
    """Menu sidebar: buka dashboard Pemberdayaan Masyarakat dari data terbaru."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_PROFESI_PERKOTAAN} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Bidang Pemberdayaan Masyarakat. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Pemberdayaan Masyarakat).'
        )
        return redirect('home')

    return redirect('profesi_perkotaan', pk=dataset.id)

def intervensi(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_INTERVENSI
    )

    # Bidang Pemberdayaan Masyarakat diunggah sebagai file tersendiri. Bila id
    # yang dibuka milik file bidang lain, pakai data terbaru bidang ini.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_INTERVENSI} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_INTERVENSI} tidak ditemukan. '
            'Upload file Excel Bidang Pemberdayaan Masyarakat di Halaman Utama '
            '(pilih Bidang Pemberdayaan Masyarakat).'
        )
        return redirect('home')

    return render(request, 'dashboard/intervensi.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def intervensi_terbaru(request):
    """Menu sidebar: buka dashboard Pemberdayaan Masyarakat dari data terbaru."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_INTERVENSI} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Bidang Pemberdayaan Masyarakat. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Pemberdayaan Masyarakat).'
        )
        return redirect('home')

    return redirect('intervensi', pk=dataset.id)


# ============================================================
# BIDANG REHABILITASI
# ============================================================

def rehabilitasi(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_REHABILITASI
    )

    # Bidang Rehabilitasi diunggah sebagai file tersendiri. Bila id
    # yang dibuka milik file bidang lain, pakai data terbaru bidang ini.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_REHABILITASI} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_REHABILITASI} tidak ditemukan. '
            'Upload file Excel Rehabilitasi di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return render(request, 'dashboard/rehabilitasi.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def rehabilitasi_terbaru(request):
    """Menu sidebar: buka dashboard Rehabilitasi dari data terbaru."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_REHABILITASI} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Bidang Rehabilitasi. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return redirect('rehabilitasi', pk=dataset.id)

def rehab_jenis(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_REHAB_JENIS
    )

    # Bidang Rehabilitasi diunggah sebagai file tersendiri. Bila id
    # yang dibuka milik file bidang lain, pakai data terbaru bidang ini.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_REHAB_JENIS} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_REHAB_JENIS} tidak ditemukan. '
            'Upload file Excel Bidang Rehabilitasi di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return render(request, 'dashboard/rehab_jenis.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def rehab_jenis_terbaru(request):
    """Menu sidebar: buka dashboard Rehabilitasi dari data terbaru."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_REHAB_JENIS} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Bidang Rehabilitasi. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return redirect('rehab_jenis', pk=dataset.id)

def rehab_kelamin(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_REHAB_KELAMIN
    )

    # Bidang Rehabilitasi diunggah sebagai file tersendiri. Bila id
    # yang dibuka milik file bidang lain, pakai data terbaru bidang ini.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_REHAB_KELAMIN} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_REHAB_KELAMIN} tidak ditemukan. '
            'Upload file Excel Bidang Rehabilitasi di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return render(request, 'dashboard/rehab_kelamin.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def rehab_kelamin_terbaru(request):
    """Menu sidebar: buka dashboard Rehabilitasi dari data terbaru."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_REHAB_KELAMIN} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Bidang Rehabilitasi. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return redirect('rehab_kelamin', pk=dataset.id)

def rehab_usia(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_REHAB_USIA
    )

    # Bidang Rehabilitasi diunggah sebagai file tersendiri. Bila id
    # yang dibuka milik file bidang lain, pakai data terbaru bidang ini.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_REHAB_USIA} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_REHAB_USIA} tidak ditemukan. '
            'Upload file Excel Bidang Rehabilitasi di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return render(request, 'dashboard/rehab_usia.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def rehab_usia_terbaru(request):
    """Menu sidebar: buka dashboard Rehabilitasi dari data terbaru."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_REHAB_USIA} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Bidang Rehabilitasi. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return redirect('rehab_usia', pk=dataset.id)

def rehab_pendidikan(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_REHAB_PENDIDIKAN
    )

    # Bidang Rehabilitasi diunggah sebagai file tersendiri. Bila id
    # yang dibuka milik file bidang lain, pakai data terbaru bidang ini.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_REHAB_PENDIDIKAN} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_REHAB_PENDIDIKAN} tidak ditemukan. '
            'Upload file Excel Bidang Rehabilitasi di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return render(request, 'dashboard/rehab_pendidikan.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def rehab_pendidikan_terbaru(request):
    """Menu sidebar: buka dashboard Rehabilitasi dari data terbaru."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_REHAB_PENDIDIKAN} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Rehabilitasi. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return redirect('rehab_pendidikan', pk=dataset.id)

def rehab_pekerjaan(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_REHAB_PEKERJAAN
    )

    # Bidang Rehabilitasi diunggah sebagai file tersendiri. Bila id
    # yang dibuka milik file bidang lain, pakai data terbaru bidang ini.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_REHAB_PEKERJAAN} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_REHAB_PEKERJAAN} tidak ditemukan. '
            'Upload file Excel Bidang Rehabilitasi di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return render(request, 'dashboard/rehab_pekerjaan.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def rehab_pekerjaan_terbaru(request):
    """Menu sidebar: buka dashboard Rehabilitasi dari data terbaru."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_REHAB_PEKERJAAN} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Rehabilitasi. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return redirect('rehab_pekerjaan', pk=dataset.id)

def rehab_kawin(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_REHAB_KAWIN
    )

    # Bidang Rehabilitasi diunggah sebagai file tersendiri. Bila id
    # yang dibuka milik file bidang lain, pakai data terbaru bidang ini.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_REHAB_KAWIN} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_REHAB_KAWIN} tidak ditemukan. '
            'Upload file Excel Bidang Rehabilitasi di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return render(request, 'dashboard/rehab_kawin.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def rehab_kawin_terbaru(request):
    """Menu sidebar: buka dashboard Rehabilitasi dari data terbaru."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_REHAB_KAWIN} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Bidang Rehabilitasi. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return redirect('rehab_kawin', pk=dataset.id)

def rehab_fasilitas(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_REHAB_FASILITAS
    )

    # Bidang Rehabilitasi diunggah sebagai file tersendiri. Bila id
    # yang dibuka milik file bidang lain, pakai data terbaru bidang ini.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_REHAB_FASILITAS} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_REHAB_FASILITAS} tidak ditemukan. '
            'Upload file Excel Bidang Rehabilitasi di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return render(request, 'dashboard/rehab_fasilitas.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def rehab_fasilitas_terbaru(request):
    """Menu sidebar: buka dashboard Rehabilitasi dari data terbaru."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_REHAB_FASILITAS} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Bidang Rehabilitasi. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return redirect('rehab_fasilitas', pk=dataset.id)

def rehab_rujukan(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_REHAB_RUJUKAN
    )

    # Bidang Rehabilitasi diunggah sebagai file tersendiri. Bila id
    # yang dibuka milik file bidang lain, pakai data terbaru bidang ini.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_REHAB_RUJUKAN} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_REHAB_RUJUKAN} tidak ditemukan. '
            'Upload file Excel Bidang Rehabilitasi di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return render(request, 'dashboard/rehab_rujukan.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def rehab_rujukan_terbaru(request):
    """Menu sidebar: buka dashboard Rehabilitasi dari data terbaru."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_REHAB_RUJUKAN} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Bidang Rehabilitasi. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return redirect('rehab_rujukan', pk=dataset.id)



def agen_pemulihan(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_AGEN_PEMULIHAN
    )

    # Agen Pemulihan diunggah sebagai file tersendiri. Bila id yang
    # dibuka milik file bidang lain, pakai data terbaru bidang ini.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_AGEN_PEMULIHAN} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_AGEN_PEMULIHAN} tidak ditemukan. '
            'Upload file Excel Agen Pemulihan di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return render(request, 'dashboard/agen_pemulihan.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def agen_pemulihan_terbaru(request):
    """Menu sidebar: buka dashboard Agen Pemulihan dari data terbaru."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_AGEN_PEMULIHAN} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Agen Pemulihan. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return redirect('agen_pemulihan', pk=dataset.id)



def hiv_aids(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_HIV_AIDS
    )

    # HIV/AIDS diunggah sebagai file tersendiri. Bila id yang dibuka
    # milik file bidang lain, pakai data terbaru bidang ini.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_HIV_AIDS} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_HIV_AIDS} tidak ditemukan. '
            'Upload file Excel HIV/AIDS di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return render(request, 'dashboard/hiv_aids.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def hiv_aids_terbaru(request):
    """Menu sidebar: buka dashboard HIV/AIDS dari data terbaru."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_HIV_AIDS} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data HIV/AIDS. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return redirect('hiv_aids', pk=dataset.id)

def rehabilitasi_sosial(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_REHABILITASI_SOSIAL
    )

    # Rehabilitasi Sosial diunggah sebagai file tersendiri. Bila id yang
    # dibuka milik file bidang lain, pakai data terbaru bidang ini.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_REHABILITASI_SOSIAL} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_REHABILITASI_SOSIAL} tidak ditemukan. '
            'Upload file Excel Rehabilitasi Sosial di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return render(request, 'dashboard/rehabilitasi_sosial.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def rehabilitasi_sosial_terbaru(request):
    """Menu sidebar: buka dashboard Rehabilitasi Sosial dari data terbaru."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_REHABILITASI_SOSIAL} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Rehabilitasi Sosial. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Rehabilitasi).'
        )
        return redirect('home')

    return redirect('rehabilitasi_sosial', pk=dataset.id)

# ============================================================
# TRIWULANAN
# ============================================================

# ============================================================
# BIDANG PEMBERANTASAN (TRIWULANANA)
# ============================================================
def detail_triwulan(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_TW_PEMBERANTASAN
    )

    # Data triwulanan diunggah sebagai file tersendiri. Bila id yang dibuka
    # milik file lain, pakai data triwulanan terbaru.
    if dataset is None:
            dataset = Dataset.objects.filter(
                nama_file__startswith=f'{SHEET_TW_PEMBERANTASAN} - '
            ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_TW_PEMBERANTASAN} tidak ditemukan. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Pemberantasan (Triwulanan)).'
        )
        return redirect('home')

    return render(request, 'dashboard/detail_triwulan.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def detail_triwulan_terbaru(request):
    """Untuk menu/tombol yang tidak punya id dataset."""

    dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_TW_PEMBERANTASAN} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Kasus Triwulanan. '
            'Upload file Excel-nya di Halaman Utama.'
        )
        return redirect('home')

    return redirect('detail_triwulan', pk=dataset.id)

def tersangka_tw(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_TERSANGKA_TW
    )

    # Data triwulanan diunggah sebagai file tersendiri.
    # Bila ID yang dibuka milik file lain, gunakan data terbaru.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_TERSANGKA_TW} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_TERSANGKA_TW} tidak ditemukan. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Pemberantasan (Triwulanan)).'
        )
        return redirect('home')

    return render(request, 'dashboard/tersangka_tw.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def tersangka_tw_terbaru(request):
    """Untuk menu Tersangka per Provinsi Triwulanan tanpa ID dataset."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_TERSANGKA_TW} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Tersangka Triwulanan. '
            'Upload file Excel-nya di Halaman Utama.'
        )
        return redirect('home')

    return redirect('tersangka_tw', pk=dataset.id)


def tersangka_jenis_tw(request, pk):
    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_TERSANGKA_JENIS_TW
    )

    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_TERSANGKA_JENIS_TW} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_TERSANGKA_JENIS_TW} tidak ditemukan. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Pemberantasan (Triwulanan)).'
        )
        return redirect('home')

    return render(request, 'dashboard/tersangka_jenis_tw.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def tersangka_jenis_tw_terbaru(request):
    """Untuk menu Tersangka Berdasarkan Jenis Triwulanan tanpa ID dataset."""
    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_TERSANGKA_JENIS_TW} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Tersangka Berdasarkan Jenis Triwulanan. '
            'Upload file Excel-nya di Halaman Utama.'
        )
        return redirect('home')

    return redirect('tersangka_jenis_tw', pk=dataset.id)

def jenis_kelamin_tw(request, pk):
    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_JENIS_KELAMIN_TW
    )

    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_JENIS_KELAMIN_TW} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_JENIS_KELAMIN_TW} tidak ditemukan. '
            'Upload file Excel-nya di Portal Triwulanan '
            '(pilih Bidang Pemberantasan (Triwulanan)).'
        )
        return redirect('home_triwulan')

    return render(request, 'dashboard/jenis_kelamin_tw.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def jenis_kelamin_tw_terbaru(request):
    """Untuk menu Jenis Kelamin Triwulanan tanpa ID dataset."""
    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_JENIS_KELAMIN_TW} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Jenis Kelamin Triwulanan. '
            'Upload file Excel-nya di Portal Triwulanan.'
        )
        return redirect('home_triwulan')

    return redirect('jenis_kelamin_tw', pk=dataset.id)


def kewarganegaraan_tw(request, pk):
    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_KEWARGANEGARAAN_TW
    )

    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_KEWARGANEGARAAN_TW} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_KEWARGANEGARAAN_TW} tidak ditemukan. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Pemberantasan (Triwulanan)).'
        )
        return redirect('home')

    return render(request, 'dashboard/kewarganegaraan_tw.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def kewarganegaraan_tw_terbaru(request):
    """Untuk menu Kewarganegaraan Triwulanan tanpa ID dataset."""
    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_KEWARGANEGARAAN_TW} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Kewarganegaraan Triwulanan. '
            'Upload file Excel-nya di Halaman Utama.'
        )
        return redirect('home')

    return redirect('kewarganegaraan_tw', pk=dataset.id)

def tingkat_pendidikan_tw(request, pk):
    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_TINGKAT_PENDIDIKAN_TW
    )

    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_TINGKAT_PENDIDIKAN_TW} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_TINGKAT_PENDIDIKAN_TW} tidak ditemukan. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Pemberantasan (Triwulanan)).'
        )
        return redirect('home')

    return render(request, 'dashboard/tingkat_pendidikan_tw.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def tingkat_pendidikan_tw_terbaru(request):
    """Untuk menu Tingkat Pendidikan Triwulanan tanpa ID dataset."""
    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_TINGKAT_PENDIDIKAN_TW} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Tingkat Pendidikan Triwulanan. '
            'Upload file Excel-nya di Halaman Utama.'
        )
        return redirect('home')

    return redirect('tingkat_pendidikan_tw', pk=dataset.id)

def kelompok_usia_tw(request, pk):
    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_KELOMPOK_USIA_TW
    )

    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_KELOMPOK_USIA_TW} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_KELOMPOK_USIA_TW} tidak ditemukan. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Pemberantasan (Triwulanan)).'
        )
        return redirect('home')

    return render(request, 'dashboard/kelompok_usia_tw.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def kelompok_usia_tw_terbaru(request):
    """Untuk menu Kelompok Usia Triwulanan tanpa ID dataset."""
    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_KELOMPOK_USIA_TW} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Kelompok Usia Triwulanan. '
            'Upload file Excel-nya di Halaman Utama.'
        )
        return redirect('home')

    return redirect('kelompok_usia_tw', pk=dataset.id)

def pekerjaan_tw(request, pk):
    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_PEKERJAAN_TW
    )

    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_PEKERJAAN_TW} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_PEKERJAAN_TW} tidak ditemukan. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Pemberantasan (Triwulanan)).'
        )
        return redirect('home')

    return render(request, 'dashboard/pekerjaan_tw.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def pekerjaan_tw_terbaru(request):
    """Untuk menu Pekerjaan Triwulanan tanpa ID dataset."""
    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_PEKERJAAN_TW} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Pekerjaan Triwulanan. '
            'Upload file Excel-nya di Halaman Utama.'
        )
        return redirect('home')

    return redirect('pekerjaan_tw', pk=dataset.id)

def peran_tw(request, pk):
    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_PERAN_TW
    )

    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_PERAN_TW} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_PERAN_TW} tidak ditemukan. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Pemberantasan (Triwulanan)).'
        )
        return redirect('home')

    return render(request, 'dashboard/peran_tw.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def peran_tw_terbaru(request):
    """Untuk menu Peran Triwulanan tanpa ID dataset."""
    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_PERAN_TW} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Peran Triwulanan. '
            'Upload file Excel-nya di Halaman Utama.'
        )
        return redirect('home')

    return redirect('peran_tw', pk=dataset.id)


def barang_bukti_tw(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_BARANG_BUKTI_TW
    )

    # Data triwulanan diunggah sebagai file tersendiri.
    # Bila ID yang dibuka milik file lain, gunakan data terbaru.
    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_BARANG_BUKTI_TW} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_BARANG_BUKTI_TW} tidak ditemukan. '
            'Upload file Excel-nya di Halaman Utama '
            '(pilih Bidang Pemberantasan (Triwulanan)).'
        )
        return redirect('home')

    return render(request, 'dashboard/barang_bukti_tw.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def barang_bukti_tw_terbaru(request):
    """Untuk menu Barang Bukti Triwulanan tanpa ID dataset."""

    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_BARANG_BUKTI_TW} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Barang Bukti Triwulanan. '
            'Upload file Excel-nya di Halaman Utama.'
        )
        return redirect('home')

    return redirect('barang_bukti_tw', pk=dataset.id)


def _dataset_jenis_triwulan_terbaru():
    """Data Jenis Narkoba Triwulanan yang paling baru diunggah."""

    return Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_JENIS_TW} - '
    ).order_by('-tanggal_upload').first()


def jenis_narkoba_triwulan(request, pk):

    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_JENIS_TW
    )

    # Bila id yang dibuka milik file lain, pakai data jenis triwulanan terbaru.
    if dataset is None:
        dataset = _dataset_jenis_triwulan_terbaru()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_JENIS_TW} tidak ditemukan. '
            'Upload file Excel yang memuat sheet tersebut di Halaman Utama '
            '(pilih Bidang Pemberantasan (Triwulanan)).'
        )
        return redirect('home')

    return render(request, 'dashboard/jenis_narkoba_triwulan.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def jenis_narkoba_triwulan_terbaru(request):
    """Untuk menu sidebar dan tombol yang tidak punya id dataset."""

    dataset = _dataset_jenis_triwulan_terbaru()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Jenis Narkoba Triwulanan. '
            'Upload file Excel-nya di Halaman Utama.'
        )
        return redirect('home')

    return redirect('jenis_narkoba_triwulan', pk=dataset.id)


def tahanan_tw(request, pk):
    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_TAHANAN_TW
    )

    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_TAHANAN_TW} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_TAHANAN_TW} tidak ditemukan. '
            'Upload file Excel-nya di Portal Triwulanan '
            '(pilih Bidang Pemberantasan (Triwulanan)).'
        )
        return redirect('home_triwulan')

    return render(request, 'dashboard/tahanan_tw.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def tahanan_tw_terbaru(request):
    """Untuk menu Tahanan BNN Triwulanan tanpa ID dataset."""
    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_TAHANAN_TW} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Tahanan BNN Triwulanan. '
            'Upload file Excel-nya di Portal Triwulanan.'
        )
        return redirect('home_triwulan')

    return redirect('tahanan_tw', pk=dataset.id)

def napi_tahanan_tw(request, pk):
    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_NAPI_TAHANAN_TW
    )

    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_NAPI_TAHANAN_TW} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_NAPI_TAHANAN_TW} tidak ditemukan. '
            'Upload file Excel-nya di Portal Triwulanan.'
        )
        return redirect('home_triwulan')

    return render(request, 'dashboard/napi_tahanan_tw.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def napi_tahanan_tw_terbaru(request):
    """Untuk menu Napi & Tahanan Triwulanan tanpa ID dataset."""
    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_NAPI_TAHANAN_TW} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Napi dan Tahanan Triwulanan. '
            'Upload file Excel-nya di Portal Triwulanan.'
        )
        return redirect('home_triwulan')

    return redirect('napi_tahanan_tw', pk=dataset.id)

# ============================================================
# BIDANG PEMBERDAYAAN MASYARAKAT (TRIWULANANA)
# ============================================================

def pemberdayaan_triwulan(request, pk):
    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_URIN_TW
    )

    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_URIN_TW} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_URIN_TW} tidak ditemukan. '
            'Upload file Excel-nya di Portal Triwulanan.'
        )
        return redirect('home_triwulan')

    return render(request, 'dashboard/urin_tw.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def pemberdayaan_triwulan_terbaru(request):
    """Untuk menu Tes Urin / Pemberdayaan Triwulanan tanpa ID dataset."""
    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_URIN_TW} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Tes Urin Triwulanan. '
            'Upload file Excel-nya di Portal Triwulanan.'
        )
        return redirect('home_triwulan')

    return redirect('pemberdayaan_triwulan', pk=dataset.id)


def bangpas_tw(request, pk):
    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_BANGPAS_TW
    )

    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_BANGPAS_TW} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_BANGPAS_TW} tidak ditemukan. '
            'Upload file Excel-nya di Portal Triwulanan.'
        )
        return redirect('home_triwulan')

    return render(request, 'dashboard/bangpas_tw.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def bangpas_tw_terbaru(request):
    """Untuk menu Pengembangan Kapasitas Triwulanan tanpa ID dataset."""
    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_BANGPAS_TW} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Pengembangan Kapasitas Triwulanan. '
            'Upload file Excel-nya di Portal Triwulanan.'
        )
        return redirect('home_triwulan')

    return redirect('bangpas_tw', pk=dataset.id)

# ============================================================
# BIDANG PENCEGAHAN (TRIWULANANA)
# ============================================================

def pencegahan_triwulan(request, pk):
    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_PENCEGAHAN_TW
    )

    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_PENCEGAHAN_TW} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_PENCEGAHAN_TW} tidak ditemukan. '
            'Upload file Excel-nya di Portal Triwulanan.'
        )
        return redirect('home_triwulan')

    return render(request, 'dashboard/pencegahan_tw.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
    })


def pencegahan_triwulan_terbaru(request):
    """Untuk menu Bidang Pencegahan Triwulanan tanpa ID dataset."""
    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_PENCEGAHAN_TW} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Bidang Pencegahan Triwulanan. '
            'Upload file Excel-nya di Portal Triwulanan.'
        )
        return redirect('home_triwulan')

    return redirect('pencegahan_triwulan', pk=dataset.id)
# ============================================================
# BIDANG REHABILITASI (TRIWULANANA)
# ============================================================
def rehabilitasi_triwulan(request, pk):
    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_REHABILITASI_TW
    )

    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_REHABILITASI_TW} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_REHABILITASI_TW} tidak ditemukan. '
            'Upload file Excel-nya di Portal Triwulanan.'
        )
        return redirect('home_triwulan')

    return render(request, 'dashboard/rehabilitasi_triwulan.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
        'nav_id': dataset_awal.id,
    })


def rehabilitasi_triwulan_terbaru(request):
    """Untuk menu Bidang Rehabilitasi Triwulanan tanpa ID dataset."""
    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_REHABILITASI_TW} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Bidang Rehabilitasi Triwulanan. '
            'Upload file Excel-nya di Portal Triwulanan.'
        )
        return redirect('home_triwulan')

    return redirect('rehabilitasi_triwulan', pk=dataset.id)


def rehab_kelamin_tw(request, pk):
    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_REHAB_KELAMIN_TW
    )

    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_REHAB_KELAMIN_TW} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_REHAB_KELAMIN_TW} tidak ditemukan. '
            'Upload file Excel-nya di Portal Triwulanan.'
        )
        return redirect('home_triwulan')

    return render(request, 'dashboard/rehab_kelamin_tw.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
        'nav_id': dataset_awal.id,
    })


def rehab_kelamin_tw_terbaru(request):
    """Untuk menu Jenis Kelamin (Bidang Rehabilitasi Triwulanan) tanpa ID dataset."""
    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_REHAB_KELAMIN_TW} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Jenis Kelamin Bidang Rehabilitasi Triwulanan. '
            'Upload file Excel-nya di Portal Triwulanan.'
        )
        return redirect('home_triwulan')

    return redirect('rehab_kelamin_tw', pk=dataset.id)

def rehab_usia_tw(request, pk):
    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_REHAB_USIA_TW
    )

    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_REHAB_USIA_TW} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_REHAB_USIA_TW} tidak ditemukan. '
            'Upload file Excel-nya di Portal Triwulanan.'
        )
        return redirect('home_triwulan')

    return render(request, 'dashboard/rehab_usia_tw.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
        'nav_id': dataset_awal.id,
    })


def rehab_usia_tw_terbaru(request):
    """Untuk menu Kelompok Usia (Bidang Rehabilitasi Triwulanan) tanpa ID dataset."""
    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_REHAB_USIA_TW} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Kelompok Usia Bidang Rehabilitasi Triwulanan. '
            'Upload file Excel-nya di Portal Triwulanan.'
        )
        return redirect('home_triwulan')

    return redirect('rehab_usia_tw', pk=dataset.id)

def rehab_pendidikan_tw(request, pk):
    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_REHAB_PENDIDIKAN_TW
    )

    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_REHAB_PENDIDIKAN_TW} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_REHAB_PENDIDIKAN_TW} tidak ditemukan. '
            'Upload file Excel-nya di Portal Triwulanan.'
        )
        return redirect('home_triwulan')

    return render(request, 'dashboard/rehab_pendidikan_tw.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
        'nav_id': dataset_awal.id,
    })


def rehab_pendidikan_tw_terbaru(request):
    """Untuk menu Pendidikan (Bidang Rehabilitasi Triwulanan) tanpa ID dataset."""
    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_REHAB_PENDIDIKAN_TW} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Pendidikan Bidang Rehabilitasi Triwulanan. '
            'Upload file Excel-nya di Portal Triwulanan.'
        )
        return redirect('home_triwulan')

    return redirect('rehab_pendidikan_tw', pk=dataset.id)

def rehab_pekerjaan_tw(request, pk):
    dataset_awal = get_object_or_404(Dataset, pk=pk)

    dataset = cari_dataset_sheet(
        dataset_awal,
        SHEET_REHAB_PEKERJAAN_TW
    )

    if dataset is None:
        dataset = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_REHAB_PEKERJAAN_TW} - '
        ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            f'Sheet {SHEET_REHAB_PEKERJAAN_TW} tidak ditemukan. '
            'Upload file Excel-nya di Portal Triwulanan.'
        )
        return redirect('home_triwulan')

    return render(request, 'dashboard/rehab_pekerjaan_tw.html', {
        'dataset': dataset,
        'dataset_awal': dataset_awal,
        'nav_id': dataset_awal.id,
    })


def rehab_pekerjaan_tw_terbaru(request):
    """Untuk menu Pekerjaan (Bidang Rehabilitasi Triwulanan) tanpa ID dataset."""
    dataset = Dataset.objects.filter(
        nama_file__startswith=f'{SHEET_REHAB_PEKERJAAN_TW} - '
    ).order_by('-tanggal_upload').first()

    if dataset is None:
        messages.error(
            request,
            'Belum ada data Pekerjaan Bidang Rehabilitasi Triwulanan. '
            'Upload file Excel-nya di Portal Triwulanan.'
        )
        return redirect('home_triwulan')

    return redirect('rehab_pekerjaan_tw', pk=dataset.id)



# ================================================================


def chart_data(request, pk):

    dataset = get_object_or_404(Dataset, pk=pk)

    x_column = request.GET.get('x')
    y_column = request.GET.get('y')

    if x_column not in dataset.headers:
        return JsonResponse({'error': 'Kolom X tidak valid'}, status=400)

    if y_column not in dataset.headers:
        return JsonResponse({'error': 'Kolom Y tidak valid'}, status=400)

    hasil = {}

    for row in dataset.rows:

        kategori = str(row.get(x_column) or 'Kosong')
        nilai = pd.to_numeric(
            row.get(y_column),
            errors='coerce'
        )

        if pd.notna(nilai):
            hasil[kategori] = hasil.get(kategori, 0) + float(nilai)

    return JsonResponse({
        'labels': list(hasil.keys()),
        'values': list(hasil.values())
    })


# ============================================================
# HAPUS (User, Super Admin)
# ============================================================

@izin_required('delete')
@require_POST
def hapus_dataset(request, pk):

    dataset = get_object_or_404(Dataset, pk=pk)
    nama_file = dataset.nama_file
    sheet = _sheet_dari_nama(nama_file)

    if _adalah_sheet_excel(dataset):
        # Hapus semua sheet dari file Excel yang sama
        Dataset.objects.filter(nama_file__in=nama_semua_sheet(dataset)).delete()
    else:
        dataset.delete()

    messages.success(
        request,
        f'Dataset {nama_file} berhasil dihapus!'
    )

    tujuan_bawaan = 'home_triwulan' if sheet in SHEET_TRIWULAN else 'home'
    tujuan = request.POST.get('kembali_ke', tujuan_bawaan)
    return redirect(tujuan if tujuan in HALAMAN_KEMBALI_UPLOAD else tujuan_bawaan)


# ============================================================
# UNDUH (User, Super Admin)
# ============================================================

def _nilai_excel(nilai):
    if nilai is None or isinstance(nilai, (str, int, float, bool)):
        return nilai
    return json.dumps(nilai, ensure_ascii=False)


@izin_required('download')
def unduh_dataset(request, pk):
    """Unduh seluruh sheet dari file yang sama sebagai satu berkas Excel."""

    from openpyxl import Workbook

    dataset = get_object_or_404(Dataset, pk=pk)
    hanya_struktur = request.GET.get('mode') == 'struktur'

    wb = Workbook()
    wb.remove(wb.active)

    for nama_sheet, ds in sheet_terbaru_file(dataset):

        ws = wb.create_sheet(title=nama_sheet[:31])
        ws.append([str(h) for h in ds.headers])

        for row in ([] if hanya_struktur else ds.rows):
            ws.append([_nilai_excel(row.get(h)) for h in ds.headers])

        for i, h in enumerate(ds.headers, start=1):
            ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = \
                max(12, min(40, len(str(h)) + 4))

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    nama = nama_file_asli(dataset)
    dasar = os.path.splitext(nama)[0] or 'dataset'

    return FileResponse(
        buffer,
        as_attachment=True,
        filename=f'{dasar}_struktur.xlsx' if hanya_struktur else f'{dasar}.xlsx',
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )


# ============================================================
# EDIT (User, Super Admin)
# ============================================================

def _kolom_numerik(rows, header):
    """Kolom dianggap angka bila sebagian besar isinya angka."""
    angka = lainnya = 0

    for row in rows[:300]:
        nilai = row.get(header)

        if nilai is None or nilai == '':
            continue

        if isinstance(nilai, (int, float)) and not isinstance(nilai, bool):
            angka += 1
        else:
            lainnya += 1

    return angka > 0 and angka >= 4 * lainnya


def _ubah_nilai(teks, numerik):
    """(nilai_baru, pesan_galat)."""
    if teks is None:
        return None, None

    teks = str(teks).strip()

    if teks == '':
        return None, None

    if not numerik:
        return teks, None

    bersih = teks.replace(' ', '')

    if ',' in bersih and '.' in bersih:
        bersih = bersih.replace('.', '').replace(',', '.')
    elif ',' in bersih:
        bersih = bersih.replace(',', '.')

    try:
        angka = float(bersih)
    except ValueError:
        return None, 'harus berupa angka'

    if angka.is_integer():
        return int(angka), None

    return angka, None


def _teks_tahun(nilai):
    """2024, 2024.0, ' 2024 ' -> '2024' (None -> '')."""
    if nilai is None:
        return ''
    if isinstance(nilai, float) and nilai.is_integer():
        nilai = int(nilai)
    return str(nilai).strip()


def _kolom_tahun(headers):
    """Kolom pertama yang namanya memuat kata 'tahun' (None bila tidak ada)."""
    return next((h for h in headers if 'tahun' in str(h).lower()), None)


# Kolom yang tidak ikut dicari di kotak pencarian halaman edit
# (nama kolom, huruf kecil). Tetap tampil di tabel.
KOLOM_TANPA_PENCARIAN = {'catatan'}


def _tanpa_aksen(teks):
    """'Jawá Tengah' -> 'Jawa Tengah' (agar pencarian tidak peka aksen)."""
    return ''.join(
        c for c in unicodedata.normalize('NFKD', teks)
        if not unicodedata.combining(c)
    )


def _teks_cari(row, headers):
    """Teks baris untuk pencarian: kolom yang tampil di tabel (kecuali KOLOM_TANPA_PENCARIAN),
    huruf kecil, tanpa aksen.

    Angka ikut dicari dalam bentuk yang tampil di layar (mis. '11447,0' atau '1.234,5',
    sesuai pengaturan bahasa) maupun bentuk mentahnya ('11447.0').
    """
    bagian = []

    for h in headers:

        if str(h).strip().lower() in KOLOM_TANPA_PENCARIAN:
            continue

        v = row.get(h)

        if v is None:
            continue

        bagian.append(str(v))

        if isinstance(v, (int, float)) and not isinstance(v, bool):
            tampil = str(localize(v))
            if tampil != str(v):
                bagian.append(tampil)

    return _tanpa_aksen(' '.join(bagian).lower())


@izin_required('edit')
def edit_dataset(request, pk):

    dataset = get_object_or_404(Dataset, pk=pk)

    tab_sheet = [
        {'id': ds.id, 'nama': nama_sheet, 'aktif': ds.id == dataset.id,
         'jumlah': len(ds.rows)}
        for nama_sheet, ds in sheet_terbaru_file(dataset)
    ]

    # Bila yang dibuka bukan sheet terbaru, tetap tampilkan sheet itu sendiri
    if not any(t['aktif'] for t in tab_sheet):
        tab_sheet.append({'id': dataset.id, 'nama': dataset.nama_file,
                          'aktif': True, 'jumlah': len(dataset.rows)})

    kata_kunci = request.GET.get('q', '').strip().lower()

    pasangan = list(enumerate(dataset.rows))

    # ---- filter tahun (hanya bila sheet punya kolom tahun) ----
    kolom_tahun = _kolom_tahun(dataset.headers)
    tahun = request.GET.get('tahun', '').strip()
    daftar_tahun = []

    

    if kolom_tahun:
        unik = {_teks_tahun(r.get(kolom_tahun)) for r in dataset.rows} - {''}
        daftar_tahun = sorted(unik, key=lambda t: (not t.isdigit(), int(t) if t.isdigit() else 0, t))

        if tahun:
            pasangan = [
                (i, row) for i, row in pasangan
                if _teks_tahun(row.get(kolom_tahun)) == tahun
            ]
    else:
        tahun = ''

        unik = {_teks_tahun(r.get(kolom_tahun)) for r in dataset.rows} - {''}
    

    # Semua kata yang diketik harus ada di baris (boleh di kolom berbeda),
    # tidak peka huruf besar/kecil maupun aksen.
    if kata_kunci:

        kata = _tanpa_aksen(kata_kunci).split()
        cocok = []

        for i, row in pasangan:
            teks_baris = _teks_cari(row, dataset.headers)
            if all(k in teks_baris for k in kata):
                cocok.append((i, row))

        pasangan = cocok

    halaman = Paginator(pasangan, UKURAN_HALAMAN_EDIT).get_page(request.GET.get('page'))

    baris = [
        {'index': i, 'cells': [{'h': h, 'v': row.get(h)} for h in dataset.headers]}
        for i, row in halaman
    ]

    url_kembali = 'home_triwulan' if _sheet_dari_nama(dataset.nama_file) in SHEET_TRIWULAN else 'home'

    return render(request, 'dashboard/edit.html', {
        'dataset': dataset,
        'tab_sheet': tab_sheet,
        'baris': baris,
        'halaman': halaman,
        'q': request.GET.get('q', '').strip(),
        'nama_asli': nama_file_asli(dataset),
        'nama_sheet': _nama_sheet(dataset),
        'daftar_tahun': daftar_tahun,
        'tahun': tahun,
        'url_kembali': url_kembali,
    })




@izin_required('edit', ajax=True)
@require_POST
def ubah_baris(request, pk, index):

    dataset = get_object_or_404(Dataset, pk=pk)

    try:
        values = json.loads(request.body)['values']
        assert isinstance(values, dict)
    except Exception:
        return JsonResponse({'error': 'Data yang dikirim tidak valid.'}, status=400)

    if index < 0 or index >= len(dataset.rows):
        return JsonResponse({'error': 'Baris tidak ditemukan.'}, status=404)

    row = dict(dataset.rows[index])
    galat = {}

    for header in dataset.headers:

        if header not in values:
            continue

        nilai, pesan = _ubah_nilai(
            values[header],
            _kolom_numerik(dataset.rows, header),
        )

        if pesan:
            galat[header] = pesan
        else:
            row[header] = nilai

    if galat:
        return JsonResponse({'error': 'Ada isian yang tidak valid.', 'fields': galat}, status=400)

    dataset.rows[index] = row
    dataset.save(update_fields=['rows'])

    return JsonResponse({'ok': True, 'row': [row.get(h) for h in dataset.headers]})


@izin_required('edit', ajax=True)
@require_POST
def hapus_baris(request, pk, index):

    dataset = get_object_or_404(Dataset, pk=pk)

    if index < 0 or index >= len(dataset.rows):
        return JsonResponse({'error': 'Baris tidak ditemukan.'}, status=404)

    if len(dataset.rows) <= 1:
        return JsonResponse(
            {'error': 'Baris terakhir tidak bisa dihapus. Hapus dataset bila perlu.'},
            status=400,
        )

    del dataset.rows[index]
    dataset.save(update_fields=['rows'])

    return JsonResponse({'ok': True, 'sisa': len(dataset.rows)})


@izin_required('edit', ajax=True)
@require_POST
def tambah_baris(request, pk):
    """Tambah satu baris baru ke sheet; setiap kolom diisi lewat formulir."""

    dataset = get_object_or_404(Dataset, pk=pk)

    try:
        values = json.loads(request.body)['values']
        assert isinstance(values, dict)
    except Exception:
        return JsonResponse({'error': 'Data yang dikirim tidak valid.'}, status=400)

    row = {}
    galat = {}
    ada_isi = False

    for header in dataset.headers:

        nilai, pesan = _ubah_nilai(
            values.get(header),
            _kolom_numerik(dataset.rows, header),
        )

        if pesan:
            galat[header] = pesan
        else:
            row[header] = nilai
            if nilai is not None:
                ada_isi = True

    if galat:
        return JsonResponse({'error': 'Ada isian yang tidak valid.', 'fields': galat}, status=400)

    if not ada_isi:
        return JsonResponse({'error': 'Isi minimal satu kolom.'}, status=400)

    dataset.rows.append(row)
    dataset.save(update_fields=['rows'])

    return JsonResponse({'ok': True, 'jumlah': len(dataset.rows)})


@izin_required('edit')
@require_POST
def upload_sheet(request, pk):
    """
    Tambahkan baris dari file Excel ke sheet ini. Kolom file harus sama
    dengan kolom sheet; data lama tidak dihapus.
    """

    dataset = get_object_or_404(Dataset, pk=pk)
    file = request.FILES.get('file')

    if not file:
        messages.error(request, 'Silakan pilih file.')
        return redirect('edit_dataset', pk=pk)

    if os.path.splitext(file.name)[1].lower() not in ['.xlsx', '.xls']:
        messages.error(request, 'Format file harus .xlsx atau .xls.')
        return redirect('edit_dataset', pk=pk)

    if file.size > 10 * 1024 * 1024:
        messages.error(request, 'Ukuran maksimal file adalah 10 MB.')
        return redirect('edit_dataset', pk=pk)

    nama_sheet = _nama_sheet(dataset)

    try:
        excel_file = pd.ExcelFile(file)
        tersedia = excel_file.sheet_names

        # Pakai sheet bernama sama; bila file hanya berisi satu sheet, pakai itu
        pilih = next(
            (s for s in tersedia if str(s).strip().lower() == nama_sheet.lower()),
            None,
        )

        if pilih is None and len(tersedia) == 1:
            pilih = tersedia[0]

        if pilih is None:
            raise ValueError(
                f'Sheet "{nama_sheet}" tidak ditemukan di file. '
                f'Sheet yang ada: {", ".join(str(s) for s in tersedia)}.'
            )

        df = pd.read_excel(excel_file, sheet_name=pilih)
        df = df.dropna(how='all')
        df.columns = [str(c).strip() for c in df.columns]

        kolom_file = {c.lower(): c for c in df.columns}
        kolom_sheet = {str(h).strip().lower() for h in dataset.headers}

        kurang = [h for h in dataset.headers if str(h).strip().lower() not in kolom_file]
        lebih = [c for c in df.columns if c.lower() not in kolom_sheet]

        if kurang or lebih:
            rincian = []
            if kurang:
                rincian.append('kolom kurang: ' + ', '.join(str(h) for h in kurang))
            if lebih:
                rincian.append('kolom berlebih: ' + ', '.join(lebih))
            raise ValueError(
                'Kolom file tidak sesuai dengan sheet ini (' + '; '.join(rincian) + ').'
            )

        df = df.where(pd.notna(df), None)

        records = json.loads(df.to_json(orient='records', force_ascii=False))

        if not records:
            raise ValueError('Tidak ada baris data pada file.')

        numerik = {h: _kolom_numerik(dataset.rows, h) for h in dataset.headers}
        tambahan = []

        for nomor, rec in enumerate(records, start=2):

            row = {}

            for h in dataset.headers:

                nilai = rec.get(kolom_file[str(h).strip().lower()])

                if isinstance(nilai, float) and nilai.is_integer():
                    nilai = int(nilai)

                if numerik[h] and isinstance(nilai, str):
                    nilai, pesan = _ubah_nilai(nilai, True)
                    if pesan:
                        raise ValueError(f'Baris {nomor}, kolom "{h}" {pesan}.')

                row[h] = nilai

            tambahan.append(row)

        dataset.rows = list(dataset.rows) + tambahan
        dataset.save(update_fields=['rows'])

        messages.success(
            request,
            f'{len(tambahan)} baris ditambahkan ke sheet {nama_sheet}.'
        )

    except Exception as e:
        messages.error(request, f'Gagal memproses file: {str(e)}')

    return redirect('edit_dataset', pk=pk)


@izin_required('edit')
@require_POST
def ganti_nama(request, pk):

    dataset = get_object_or_404(Dataset, pk=pk)
    baru = request.POST.get('nama_baru', '').strip()
    lama = nama_file_asli(dataset)

    if not baru:
        messages.error(request, 'Nama file tidak boleh kosong.')
        return redirect('edit_dataset', pk=pk)

    if ' - ' in baru or len(baru) > 200:
        messages.error(request, 'Nama file tidak valid (maksimal 200 karakter, tanpa " - ").')
        return redirect('edit_dataset', pk=pk)

    if baru == lama:
        return redirect('edit_dataset', pk=pk)

    if _adalah_sheet_excel(dataset):

        if any(
            Dataset.objects.filter(nama_file=f'{sheet} - {baru}').exists()
            for sheet in SEMUA_SHEET
        ):
            messages.error(request, 'Sudah ada file dengan nama tersebut.')
            return redirect('edit_dataset', pk=pk)

        for sheet in SEMUA_SHEET:
            Dataset.objects.filter(
                nama_file=f'{sheet} - {lama}'
            ).update(nama_file=f'{sheet} - {baru}')

    else:

        if Dataset.objects.filter(nama_file=baru).exists():
            messages.error(request, 'Sudah ada file dengan nama tersebut.')
            return redirect('edit_dataset', pk=pk)

        dataset.nama_file = baru
        dataset.save(update_fields=['nama_file'])

    messages.success(request, 'Nama file diperbarui.')
    return redirect('edit_dataset', pk=pk)



# ============
# PROYEKSI
# ============

def proyeksi_rehabilitasi(request):
    dataset = Dataset.objects.filter(
        nama_file__startswith="Berdasarkan Jenis Narkoba - "
    ).order_by("-tanggal_upload").first()

    if dataset is None:
        messages.error(
            request,
            "Belum ada data sheet 'Berdasarkan Jenis Narkoba'. "
            "Upload file Excel Bidang Rehabilitasi di Halaman Utama terlebih dahulu.",
        )
        return redirect("home")

    records = []
    if dataset.rows:
        df = pd.DataFrame(dataset.rows)
        df.columns = [str(c).strip() for c in df.columns]

        col_tahun = _kolom_tahun(df.columns) or "Tahun"
        col_jenis = next(
            (c for c in df.columns if c.lower() in ("kategori", "jenis narkoba/kategori", "jenis narkoba", "jenis")),
            None,
        )
        col_nilai = next(
            (c for c in df.columns if c.lower() in ("jumlah", "total", "pasien")),
            None,
        )

        if col_tahun in df.columns and col_jenis and col_nilai:
            df_sumber = df[[col_tahun, col_jenis, col_nilai]].rename(
                columns={col_tahun: "Tahun", col_jenis: "Jenis", col_nilai: "Jumlah"}
            )
            # 10 tahun ke depan; slicer "Prediksi" di halaman memilih 2/4/6/8/10 tahun.
            records = _hitung_proyeksi_gm11(df_sumber, tahun_proyeksi=10)

    tahun_proj = sorted({r["Tahun"] for r in records if r["Tipe"] == "Proyeksi"})
    rentang_proyeksi = f"{tahun_proj[0]}-{tahun_proj[-1]}" if tahun_proj else "2026-2030"

    context = {
        "dataset": dataset,
        "nav_aktif": "proyeksi_rehabilitasi",
        "records_proyeksi": records,
        "jumlah_tahun_proyeksi": len(tahun_proj) or 10,
        "rentang_proyeksi": rentang_proyeksi,
    }
    return render(request, "dashboard/proyeksi_rehabilitasi.html", context)

def _lengkapi_tahun_interpolasi(tahun, nilai):
    s = pd.Series(nilai, index=tahun).sort_index()
    rentang_penuh = range(s.index.min(), s.index.max() + 1)
    s = s.reindex(rentang_penuh).interpolate(method="linear", limit_area="inside")
    return s.index.tolist(), s.values.tolist()


def _moving_average(nilai, window=3):
    import numpy as np

    nilai = np.array(nilai, dtype=float)
    n = len(nilai)
    setengah = window // 2
    hasil = np.zeros(n)
    for i in range(n):
        kiri = max(0, i - setengah)
        kanan = min(n, i + setengah + 1)
        hasil[i] = np.mean(nilai[kiri:kanan])
    return hasil


def _gm11_fit(x0):
    import numpy as np

    x0 = np.array(x0, dtype=float)
    n = len(x0)
    x1 = np.cumsum(x0)
    z1 = 0.5 * (x1[1:] + x1[:-1])
    B = np.column_stack((-z1, np.ones(n - 1)))
    Y = x0[1:]
    (a, b), *_ = np.linalg.lstsq(B, Y, rcond=None)
    return a, b, x0[0]


def _gm11_predict(a, b, x0_awal, jumlah_titik):
    import numpy as np

    k = np.arange(jumlah_titik)
    x1_pred = (x0_awal - b / a) * np.exp(-a * k) + b / a
    return np.diff(x1_pred, prepend=0.0)


def _hitung_proyeksi_gm11(df_raw, min_titik=5, tahun_proyeksi=5, window=3):
    import numpy as np

    df = df_raw.dropna(subset=["Tahun", "Jenis", "Jumlah"]).copy()
    df["Tahun"] = pd.to_numeric(df["Tahun"], errors="coerce")
    df["Jumlah"] = pd.to_numeric(df["Jumlah"], errors="coerce")
    df = df.dropna(subset=["Tahun", "Jumlah"])
    df["Tahun"] = df["Tahun"].astype(int)
    df["Jenis"] = df["Jenis"].astype(str).str.strip()
    df = df[df["Jenis"] != ""]

    nasional = df.groupby(["Tahun", "Jenis"])["Jumlah"].sum().reset_index()
    if nasional.empty:
        return []

    # Kunci tahun aktual terakhir secara global (mis. 2025) agar semua jenis proyeksinya mulai di 2026
    tahun_akhir_global = int(nasional["Tahun"].max())

    jumlah_tahun = nasional.groupby("Jenis")["Tahun"].nunique()
    daftar_jenis = jumlah_tahun[jumlah_tahun >= min_titik].index.tolist()
    volume = nasional.groupby("Jenis")["Jumlah"].sum()
    daftar_jenis.sort(key=lambda x: -volume[x])

    records = []
    for jenis in daftar_jenis:
        sub = nasional[nasional["Jenis"] == jenis].sort_values("Tahun")
        tahun, nilai = _lengkapi_tahun_interpolasi(
            sub["Tahun"].tolist(), sub["Jumlah"].tolist()
        )

        # Jika ada jenis narkoba yang data aktualnya berhenti sebelum 2025, isi 0 sampai tahun_akhir_global
        while tahun[-1] < tahun_akhir_global:
            tahun.append(tahun[-1] + 1)
            nilai.append(0.0)

        nilai_arr = np.array(nilai, dtype=float)
        nilai_halus = _moving_average(nilai_arr, window=window)
        th_proj = [tahun_akhir_global + i + 1 for i in range(tahun_proyeksi)]

        if np.allclose(nilai_halus, 0) or len(nilai_halus) < 2:
            pred_proj = np.zeros(tahun_proyeksi)
        else:
            a, b, x0_awal = _gm11_fit(nilai_halus)
            semua_pred = _gm11_predict(a, b, x0_awal, len(tahun) + tahun_proyeksi)
            pred_proj = np.maximum(semua_pred[len(tahun):], 0)

        for th, v in zip(tahun, nilai_arr):
            records.append({
                "Jenis": jenis,
                "Tahun": int(th),
                "Tipe": "Aktual",
                "Nilai": int(round(v)),
            })
        for th, v in zip(th_proj, pred_proj):
            records.append({
                "Jenis": jenis,
                "Tahun": int(th),
                "Tipe": "Proyeksi",
                "Nilai": int(round(v)),
            })

    return records


def proyeksi_pemberantasan(request):
    dataset = Dataset.objects.filter(
        nama_file__startswith="Kasus Berdasarkan Jenis - "
    ).order_by("-tanggal_upload").first()

    if dataset is None:
        messages.error(
            request,
            "Belum ada data sheet 'Kasus Berdasarkan Jenis'. "
            "Upload file Excel Bidang Pemberantasan di Halaman Utama terlebih dahulu.",
        )
        return redirect("home")

    records = []
    if dataset.rows:
        df = pd.DataFrame(dataset.rows)
        df.columns = [str(c).strip() for c in df.columns]

        # Filter Level == "Item" persis seperti fungsi baca_data_jenis() di skrip revisi
        if "Level" in df.columns:
            df = df[df["Level"].astype(str).str.strip().str.lower() == "item"]

        col_tahun = _kolom_tahun(df.columns) or "Tahun"
        col_jenis = next(
            (c for c in df.columns if c.lower() in ("jenis narkoba/kategori", "jenis narkoba", "kategori", "jenis")),
            None,
        )
        col_nilai = next(
            (c for c in df.columns if c.lower() in ("jumlah", "total", "kasus")),
            None,
        )

        if col_tahun in df.columns and col_jenis and col_nilai:
            df_sumber = df[[col_tahun, col_jenis, col_nilai]].rename(
                columns={col_tahun: "Tahun", col_jenis: "Jenis", col_nilai: "Jumlah"}
            )
            # 10 tahun ke depan; slicer "Prediksi" di halaman memilih 2/4/6/8/10 tahun.
            # Nilai tiap tahun proyeksi tidak bergantung pada panjang horizon,
            # jadi tahun-tahun awalnya sama dengan hasil 5 tahun sebelumnya.
            records = _hitung_proyeksi_gm11(df_sumber, tahun_proyeksi=10)

    tahun_proj = sorted({r["Tahun"] for r in records if r["Tipe"] == "Proyeksi"})
    rentang_proyeksi = f"{tahun_proj[0]}-{tahun_proj[-1]}" if tahun_proj else "2026-2030"

    context = {
        "dataset": dataset,
        "nav_aktif": "proyeksi_pemberantasan",
        "records_proyeksi": records,
        "jumlah_tahun_proyeksi": len(tahun_proj) or 10,
        "rentang_proyeksi": rentang_proyeksi,
    }
    return render(request, "dashboard/proyeksi_pemberantasan.html", context)