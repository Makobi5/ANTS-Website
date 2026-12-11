from datetime import datetime, timedelta, timezone

from django.db import migrations


def create_default_overlay(apps, schema_editor):
    overlay_model = apps.get_model('core', 'HomepageChristmasOverlay')
    east_africa_time = timezone(timedelta(hours=3))
    overlay_model.objects.using(schema_editor.connection.alias).get_or_create(
        pk=1,
        defaults={
            'is_active': True,
            'show_snow': True,
            'starts_at': datetime(2026, 12, 4, 0, 0, tzinfo=east_africa_time),
            'ends_at': datetime(2026, 12, 22, 23, 59, tzinfo=east_africa_time),
        },
    )


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0037_homepagechristmasoverlay'),
    ]

    operations = [
        migrations.RunPython(create_default_overlay, migrations.RunPython.noop),
    ]
