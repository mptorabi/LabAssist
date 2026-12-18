from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("labs", "0010_report_specimen_result_kind")]

    operations = [
        migrations.CreateModel(
            name="SubmissionReceipt",
            fields=[
                ("nonce", models.UUIDField(editable=False, primary_key=True, serialize=False)),
            ],
            options={"default_permissions": ()},
        ),
    ]
