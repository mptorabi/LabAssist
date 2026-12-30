from core.models import AttributedRecord
from django.db import models
from django.core.exceptions import ValidationError
from core.temporal import LINKED_CONFLICT, changed, is_day, order_error, validate_day
from patients.models import Patient
from . import structured_schema_v1 as v1
from .structured_storage import validate_structure


def _birth(patient_id):
    if patient_id:
        return Patient.objects.filter(pk=patient_id).values_list('date_of_birth', flat=True).first()

class LabTestCategory(models.Model):
    code = models.SlugField(
        max_length=50,
        unique=True,
        help_text="Stable local category code.",
    )
    name = models.CharField(max_length=200)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name", "code"]
        verbose_name = "Lab test category"
        verbose_name_plural = "Lab test categories"

    def __str__(self):
        return self.name

class LabTest(models.Model):
    class InputType(models.TextChoices):
        TEXT = "text", "Free text"
        NUMERIC = "numeric", "Numeric or comparison value"
        QUALITATIVE = "qualitative", "Qualitative"
        STRUCTURED = "structured", "Structured (text fallback)"

    code = models.CharField(
        max_length=50,
        unique=True,
        help_text="Unique local code, for example: CBC_HGB.",
    )
    name = models.CharField(
        max_length=200,
        help_text="Test name, for example: Hemoglobin.",
    )
    category = models.ForeignKey(
        LabTestCategory,
        on_delete=models.PROTECT,
        related_name="lab_tests",
        null=True,
        blank=True,
        help_text="Optional primary category used for browsing.",
    )
    input_type = models.CharField(
        max_length=20,
        choices=InputType.choices,
        default=InputType.TEXT,
        help_text=(
            "Suggested input format for future entry forms. "
            "Does not restrict or convert recorded result text."
        ),
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name", "code"]
        verbose_name = "Lab test"
        verbose_name_plural = "Lab tests"

    def __str__(self):
        return f"{self.name} ({self.code})"

class LabTestAlias(models.Model):
    lab_test = models.ForeignKey(
        LabTest,
        on_delete=models.CASCADE,
        related_name="aliases",
    )
    name = models.CharField(
        max_length=200,
        help_text="Alternative name or abbreviation used for searching.",
    )

    class Meta:
        ordering = ["name", "pk"]
        verbose_name = "Lab test alias"
        verbose_name_plural = "Lab test aliases"
        constraints = [
            models.UniqueConstraint(
                fields=["lab_test", "name"],
                name="labs_unique_test_alias",
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.lab_test.code})"

class LabTestUnit(models.Model):
    lab_test = models.ForeignKey(
        LabTest,
        on_delete=models.CASCADE,
        related_name="suggested_units",
    )
    symbol = models.CharField(
        max_length=100,
        help_text=(
            "Suggested unit as displayed for entry, "
            "for example: mg/dL. Not a conversion rule."
        ),
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["symbol", "pk"]
        verbose_name = "Lab test unit"
        verbose_name_plural = "Lab test units"
        constraints = [
            models.UniqueConstraint(
                fields=["lab_test", "symbol"],
                name="labs_unique_test_unit",
            ),
        ]

    def __str__(self):
        return f"{self.symbol} ({self.lab_test.code})"

class LabPanel(models.Model):
    code = models.SlugField(
        max_length=50,
        unique=True,
        help_text="Stable local panel code.",
    )
    name = models.CharField(max_length=200)
    description = models.TextField(
        blank=True,
        help_text=(
            "Describe the scope of this entry preset. "
            "A panel is not a recommendation to order tests."
        ),
    )
    version = models.PositiveIntegerField(
        default=1,
        help_text=(
            "Preset content version, starting at 1. "
            "Managed manually; not an automatic revision history."
        ),
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "code"]
        verbose_name = "Lab panel"
        verbose_name_plural = "Lab panels"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(version__gte=1),
                name="labs_panel_version_gte_1",
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.code})"


class LabPanelItem(models.Model):
    panel = models.ForeignKey(
        LabPanel,
        on_delete=models.CASCADE,
        related_name="items",
    )
    lab_test = models.ForeignKey(
        LabTest,
        on_delete=models.PROTECT,
        related_name="panel_items",
    )
    position = models.PositiveIntegerField(
        default=0,
        help_text=(
            "Display order within the panel. "
            "Lower values appear first."
        ),
    )

    class Meta:
        ordering = ["position", "pk"]
        verbose_name = "Lab panel item"
        verbose_name_plural = "Lab panel items"
        constraints = [
            models.UniqueConstraint(
                fields=["panel", "lab_test"],
                name="labs_unique_panel_test",
            ),
        ]

    def __str__(self):
        return f"{self.panel.code}: {self.lab_test.code}"

class SubmissionReceipt(models.Model):
    """A consumed random form ID, not a clinical record or payload hash."""

    nonce = models.UUIDField(primary_key=True, editable=False)

    class Meta:
        default_permissions = ()


class LabReport(AttributedRecord):
    replaced_by = models.OneToOneField(
        'self', related_name='replaces', null=True, blank=True, editable=False,
        on_delete=models.PROTECT,
    )
    specimen = models.CharField(max_length=200, blank=True,
        help_text='Specimen exactly as reported; no default.')
    collection_time_text = models.CharField(max_length=200, blank=True,
        help_text='Collection date/time exactly as printed, including timezone if supplied. No timezone is inferred.')
    received_time_text = models.CharField(max_length=200, blank=True,
        help_text='Receipt date/time exactly as printed. Leave blank if absent.')
    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.PROTECT,
        related_name="lab_reports",
    )
    report_date = models.DateField(
        null=True,
        blank=True,
        help_text=(
            "Issue date printed on the laboratory report. "
            "Leave blank if not provided."
        ),
    )
    laboratory_name = models.CharField(
        max_length=200,
        blank=True,
        help_text="Laboratory name as printed on the report.",
    )
    report_number = models.CharField(
        max_length=100,
        blank=True,
        help_text=(
            "Report identifier as printed. "
            "It is not assumed to be globally unique."
        ),
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name = "Lab report"
        verbose_name_plural = "Lab reports"
        permissions = [('replace_labreport', 'Can replace a lab report')]
        constraints = [models.CheckConstraint(
            condition=models.Q(replaced_by__isnull=True) | models.Q(replaced_by_id__gt=models.F('id')),
            name='labs_report_successor_is_newer',
        )]

    def clean(self):
        super().clean()

        errors = {}

        if is_day(self.report_date) and changed(self, 'report_date', 'patient_id'):
            error = validate_day(self.report_date, 'Report date', _birth(self.patient_id))
            if not error and not self._state.adding and self.results.active().filter(test_date__gt=self.report_date).exists():
                error = LINKED_CONFLICT
            if error:
                errors['report_date'] = error

        if self.patient_id and self.has_foreign_replacement:
            errors['__all__'] = 'Replacement reports must belong to the same patient.'

        if self.pk and self.patient_id:
            has_results_for_other_patient = (
                self.results
                .exclude(patient_id=self.patient_id)
                .exists()
            )

            if has_results_for_other_patient:
                errors["patient"] = (
                    "The report patient must match the patient "
                    "of every linked result."
                )

        if errors:
            raise ValidationError(errors)

    @property
    def has_foreign_replacement(self):
        """Check immediate links in both directions before showing report IDs."""
        previous = getattr(self, 'replaces', None) if self.pk else None
        successor = getattr(self, 'replaced_by', None)
        return ((previous is not None and previous.patient_id != self.patient_id)
                or (successor is not None and successor.patient_id != self.patient_id))

    def __str__(self):
        return f"Lab report #{self.pk} — Patient #{self.patient_id}"



class LabResultQuerySet(models.QuerySet):
    def active(self):
        return self.filter(voided_at__isnull=True)

    def voided(self):
        return self.filter(voided_at__isnull=False)


class LabResult(AttributedRecord):
    objects = LabResultQuerySet.as_manager()
    parse_status = v1.field('parse_status')
    parser_version = v1.field('parser_version')
    rule_set_key = v1.field('rule_set_key')
    parse_reason = v1.field('parse_reason')
    structured_kind = v1.field('structured_kind')
    comparison_operator = v1.field('comparison_operator')
    number_text = v1.field('number_text')
    lower_text = v1.field('lower_text')
    upper_text = v1.field('upper_text')
    result_code = v1.field('result_code')
    voided_at = models.DateTimeField(null=True, blank=True, editable=False)
    RESULT_KINDS = [('', 'Not classified'), ('numeric', 'Numeric'),
                    ('qualitative', 'Qualitative'), ('text', 'Text')]
    result_kind = models.CharField(max_length=16, blank=True, choices=RESULT_KINDS,
        help_text='Explicit transcription classification; never inferred or used for interpretation.')
    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.PROTECT,
        related_name="lab_results",
    )
    report = models.ForeignKey(
        LabReport,
        on_delete=models.PROTECT,
        related_name="results",
        null=True,
        blank=True,
        help_text=(
            "Optional laboratory report containing this result. "
            "The report must belong to the same patient."
        ),
    )
    lab_test = models.ForeignKey(
        LabTest,
        on_delete=models.PROTECT,
        related_name="results",
    )
    test_date = models.DateField(
        help_text="Date of the test as recorded on the laboratory report.",
    )
    value = models.CharField(
        max_length=255,
        help_text="Result exactly as reported, for example: 13.5, Negative, or <0.01.",
    )
    reference_review = models.JSONField(null=True, blank=True, editable=False)
    laboratory_flag = models.CharField(max_length=64, blank=True, default='',
        help_text='Laboratory flag as printed, not the calculated position.')

    unit_review = models.JSONField(null=True, blank=True, editable=False)

    @property
    def reviewed_unit(self):
        from .unit_review import stored_review
        return stored_review(self.unit, self.lab_test_id, self.unit_review)

    unit = models.CharField(
        max_length=100,
        blank=True,
        help_text="Unit as reported. Leave blank if not provided.",
    )
    reference_range = models.CharField(
        max_length=255,
        blank=True,
        help_text="Reference range as reported. Leave blank if not provided.",
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-test_date", "-created_at", "-pk"]
        verbose_name = "Lab result"
        permissions = [('void_labresult', 'Can void a lab result')]
        verbose_name_plural = "Lab results"
        constraints = [v1.constraint()]

    def clean_fields(self, exclude=None):
        # Reject float and boolean inputs before Django coerces them to text/int.
        validate_structure(self)
        if self.reference_review is not None:
            from .reference_ranges import matches_reference
            if not matches_reference(self.reference_range, self.reference_review):
                raise ValidationError('Reference structure does not match the reported range.')
        if self.unit_review is not None and self.reviewed_unit.get('invalid'):
            raise ValidationError('Unit assessment is inconsistent. Check the source record.')
        super().clean_fields(exclude=exclude)

    def clean(self):
        super().clean()

        errors = {}

        if is_day(self.test_date) and changed(self, 'test_date', 'patient_id', 'report_id'):
            error = validate_day(self.test_date, 'Test date', _birth(self.patient_id))
            if not error and self.report_id:
                issue = LabReport.objects.filter(pk=self.report_id, patient_id=self.patient_id).values_list(
                    'report_date', flat=True
                ).first()
                if order_error(self.test_date, None, issue):
                    error = LINKED_CONFLICT
            if error:
                errors['test_date'] = error

        if self.report_id and self.patient_id:
            report_has_different_patient = (
                LabReport.objects
                .filter(pk=self.report_id)
                .exclude(patient_id=self.patient_id)
                .exists()
            )

            if self._state.adding and LabReport.objects.filter(
                pk=self.report_id, replaced_by__isnull=False,
            ).exists():
                errors['report'] = 'Cannot add results to a replaced report.'
            if report_has_different_patient:
                errors["report"] = (
                    "The selected report must belong to the same patient "
                    "as this result."
                )

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return (
            f"{self.lab_test.code} — "
            f"Patient #{self.patient_id} — {self.test_date}"
        )

