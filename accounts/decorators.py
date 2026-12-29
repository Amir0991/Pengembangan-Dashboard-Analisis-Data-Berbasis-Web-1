from functools import wraps

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect

from .permissions import has_cap


def izin_required(capability, ajax=False):
    """Batasi view berdasarkan kemampuan peran (upload, edit, delete, download, ...)."""

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if has_cap(request.user, capability):
                return view(request, *args, **kwargs)

            if ajax:
                return JsonResponse(
                    {'error': 'Akun Anda tidak memiliki izin untuk tindakan ini.'},
                    status=403,
                )

            messages.error(request, 'Akun Anda tidak memiliki izin untuk tindakan ini.')
            return redirect('home')

        return wrapper

    return decorator
