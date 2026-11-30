import ordering.models

from django.core.management import call_command
from django.db import migrations, models


def create_database_cache_table(apps, schema_editor):
    call_command(
        "createcachetable",
        "django_cache",
        database=schema_editor.connection.alias,
        verbosity=0,
    )


class Migration(migrations.Migration):
    dependencies = [
        ("ordering", "0011_consolidate_categories_and_promotion_eligibility"),
    ]

    operations = [
        migrations.AlterField(
            model_name="order",
            name="reference",
            field=models.CharField(
                default=ordering.models.new_order_reference,
                editable=False,
                max_length=35,
                unique=True,
            ),
        ),
        migrations.AddField(
            model_name="order",
            name="idempotency_key",
            field=models.CharField(
                blank=True,
                max_length=36,
                null=True,
                unique=True,
            ),
        ),
        migrations.AddField(
            model_name="order",
            name="request_fingerprint",
            field=models.CharField(
                blank=True,
                max_length=64,
                null=True,
            ),
        ),
        migrations.RunPython(create_database_cache_table, migrations.RunPython.noop),
    ]
