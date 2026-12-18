from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('core', '0002_recordaudit_void')]
    operations = [
        migrations.AlterField(
            model_name='recordaudit', name='action',
            field=models.CharField(max_length=10, choices=[
                ('create', 'Create'), ('correct', 'Correct'), ('void', 'Void'), ('replace', 'Replace'),
            ]),
        ),
    ]
