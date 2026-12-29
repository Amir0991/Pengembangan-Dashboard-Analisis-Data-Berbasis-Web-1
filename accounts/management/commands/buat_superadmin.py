from getpass import getpass

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from accounts.models import Profile


class Command(BaseCommand):
    help = 'Membuat (atau menaikkan) akun Super Admin pertama.'

    def add_arguments(self, parser):
        parser.add_argument('--username', default='superadmin')
        parser.add_argument('--password', default=None)
        parser.add_argument('--nama', default='Super Admin')

    def handle(self, *args, **opts):
        User = get_user_model()
        username = opts['username']
        password = opts['password'] or getpass('Kata sandi: ')

        if not password:
            raise CommandError('Kata sandi tidak boleh kosong.')

        user, dibuat = User.objects.get_or_create(username=username)
        user.is_staff = True
        user.is_superuser = True
        user.first_name = opts['nama']
        user.set_password(password)
        user.save()

        Profile.objects.update_or_create(
            user=user,
            defaults={
                'role': Profile.ROLE_SUPERADMIN,
                'status': Profile.STATUS_APPROVED,
                'nama_lengkap': opts['nama'],
            },
        )

        self.stdout.write(self.style.SUCCESS(
            f'Super Admin "{username}" {"dibuat" if dibuat else "diperbarui"}.'
        ))
