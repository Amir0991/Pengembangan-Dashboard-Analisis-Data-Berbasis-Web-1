from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect

from .permissions import is_approved


class ApprovedUserMiddleware:
    """Keluarkan pengguna yang statusnya dicabut Super Admin saat sesi masih aktif."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, 'user', None)

        if (
            user is not None
            and user.is_authenticated
            and not is_approved(user)
            and request.path not in ('/masuk/', '/keluar/')
        ):
            logout(request)
            messages.error(
                request,
                'Akses akun Anda tidak aktif. Hubungi Super Admin.',
            )
            return redirect('login')

        return self.get_response(request)
