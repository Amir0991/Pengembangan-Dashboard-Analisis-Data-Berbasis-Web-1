"""Pemrosesan berkas GeoJSON wilayah untuk peta Leaflet."""

from __future__ import annotations

import json
from pathlib import Path

GeoJSON = dict

PROPERTY_CANDIDATES = ("Propinsi", "provinsi", "name", "NAME", "STATE_NAME", "state", "nama", "NAMAPROV", "wilayah")


class GeoJsonError(ValueError):
    """Berkas GeoJSON tidak valid atau tidak dapat dibaca."""


def muat(path: Path) -> GeoJSON:
    """Baca dan validasi berkas GeoJSON dari disk."""
    path = Path(path)
    if not path.exists():
        raise GeoJsonError(f"Berkas GeoJSON tidak ditemukan: {path.name}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise GeoJsonError(f"Berkas {path.name} bukan GeoJSON yang valid: {exc}") from exc
    if data.get("type") not in ("FeatureCollection", "Feature"):
        raise GeoJsonError("GeoJSON harus bertipe FeatureCollection atau Feature.")
    return data


def fitur(data: GeoJSON) -> list[GeoJSON]:
    """Normalisasi bentuk FeatureCollection/Feature menjadi daftar feature."""
    if data.get("type") == "FeatureCollection":
        return [f for f in data.get("features", []) if isinstance(f, dict)]
    if data.get("type") == "Feature":
        return [data]
    return [{"type": "Feature", "properties": {}, "geometry": data.get("geometry")}]


def nama_feature(f: GeoJSON, kunci: str | None = None) -> str:
    """Ambil nama wilayah dari properti feature."""
    props = f.get("properties") or {}
    if kunci and kunci in props:
        return str(props[kunci]).strip()
    for candidate in PROPERTY_CANDIDATES:
        if props.get(candidate):
            return str(props[candidate]).strip()
    for value in props.values():
        if isinstance(value, str) and len(value) > 2 and not value.isdigit():
            return value.strip()
    return ""


def kunci_properti(data: GeoJSON) -> list[str]:
    """Daftar nama properti yang tersedia, dipakai untuk memilih kolom nama wilayah."""
    seen: list[str] = []
    for f in fitur(data):
        for key in (f.get("properties") or {}):
            if key not in seen:
                seen.append(key)
    return seen


def _titik(value):
    """Yield semua pasangan angka koordinat dari struktur list bersarang."""
    if isinstance(value, (list, tuple)):
        if len(value) >= 2 and all(isinstance(v, (int, float)) for v in value[:2]):
            yield value
            return
        for item in value:
            yield from _titik(item)


def _koordinat(geometry: GeoJSON):
    """Yield semua pasangan koordinat dalam geometry apa pun."""
    if not geometry:
        return
    if geometry.get("type") == "GeometryCollection":
        for part in geometry.get("geometries", []) or []:
            yield from _koordinat(part)
        return
    for value in geometry.get("coordinates", []) or []:
        yield from _titik(value)


def bbox(geometry: GeoJSON) -> list[float] | None:
    """Bounding box [min_lng, min_lat, max_lng, max_lat]."""
    titik = [c for c in _koordinat(geometry) if c and len(c) >= 2]
    if not titik:
        return None
    lngs = [float(p[0]) for p in titik]
    lats = [float(p[1]) for p in titik]
    return [min(lngs), min(lats), max(lngs), max(lats)]


def pusat(geometry: GeoJSON) -> list[float] | None:
    """Titik tengah bbox, dipakai untuk marker dan label."""
    box = bbox(geometry)
    if not box:
        return None
    return [round((box[0] + box[2]) / 2, 6), round((box[1] + box[3]) / 2, 6)]


def bulatkan(data: GeoJSON, desimal: int = 4) -> GeoJSON:
    """Persingkan presisi koordinat supaya payload peta lebih ringan."""
    factor = 10**desimal

    def jalan(nilai):
        if isinstance(nilai, (int, float)):
            return round(float(nilai) * factor) / factor
        if isinstance(nilai, (list, tuple)):
            return [jalan(v) for v in nilai]
        return nilai

    for f in fitur(data):
        geometry = f.get("geometry")
        if geometry and geometry.get("coordinates") is not None:
            geometry["coordinates"] = jalan(geometry["coordinates"])
    return data


def ringkas(data: GeoJSON) -> list[dict]:
    """Ringkasan tiap feature: nama, tipe geometry, jumlah titik, dan pusat."""
    hasil = []
    for f in fitur(data):
        geometry = f.get("geometry") or {}
        jumlah = len([c for c in _koordinat(geometry) if c])
        hasil.append(
            {
                "nama": nama_feature(f),
                "tipe": geometry.get("type", "-"),
                "jumlah_titik": jumlah,
                "pusat": pusat(geometry),
                "bbox": bbox(geometry),
            }
        )
    return hasil


def filter_provinsi(data: GeoJSON, kode: str) -> GeoJSON:
    """Ambil hanya feature yang cocok dengan kode/nama provinsi master."""
    from dashboard.models import Provinsi

    target = None
    if str(kode).isdigit():
        target = Provinsi.objects.filter(pk=int(kode)).first()
    target = target or Provinsi.objects.filter(kode__iexact=str(kode)).first()
    if target is None:
        raise GeoJsonError(f"Provinsi {kode} tidak ditemukan pada master data.")

    candidates = {target.nama.lower(), target.nama.replace("DKI ", "").lower()}
    terpilih = [
        f
        for f in fitur(data)
        if any(c in nama_feature(f).lower() or nama_feature(f).lower() in c for c in candidates if len(c) > 3)
    ]
    return {"type": "FeatureCollection", "features": terpilih}


def kirim_geojson(path: Path, *, desimal: int = 4) -> GeoJSON:
    """Muat, persingkan, dan lengkapi properti siap-pakai untuk Leaflet."""
    data = muat(path)
    data = bulatkan(data, desimal)
    for f in fitur(data):
        props = f.setdefault("properties", {})
        props.setdefault("nama_wilayah", nama_feature(f))
        f.setdefault("id_wilayah", props.get("kode") or props.get("ID") or props.get("Kode_Provi"))
    return data
