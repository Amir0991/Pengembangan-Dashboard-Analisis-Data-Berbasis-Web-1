from django.urls import path
from . import views

urlpatterns = [

    # ============================================================
    # TAHUNAN
    # ============================================================

    path('', views.home, name='home'),

    path('upload/', views.upload_file, name='upload'),

    path(
        'dataset/<int:pk>/',
        views.detail_dataset,
        name='detail'
    ),

    path(
        'dataset/<int:pk>/jenis-narkoba/',
        views.jenis_narkoba,
        name='jenis_narkoba'
    ),

    path(
        'dataset/<int:pk>/barang-bukti/',
        views.barang_bukti,
        name='barang_bukti'
    ),

    path(
        'dataset/<int:pk>/napi-tahanan/',
        views.napi_tahanan,
        name='napi_tahanan'
    ),

    path(
        'dataset/<int:pk>/tindak-pidana/',
        views.tindak_pidana,
        name='tindak_pidana'
    ),

    path(
        'dataset/<int:dataset_id>/tersangka/',
        views.tersangka,
        name='tersangka'
    ),

    path(
        'dataset/<int:dataset_id>/tersangka-jenis/',
        views.tersangka_jenis,
        name='tersangka_jenis'
    ),
    
    path(
        'dataset/<int:dataset_id>/tersangka-kategori/',
        views.tersangka_kategori,
        name='tersangka_kategori'
    ),

    path(
        'dataset/<int:dataset_id>/peran/',
        views.peran,
        name='peran'
    ),

    path(
        'dataset/<int:dataset_id>/jenis-kelamin/',
        views.jenis_kelamin,
        name='jenis_kelamin'
    ),

    path(
        'dataset/<int:dataset_id>/kelompok-umur/',
        views.kelompok_umur,
        name='kelompok_umur'
    ),

    path(
        'dataset/<int:dataset_id>/kewarganegaraan/',
        views.kewarganegaraan,
        name='kewarganegaraan'
    ),

    path(
        'dataset/<int:dataset_id>/pekerjaan/',
        views.pekerjaan,
        name='pekerjaan'
    ),

    path(
        'dataset/<int:dataset_id>/tingkat-pendidikan/',
        views.tingkat_pendidikan,
        name='tingkat_pendidikan'
    ),


    path(
        'dataset/<int:dataset_id>/tahanan-bnn/',
        views.tahanan_bnn,
        name='tahanan_bnn'
    ),

    path(
        'dataset/<int:dataset_id>/tat/',
        views.tat,
        name='tat'
    ),

    path(
        'dataset/<int:pk>/pencegahan/',
        views.pencegahan,
        name='pencegahan'
    ),

    path(
        'dataset/<int:pk>/diseminasi-media/',
        views.diseminasi_media,
        name='diseminasi_media'
    ),

    path(
        'dataset/<int:pk>/relawan-anti/',
        views.relawan_anti,
        name='relawan_anti'
    ),

    path(
        'dataset/<int:pk>/pemberdayaan/',
        views.pemberdayaan,
        name='pemberdayaan'
    ),

    path(
        'dataset/<int:pk>/bimtek/',
        views.bimtek,
        name='bimtek'
    ),

    path(
        'dataset/<int:pk>/bangpas/',
        views.bangpas,
        name='bangpas'
    ),

    path(
        'dataset/<int:pk>/urin/',
        views.urin,
        name='urin'
    ),

    path(
        'dataset/<int:pk>/petani/',
        views.petani,
        name='petani'
    ),

    path(
        'dataset/<int:pk>/profesi-perkotaan/',
        views.profesi_perkotaan,
        name='profesi_perkotaan'
    ),

    path(
        'dataset/<int:pk>/intervensi/',
        views.intervensi,
        name='intervensi'
    ),

    path(
        'dataset/<int:pk>/rehabilitasi/',
        views.rehabilitasi,
        name='rehabilitasi'
    ),

    path(
        'dataset/<int:pk>/rehab-jenis/',
        views.rehab_jenis,
        name='rehab_jenis'
    ),

    path(
        'dataset/<int:pk>/rehab-kelamin/',
        views.rehab_kelamin,
        name='rehab_kelamin'
    ),

    path(
        'dataset/<int:pk>/rehab-usia/',
        views.rehab_usia,
        name='rehab_usia'
    ),

    path(
        'dataset/<int:pk>/rehab-pendidikan/',
        views.rehab_pendidikan,
        name='rehab_pendidikan'
    ),

    path(
        'dataset/<int:pk>/rehab-pekerjaan/',
        views.rehab_pekerjaan,
        name='rehab_pekerjaan'
    ),

    path(
        'dataset/<int:pk>/rehab-kawin/',
        views.rehab_kawin,
        name='rehab_kawin'
    ),

    path(
        'dataset/<int:pk>/rehab-fasilitas/',
        views.rehab_fasilitas,
        name='rehab_fasilitas'
    ),

    path(
        'dataset/<int:pk>/rehab-rujukan/',
        views.rehab_rujukan,
        name='rehab_rujukan'
    ),

    path(
        'agen-pemulihan/<int:pk>/agen-pemulihan', 
        views.agen_pemulihan, 
        name='agen_pemulihan'
    ),

    path(
        'hiv-aids/<int:pk>/hiv-aids', 
        views.hiv_aids, 
        name='hiv_aids'
    ),

    path(
        'rehabilitasi-sosial/<int:pk>/rehabilitasi-sosial', 
        views.rehabilitasi_sosial,
        name='rehabilitasi_sosial'
    ),


    
    
    path('pencegahan/', views.pencegahan_terbaru, name='pencegahan_terbaru'),
    path('diseminasi-media/', views.diseminasi_media_terbaru, name='diseminasi_media_terbaru'),
    path('relawan-anti/', views.relawan_anti_terbaru, name='relawan_anti_terbaru'),
    
    path('pemberdayaan/', views.pemberdayaan_terbaru, name='pemberdayaan_terbaru'),
    path('bimtek/', views.bimtek_terbaru, name='bimtek_terbaru'),
    path('bangpas/', views.bangpas_terbaru, name='bangpas_terbaru'),
    path('urin/', views.urin_terbaru, name='urin_terbaru'),
    path('petani/', views.petani_terbaru, name='petani_terbaru'),
    path('profesi-perkotaan/', views.profesi_perkotaan_terbaru, name='profesi_perkotaan_terbaru'),
    path('intervensi/', views.intervensi_terbaru, name='intervensi_terbaru'),

    path('rehabilitasi/', views.rehabilitasi_terbaru, name='rehabilitasi_terbaru'),
    path('rehab-jenis/', views.rehab_jenis_terbaru, name='rehab_jenis_terbaru'),
    path('rehab-kelamin/', views.rehab_kelamin_terbaru, name='rehab_kelamin_terbaru'),
    path('rehab-usia/', views.rehab_usia_terbaru, name='rehab_usia_terbaru'),
    path('rehab-pendidikan/', views.rehab_pendidikan_terbaru, name='rehab_pendidikan_terbaru'),
    path('rehab-pekerjaan/', views.rehab_pekerjaan_terbaru, name='rehab_pekerjaan_terbaru'),
    path('rehab-kawin/', views.rehab_kawin_terbaru, name='rehab_kawin_terbaru'),
    path('rehab-fasilitas/', views.rehab_fasilitas_terbaru, name='rehab_fasilitas_terbaru'),
    path('rehab-rujukan/', views.rehab_rujukan_terbaru, name='rehab_rujukan_terbaru'),
    path('agen-pemulihan/', views.agen_pemulihan_terbaru, name='agen_pemulihan_terbaru'),
    path('hiv-aids/', views.hiv_aids_terbaru, name='hiv_aids_terbaru'),
    path('rehabilitasi-sosial/', views.rehabilitasi_sosial_terbaru, name='rehabilitasi_sosial_terbaru'),


    # ============================================================
    # TRIWULANAN
    # ============================================================

    path('triwulan/', views.home_triwulan, name='home_triwulan'),

    # --- Bidang Pemberantasan ---
    path(
        'triwulan/pemberantasan/<int:pk>/',
        views.detail_triwulan,
        name='detail_triwulan'
    ),
    path(
        'triwulan/pemberantasan/',
        views.detail_triwulan_terbaru,
        name='detail_triwulan_terbaru'
    ),

    path(
        'tersangka-tw/<int:pk>/',
        views.tersangka_tw, 
        name='tersangka_tw'
    ),

    path(
        'tersangka-jenis-tw/<int:pk>/',
        views.tersangka_jenis_tw, 
        name='tersangka_jenis_tw'
    ),

    path(
        'triwulan/jenis-kelamin/', 
        views.jenis_kelamin_tw_terbaru, 
        name='jenis_kelamin_tw_terbaru'
    ),

    path(
        'kewarganegaraan-tw/<int:pk>/', 
        views.kewarganegaraan_tw, 
        name='kewarganegaraan_tw'),

    path(
        'tingkat-pendidikan-tw/<int:pk>/', 
        views.tingkat_pendidikan_tw, 
        name='tingkat_pendidikan_tw'
    ),

    path(
        'kelompok-usia-tw/<int:pk>/', 
        views.kelompok_usia_tw, 
        name='kelompok_usia_tw'
    ),

    path(
        'pekerjaan-tw/<int:pk>/', 
        views.pekerjaan_tw, 
        name='pekerjaan_tw'
    ),

    path(
        'peran-tw/<int:pk>/', 
        views.peran_tw, 
        name='peran_tw'
    ),
    
    path(
        'barang-bukti-triwulan/<int:pk>/',
        views.barang_bukti_tw,
        name='barang_bukti_tw'
    ),


    path(
        'triwulan/tahanan/<int:pk>/', 
        views.tahanan_tw, 
        name='tahanan_tw'
    ),

    path(
        'triwulan/napi-tahanan/<int:pk>/', 
        views.napi_tahanan_tw, 
        name='napi_tahanan_tw'
    ),
    
    path(
        'triwulan/pencegahan/<int:pk>/', 
        views.pencegahan_triwulan, 
        name='pencegahan_triwulan'
    ),

    
    
    path(
        'triwulan/pemberdayaan/<int:pk>/', 
         views.pemberdayaan_triwulan, 
         name='pemberdayaan_triwulan'
    ),

    
    path(
        'triwulan/bangpas/<int:pk>/', 
        views.bangpas_tw, 
        name='bangpas_tw'
    ),

    path(
        'triwulan/rehabilitasi/<int:pk>/', 
        views.rehabilitasi_triwulan, 
        name='rehabilitasi_triwulan'
    ),

    path(
        'triwulan/rehab-kelamin/<int:pk>/', 
        views.rehab_kelamin_tw, 
        name='rehab_kelamin_tw'
    ),

    
    path(
        'triwulan/rehab-usia/<int:pk>/', 
         views.rehab_usia_tw, 
         name='rehab_usia_tw'
    ),

    
    path(
        'triwulan/rehab-pendidikan/<int:pk>/', 
        views.rehab_pendidikan_tw, 
        name='rehab_pendidikan_tw'
    ),

    path(
        'triwulan/rehab-pekerjaan/<int:pk>/', 
        views.rehab_pekerjaan_tw, 
        name='rehab_pekerjaan_tw'
    ),


    path('triwulan/pemberantasan/', views.detail_triwulan_terbaru, name='detail_triwulan_terbaru'),
    path('tersangka-tw/', views.tersangka_tw_terbaru, name='tersangka_tw_terbaru'),
    path('tersangka-jenis-tw/', views.tersangka_jenis_tw_terbaru, name='tersangka_jenis_tw_terbaru'),
    path('triwulan/jenis-kelamin/<int:pk>/', views.jenis_kelamin_tw, name='jenis_kelamin_tw'),
    path('kewarganegaraan-tw/', views.kewarganegaraan_tw_terbaru, name='kewarganegaraan_tw_terbaru'),
    path('tingkat-pendidikan-tw/', views.tingkat_pendidikan_tw_terbaru, name='tingkat_pendidikan_tw_terbaru'),
    path('kelompok-usia-tw/', views.kelompok_usia_tw_terbaru, name='kelompok_usia_tw_terbaru'),
    path('pekerjaan-tw/', views.pekerjaan_tw_terbaru, name='pekerjaan_tw_terbaru'),
    path('peran-tw/', views.peran_tw_terbaru, name='peran_tw_terbaru'),
    path('barang-bukti-triwulan/', views.barang_bukti_tw_terbaru, name='barang_bukti_tw_terbaru'),
    path('triwulan/jenis-narkoba/<int:pk>/', views.jenis_narkoba_triwulan, name='jenis_narkoba_triwulan'),
    path('triwulan/tahanan/', views.tahanan_tw_terbaru, name='tahanan_tw_terbaru'),
    path('triwulan/napi-tahanan/', views.napi_tahanan_tw_terbaru, name='napi_tahanan_tw_terbaru'),

    path('triwulan/pemberdayaan/', views.pemberdayaan_triwulan_terbaru, name='pemberdayaan_triwulan_terbaru'),
    path('triwulan/bangpas/', views.bangpas_tw_terbaru, name='bangpas_tw_terbaru'),

    path('triwulan/pencegahan/', views.pencegahan_triwulan_terbaru, name='pencegahan_triwulan_terbaru'),

    path('triwulan/rehabilitasi/', views.rehabilitasi_triwulan_terbaru, name='rehabilitasi_triwulan_terbaru'),
    path('triwulan/rehab-kelamin/', views.rehab_kelamin_tw_terbaru, name='rehab_kelamin_tw_terbaru'),
    path('triwulan/rehab-usia/', views.rehab_usia_tw_terbaru, name='rehab_usia_tw_terbaru'),
    path('triwulan/rehab-pendidikan/', views.rehab_pendidikan_tw_terbaru, name='rehab_pendidikan_tw_terbaru'),

    

    path("proyeksi-pemberantasan/", views.proyeksi_pemberantasan, name="proyeksi_pemberantasan"),
    path("proyeksi-rehabilitasi/", views.proyeksi_rehabilitasi, name="proyeksi_rehabilitasi"),
#   path('triwulan/jenis-narkoba/', views.jenis_narkoba_triwulan_terbaru, name='jenis_narkoba_triwulan_terbaru'),
    

    # Dashboard triwulanan bidang lain ditambahkan di sini, contoh:
    # path('triwulan/pencegahan/<int:pk>/', views.pencegahan_triwulan, name='pencegahan_triwulan'),
    # (lalu isi URL_DASHBOARD_TW di views.py dengan nama URL-nya)


    # ============================================================
    # FITUR UNTUK USER DAN SUPER ADMIN
    # ============================================================

    path('dataset/<int:pk>/unduh/', views.unduh_dataset, name='unduh_dataset'),
    path('dataset/<int:pk>/edit/', views.edit_dataset, name='edit_dataset'),
    path('dataset/<int:pk>/ganti-nama/', views.ganti_nama, name='ganti_nama'),
    path('dataset/<int:pk>/baris/tambah/', views.tambah_baris, name='tambah_baris'),
    path('dataset/<int:pk>/upload-sheet/', views.upload_sheet, name='upload_sheet'),
    path('dataset/<int:pk>/baris/<int:index>/ubah/', views.ubah_baris, name='ubah_baris'),
    path('dataset/<int:pk>/baris/<int:index>/hapus/', views.hapus_baris, name='hapus_baris'),

    path(
        'chart-data/<int:pk>/',
        views.chart_data,
        name='chart_data'
    ),

    path(
        'hapus/<int:pk>/',
        views.hapus_dataset,
        name='hapus_dataset'
    ),
]