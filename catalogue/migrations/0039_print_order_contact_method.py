from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("catalogue", "0038_add_discussion_forum_category"),
        ("catalogue", "0038_author_email_nullable"),
    ]

    operations = [
        migrations.AddField(
            model_name="printorder",
            name="contact_method",
            field=models.CharField(
                choices=[("email", "E-mail"), ("whatsapp", "WhatsApp")],
                default="email",
                max_length=20,
                verbose_name="Canal de contact préféré",
            ),
        ),
        migrations.AlterField(
            model_name="printorder",
            name="email",
            field=models.EmailField(blank=True, max_length=254, verbose_name="Email"),
        ),
        migrations.AlterField(
            model_name="printorder",
            name="phone",
            field=models.CharField(blank=True, max_length=30, verbose_name="Téléphone"),
        ),
    ]
