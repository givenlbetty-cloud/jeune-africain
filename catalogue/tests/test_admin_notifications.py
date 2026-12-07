from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings

from catalogue.models import Book, Payment, SiteConfiguration


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    DEFAULT_FROM_EMAIL="noreply@example.com",
)
class PaymentAdminNotificationTests(TestCase):
    def setUp(self):
        SiteConfiguration.objects.create(admin_notification_email="admin@example.com")
        self.user = get_user_model().objects.create_user(
            username="reader",
            email="reader@example.com",
            password="test-password",
        )
        self.book = Book.objects.create(
            title="Livre acheté",
            isbn="9780000000002",
            language="fr",
            price=Decimal("1000"),
        )
        mail.outbox.clear()

    def test_admin_is_notified_once_per_payment_status_change(self):
        with self.captureOnCommitCallbacks(execute=True):
            payment = Payment.objects.create(
                user=self.user,
                book=self.book,
                amount=Decimal("1000"),
                currency="CDF",
                transaction_id="PAYMENT-1",
                status="pending",
            )

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["admin@example.com"])
        self.assertIn("1000 CDF", mail.outbox[0].body)

        with self.captureOnCommitCallbacks(execute=True):
            payment.status = "completed"
            payment.save(update_fields=["status"])

        self.assertEqual(len(mail.outbox), 2)
        self.assertIn("Complété", mail.outbox[1].subject)

        with self.captureOnCommitCallbacks(execute=True):
            payment.amount = Decimal("1200")
            payment.save(update_fields=["amount"])

        self.assertEqual(len(mail.outbox), 2)
