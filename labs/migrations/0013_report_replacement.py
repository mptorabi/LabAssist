from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('core', '0003_recordaudit_replace'), ('labs', '0012_result_voiding')]
    operations = [
        migrations.AlterModelOptions(
            name='labreport', options={
                'ordering': ['-created_at', '-pk'],
                'verbose_name': 'Lab report', 'verbose_name_plural': 'Lab reports',
                'permissions': [('replace_labreport', 'Can replace a lab report')],
            },
        ),
        migrations.AddField(
            model_name='labreport', name='replaced_by',
            field=models.OneToOneField(blank=True, editable=False, null=True,
                                       on_delete=models.PROTECT, related_name='replaces', to='labs.labreport'),
        ),
        migrations.AddConstraint(
            model_name='labreport',
            constraint=models.CheckConstraint(
                condition=models.Q(replaced_by__isnull=True) | models.Q(replaced_by_id__gt=models.F('id')),
                name='labs_report_successor_is_newer',
            ),
        ),
    ]
