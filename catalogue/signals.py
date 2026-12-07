"""
Signaux Django pour le modèle Catalogue.
Gère l'extraction automatique des couvertures depuis les PDFs.
"""
from django.db import transaction
from django.db.models.signals import post_save, post_delete, pre_save
from django.dispatch import receiver
from django.core.files.base import ContentFile
from catalogue.models import Book, Article, Event, Payment
from catalogue.proxy_models import EventProxy
from catalogue.newsletter import send_publication_to_subscribers
from catalogue.notifications import send_admin_notification
import os


@receiver(pre_save, sender=Payment)
def remember_previous_payment_status(sender, instance, **kwargs):
    if instance.pk:
        instance._previous_status = (
            sender.objects.filter(pk=instance.pk).values_list("status", flat=True).first()
        )
    else:
        instance._previous_status = None


@receiver(post_save, sender=Payment)
def notify_admin_about_payment(sender, instance, created, **kwargs):
    previous_status = getattr(instance, "_previous_status", None)
    if not created and previous_status == instance.status:
        return

    subject = f"Paiement {instance.get_status_display()}"
    message = (
        f"Référence : {instance.transaction_id}\n"
        f"Client : {instance.user.email}\n"
        f"Livre : {instance.book.title}\n"
        f"Montant : {instance.amount} {instance.currency}\n"
        f"Statut : {instance.get_status_display()}\n"
        f"Date : {instance.created_at:%Y-%m-%d %H:%M}"
    )
    transaction.on_commit(
        lambda: send_admin_notification(subject, message)
    )


@receiver(post_save, sender=Book)
def extract_pdf_cover_on_save(sender, instance, created, **kwargs):
    """
    Signal pour extraire automatiquement la première page du PDF
    comme couverture lors de la création ou modification d'un livre.
    """
    # Ne pas faire une boucle infinie
    if hasattr(instance, '_skip_signal'):
        delattr(instance, '_skip_signal')
        return
    
    # Vérifier si le livre a un PDF et pas de couverture
    if not instance.pdf_file:
        return
    
    if instance.cover:
        # Il y a déjà une couverture personnalisée
        return
    
    try:
        import fitz  # PyMuPDF — import différé (compatibilité Windows)
        # MODIFICATION : Compatible avec le stockage distant (Cloudinary, S3)
        # Au lieu d'utiliser .path qui plante avec Cloudinary, on lit le stream
        if hasattr(instance.pdf_file, 'open'):
            instance.pdf_file.open('rb')
            pdf_content = instance.pdf_file.read()
            # Remettre le pointeur au début après lecture (bonne pratique)
            if hasattr(instance.pdf_file, 'seek'):
                instance.pdf_file.seek(0)
            
            # Ouvrir le PDF depuis la mémoire
            try:
                doc = fitz.open(stream=pdf_content, filetype="pdf")
            except Exception as e:
                # Si fitz échoue à ouvrir le stream, on abandonne
                print(f"Erreur Fitz sur stream: {e}")
                return
        else:
            # Fallback pour filesystem local standard si .open() manque
            pdf_path = instance.pdf_file.path
            if not os.path.exists(pdf_path):
                return
            doc = fitz.open(pdf_path)
        
        if len(doc) == 0:
            doc.close()
            return
        
        # Extraire la première page

        page = doc[0]
        
        # Rendre la page en image (300x450 = ratio couverture standard)
        pix = page.get_pixmap(
            matrix=fitz.Matrix(300/page.rect.width, 450/page.rect.height)
        )
        
        # Convertir en JPEG
        jpeg_bytes = pix.tobytes("jpeg")
        
        # Sauvegarder la couverture
        filename = f"cover_pdf_{instance.id}.jpg"
        
        # Marquer pour éviter une boucle infinie
        instance._skip_signal = True
        
        instance.cover.save(
            filename,
            ContentFile(jpeg_bytes),
            save=True
        )
        
        doc.close()
        
    except Exception as e:
        # Silencieusement ignorer les erreurs (le PDF peut être corrompu, etc.)
        print(f"⚠️  Impossible d'extraire la couverture pour '{instance.title}': {e}")
        pass


# ==================== FORUM SIGNALS ====================

from catalogue.models import Comment, Vote, Discussion


@receiver(post_save, sender=Article)
@receiver(post_save, sender=Event)
@receiver(post_save, sender=EventProxy)
def send_newsletter_for_published_content(sender, instance, **kwargs):
    """Notify subscribers when an article or event is published."""
    if instance.is_published:
        transaction.on_commit(lambda: send_publication_to_subscribers(instance))

@receiver(post_save, sender=Comment)
def update_discussion_on_comment_save(sender, instance, created, **kwargs):
    """Mettre à jour les compteurs de discussion quand un commentaire est créé."""
    if created:
        discussion = instance.discussion
        discussion.comments_count = discussion.comments.count()
        discussion.last_comment_at = instance.created_at
        discussion.save(update_fields=['comments_count', 'last_comment_at'])


@receiver(post_delete, sender=Comment)
def update_discussion_on_comment_delete(sender, instance, **kwargs):
    """Mettre à jour les compteurs de discussion quand un commentaire est supprimé."""
    discussion = instance.discussion
    discussion.comments_count = discussion.comments.count()
    discussion.save(update_fields=['comments_count'])


@receiver(post_save, sender=Vote)
def update_counts_on_vote_save(sender, instance, created, **kwargs):
    """Mettre à jour les compteurs de votes."""
    if instance.discussion:
        # Recalculer les upvotes de la discussion
        upvotes = instance.discussion.votes.filter(value=1).count()
        instance.discussion.upvotes_count = upvotes
        instance.discussion.save(update_fields=['upvotes_count'])
    elif instance.comment:
        # Recalculer les upvotes du commentaire
        upvotes = instance.comment.votes.filter(value=1).count()
        instance.comment.upvotes_count = upvotes
        instance.comment.save(update_fields=['upvotes_count'])
