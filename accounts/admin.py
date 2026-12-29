from django.contrib import admin

from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'nama_lengkap', 'role', 'status', 'dibuat')
    list_filter = ('role', 'status')
    search_fields = ('user__username', 'nama_lengkap', 'instansi')
