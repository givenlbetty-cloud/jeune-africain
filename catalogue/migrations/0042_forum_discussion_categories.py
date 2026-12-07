from django.db import migrations


TARGET_CATEGORIES = (
    {
        "slug": "coup-de-coeur",
        "name": "Coup de cœur",
        "description": "Partagez vos coups de cœur littéraires et recommandations.",
        "icon": "❤️",
        "order": 1,
    },
    {
        "slug": "evenement",
        "name": "Événement",
        "description": "Échanges autour des événements culturels et littéraires.",
        "icon": "📅",
        "order": 2,
    },
    {
        "slug": "lecture-en-cours",
        "name": "Lecture en cours",
        "description": "Parlez de vos lectures du moment.",
        "icon": "📖",
        "order": 3,
    },
)


def set_discussion_categories(apps, schema_editor):
    ForumCategory = apps.get_model("catalogue", "ForumCategory")
    Discussion = apps.get_model("catalogue", "Discussion")

    keep_ids = []
    for category_data in TARGET_CATEGORIES:
        category, _ = ForumCategory.objects.update_or_create(
            slug=category_data["slug"],
            defaults={
                "name": category_data["name"],
                "description": category_data["description"],
                "icon": category_data["icon"],
                "order": category_data["order"],
                "is_active": True,
            },
        )
        keep_ids.append(category.id)

    default_category = ForumCategory.objects.get(slug="coup-de-coeur")
    Discussion.objects.exclude(category_id__in=keep_ids).update(category=default_category)

    ForumCategory.objects.exclude(id__in=keep_ids).update(is_active=False)


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("catalogue", "0041_site_identity_currency"),
    ]

    operations = [
        migrations.RunPython(set_discussion_categories, noop_reverse),
    ]
