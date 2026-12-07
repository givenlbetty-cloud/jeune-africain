from django.db.models import F
from django.db.models.functions import Coalesce
from .models import SiteConfiguration, Book, Category, LienSocial


def _site_configuration_for_request(request):
    if not hasattr(request, "_site_configuration"):
        request._site_configuration = SiteConfiguration.load()
    return request._site_configuration


def site_configuration(request):
    return {
        'site_config': _site_configuration_for_request(request)
    }


# CORRECTION #4: Livres à la une avec scoring de popularité
def featured_books(request):
    """
    Retourne les livres à la une avec scoring: 
    (reads × 0.3) + (downloads × 0.4) + (rating × 30)
    """
    try:
        books = Book.objects.annotate(
            popularity_score = (
                Coalesce(F('reads_count'), 0) * 0.3 + 
                Coalesce(F('downloads_count'), 0) * 0.4 +
                (Coalesce(F('rating'), 0) * 30)
            )
        ).filter(is_published=True).order_by('-popularity_score', '-created_at')[:8]
    except Exception:
        books = Book.objects.filter(is_published=True).order_by('-created_at')[:8]
    
    return {'featured_books': books}


def site_categories(request):
    """Catégories pour la navigation."""
    try:
        categories = Category.objects.all()[:10]
    except Exception:
        categories = []
    return {'site_categories': categories}


def social_links(request):
    """Liens sociaux actifs pour toutes les pages."""
    try:
        links = LienSocial.objects.filter(is_active=True)
    except Exception:
        links = []
    return {'liens_sociaux': links}


def legal_platform(request):
    """Informations légales communes (domaine, contact, description BNC)."""
    from django.conf import settings
    config = _site_configuration_for_request(request)
    domain = getattr(settings, "PLATFORM_DOMAIN", "bncalures.org")
    site_url = getattr(settings, "SITE_URL", "http://localhost:8000").rstrip("/")
    return {
        "platform_domain": domain,
        "platform_url": site_url,
        "contact_email": config.public_contact_email or settings.CONTACT_EMAIL,
        "platform_legal_name": config.legal_entity_name,
        "legal_entity_form": config.legal_entity_form,
        "legal_registered_office": config.registered_office,
        "legal_registration_numbers": config.registration_numbers,
        "publication_director": config.publication_director,
        "privacy_retention_policy": config.privacy_retention_policy,
    }
