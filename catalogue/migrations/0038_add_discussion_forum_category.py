from django.db import migrations


def add_discussion_category(apps, schema_editor):
    ForumCategory = apps.get_model("catalogue", "ForumCategory")
    ForumCategory.objects.update_or_create(
        slug="discussion",
        defaults={
            "name": "Discussion",
            "description": "Échanges libres sur les livres, auteurs, publications numériques et publications papier.",
            "icon": "💬",
            "order": 0,
            "is_active": True,
        },
    )


class Migration(migrations.Migration):

    dependencies = [
        ("catalogue", "0037_client_feedback_june2026"),
    ]

    operations = [
        migrations.RunPython(add_discussion_category, migrations.RunPython.noop),
    ]
