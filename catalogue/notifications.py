import logging

from django.conf import settings
from django.core.mail import send_mail

from catalogue.models import SiteConfiguration

logger = logging.getLogger(__name__)


def send_admin_notification(subject, message):
    """Send an operational alert to the address configured in the admin."""
    try:
        recipient = (
            SiteConfiguration.objects.filter(pk=1)
            .values_list("admin_notification_email", flat=True)
            .first()
            or settings.ADMIN_NOTIFICATION_EMAIL
        )
        sent = send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False,
        )
    except Exception:
        logger.exception("Could not send admin notification: %s", subject)
        return False

    if not sent:
        logger.error("Admin notification was not sent: %s", subject)
    return bool(sent)
