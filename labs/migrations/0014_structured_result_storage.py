from django.db import migrations

from labs import structured_schema_v1 as v1


class Migration(migrations.Migration):
    dependencies = [('labs', '0013_report_replacement')]
    operations = [
        migrations.AddField(model_name='labresult', name=name, field=v1.field(name))
        for name in v1.FIELDS
    ] + [migrations.AddConstraint(model_name='labresult', constraint=v1.constraint())]
