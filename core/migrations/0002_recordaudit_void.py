from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('core', '0001_initial')]
    operations = [
        migrations.AlterField(
            model_name='recordaudit', name='action',
            field=models.CharField(max_length=10, choices=[
                ('create', 'Create'), ('correct', 'Correct'), ('void', 'Void'),
            ]),
        ),
    ]
