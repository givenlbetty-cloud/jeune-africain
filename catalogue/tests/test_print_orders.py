from decimal import Decimal

from django.core import mail
from django.contrib import admin
from django.test import TestCase, override_settings
from django.urls import reverse

import catalogue.admin  # noqa: F401
from catalogue.models import Book, PrintOrder, SiteConfiguration


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    CONTACT_EMAIL="orders@example.com",
    DEFAULT_FROM_EMAIL="noreply@example.com",
    SECURE_SSL_REDIRECT=False,
)
class PrintOrderTests(TestCase):
    def setUp(self):
        SiteConfiguration.objects.create(admin_notification_email="orders@example.com")
        self.book = Book.objects.create(
            title="Livre de test",
            isbn="9780000000001",
            language="fr",
            price=Decimal("10.00"),
            is_published=True,
        )
        self.url = reverse("catalogue:order_print", args=[self.book.pk])

    def test_email_order_is_saved_and_notifies_calures(self):
        response = self.client.post(self.url, {
            "full_name": "Aline Test",
            "contact_method": "email",
            "email": "aline@example.com",
            "city": "Kinshasa",
        })

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])
        order = PrintOrder.objects.get()
        self.assertEqual(order.contact_method, "email")
        self.assertEqual(order.email, "aline@example.com")
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["orders@example.com"])
        self.assertIn("aline@example.com", mail.outbox[0].body)

    def test_whatsapp_order_notifies_calures_with_customer_contact_link(self):
        response = self.client.post(self.url, {
            "full_name": "Aline Test",
            "contact_method": "whatsapp",
            "phone": "+243 812 345 678",
            "city": "Kinshasa",
        })

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])
        order = PrintOrder.objects.get()
        self.assertEqual(order.contact_method, "whatsapp")
        self.assertEqual(order.phone, "+243 812 345 678")
        self.assertIn("https://wa.me/243812345678", mail.outbox[0].body)

    def test_missing_preferred_contact_does_not_create_order(self):
        response = self.client.post(self.url, {
            "full_name": "Aline Test",
            "contact_method": "whatsapp",
            "city": "Kinshasa",
        })

        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()["success"])
        self.assertFalse(PrintOrder.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_invalid_email_does_not_create_order(self):
        response = self.client.post(self.url, {
            "full_name": "Aline Test",
            "contact_method": "email",
            "email": "not-an-email",
            "city": "Kinshasa",
        })

        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()["success"])
        self.assertFalse(PrintOrder.objects.exists())

    def test_print_orders_are_available_in_admin(self):
        self.assertIn(PrintOrder, admin.site._registry)
