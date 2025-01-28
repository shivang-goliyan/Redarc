from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('scanner', '0001_initial'),
    ]

    operations = [
        migrations.RunSQL(
            sql='CREATE EXTENSION IF NOT EXISTS timescaledb;',
            reverse_sql='DROP EXTENSION IF EXISTS timescaledb;',
        ),
    ]
