from django.core import mail
from django.core import signing
from django.test import TestCase, override_settings
from django.urls import reverse

from catalogue.models import Article, Event, NewsletterDelivery, NewsletterSubscription, SiteConfiguration


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    DEFAULT_FROM_EMAIL="newsletter@example.com",
    SITE_URL="https://bncalures.example",
    SECURE_SSL_REDIRECT=False,
)
class NewsletterTests(TestCase):
    def setUp(self):
        SiteConfiguration.objects.create(admin_notification_email="admin@example.com")
        self.subscription = NewsletterSubscription.objects.create(email="reader@example.com")

    def test_published_article_is_emailed_once_with_unsubscribe_link(self):
        with self.captureOnCommitCallbacks(execute=True):
            article = Article.objects.create(
                title="Nouveauté littéraire",
                excerpt="Un nouvel article à découvrir.",
                content="Contenu complet.",
                is_published=True,
            )

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["reader@example.com"])
        self.assertIn("https://bncalures.example/fr/books/actualites/", mail.outbox[0].body)
        self.assertIn("newsletter/desinscription", mail.outbox[0].body)
        self.assertEqual(NewsletterDelivery.objects.get().status, "sent")

        with self.captureOnCommitCallbacks(execute=True):
            article.title = "Titre modifié"
            article.save()

        self.assertEqual(len(mail.outbox), 1)

    def test_published_event_is_emailed_to_subscribers(self):
        from django.utils import timezone

        with self.captureOnCommitCallbacks(execute=True):
            Event.objects.create(
                title="Rencontre littéraire",
                description="Une rencontre à Kinshasa.",
                date_start=timezone.now(),
                is_published=True,
            )

        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("event/", mail.outbox[0].body)

    def test_unsubscribe_requires_confirmation_and_stops_future_emails(self):
        token = signing.dumps(str(self.subscription.pk), salt="newsletter-unsubscribe")
        url = reverse(
            "catalogue:newsletter_unsubscribe",
            kwargs={"subscription_id": self.subscription.pk, "token": token},
        )

        self.assertEqual(self.client.get(url).status_code, 200)
        self.subscription.refresh_from_db()
        self.assertTrue(self.subscription.is_active)

        response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        self.subscription.refresh_from_db()
        self.assertFalse(self.subscription.is_active)
        self.assertIsNotNone(self.subscription.unsubscribed_at)

        with self.captureOnCommitCallbacks(execute=True):
            Article.objects.create(
                title="Nouvelle publication",
                excerpt="Extrait.",
                content="Contenu.",
                is_published=True,
            )
        self.assertEqual(len(mail.outbox), 0)

    def test_invalid_unsubscribe_token_is_rejected(self):
        url = reverse(
            "catalogue:newsletter_unsubscribe",
            kwargs={"subscription_id": self.subscription.pk, "token": "invalid"},
        )

        self.assertEqual(self.client.get(url).status_code, 404)

    def test_subscribe_validates_email_and_reactivates_unsubscribed_address(self):
        url = reverse("catalogue:newsletter_subscribe")
        self.subscription.is_active = False
        self.subscription.save(update_fields=["is_active"])

        response = self.client.post(url, {"email": " READER@example.com "})

        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["admin@example.com"])
        self.assertIn("reader@example.com", mail.outbox[0].body)
        self.subscription.refresh_from_db()
        self.assertTrue(self.subscription.is_active)
        self.assertIsNone(self.subscription.unsubscribed_at)

        response = self.client.post(url, {"email": "not-an-email"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(NewsletterSubscription.objects.count(), 1)
