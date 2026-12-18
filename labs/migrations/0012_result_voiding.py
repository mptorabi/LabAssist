from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('core', '0002_recordaudit_void'), ('labs', '0011_submissionreceipt')]
    operations = [
        migrations.AddField(
            model_name='labresult', name='voided_at',
            field=models.DateTimeField(blank=True, editable=False, null=True),
        ),
        migrations.AlterModelOptions(
            name='labresult', options={
                'ordering': ['-test_date', '-created_at', '-pk'],
                'verbose_name': 'Lab result', 'verbose_name_plural': 'Lab results',
                'permissions': [('void_labresult', 'Can void a lab result')],
            },
        ),
    ]
