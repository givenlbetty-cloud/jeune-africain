"""
Django settings for BNC (Bibliothèque Numérique) project.
Modern security practices and custom user model.
"""

from pathlib import Path
import os
import dj_database_url
from dotenv import load_dotenv

load_dotenv()

# Build paths
BASE_DIR = Path(__file__).resolve().parent.parent

# Security & Environment
SECRET_KEY = os.environ.get("SECRET_KEY", "django-insecure-dev-key-change-in-production")
DEBUG = os.environ.get("DEBUG", "False") == "True"
CALURES_BRIDGE_URL = os.environ.get(
    "CALURES_BRIDGE_URL",
    "https://calures-editions.vercel.app/integrations/bnc/articles/",
).strip()
CALURES_BRIDGE_TOKEN = os.environ.get("CALURES_BRIDGE_TOKEN", "").strip()
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0"]
CUSTOM_DOMAIN = os.environ.get("CUSTOM_DOMAIN")

# CSRF & Security Configuration
CSRF_TRUSTED_ORIGINS = [
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://0.0.0.0:8000",
    "https://localhost:8000",
    "https://127.0.0.1:8000",
    "https://0.0.0.0:8000",
    "http://localhost:8001",
    "http://127.0.0.1:8001",
    "http://0.0.0.0:8001",
    "https://localhost:8001",
    "https://127.0.0.1:8001",
    "https://0.0.0.0:8001",
    "http://localhost:8003",
    "http://127.0.0.1:8003",
    "http://0.0.0.0:8003",
    "https://localhost:8003",
    "https://127.0.0.1:8003",
    "https://0.0.0.0:8003",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
    "http://0.0.0.0:8080",
    "https://localhost:8080",
    "https://127.0.0.1:8080",
    "https://0.0.0.0:8080",
    "https://bug-free-space-palm-tree-gxxwxj7v554h6vr-8000.app.github.dev",
]


def _register_host(host: str) -> None:
    """Ajoute un hôte à ALLOWED_HOSTS et son origine HTTPS à CSRF_TRUSTED_ORIGINS."""
    host = (host or "").strip()
    if not host or host in ALLOWED_HOSTS:
        return
    ALLOWED_HOSTS.append(host)
    if not host.startswith("."):
        origin = f"https://{host}"
        if origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(origin)


if CUSTOM_DOMAIN:
    _register_host(CUSTOM_DOMAIN)
    _register_host(f"www.{CUSTOM_DOMAIN}")
if os.environ.get("RENDER_EXTERNAL_HOSTNAME"):
    _register_host(os.environ.get("RENDER_EXTERNAL_HOSTNAME"))

for _host in os.environ.get("ALLOWED_HOSTS", "").split(","):
    _register_host(_host)

for _host in ("calures.org", "www.calures.org", "bncalures.org"):
    _register_host(_host)


CSRF_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_HTTPONLY = False  # Keep False for Jazzmin admin
SESSION_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 60 * 60 * 24 * 7  # 7 days
SESSION_SAVE_EVERY_REQUEST = True
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https') if not DEBUG else None
SECURE_SSL_REDIRECT = not DEBUG
SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG
SECURE_HSTS_PRELOAD = not DEBUG
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'

# Email Configuration
# Production : utiliser un service SMTP (Gmail, SendGrid, Mailgun, etc.)
# Définir EMAIL_HOST_USER et EMAIL_HOST_PASSWORD dans les variables d'environnement Render
EMAIL_BACKEND = os.environ.get(
    'EMAIL_BACKEND',
    'django.core.mail.backends.smtp.EmailBackend' if not DEBUG else 'django.core.mail.backends.console.EmailBackend'
)
EMAIL_HOST = os.environ.get('EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', '587'))
EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', 'True') == 'True'
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', 'Calures Éditions <noreply@calures.com>')
SERVER_EMAIL = os.environ.get('SERVER_EMAIL', DEFAULT_FROM_EMAIL)

# CORS Configuration for mobile apps
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://localhost:8001",
    "http://127.0.0.1:8001",
    "http://localhost:8100",  # Ionic
    "http://localhost:8081",  # React Native
]

CORS_ALLOW_CREDENTIALS = True

# Application definition - Jazzmin MUST be first
INSTALLED_APPS = [
    # Jazzmin (avant Django admin)
    "jazzmin",
    
    # Django core
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sites",  # Required for allauth
    
    # REST Framework
    "rest_framework",
    "rest_framework.authtoken",
    "corsheaders",
    
    # Authentication (django-allauth)
    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "allauth.socialaccount.providers.google",
    "allauth.socialaccount.providers.apple",
    "allauth.socialaccount.providers.microsoft",
    
    # Third-party
    "django_filters",
    "import_export",
    "mathfilters",
    "django_ckeditor_5",
    
    # Local apps
    "users.apps.UsersConfig",
    "catalogue.apps.CatalogueConfig",
    "catalogue.apps.MediaConfig",
    "catalogue.apps.FinanceConfig",
    "catalogue.apps.EventsConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware", # Whitenoise for static files
    "corsheaders.middleware.CorsMiddleware",  # CORS middleware
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",  # Language middleware (MUST be after SessionMiddleware)
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "allauth.account.middleware.AccountMiddleware",  # Required for allauth
    "config.pwa_config.PWAMiddleware",  # PWA support
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "django.template.context_processors.i18n",  # i18n context processor
                "catalogue.context_processors.site_configuration",
                "catalogue.context_processors.featured_books",  # CORRECTION #4
                "catalogue.context_processors.site_categories",  # Navigation
                "catalogue.context_processors.social_links",  # Liens sociaux
                "catalogue.context_processors.legal_platform",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Database
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# Render PostgreSQL Database (Production)
db_from_env = dj_database_url.config(conn_max_age=600)
if db_from_env:
    DATABASES['default'].update(db_from_env)
elif not DEBUG:
    import warnings
    warnings.warn(
        "⚠️ DATABASE_URL non défini en production ! "
        "L'app utilise SQLite — les données seront perdues à chaque déploiement.",
        RuntimeWarning
    )

# Auth & Custom User Model
AUTH_USER_MODEL = "users.CustomUser"

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# Internationalization (i18n)
LANGUAGE_CODE = "fr"  # Default language
LANGUAGES = [
    ('fr', 'Français'),
    ('en', 'English'),
    ('ar', 'العربية'),
]
TIME_ZONE = "Africa/Dakar"
USE_I18N = True
USE_L10N = True
USE_TZ = True

# Locale paths for translations
LOCALE_PATHS = [
    BASE_DIR / 'locale',
]

# Language cookie settings
LANGUAGE_COOKIE_AGE = 31536000  # 1 year
LANGUAGE_COOKIE_SECURE = True
LANGUAGE_COOKIE_HTTPONLY = False  # Must be False for JavaScript access
LANGUAGE_COOKIE_SAMESITE = 'Lax'

# Static files
STATIC_URL = "/static/"
STATICFILES_DIRS = []
if (BASE_DIR / "static").exists():
    STATICFILES_DIRS = [BASE_DIR / "static"]

STATIC_ROOT = BASE_DIR / "staticfiles"

# Storage configuration
STATIC_FILES_BACKEND = "whitenoise.storage.CompressedManifestStaticFilesStorage"
if DEBUG:
    STATIC_FILES_BACKEND = "django.contrib.staticfiles.storage.StaticFilesStorage"

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": STATIC_FILES_BACKEND,
    },
}

# Upload Limits (Increased for bulk processing)
DATA_UPLOAD_MAX_MEMORY_SIZE = 524288000  # 500 MB (default 2.5MB)
FILE_UPLOAD_MAX_MEMORY_SIZE = 524288000  # 500 MB (default 2.5MB)

MEDIA_URL = "/media/"
# Sur Render : utiliser le disque persistant montée sur /var/data/media
# En local : dossier media/ classique
MEDIA_ROOT = Path(os.environ.get("RENDER_MEDIA_ROOT", str(BASE_DIR / "media")))

# Default primary key field type
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# REST Framework Configuration
REST_FRAMEWORK = {
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticatedOrReadOnly',
    ],
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '100/hour',
        'user': '1000/hour',
    },
}

# Jazzmin Configuration - SIMPLIFIÉ POUR NON-TECHNICIENS
JAZZMIN_SETTINGS = {
    "site_title": "Administration Calures",
    "site_header": "Bibliothèque Calures",
    "site_brand": "Calures Admin",
    "site_logo": None,  # Utilise le css si null
    "welcome_sign": "Bienvenue dans l'administration Calures",
    "copyright": "Calures Éditions",
    "user_avatar": None,
    
    # ✅ Navigation optimisée
    "show_sidebar": True,
    "navigation_expanded": True,
    "show_ui_builder": False,
    
    # ✅ Icônes professionnelles
    "icons": {
        "users.CustomUser": "fas fa-users",
        
        # Configuration
        "catalogue.SiteConfiguration": "fas fa-cogs",
        "catalogue.PrintOrder": "fas fa-print",
        "catalogue.PaymentProxy": "fas fa-credit-card",
        "catalogue.NewsletterSubscription": "fas fa-envelope",
        "catalogue.NewsletterDelivery": "fas fa-paper-plane",
        
        # Catalogue Principal
        "catalogue.Book": "fas fa-book-open",
        "catalogue.Author": "fas fa-feather-alt",
        "catalogue.Category": "fas fa-tags",
        
        # Médias (Proxies)
        "catalogue.AudiobookProxy": "fas fa-headphones",
        "catalogue.VideoProxy": "fas fa-video",
        "catalogue.PodcastProxy": "fas fa-microphone",
        
        # Gestion
        "catalogue.MerchantAccountProxy": "fas fa-university",
        "catalogue.EventProxy": "fas fa-calendar-alt",
        "catalogue.ReadingSession": "fas fa-chart-pie",
        "catalogue.Library": "fas fa-building",
    },
    
    # ✅ Ordre LOGIQUE (Pertinence)
    "order_with_respect_to": [
        # 1. Priorités opérationnelles et coordonnées légales
        "catalogue.SiteConfiguration",
        "catalogue.PrintOrder",
        "catalogue.PaymentProxy",
        "catalogue.NewsletterSubscription",
        "catalogue.NewsletterDelivery",
        
        # 2. Utilisateurs et catalogue
        "users.CustomUser",
        "catalogue.Book",
        "catalogue.Author",
        "catalogue.Category",
        
        # 3. Les Médias Interactifs
        "catalogue.AudiobookProxy",
        "catalogue.VideoProxy",
        "catalogue.PodcastProxy",
        
        # 4. Activité des utilisateurs
        "catalogue.ReadingSession",
        
        # 5. Finances et gestion
        "catalogue.MerchantAccountProxy",
        "catalogue.EventProxy",
        "catalogue.Library",
    ],
    
    # ✅ Modèles masqués (bruit visuel)
    "hide_models": [
        "auth.Group",
        "sites.Site",
        "account.EmailAddress",
        "socialaccount.SocialAccount",
        "socialaccount.SocialApp",
        "socialaccount.SocialToken",
        "authtoken.TokenProxy",
        "catalogue.AuthorMedia",
        "catalogue.LibraryBook",
        "catalogue.AuthorBook",
        "catalogue.AuditLog",
        "catalogue.ReaderActivity",
        "catalogue.BookSimilarity",
        "catalogue.UserRecommendation",
        "catalogue.RecommendationStatistic",
        "catalogue.SyncQueue",
        "catalogue.UserRecommendationFeedback",
        # Masquer les modèles originaux remplacés par les proxies
        "catalogue.AudiobookMetadata",
        "catalogue.VideoMaterial",
        "catalogue.Podcast",
        "catalogue.MerchantPaymentAccount",
    ],
    
    "default_icon_parents": "fas fa-folder",
    "default_icon_children": "fas fa-circle",
    "search_model": [
        "catalogue.Book",
        "users.CustomUser",
        "catalogue.Author",
        "catalogue.PrintOrder",
        "catalogue.PaymentProxy",
        "catalogue.NewsletterSubscription",
    ],
}

# ✅ Design Professionnel (Thème sombre/bleu "Enterprise")
JAZZMIN_UI_TWEAKS = {
    "navbar_small_text": False,
    "footer_small_text": False,
    "body_small_text": False,
    "brand_small_text": False,
    "brand_colour": "navbar-light",
    "accent": "accent-indigo",
    "navbar": "navbar-white navbar-light",
    "no_navbar_border": False,
    "navbar_fixed": False,
    "layout_boxed": False,
    "footer_fixed": False,
    "sidebar_fixed": True,
    "sidebar": "sidebar-dark-indigo",  # Bleu professionnel foncé
    "sidebar_nav_small_text": False,
    "sidebar_disable_expand": False,
    "sidebar_nav_child_indent": True,
    "main_bg_color": "#f4f6f9",
    "button_classes": {
        "primary": "btn-primary",
        "secondary": "btn-secondary",
        "info": "btn-info",
        "warning": "btn-warning",
        "danger": "btn-danger",
        "success": "btn-success"
    }
}

# Logging
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
}

# Django-allauth Configuration
SITE_ID = 1

AUTHENTICATION_BACKENDS = [
    # Needed to login by username in Django admin, regardless of `allauth`
    'django.contrib.auth.backends.ModelBackend',

    # Custom Backend for Phone/OTP Authentication
    'users.authentication.PhoneBackend',
    
    # `allauth` specific authentication methods, such as login by e-mail
    'allauth.account.auth_backends.AuthenticationBackend',
    
    # Social account authentication (handled by provider plugins)
    # No need to specify explicit backends - providers are auto-discovered
]

# Allauth settings (v0.63.x compatible)
ACCOUNT_AUTHENTICATION_METHOD = 'username_email'  # Connexion par email OU username
ACCOUNT_EMAIL_REQUIRED = True
ACCOUNT_USERNAME_REQUIRED = True
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_EMAIL_VERIFICATION = 'mandatory'  # Require email verification before login

# Login URLs
LOGIN_URL = 'users:login'
LOGIN_REDIRECT_URL = 'home'
ACCOUNT_LOGOUT_REDIRECT_URL = 'home'

# OAuth Multi-Provider Configuration (Google, Apple, Microsoft)
SOCIALACCOUNT_PROVIDERS = {
    'google': {
        'SCOPE': [
            'profile',
            'email',
        ],
        'AUTH_PARAMS': {
            'access_type': 'online',
        },
        'APP': {
            'client_id': os.getenv('GOOGLE_OAUTH_CLIENT_ID', ''),
            'secret': os.getenv('GOOGLE_OAUTH_SECRET', ''),
            'key': ''
        }
    },
    'apple': {
        'SCOPE': [
            'email',
            'name',
        ],
        'AUTH_PARAMS': {
            'response_mode': 'form_post',
        },
        'APP': {
            'client_id': os.getenv('APPLE_OAUTH_CLIENT_ID', ''),
            'secret': os.getenv('APPLE_OAUTH_SECRET', ''),
            'key': os.getenv('APPLE_TEAM_ID', ''),
        },
        'VERIFIED_EMAIL': True,
        'VERSION': 'v1',
    },
    'microsoft': {
        'TENANT': os.getenv('MICROSOFT_TENANT', 'common'),
        'SCOPE': [
            'User.Read',
            'email',
            'profile',
        ],
        'AUTH_PARAMS': {},
        'APP': {
            'client_id': os.getenv('MICROSOFT_OAUTH_CLIENT_ID', ''),
            'secret': os.getenv('MICROSOFT_OAUTH_SECRET', ''),
            'key': '',
        },
        'VERIFIED_EMAIL': True,
    }
}

SOCIALACCOUNT_AUTO_SIGNUP = True
SOCIALACCOUNT_QUERY_EMAIL = True
SOCIALACCOUNT_EMAIL_REQUIRED = True
SOCIALACCOUNT_EMAIL_VERIFICATION = 'none'  # OAuth providers already verify emails

# Social adapter: auto-link OAuth logins to existing email accounts
SOCIALACCOUNT_ADAPTER = 'users.social_adapter.AutoLinkSocialAccountAdapter'

# ============================================================================
# PAYMENT GATEWAYS CONFIGURATION
# ============================================================================

# Stripe Configuration
STRIPE_API_KEY = os.getenv('STRIPE_API_KEY', '')
STRIPE_PUBLISHABLE_KEY = os.getenv('STRIPE_PUBLISHABLE_KEY', '')
STRIPE_WEBHOOK_SECRET = os.getenv('STRIPE_WEBHOOK_SECRET', '')

# PayPal Configuration
PAYPAL_CLIENT_ID = os.getenv('PAYPAL_CLIENT_ID', '')
PAYPAL_CLIENT_SECRET = os.getenv('PAYPAL_CLIENT_SECRET', '')
PAYPAL_MODE = os.getenv('PAYPAL_MODE', 'sandbox')  # 'sandbox' or 'live'

# Moneroo Configuration (unified payment gateway for RDC)
MONEROO_MODE = os.getenv('MONEROO_MODE', 'sandbox').lower()
MONEROO_API_KEY = os.getenv('MONEROO_API_KEY', '') or os.getenv('MONEROO_PUBLIC_KEY', '')
MONEROO_PUBLIC_KEY = MONEROO_API_KEY
MONEROO_SECRET_KEY = os.getenv('MONEROO_SECRET_KEY', '') or os.getenv('MONEROO_WEBHOOK_SECRET', '')
MONEROO_WEBHOOK_SECRET = MONEROO_SECRET_KEY
MONEROO_API_URL = os.getenv('MONEROO_API_URL', 'https://api.moneroo.io/v1')
USE_MONEROO_FOR_ALL = os.getenv('USE_MONEROO_FOR_ALL', 'True') == 'True'
# Devise envoyée à Moneroo : CDF en production (RDC), USD pour Test Payment Gateway (Sandbox)
MONEROO_CURRENCY = os.getenv('MONEROO_CURRENCY', os.getenv('DEFAULT_CURRENCY', 'CDF'))

# Flutterwave Configuration (fallback mobile money)
FLUTTERWAVE_SECRET_KEY = os.getenv('FLUTTERWAVE_SECRET_KEY', '')
FLUTTERWAVE_PUBLIC_KEY = os.getenv('FLUTTERWAVE_PUBLIC_KEY', '')

# Mobile Money Configuration (Airtel Money, M-Pesa, Orange Money RDC)
AIRTEL_CLIENT_ID = os.getenv('AIRTEL_CLIENT_ID', '')
AIRTEL_CLIENT_SECRET = os.getenv('AIRTEL_CLIENT_SECRET', '')
AIRTEL_PIN = os.getenv('AIRTEL_PIN', '')

MPESA_CONSUMER_KEY = os.getenv('MPESA_CONSUMER_KEY', '')
MPESA_CONSUMER_SECRET = os.getenv('MPESA_CONSUMER_SECRET', '')
MPESA_SHORTCODE = os.getenv('MPESA_SHORTCODE', '')
MPESA_PASSKEY = os.getenv('MPESA_PASSKEY', '')

ORANGE_MONEY_API_KEY = os.getenv('ORANGE_MONEY_API_KEY', '')
ORANGE_MONEY_API_SECRET = os.getenv('ORANGE_MONEY_API_SECRET', '')

# Payment Configuration
SITE_URL = os.getenv('SITE_URL', 'http://localhost:8000')
PLATFORM_DOMAIN = os.getenv('PLATFORM_DOMAIN', 'bncalures.org')
CONTACT_EMAIL = os.getenv('CONTACT_EMAIL', 'calureseditions@gmail.com')
ADMIN_NOTIFICATION_EMAIL = os.getenv('ADMIN_NOTIFICATION_EMAIL', 'calureseditions@gmail.com')
# Prix livre audio = prix du livre numérique × ce pourcentage (100 = même prix)
AUDIOBOOK_PRICE_PERCENT = int(os.getenv('AUDIOBOOK_PRICE_PERCENT', '100'))
DEFAULT_CURRENCY = 'CDF'  # Francs Congolais
PAYMENT_TIMEOUT_MINUTES = 30  # Délai avant annulation paiement

# Free preview pages (livres payants)
FREE_PREVIEW_PAGES = int(os.getenv('FREE_PREVIEW_PAGES', '30'))

# Éditeur du champ Contenu des articles. Pas d'envoi d'image : la couverture a son propre champ.
CKEDITOR_5_FILE_UPLOAD_PERMISSION = "staff"
CKEDITOR_5_CUSTOM_CSS = "css/article-editor.css"
CKEDITOR_5_CONFIGS = {
    "article": {
        "language": "fr",
        "toolbar": [
            "heading", "|",
            "bold", "italic", "underline", "|",
            "fontSize", "fontColor", "|",
            "link", "|",
            "bulletedList", "numberedList", "|",
            "undo", "redo", "removeFormat",
        ],
        "heading": {
            "options": [
                {"model": "paragraph", "title": "Paragraphe", "class": "ck-heading_paragraph"},
                {"model": "heading2", "title": "Grand titre", "class": "ck-heading_heading2"},
                {"model": "heading3", "title": "Sous-titre", "class": "ck-heading_heading3"},
            ]
        },
        "fontSize": {
            "options": ["small", "default", "big", "huge"],
        },
        "fontColor": {
            "colors": [
                {"color": "#1B2A4A", "label": "Bleu Calures"},
                {"color": "#E63946", "label": "Rouge"},
                {"color": "#1B7F4E", "label": "Vert"},
                {"color": "#C2410C", "label": "Orange"},
                {"color": "#111111", "label": "Noir"},
            ],
            "colorPicker": True,
        },
        "link": {
            "addTargetToExternalLinks": True,
            "defaultProtocol": "https://",
        },
    },
}
