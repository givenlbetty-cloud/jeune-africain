from django.db import migrations, models
import django.core.validators
from django.utils.translation import gettext_lazy as _


class Migration(migrations.Migration):

    dependencies = [
        ("catalogue", "0040_newsletter_delivery"),
    ]

    operations = [
        migrations.AddField(
            model_name="siteconfiguration",
            name="legal_entity_name",
            field=models.CharField(
                default="Calures Éditions",
                max_length=255,
                verbose_name=_("Nom légal de l'éditeur"),
            ),
        ),
        migrations.AddField(
            model_name="siteconfiguration",
            name="legal_entity_form",
            field=models.CharField(
                blank=True,
                default="",
                max_length=100,
                verbose_name=_("Forme juridique"),
            ),
        ),
        migrations.AddField(
            model_name="siteconfiguration",
            name="registered_office",
            field=models.TextField(
                default="9FHJ+PQ2 Avenue Lwika-Calures, Lubumbashi, Haut-Katanga, RDC",
                verbose_name=_("Siège social"),
            ),
        ),
        migrations.AddField(
            model_name="siteconfiguration",
            name="registration_numbers",
            field=models.TextField(
                blank=True,
                default="",
                help_text="Laissez vide jusqu'à confirmation des numéros officiels.",
                verbose_name=_("Références d'enregistrement"),
            ),
        ),
        migrations.AddField(
            model_name="siteconfiguration",
            name="privacy_retention_policy",
            field=models.TextField(
                default=(
                    "Les données sont conservées pendant la durée nécessaire à la fourniture "
                    "du service et au respect des obligations légales applicables."
                ),
                help_text="Précisez les durées réelles de conservation par catégorie de données.",
                verbose_name=_("Durées de conservation des données"),
            ),
        ),
        migrations.AddField(
            model_name="siteconfiguration",
            name="publication_director",
            field=models.CharField(
                default="Responsable de la publication",
                max_length=255,
                verbose_name=_("Responsable de publication"),
            ),
        ),
        migrations.AddField(
            model_name="siteconfiguration",
            name="public_contact_email",
            field=models.EmailField(
                default="calureseditions@gmail.com",
                max_length=254,
                verbose_name=_("E-mail public de contact"),
            ),
        ),
        migrations.AddField(
            model_name="siteconfiguration",
            name="admin_notification_email",
            field=models.EmailField(
                default="calureseditions@gmail.com",
                max_length=254,
                verbose_name=_("E-mail des alertes administratives"),
            ),
        ),
        migrations.AlterField(
            model_name="audiobookmetadata",
            name="price",
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                help_text="Laisser vide pour appliquer la règle automatique (prix du livre × coefficient).",
                max_digits=8,
                null=True,
                validators=[django.core.validators.MinValueValidator(0)],
                verbose_name=_("Prix audio (CDF)"),
            ),
        ),
        migrations.AlterField(
            model_name="donateur",
            name="montant",
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                max_digits=12,
                null=True,
                verbose_name=_("Montant (CDF)"),
            ),
        ),
        migrations.AlterModelOptions(
            name="siteconfiguration",
            options={
                "verbose_name": _("Identité légale et paramètres du site"),
                "verbose_name_plural": _("Identité légale et paramètres du site"),
            },
        ),
    ]
