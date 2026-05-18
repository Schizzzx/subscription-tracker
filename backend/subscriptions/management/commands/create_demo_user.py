from django.contrib.auth.models import User
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Create or update a development user."

    def add_arguments(self, parser):
        parser.add_argument("--username", default="demo")
        parser.add_argument("--password", default="demo12345")
        parser.add_argument("--email", default="demo@example.com")
        parser.add_argument("--superuser", action="store_true")

    def handle(self, *args, **options):
        username = options["username"]
        password = options["password"]
        email = options["email"]

        user, created = User.objects.get_or_create(username=username, defaults={"email": email})
        user.email = email
        user.set_password(password)
        if options["superuser"]:
            user.is_staff = True
            user.is_superuser = True
        user.save()

        status = "created" if created else "updated"
        self.stdout.write(self.style.SUCCESS(f"Development user {status}: {username} / {password}"))
