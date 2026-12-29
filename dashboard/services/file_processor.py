"""Pemrosesan berkas Excel/CSV menjadi data lokasi pemberantasan."""

from __future__ import annotations

import csv
import io
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from openpyxl import load_workbook

from dashboard.models import LokasiPemberantasan, Provinsi

# Nama kolom yang dikenali file unggahan, dengan variasi penulisan header.
ALIASES = {
    "nama_lokasi": ("nama lokasi", "namalokasi", "lokasi", "nama tempat", "objek", "nama"),
    "provinsi": ("provinsi", "wilayah", "propinsi", "state"),
    "kabupaten": ("kabupaten", "kabupaten/kota", "kab kota", "kota", "kab"),
    "kecamatan": ("kecamatan", "camat"),
    "kelurahan": ("kelurahan", "desa", "kelurahan/desa", "kel"),
    "alamat": ("alamat", "address"),
    "latitude": ("latitude", "lat", "lintang", "-90"),
    "longitude": ("longitude", "long", "lng", "bujur", "-180"),
    "jenis_tempat": ("jenis tempat", "jenis", "kategori", "tipe"),
    "status": ("status", "state status", "kondisi"),
    "jumlah_temuan": ("jumlah temuan", "quantity", "jumlah"),
    "nilai_temuan": ("nilai temuan", "rupiah", "amount", "nilai"),
    "penanggung_jawab": ("penanggung jawab", "pj", "pic", "penanggung-jawab"),
    "kontak": ("kontak", "telepon", "telp", "no hp", "hp"),
    "keterangan": ("keterangan", "catatan", "note", "deskripsi"),
    "tanggal_dikelola": ("tanggal", "tgl", "date", "tanggal laporan"),
}

VALID_STATUS = {choice.value: choice.value for choice in LokasiPemberantasan.Status}
STATUS_LABEL = {choice.label.lower(): choice.value for choice in LokasiPemberantasan.Status}
STATUS_LABEL["ditindaklanjuti"] = LokasiPemberantasan.Status.PROSES
STATUS_LABEL["selesai ditindaklanjuti"] = LokasiPemberantasan.Status.SELESAI
STATUS_LABEL["belum"] = LokasiPemberantasan.Status.RENCANA

JENIS_KEYWORDS = (
    (LokasiPemberantasan.JenisTempat.GUDANG, ("gudang", "warehouse", "pergudangan")),
    (LokasiPemberantasan.JenisTempat.PABRIK, ("pabrik", "factory", "industri", "produksi")),
    (LokasiPemberantasan.JenisTempat.TOKO, ("toko", "warung", "minimarket", "kios", "pertokoan")),
    (LokasiPemberantasan.JenisTempat.TEMPAT_HIBURAN, ("hiburan", "karaok", "diskotek", "cafe", "kafe")),
    (LokasiPemberantasan.JenisTempat.KANTOR, ("kantor", "office", "bank")),
    (LokasiPemberantasan.JenisTempat.RUMAH, ("rumah", "perumahan", "tempat tinggal", "kontrakan")),
    (LokasiPemberantasan.JenisTempat.LAPANGAN, ("lapangan", "stadion", "venue")),
)

FIELD_NAMES = tuple(ALIASES)


@dataclass
class BarisHasil:
    """Status import satu baris berkas."""

    nomor_baris: int
    data: dict = field(default_factory=dict)
    error: list[str] = field(default_factory=list)

    @property
    def sukses(self) -> bool:
        return not self.error


@dataclass
class HasilImport:
    """Ringkasan proses satu berkas."""

    total_baris: int = 0
    berhasil: int = 0
    gagal: int = 0
    baris: list[BarisHasil] = field(default_factory=list)
    peringatan: list[str] = field(default_factory=list)

    def tambah_error(self, baris: BarisHasil, pesan: str) -> None:
        baris.error.append(pesan)


def normalisasi_teks(nilai) -> str:
    """Buang spasi berlebih, karakter tak terlihat, dan seragamkan huruf."""
    if nilai is None:
        return ""
    teks = str(nilai)
    teks = unicodedata.normalize("NFKC", teks)
    teks = re.sub(r"[\r\n\t]+", " ", teks)
    return re.sub(r"\s+", " ", teks).strip()


def _baca_csv(istream: io.IOBase) -> list[list]:
    raw = istream.read()
    if isinstance(raw, bytes):
        for encoding in ("utf-8-sig", "utf-8", "latin-1"):
            try:
                raw = raw.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        else:
            raise ValueError("Berkas bukan CSV/Excel yang dapat dibaca.")
    return [list(row) for row in csv.reader(io.StringIO(raw)) if any(normalisasi_teks(c) for c in row)]


def _baca_xlsx(istream: io.IOBase) -> list[list]:
    konten = istream.read()
    if isinstance(konten, str):
        konten = konten.encode("utf-8")
    workbook = load_workbook(io.BytesIO(konten), read_only=True, data_only=True)
    try:
        sheet = workbook.active
        return [list(row) for row in sheet.iter_rows(values_only=True) if any(normalisasi_teks(c) for c in row)]
    finally:
        workbook.close()


def baca_baris(nama_file: str, istream: io.IOBase) -> list[list]:
    """Baca berkas menjadi list of row; format ditentukan dari ekstensi."""
    if nama_file.lower().endswith((".xlsx", ".xlsm")):
        return _baca_xlsx(istream)
    if nama_file.lower().endswith(".xls"):
        raise ValueError(
            "Format .xls lama tidak didukung. Simpan ulang sebagai .xlsx atau .csv sebelum mengunggah."
        )
    return _baca_csv(istream)


def petakan_header(rows: list[list]) -> dict[int, str]:
    """Indeks kolom -> nama field model dari baris judul.

    Dua tahap: pencocokan persis lebih dulu, sisanya pencocokan sebagian dengan
    prioritas alias terpanjang. Satu field hanya boleh dipetakan ke satu kolom,
    supaya header seperti "Jumlah Temuan" dan "Nilai Temuan" tidak bertumbukan.
    """
    if not rows:
        return {}

    headers = [normalisasi_teks(h).lower().replace("_", " ") for h in rows[0]]
    peta: dict[int, str] = {}
    terpakai: set[str] = set()

    for i, header in enumerate(headers):
        for field_name, aliases in ALIASES.items():
            if header and header in aliases and field_name not in terpakai:
                peta[i] = field_name
                terpakai.add(field_name)
                break

    for i, header in enumerate(headers):
        if i in peta or not header:
            continue
        kandidat = [
            (len(alias), field_name)
            for field_name, aliases in ALIASES.items()
            if field_name not in terpakai
            for alias in aliases
            if alias in header
        ]
        if kandidat:
            field_name = max(kandidat)[1]
            peta[i] = field_name
            terpakai.add(field_name)

    return peta


def header_belum_dikenali(rows: list[list]) -> list[str]:
    """Daftar judul kolom yang tidak dipetakan, agar pengguna tahu datanya terbuang."""
    if not rows:
        return []
    dikenali = set(petakan_header(rows).keys())
    return [normalisasi_teks(c) for i, c in enumerate(rows[0]) if i not in dikenali and normalisasi_teks(c)]


def _parse_decimal(nilai: str, nama_kolom: str, hasil: BarisHasil) -> Decimal | None:
    if not nilai:
        return None
    bersih = re.sub(r"(?i)rp\.?\s*", "", str(nilai)).strip()
    # Pemisah ribuan/desimal Indonesia (1.234.567,89) maupun Inggris (1,234,567.89).
    koma = bersih.rfind(",")
    titik = bersih.rfind(".")
    if koma > -1 and titik > -1:
        if koma > titik:
            bersih = bersih.replace(".", "").replace(",", ".")
        else:
            bersih = bersih.replace(",", "")
    elif koma > -1:
        # Koma tunggal: desimal kecuali bila diikuti tepat tiga digit (ribuan).
        bersih = bersih.replace(",", ".") if len(bersih) - koma - 1 != 3 else bersih.replace(",", "")
    elif bersih.count(".") > 1:
        bersih = bersih.replace(".", "")
    try:
        return Decimal(bersih)
    except InvalidOperation:
        hasil.error.append(f"Nilai {nama_kolom} '{nilai}' bukan angka.")
        return None


def _parse_int(nilai: str) -> int:
    if not nilai:
        return 0
    digits = re.sub(r"[^\d]", "", nilai)
    return int(digits) if digits else 0


def _parse_tanggal(nilai):
    if isinstance(nilai, datetime):
        return nilai.date()
    if isinstance(nilai, date):
        return nilai
    teks = normalisasi_teks(nilai)
    if not teks:
        return None
    for format_ in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(teks, format_).date()
        except ValueError:
            continue
    return None


def _tebak_status(nilai: str, hasil: BarisHasil) -> str:
    teks = normalisasi_teks(nilai).lower()
    if not teks:
        return LokasiPemberantasan.Status.RENCANA
    if teks in VALID_STATUS:
        return teks
    for label, value in STATUS_LABEL.items():
        if label in teks:
            return value
    hasil.error.append(f"Status '{nilai}' tidak dikenali.")
    return LokasiPemberantasan.Status.RENCANA


def _tebak_jenis(nilai: str, nama_lokasi: str) -> str:
    teks = normalisasi_teks(f"{nilai} {nama_lokasi}").lower()
    for jenis, keywords in JENIS_KEYWORDS:
        if any(k in teks for k in keywords):
            return jenis
    return LokasiPemberantasan.JenisTempat.LAINNYA


def _resolve_provinsi(nama: str, cache: dict) -> Provinsi | None:
    """Cari provinsi berdasar nama, dengan penyesuaian ejaan umum."""
    if not nama:
        return None
    key = normalisasi_teks(nama).lower()
    if key in cache:
        return cache[key]
    query = nama
    if key in ("dki", "dki jakarta", "jakarta"):
        query = "DKI Jakarta"
    elif key in ("diy", "yogyakarta"):
        query = "DI Yogyakarta"
    provinsi = (
        Provinsi.objects.filter(nama__iexact=query).first()
        or Provinsi.objects.filter(nama__icontains=key).first()
    )
    cache[key] = provinsi
    return provinsi


def pratinjau(rows: list[list], batas: int = 10) -> list[dict]:
    """Kembalikan beberapa baris pertama beserta kolom terpetakan untuk ditampilkan ke user."""
    peta = petakan_header(rows)
    hasil = []
    for row in rows[1 : 1 + batas]:
        record = {}
        for idx, key in peta.items():
            record[key] = normalisasi_teks(row[idx] if idx < len(row) else "")
        hasil.append(record)
    return hasil


def import_rows(rows: list[list], *, simpan: bool = True) -> HasilImport:
    """Validasi dan (opsional) simpan baris hasil baca berkas ke database."""
    hasil = HasilImport()
    peta = petakan_header(rows)
    if "nama_lokasi" not in peta.values():
        hasil.peringatan.append(
            "Kolom wajib 'Nama Lokasi' tidak ditemukan, sehingga tidak ada baris yang dapat diimport."
        )
        hasil.gagal = max(len(rows) - 1, 0)
        return hasil

    cache_provinsi: dict = {}
    for nomor, row in enumerate(rows[1:], start=2):
        hasil.total_baris += 1
        baris = BarisHasil(nomor_baris=nomor)
        record = {key: row[idx] if idx < len(row) else "" for idx, key in peta.items()}

        for key, nilai in record.items():
            if key in ("latitude", "longitude", "tanggal_dikelola", "status", "jenis_tempat"):
                continue
            baris.data[key] = normalisasi_teks(nilai)

        nama_lokasi = baris.data.get("nama_lokasi", "")
        if not nama_lokasi:
            baris.error.append("Nama lokasi kosong.")
        baris.data["nama_lokasi"] = nama_lokasi

        baris.data["status"] = _tebak_status(normalisasi_teks(record.get("status")), baris)
        baris.data["jenis_tempat"] = _tebak_jenis(
            normalisasi_teks(record.get("jenis_tempat")), nama_lokasi
        )
        baris.data["jumlah_temuan"] = _parse_int(normalisasi_teks(record.get("jumlah_temuan")))
        baris.data["nilai_temuan"] = int(
            _parse_decimal(normalisasi_teks(record.get("nilai_temuan")), "nilai temuan", baris) or 0
        )
        baris.data["tanggal_dikelola"] = _parse_tanggal(record.get("tanggal_dikelola"))

        for key, label in (("latitude", "latitude"), ("longitude", "longitude")):
            nilai = _parse_decimal(normalisasi_teks(record.get(key)), label, baris)
            if nilai is not None:
                batas = Decimal("90") if key == "latitude" else Decimal("180")
                if abs(nilai) > batas:
                    baris.error.append(f"{label} {nilai} di luar rentang +/-{batas}.")
                    nilai = None
            baris.data[key] = nilai

        baris.data["provinsi"] = _resolve_provinsi(normalisasi_teks(record.get("provinsi")), cache_provinsi)
        if normalisasi_teks(record.get("provinsi")) and baris.data["provinsi"] is None:
            baris.error.append(f"Provinsi '{record.get('provinsi')}' tidak ada di master data.")

        if baris.sukses and simpan:
            LokasiPemberantasan.objects.create(
                nama_lokasi=baris.data["nama_lokasi"],
                provinsi=baris.data["provinsi"],
                kabupaten=baris.data.get("kabupaten", ""),
                kecamatan=baris.data.get("kecamatan", ""),
                kelurahan=baris.data.get("kelurahan", ""),
                alamat=baris.data.get("alamat", ""),
                latitude=baris.data.get("latitude"),
                longitude=baris.data.get("longitude"),
                jenis_tempat=baris.data["jenis_tempat"],
                status=baris.data["status"],
                jumlah_temuan=baris.data["jumlah_temuan"],
                nilai_temuan=baris.data["nilai_temuan"],
                penanggung_jawab=baris.data.get("penanggung_jawab", ""),
                kontak=baris.data.get("kontak", ""),
                keterangan=baris.data.get("keterangan", ""),
                tanggal_dikelola=baris.data.get("tanggal_dikelola"),
            )

        if baris.sukses:
            hasil.berhasil += 1
        else:
            hasil.gagal += 1
        hasil.baris.append(baris)

    return hasil
