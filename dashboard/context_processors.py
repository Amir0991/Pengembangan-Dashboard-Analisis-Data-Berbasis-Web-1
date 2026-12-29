from .models import Dataset

SHEET_UTAMA = 'Kasus Perprovinsi'
SEMUA_AWALAN = [
    'Kasus Perprovinsi', 'Kasus Berdasarkan Jenis', 'TPPU',
    'Tersangka Perprovinsi', 'Tersangka Berdasarkan Jenis',
]


def navigasi(request):
    """id dataset dasar untuk menu samping, sehingga semua link selalu memakai
    file Excel yang sedang dibuka (bukan id sheet yang salah)."""

    user = getattr(request, 'user', None)

    if user is None or not user.is_authenticated:
        return {}

    match = getattr(request, 'resolver_match', None)
    pk = None

    if match is not None:
        pk = match.kwargs.get('pk') or match.kwargs.get('dataset_id')

    nama_asli = None

    if pk:
        nama = Dataset.objects.filter(pk=pk).values_list('nama_file', flat=True).first()

        if nama:
            nama_asli = nama.split(' - ', 1)[-1]

    if nama_asli:
        nav_id = Dataset.objects.filter(
            nama_file=f'{SHEET_UTAMA} - {nama_asli}'
        ).order_by('-tanggal_upload').values_list('id', flat=True).first()
    else:
        nav_id = None

    if nav_id is None:
        nav_id = Dataset.objects.filter(
            nama_file__startswith=f'{SHEET_UTAMA} - '
        ).order_by('-tanggal_upload').values_list('id', flat=True).first()

    return {
        'nav_id': nav_id,
        'nav_aktif': match.url_name if match is not None else '',
    }
