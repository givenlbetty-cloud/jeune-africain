from decimal import Decimal
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from catalogue.models import Book, Payment, SiteConfiguration


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    MONEROO_CURRENCY="CDF",
    SECURE_SSL_REDIRECT=False,
)
class MonerooCurrencyTests(TestCase):
    def setUp(self):
        SiteConfiguration.objects.create(admin_notification_email="admin@example.com")
        user = get_user_model().objects.create_user(
            username="reader",
            email="reader@example.com",
            password="test-password",
        )
        self.client.force_login(user)
        self.book = Book.objects.create(
            title="Livre de paiement",
            isbn="9780000000003",
            language="fr",
            price=Decimal("1000"),
        )
        mail.outbox.clear()

    @patch("catalogue.views_moneroo.requests.post")
    def test_configured_currency_is_used_when_request_omits_it(self, mock_post):
        response_from_provider = Mock()
        response_from_provider.json.return_value = {"data": {"checkout_url": "https://pay.example/checkout"}}
        mock_post.return_value = response_from_provider

        response = self.client.post(
            reverse("moneroo:initiate_payment"),
            {
                "amount": "1000",
                "payment_method": "card",
                "reference": "PAYMENT-CDF-1",
                "book_id": str(self.book.pk),
            },
        )

        self.assertRedirects(response, "https://pay.example/checkout", fetch_redirect_response=False)
        self.assertEqual(mock_post.call_args.kwargs["json"]["currency"], "CDF")
        self.assertEqual(Payment.objects.get().currency, "CDF")
