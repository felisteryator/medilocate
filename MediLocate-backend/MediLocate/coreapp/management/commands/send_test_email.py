"""Check that MediLocate can send email.

Usage:
    python manage.py send_test_email someone@example.com
"""

from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Send a test email to check the email settings in .env."

    def add_arguments(self, parser):
        parser.add_argument("recipient", help="Address to send the test email to.")

    def handle(self, *args, **options):
        if settings.EMAIL_BACKEND.endswith("console.EmailBackend"):
            self.stdout.write(self.style.WARNING(
                "EMAIL_HOST is not set, so the email below is only printed here, "
                "not sent. Add your details to .env (see .env.example)."
            ))
        else:
            self.stdout.write(
                f"Sending through {settings.EMAIL_HOST}:{settings.EMAIL_PORT} "
                f"as {settings.EMAIL_HOST_USER or '(no user)'}..."
            )
        try:
            send_mail(
                "MediLocate test email",
                "If you can read this, MediLocate can send email.",
                settings.DEFAULT_FROM_EMAIL,
                [options["recipient"]],
                fail_silently=False,
            )
        except Exception as exc:
            raise CommandError(f"Sending failed: {exc}") from exc
        self.stdout.write(self.style.SUCCESS(f"Test email sent to {options['recipient']}."))
