"""
Configuration Django Admin SIMPLIFIÉE pour utilisateurs non-techniques.
Focus sur les actions essentielles uniquement.
"""

from django import forms
from django.contrib import admin, messages
from django.utils.html import format_html, mark_safe
from django_ckeditor_5.widgets import CKEditor5Widget
from django.urls import reverse, path
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.db import IntegrityError, connections, router, transaction
from django.db.models import Count
from django.forms import ValidationError
from django.forms.models import BaseInlineFormSet
from .article_content import content_for_editor
from .calures_bridge import CaluresBridgeError, send_article_to_calures
from .models import (
    Book, Author, Library, Payment, Event, 
    ReadingSession, BookRating, Category, AuthorBook, MerchantPaymentAccount,
    BookSimilarity, UserPreference, UserRecommendation, RecommendationStatistic,
    SyncQueue, UserRecommendationFeedback,
    AudiobookMetadata, VideoMaterial, Podcast,
    SiteConfiguration, Donateur, LienSocial, Article, NewsletterSubscription,
    NewsletterDelivery, PrintOrder
)
from .proxy_models import (
    AudiobookProxy, VideoProxy, PodcastProxy, 
    PaymentProxy, MerchantAccountProxy, 
    EventProxy
)

# =============================================================
# SIMPLIFICATIONS - Affichage des listes
# =============================================================

class AudiobookInline(admin.StackedInline):
    """Inline pour l'audiobook."""
    model = AudiobookMetadata
    extra = 0
    fields = ('duration_hours', 'narrator', 'audio_file', 'is_published')

class VideoInline(admin.TabularInline):
    """Inline pour les vidéos."""
    model = VideoMaterial
    extra = 0
    fields = ('title', 'video_type', 'external_url', 'is_published')

class PodcastInline(admin.TabularInline):
    """Inline pour les podcasts."""
    model = Podcast
    extra = 0
    fields = ('title', 'episode_count', 'is_active')

class AuthorBookConflict(Exception):
    """An author association changed after the inline was validated."""


class AuthorBookInlineFormSet(BaseInlineFormSet):
    """Empêche de soumettre deux fois le même auteur avec le même rôle."""

    def __init__(self, *args, author_link_conflict=False, **kwargs):
        self.author_link_conflict = author_link_conflict
        super().__init__(*args, **kwargs)

    def clean(self):
        if self.author_link_conflict:
            raise ValidationError(
                "Cet auteur vient d'être associé à ce livre avec ce rôle. "
                "Aucune modification de cet enregistrement n'a été sauvegardée. "
                "Vos champs saisis sont affichés ci-dessous. Rechargez la fiche "
                "pour vérifier les auteurs avant de réessayer."
            )
        super().clean()
        if any(self.errors):
            return

        seen = set()
        for form in self.forms:
            if not form.cleaned_data or form.cleaned_data.get('DELETE'):
                continue

            author = form.cleaned_data.get('author')
            role = form.cleaned_data.get('role')
            if not author or not role:
                continue

            identity = (author.pk, role)
            if identity in seen:
                raise ValidationError(
                    "Cet auteur est déjà associé à ce livre avec ce rôle. "
                    "Supprimez la ligne en double ou choisissez un autre rôle."
                )
            seen.add(identity)

    def _save_author_link(self, form, save, *args, commit=True):
        using = router.db_for_write(self.model, instance=form.instance)
        try:
            # A savepoint is needed before querying after an IntegrityError.
            with transaction.atomic(using=using):
                return save(form, *args, commit=commit)
        except IntegrityError as error:
            cause = error.__cause__
            sqlstate = getattr(cause, 'sqlstate', None) or getattr(cause, 'pgcode', None)
            table = self.model._meta.db_table
            columns = {'author_id', 'book_id', 'role'}
            # Identify the constraint itself: the conflicting row might already
            # have been removed by another transaction by the time we get here.
            if sqlstate == '23505':  # PostgreSQL, psycopg 2 or 3.
                diag = cause.diag
                if diag.table_name == table:
                    connection = connections[using]
                    with connection.cursor() as cursor:
                        constraints = connection.introspection.get_constraints(cursor, table)
                    constraint = constraints.get(diag.constraint_name, {})
                    if constraint.get('unique') and set(constraint.get('columns', [])) == columns:
                        raise AuthorBookConflict from error
            elif getattr(cause, 'sqlite_errorname', None) == 'SQLITE_CONSTRAINT_UNIQUE':
                violated_columns = set(str(cause).removeprefix('UNIQUE constraint failed: ').split(', '))
                if violated_columns == {f'{table}.{column}' for column in columns}:
                    raise AuthorBookConflict from error
            raise

    def save_new(self, form, commit=True):
        return self._save_author_link(form, super().save_new, commit=commit)

    def save_existing(self, form, instance, commit=True):
        return self._save_author_link(
            form, super().save_existing, instance, commit=commit,
        )

class AuthorBookInline(admin.TabularInline):
    """Inline pour gérer les auteurs depuis le livre."""
    model = AuthorBook
    formset = AuthorBookInlineFormSet
    extra = 1
    autocomplete_fields = ['author'] # To allow searching authors
    verbose_name = "Associer un auteur"
    verbose_name_plural = "Auteurs du livre"

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    """Admin simplifié pour les livres."""
    
    inlines = [AuthorBookInline, AudiobookInline, VideoInline, PodcastInline]
    search_fields = ('title', 'isbn', 'description')  # Important pour autocomplete_fields des autres modèles
    
    # ✅ Colonnes affichées - ESSENTIELLES UNIQUEMENT
    list_display = ('title', 'get_authors', 'genre', 'price_display', 'is_paid_badge', 'get_cover_preview')
    
    # ✅ Filtres importants seulement
    list_filter = ('is_paid', 'genre', 'language', 'created_at')
    
    # ✅ Recherche rapide
    search_fields = ('title', 'isbn', 'description')
    
    # ✅ Champs du formulaire - RÉDUITS
    fieldsets = (
        ('📖 INFORMATIONS ESSENTIELLES', {
            'fields': ('title', 'isbn', 'description', 'genre', 'language')
        }),
        ('📚 DETAILS', {
            'fields': ('pages_count', 'cover', 'pdf_file', 'epub_file'),
            'classes': ('collapse',),
        }),
        ('💰 TARIFICATION', {
            'fields': ('price', 'discount_percentage', 'is_paid', 'free_pages_count', 'is_published', 'publication_date'),
            'description': 'Configurez le prix et la disponibilité du livre'
        }),
    )
    
    readonly_fields = ('created_at', 'updated_at')
    
    ordering = ('-created_at',)

    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        try:
            return super().changeform_view(request, object_id, form_url, extra_context)
        except AuthorBookConflict:
            # The admin's transaction has rolled back the entire submission.
            # Bind the same POST again, forcing a validation error, never a retry.
            request._author_link_conflict = True
            try:
                return super().changeform_view(request, object_id, form_url, extra_context)
            finally:
                del request._author_link_conflict

    def get_formset_kwargs(self, request, obj, inline, prefix):
        kwargs = super().get_formset_kwargs(request, obj, inline, prefix)
        if isinstance(inline, AuthorBookInline):
            kwargs['author_link_conflict'] = getattr(request, '_author_link_conflict', False)
        return kwargs

    def save_model(self, request, obj, form, change):
        # Inline authors are saved after the book. Do not infer an author
        # in between form validation and saving those explicit associations.
        obj._defer_author_linking = True
        try:
            super().save_model(request, obj, form, change)
        finally:
            del obj._defer_author_linking

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        authors_deleted = any(
            formset.model is AuthorBook and formset.deleted_objects
            for formset in formsets
        )
        if form.instance.pdf_file and not authors_deleted:
            form.instance.ensure_authors_linked()
    
    def get_authors(self, obj):
        """Affiche les auteurs formatés."""
        authors = obj.authorbook_set.all()
        return ', '.join([f"{a.author.first_name} {a.author.last_name}" for a in authors]) or "—"
    get_authors.short_description = "Auteur(s)"
    
    def price_display(self, obj):
        """Affiche le prix avec couleur."""
        if obj.is_paid:
            return format_html(
                '<span style="color: green; font-weight: bold;">{} CDF</span>',
                obj.price
            )
        return mark_safe('<span style="color: blue;">GRATUIT</span>')
    price_display.short_description = "Prix"
    
    def is_paid_badge(self, obj):
        """Badge de tarification."""
        if obj.is_paid:
            return mark_safe('<span style="background: #28a745; color: white; padding: 3px 8px; border-radius: 3px;">💰 Payant</span>')
        return mark_safe('<span style="background: #007bff; color: white; padding: 3px 8px; border-radius: 3px;">✓ Gratuit</span>')
    is_paid_badge.short_description = "Tarif"
    
    def get_cover_preview(self, obj):
        """Aperçu miniature de la couverture."""
        if obj.cover:
            return format_html(
                '<img src="{}" style="max-height: 40px; border-radius: 3px;" />',
                obj.cover.url
            )
        return "—"
    get_cover_preview.short_description = "Couverture"

    # =========================================================
    # BULK IMPORT (Import multiple)
    # =========================================================
    change_list_template = "admin/catalogue/book/change_list.html"

    def get_urls(self):
        urls = super().get_urls()
        my_urls = [
            path('bulk-import/', self.admin_site.admin_view(self.bulk_import_view), name='book_bulk_import'),
        ]
        return my_urls + urls

    def bulk_import_view(self, request):
        if request.method == 'POST':
            files = request.FILES.getlist('pdf_files')
            is_ajax = request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.GET.get('ajax') == '1'

            if files:
                count = 0
                results = []
                for f in files:
                    try:
                        # Création du livre (les métadonnées seront auto-générées par save())
                        # Note: On passe le fichier directement.
                        book = Book(
                            pdf_file=f,
                            is_published=True  # Force published
                        )
                        book.save()
                        count += 1
                        results.append({'file': f.name, 'status': 'success'})
                    except Exception as e:
                        error_msg = str(e)
                        results.append({'file': f.name, 'status': 'error', 'message': error_msg})
                        if not is_ajax:
                            messages.error(request, f"Erreur lors de l'import de {f.name}: {error_msg}")
                
                if is_ajax:
                    return JsonResponse({'saved': count, 'results': results})

                if count > 0:
                    messages.success(request, f"{count} livres importés avec succès !")
                return redirect('admin:catalogue_book_changelist')
            else:
                if is_ajax:
                    return JsonResponse({'error': 'Aucun fichier reçu'}, status=400)
                messages.warning(request, "Aucun fichier sélectionné.")
        
        context = dict(
           self.admin_site.each_context(request),
        )
        return render(request, "admin/catalogue/book/bulk_import.html", context)

    actions = ['make_published', 'make_unpublished']

    @admin.action(description="Publier les livres sélectionnés")
    def make_published(self, request, queryset):
        queryset.update(is_published=True)
        self.message_user(request, "Livres publiés avec succès.")

    @admin.action(description="Dépublier les livres sélectionnés")
    def make_unpublished(self, request, queryset):
        queryset.update(is_published=False)
        self.message_user(request, "Livres dépubliés avec succès.")


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    """Admin simplifié pour les auteurs."""
    
    list_display = ('name', 'email', 'nationality', 'book_count', 'is_verified_badge')
    list_filter = ('is_verified', 'created_at', 'nationality')
    search_fields = ('first_name', 'last_name', 'email')
    
    fieldsets = (
        ('👤 PROFIL', {
            'fields': ('first_name', 'last_name', 'email', 'nationality', 'photo'),
        }),
        ('🔗 RÉSEAUX SOCIAUX', {
            'fields': (
                'website',
                'facebook_url',
                'instagram_url',
                'x_url',
                'linkedin_url',
                'youtube_url',
                'tiktok_url',
                'biography',
            ),
            'classes': ('collapse',)
        }),
        ('✓ VÉRIFICATION', {
            'fields': ('is_verified',),
        }),
    )
    
    readonly_fields = ('created_at',)
    ordering = ('last_name', 'first_name')
    
    def name(self, obj):
        return f"{obj.first_name} {obj.last_name}"
    name.short_description = "Nom"
    
    def book_count(self, obj):
        count = obj.authorbook_set.count()
        return format_html('<strong>{}</strong> livre(s)', count)
    book_count.short_description = "Livres"
    
    def is_verified_badge(self, obj):
        if obj.is_verified:
            return mark_safe('<span style="color: green;">✓ Vérifié</span>')
        return mark_safe('<span style="color: orange;">⚠ À vérifier</span>')
    is_verified_badge.short_description = "Vérification"



# Les modèles originaux sont masqués au profit des Proxies ci-dessous
# pour permettre une séparation visuelle dans l'interface admin.
# @admin.register(Payment)
# class PaymentAdmin(admin.ModelAdmin):
#    pass

# @admin.register(Event)
# class EventAdmin(admin.ModelAdmin):
#    pass

# @admin.register(MerchantPaymentAccount)
# class MerchantPaymentAccountAdmin(admin.ModelAdmin):
#    pass


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Admin simplifié pour les catégories."""
    
    list_display = ('name', 'book_count')
    search_fields = ('name',)
    ordering = ('name',)
    
    def book_count(self, obj):
        count = obj.books.count()
        return format_html('<strong>{}</strong>', count)
    book_count.short_description = "Livres"


# =============================================================
# GESTION DES MÉDIAS (Audio, Vidéo, Podcast)
# =============================================================

@admin.register(AudiobookProxy)
class AudiobookMetadataAdmin(admin.ModelAdmin):
    """Admin pour les audiobooks."""
    list_display = ('book_title', 'duration_display', 'narrator', 'is_published_badge')
    list_filter = ('is_published', 'created_at')
    search_fields = ('book__title', 'narrator')
    autocomplete_fields = ['book']
    
    fieldsets = (
        ('LIVRE ASSOCIÉ', {
            'fields': ('book',)
        }),
        ('FICHIER & INFO', {
            'fields': ('audio_file', 'duration_hours', 'narrator', 'cover_image', 'price')
        }),
        ('PUBLICATION', {
            'fields': ('is_published',)
        })
    )

    def book_title(self, obj):
        return obj.book.title
    book_title.short_description = "Livre"

    def duration_display(self, obj):
        return f"{obj.duration_hours}h"
    duration_display.short_description = "Durée"

    def is_published_badge(self, obj):
        if obj.is_published:
            return mark_safe('<span style="color: green;">✓ Publié</span>')
        return mark_safe('<span style="color: red;">⊘ Caché</span>')
    is_published_badge.short_description = "Statut"


@admin.register(VideoProxy)
class VideoMaterialAdmin(admin.ModelAdmin):
    """Admin pour les vidéos."""
    list_display = ('title', 'book_link', 'video_type', 'view_count', 'is_published_badge')
    list_filter = ('is_published', 'video_type')
    search_fields = ('title', 'book__title')
    autocomplete_fields = ['book']

    fieldsets = (
        ('INFO VIDÉO', {
            'fields': ('title', 'book', 'video_type', 'description')
        }),
        ('SOURCE', {
            'fields': ('external_url', 'video_file', 'thumbnail', 'duration_seconds')
        }),
        ('PUBLICATION', {
            'fields': ('is_published',)
        })
    )

    def book_link(self, obj):
        return obj.book.title
    book_link.short_description = "Livre lié"

    def is_published_badge(self, obj):
        if obj.is_published:
            return mark_safe('<span style="color: green;">✓ Publié</span>')
        return mark_safe('<span style="color: red;">⊘ Caché</span>')
    is_published_badge.short_description = "Statut"


@admin.register(PodcastProxy)
class PodcastAdmin(admin.ModelAdmin):
    """Admin pour les podcasts."""
    list_display = ('title', 'author', 'episode_count', 'is_active_badge')
    list_filter = ('is_active',)
    search_fields = ('title', 'author', 'book__title')
    autocomplete_fields = ['book']

    fieldsets = (
        ('INFO PODCAST', {
            'fields': ('title', 'author', 'book', 'description')
        }),
        ('MÉDIAS', {
            'fields': ('rss_feed_url', 'image_url', 'website_url')
        }),
        ('STATUT', {
            'fields': ('is_active', 'episode_count')
        })
    )

    def is_active_badge(self, obj):
        if obj.is_active:
            return mark_safe('<span style="color: green;">✓ Actif</span>')
        return mark_safe('<span style="color: red;">⊘ Inactif</span>')
    is_active_badge.short_description = "Statut"


# =============================================================
# COMPTES DE PERCEPTION & FINANCE (Proxies)
# =============================================================

@admin.register(MerchantAccountProxy)
class MerchantPaymentAccountAdmin(admin.ModelAdmin):
    """Admin pour gérer les comptes de réception du vendeur."""
    
    list_display = ('get_method_display', 'account_number', 'account_holder_name', 'is_active_badge', 'bank_name')
    list_filter = ('is_active', 'payment_method', 'created_at')
    search_fields = ('account_number', 'account_holder_name', 'bank_name')
    
    fieldsets = (
        ('💳 COMPTE DE RÉCEPTION', {
            'fields': ('payment_method', 'account_number', 'account_holder_name'),
            'description': 'Vos informations pour recevoir les paiements'
        }),
        ('🏦 DÉTAILS OPTIONNELS', {
            'fields': ('bank_name', 'is_active', 'notes'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('payment_method',)
    
    def get_method_display(self, obj):
        """Affiche la méthode avec couleur."""
        # ... (same logic as before, omitted for brevity but using same helper if possible)
        # Re-implementing simplified version
        icons = {'airtel_money': '📱', 'mpesa': '📱', 'credit_card': '💳'}
        return f"{icons.get(obj.payment_method, '💰')} {obj.get_payment_method_display()}"
    get_method_display.short_description = "Méthode"
    
    def is_active_badge(self, obj):
        """Badge actif/inactif."""
        if obj.is_active:
            return mark_safe('<span style="color: green;">✅ Actif</span>')
        return mark_safe('<span style="color: red;">❌ Inactif</span>')
    is_active_badge.short_description = "Statut"


@admin.register(PaymentProxy)
class PaymentAdmin(admin.ModelAdmin):
    """Admin simplifié pour les paiements."""
    
    list_display = ('id_short', 'user_name', 'book_title', 'amount_display', 'status_badge', 'created_at')
    list_filter = ('status', 'payment_method', 'created_at')
    search_fields = ('user__email', 'book__title', 'id', 'phone_number')
    
    fieldsets = (
        ('💰 TRANSACTION', {
            'fields': ('user', 'book', 'amount', 'status'),
        }),
        ('DÉTAILS TECHNIQUES', {
            'fields': ('transaction_id', 'payment_method', 'phone_number', 'currency'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('created_at', 'updated_at')
    can_delete = False
    ordering = ('-created_at',)
    
    def id_short(self, obj):
        return str(obj.id)[:8]
    id_short.short_description = "Ref"
    
    def user_name(self, obj):
        return obj.user.email
    user_name.short_description = "Client"
    
    def book_title(self, obj):
        return obj.book.title
    book_title.short_description = "Livre"
    
    def amount_display(self, obj):
        return format_html('<strong>{} {}</strong>', obj.amount, obj.currency)
    amount_display.short_description = "Montant"
    
    def status_badge(self, obj):
        colors = {'PENDING': '#ffc107', 'COMPLETED': '#28a745', 'FAILED': '#dc3545'}
        color = colors.get(obj.status, '#6c757d')
        return format_html(
            '<span style="background: {}; color: white; padding: 2px 6px; border-radius: 3px; font-weight: bold; font-size: 0.85em;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = "État"


@admin.register(EventProxy)
class EventAdmin(admin.ModelAdmin):
    """Admin simplifié pour les événements."""
    
    list_display = ('title', 'type_display', 'date_start_display', 'registrations_count', 'is_published_badge')
    list_filter = ('is_published', 'event_type', 'date_start')
    search_fields = ('title', 'description')
    
    fieldsets = (
        ('📅 INFO ÉVÉNEMENT', {
            'fields': ('title', 'event_type', 'date_start', 'date_end', 'location'),
        }),
        ('CONTENU', {
            'fields': ('image', 'description', 'book', 'url'),
            'classes': ('collapse',)
        }),
        ('PUBLICATION', {
            'fields': ('is_published',),
        }),
    )
    
    readonly_fields = ('created_at',)
    ordering = ('-date_start',)
    
    def type_display(self, obj):
        return obj.get_event_type_display()
    type_display.short_description = "Type"
    
    def date_start_display(self, obj):
        return obj.date_start.strftime('%d/%m %H:%M') if obj.date_start else "—"
    date_start_display.short_description = "Date"
    
    def registrations_count(self, obj):
        return obj.registrations.count()
    registrations_count.short_description = "Inscrits"

    def is_published_badge(self, obj):
        return mark_safe('<span style="color: green;">✓ Publié</span>') if obj.is_published else mark_safe('<span style="color: red;">⊘ Brouillon</span>')
    is_published_badge.short_description = "Statut"


# =============================================================
# MODELS TECHNIQUES (Masqués pour simplifier l'interface)
# =============================================================

# Les modèles suivants sont masqués car ils sont gérés automatiquement
# par le système de recommandation et n'ont pas besoin d'être édités manuellement.

# @admin.register(BookSimilarity)
# class BookSimilarityAdmin(admin.ModelAdmin):
#     """Admin pour les similarités entre livres"""
#     list_display = ('book1_title', 'book2_title', 'overall_similarity', 'calculated_at')
#     pass

# @admin.register(UserPreference)
# class UserPreferenceAdmin(admin.ModelAdmin):
#     """Admin pour les préférences utilisateur"""
#     pass

# @admin.register(UserRecommendation)
# class UserRecommendationAdmin(admin.ModelAdmin):
#     """Admin pour les recommandations utilisateur"""
#     pass

# @admin.register(RecommendationStatistic)
# class RecommendationStatisticAdmin(admin.ModelAdmin):
#     """Admin pour les statistiques de recommandations"""
#     pass

# @admin.register(SyncQueue)
# class SyncQueueAdmin(admin.ModelAdmin):
#     """Admin pour la queue de synchronisation offline"""
#     pass

# @admin.register(UserRecommendationFeedback)
# class UserRecommendationFeedbackAdmin(admin.ModelAdmin):
#     """Admin pour les feedbacks sur les recommandations"""
#     pass


# =============================================================
# CONFIG SITE ADMIN
# =============================================================


# =============================================================
# CONFIG SITE ADMIN
# =============================================================

admin.site.site_header = "📚 Bibliothèque Numérique Calures"
admin.site.site_title = "Admin BNC"
admin.site.index_title = "Commandes, paiements et newsletter"

@admin.register(SiteConfiguration)
class SiteConfigurationAdmin(admin.ModelAdmin):
    list_display = ('legal_entity_name', 'public_contact_email', 'site_name')
    fieldsets = (
        ('Identité légale et contacts', {
            'fields': (
                'legal_entity_name',
                'legal_entity_form',
                'registered_office',
                'registration_numbers',
                'privacy_retention_policy',
                'publication_director',
                'public_contact_email',
                'admin_notification_email',
            ),
            'description': (
                "Coordonnées affichées dans les pages légales et adresse recevant "
                "les alertes administratives. Les références non confirmées peuvent rester vides."
            ),
        }),
        ('Identité du site', {
            'fields': ('site_name', 'logo', 'pwa_logo'),
            'description': "Gérez le nom du site, le logo visible et le logo utilisé pour l'application PWA."
        }),
        ('Page d\'accueil', {
            'fields': ('home_title', 'home_description'),
            'description': "Personnalisez le texte principal de la page d'accueil."
        }),
        ('Pied de page', {
            'fields': ('footer_text',),
            'description': "Texte affiché en bas de chaque page."
        }),
    )
    
    def has_add_permission(self, request):
        # Empêcher de créer plus d'une configuration
        return not SiteConfiguration.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Donateur)
class DonateurAdmin(admin.ModelAdmin):
    list_display = ('nom', 'contact', 'montant', 'status', 'is_visible', 'order', 'created_at')
    list_editable = ('is_visible', 'order')
    list_filter = ('is_visible', 'status')
    search_fields = ('nom', 'contact', 'message', 'transaction_id')
    ordering = ('order', '-created_at')
    readonly_fields = ('transaction_id', 'status', 'created_at')


@admin.register(LienSocial)
class LienSocialAdmin(admin.ModelAdmin):
    list_display = ('platform', 'label', 'url', 'is_active', 'order')
    list_editable = ('is_active', 'order')
    list_filter = ('platform', 'is_active')
    search_fields = ('label', 'url')
    ordering = ('order',)


class ArticleAdminForm(forms.ModelForm):
    content = forms.CharField(
        label="Contenu",
        help_text="Gras, titre, soulignement, couleur et lien. Le même outil s'applique aux articles déjà publiés.",
        widget=CKEditor5Widget(config_name="article"),
    )

    class Meta:
        model = Article
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if getattr(self.instance, "pk", None) and "content" not in self.data:
            self.initial["content"] = content_for_editor(self.instance.content)


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    """Admin pour les articles d'actualité."""
    form = ArticleAdminForm
    list_display = ('title', 'category', 'author_name', 'is_published', 'is_featured', 'views_count', 'created_at')
    list_filter = ('is_published', 'is_featured', 'category')
    list_editable = ('is_published', 'is_featured')
    search_fields = ('title', 'excerpt', 'content')
    prepopulated_fields = {'slug': ('title',)}
    ordering = ('-created_at',)
    actions = ('send_to_calures',)

    @admin.action(permissions=['change'], description='Envoyer sur CALURES comme brouillon')
    def send_to_calures(self, request, queryset):
        sent = 0
        for article in queryset:
            try:
                send_article_to_calures(article)
            except CaluresBridgeError as exc:
                self.message_user(request, f"{article.title} : {exc}", level=messages.ERROR)
            else:
                sent += 1
        if sent:
            self.message_user(
                request,
                f"{sent} article(s) envoyé(s) dans les brouillons CALURES.",
                level=messages.SUCCESS,
            )
    
    fieldsets = (
        ('📰 ARTICLE', {
            'fields': ('title', 'slug', 'category', 'author_name', 'image'),
        }),
        ('CONTENU', {
            'fields': ('excerpt', 'content'),
        }),
        ('📅 DATE & LIEU (optionnel)', {
            'fields': ('event_date', 'event_end_date', 'event_location'),
            'description': "Renseignez ces champs si l'article est lié à un événement avec une date et un lieu précis.",
        }),
        ('PUBLICATION', {
            'fields': ('is_published', 'is_featured'),
        }),
    )


@admin.register(NewsletterSubscription)
class NewsletterSubscriptionAdmin(admin.ModelAdmin):
    list_display = ('email', 'is_active', 'subscribed_at', 'unsubscribed_at')
    list_filter = ('is_active',)
    search_fields = ('email',)
    ordering = ('-subscribed_at',)


@admin.action(description="Relancer les envois échoués")
def retry_failed_newsletter_deliveries(modeladmin, request, queryset):
    from .newsletter import send_newsletter_delivery

    retried = 0
    for delivery in queryset.filter(status="failed", subscription__is_active=True):
        if send_newsletter_delivery(delivery):
            retried += 1
    modeladmin.message_user(
        request,
        f"{retried} e-mail(s) envoyé(s) lors de la relance.",
        level=messages.SUCCESS if retried else messages.WARNING,
    )


@admin.register(NewsletterDelivery)
class NewsletterDeliveryAdmin(admin.ModelAdmin):
    list_display = ("content_object", "subscription", "status", "sent_at", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("subscription__email", "error")
    readonly_fields = ("subscription", "content_type", "object_id", "content_object", "error", "created_at", "sent_at")
    actions = (retry_failed_newsletter_deliveries,)
    ordering = ("-created_at",)

    def has_add_permission(self, request):
        return False


@admin.register(PrintOrder)
class PrintOrderAdmin(admin.ModelAdmin):
    list_display = ('book', 'full_name', 'city', 'contact_method', 'status', 'created_at')
    list_filter = ('status', 'contact_method', 'created_at')
    search_fields = ('book__title', 'full_name', 'email', 'phone', 'city')
    readonly_fields = ('book', 'user', 'full_name', 'phone', 'email', 'city', 'contact_method', 'created_at')
    ordering = ('-created_at',)
