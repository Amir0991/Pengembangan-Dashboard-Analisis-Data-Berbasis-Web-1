from django.db import models


class Dataset(models.Model):
    nama_file = models.CharField(max_length=255)
    tipe_file = models.CharField(max_length=20)
    headers = models.JSONField()
    rows = models.JSONField()
    tanggal_upload = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nama_file