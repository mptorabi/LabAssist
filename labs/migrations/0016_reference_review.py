from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('labs', '0015_unit_review')]
    operations = [
        migrations.AddField(
            model_name='labresult', name='reference_review',
            field=models.JSONField(blank=True, editable=False, null=True),
        ),
        migrations.AddField(
            model_name='labresult', name='laboratory_flag',
            field=models.CharField(blank=True, default='', max_length=64,
                help_text='Laboratory flag as printed, not the calculated position.'),
        ),
    ]
