"""Simpan sebagai dashboard/templatetags/sidebar_tags.py"""
from django import template
from django.db.models import Q

from ..models import Dataset
from ..views import BIDANG, nama_file_asli

register = template.Library()


@register.simple_tag
def id_bidang(kode, nav_id=None):
    """Id dataset untuk tautan sidebar satu bidang ('' bila belum ada data).

    Urutan: file yang sedang dibuka (bila milik bidang ini), lalu unggahan
    sheet utama terbaru, lalu sheet apa pun yang terbaru dari bidang ini.
    """
    bidang = BIDANG[kode]
    sheets = bidang['wajib'] + bidang['opsional']

    filter_bidang = Q(pk__in=[])
    for sheet in sheets:
        filter_bidang |= Q(nama_file__startswith=f'{sheet} - ')

    milik_bidang = Dataset.objects.filter(filter_bidang).order_by('-tanggal_upload')

    dataset = None

    if str(nav_id or '').isdigit():
        dibuka = Dataset.objects.filter(pk=nav_id).first()
        if dibuka is not None:
            asli = nama_file_asli(dibuka)
            dataset = milik_bidang.filter(
                nama_file__in=[f'{sheet} - {asli}' for sheet in sheets]
            ).first()

    if dataset is None:
        dataset = (
            milik_bidang.filter(nama_file__startswith=f"{bidang['utama']} - ").first()
            or milik_bidang.first()
        )

    return dataset.id if dataset else ''