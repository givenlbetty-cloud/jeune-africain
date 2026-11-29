import logging
import smtplib

from django.conf import settings
from django.core import signing
from django.core.mail import BadHeaderError, EmailMultiAlternatives
from django.contrib.contenttypes.models import ContentType
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from .models import NewsletterDelivery, NewsletterSubscription

logger = logging.getLogger(__name__)


def send_publication_to_subscribers(publication):
    """Send a published article or event once to every active subscriber."""
    if not publication.is_published:
        return

    content_type = ContentType.objects.get_for_model(publication, for_concrete_model=True)
    subscribers = NewsletterSubscription.objects.filter(is_active=True).iterator()
    for subscription in subscribers:
        delivery, _ = NewsletterDelivery.objects.get_or_create(
            subscription=subscription,
            content_type=content_type,
            object_id=publication.pk,
        )
        send_newsletter_delivery(delivery)


def send_newsletter_delivery(delivery):
    """Send or retry one publication notification."""
    if delivery.status == "sent" or not delivery.subscription.is_active:
        return delivery.status == "sent"

    publication = delivery.content_object
    if publication is None or not publication.is_published:
        delivery.status = "failed"
        delivery.error = "La publication n’existe plus ou n’est pas publiée."
        delivery.save(update_fields=["status", "error"])
        return False

    if hasattr(publication, "get_absolute_url"):
        publication_path = publication.get_absolute_url()
    else:
        publication_path = reverse(
            "catalogue:event_detail",
            kwargs={"event_id": publication.pk},
        )
    site_url = settings.SITE_URL.rstrip("/")
    publication_url = f"{site_url}{publication_path}"
    unsubscribe_token = signing.dumps(
        str(delivery.subscription_id),
        salt="newsletter-unsubscribe",
    )
    unsubscribe_path = reverse(
        "catalogue:newsletter_unsubscribe",
        kwargs={
            "subscription_id": delivery.subscription_id,
            "token": unsubscribe_token,
        },
    )
    unsubscribe_url = f"{site_url}{unsubscribe_path}"
    title = publication.title
    excerpt = getattr(publication, "excerpt", "") or getattr(publication, "description", "")
    context = {
        "title": title,
        "excerpt": excerpt[:500],
        "publication_url": publication_url,
        "unsubscribe_url": unsubscribe_url,
        "site_name": "Bibliothèque Numérique Calures",
    }

    text_body = render_to_string("email/newsletter_publication.txt", context)
    html_body = render_to_string("email/newsletter_publication.html", context)
    message = EmailMultiAlternatives(
        subject="Nouvelle publication — Bibliothèque Numérique Calures",
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[delivery.subscription.email],
    )
    message.attach_alternative(html_body, "text/html")

    try:
        sent = message.send(fail_silently=False)
    except (OSError, smtplib.SMTPException, BadHeaderError, ValueError) as error:
        delivery.status = "failed"
        delivery.error = str(error)[:500]
        delivery.save(update_fields=["status", "error"])
        logger.exception("Newsletter delivery %s failed.", delivery.pk)
        return False

    if not sent:
        delivery.status = "failed"
        delivery.error = "Le serveur e-mail n’a pas accepté le message."
        delivery.save(update_fields=["status", "error"])
        logger.error("Newsletter delivery %s was rejected by the email backend.", delivery.pk)
        return False

    delivery.status = "sent"
    delivery.error = ""
    delivery.sent_at = timezone.now()
    delivery.save(update_fields=["status", "error", "sent_at"])
    return True
