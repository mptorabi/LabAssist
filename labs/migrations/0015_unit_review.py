from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('labs', '0014_structured_result_storage')]
    operations = [
        migrations.AddField(
            model_name='labresult', name='unit_review',
            field=models.JSONField(null=True, blank=True, editable=False),
        ),
    ]
