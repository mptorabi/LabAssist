"""Read-only small-multiple charts; no clinical or unit equivalence inference."""
from django import forms
from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import get_object_or_404, render

from django.views.decorators.cache import never_cache
from core.access import RESULT_READ
from labs.trends import UNIT_OPTIONS, requested_unit, trend_source
from labs.history import grouped_history
from labs.models import LabTest
from .models import Patient


class ComparisonForm(forms.Form):
    tests = forms.ModelMultipleChoiceField(
        queryset=LabTest.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        help_text='Select up to four tests. Each has its own value scale.',
    )
    start = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    end = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))

    display_unit = forms.ChoiceField(choices=UNIT_OPTIONS, required=False,
        help_text='Applies only to eligible Hemoglobin results. Other tests retain their units.')

    def clean_display_unit(self):
        if hasattr(self.data, 'getlist'):
            try:
                return requested_unit(self.data)
            except ValueError as error:
                raise forms.ValidationError(str(error)) from error
        return self.cleaned_data['display_unit']

    def __init__(self, *args, patient, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['tests'].queryset = LabTest.objects.filter(
            pk__in=trend_source(patient.lab_results).values('lab_test_id')).order_by('name', 'pk')

    def clean(self):
        data = super().clean()
        if len(data.get('tests', [])) > 4:
            self.add_error('tests', 'Select no more than four tests.')
        if data.get('start') and data.get('end') and data['start'] > data['end']:
            self.add_error('end', 'End date must not precede start date.')
        return data


def comparison_sections(results, *, show_report_context=False, target=''):
    """Add the catalogue identity to each shared, patient-scoped group."""
    _, sections = grouped_history(results, show_report_context=show_report_context, target=target)
    for section in sections:
        section['lab_test'] = section['history_rows'][0]['result'].lab_test
    return sections


@never_cache
@login_required
@permission_required(RESULT_READ, raise_exception=True)
def patient_comparison(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    form = ComparisonForm(request.GET if request.GET else None, patient=patient)
    sections = []
    if form.is_bound and form.is_valid():
        results = trend_source(patient.lab_results).filter(lab_test__in=form.cleaned_data['tests'])
        if form.cleaned_data.get('start'):
            results = results.filter(test_date__gte=form.cleaned_data['start'])
        if form.cleaned_data.get('end'):
            results = results.filter(test_date__lte=form.cleaned_data['end'])
        results = results.order_by('lab_test__name', 'lab_test_id', '-test_date', '-created_at', '-pk')
        sections = comparison_sections(
            results, target=form.cleaned_data['display_unit'],
            show_report_context=request.user.has_perm('labs.view_labreport'),
        )
    return render(request, 'patients/patient_comparison.html', {
        'patient': patient, 'form': form, 'sections': sections,
    })
