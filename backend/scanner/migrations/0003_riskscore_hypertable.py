from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('scanner', '0002_enable_timescaledb'),
    ]

    operations = [
        migrations.RunSQL(
            sql=[
                "ALTER TABLE scanner_riskscore DROP CONSTRAINT IF EXISTS scanner_riskscore_pkey;",
                "SELECT create_hypertable('scanner_riskscore', 'scored_at', migrate_data => true);",
                "CREATE INDEX IF NOT EXISTS riskscore_id_idx ON scanner_riskscore (id);",
            ],
            reverse_sql="-- hypertable conversion cannot be cleanly reverted",
        ),
    ]
