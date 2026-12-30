from django import forms
from django.forms import modelform_factory
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import OperationalError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods
from .audit import EDITABLE, StaleRecord, correct_record
from django.views.decorators.cache import never_cache
from .access import READ, can_review
from labs.structured_schema_v1 import FIELDS
from .models import RecordAudit


class CorrectionForm(forms.ModelForm):
    revision = forms.IntegerField(min_value=0, widget=forms.HiddenInput)
    reason = forms.CharField(max_length=1000, widget=forms.Textarea(attrs={'rows': 2}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ('value', 'unit', 'reference_range', 'laboratory_flag', 'notes', 'laboratory_name', 'report_number',
                     'specimen', 'collection_time_text', 'received_time_text'):
            if name in self.fields:
                self.fields[name].strip = False

    def clean(self):
        data = super().clean()
        # ModelForm validates its temporary instance before the revision claim.
        # Do not validate a new classification against the old payload.
        if self.instance._meta.label_lower == 'labs.labresult' and any(
            key in data and data[key] != getattr(self.instance, key)
            for key in ('value', 'result_kind')
        ):
            for key in FIELDS:
                setattr(self.instance, key, None)
        if ('reference_range' in data and self.instance._meta.label_lower == 'labs.labresult'
                and data['reference_range'] != self.instance.reference_range):
            self.instance.reference_review = None
        if ('unit' in data and self.instance._meta.label_lower == 'labs.labresult'
                and data['unit'] != self.instance.unit):
            # Temporary form instance only; the transactional writer recomputes it.
            self.instance.unit_review = None
        return data

    def clean_full_name(self):
        name = self.cleaned_data['full_name'].strip()
        if not name:
            raise forms.ValidationError('Enter a full name.')
        return name

    def clean_value(self):
        value = self.cleaned_data['value']
        if not value.strip():
            raise forms.ValidationError('Enter the reported value.')
        return value


def correction_view(model):
    label = model._meta.label_lower
    fields = EDITABLE[label]
    form_class = modelform_factory(model, form=CorrectionForm, fields=fields,
        widgets={name: forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'})
                 for name in ('date_of_birth', 'report_date', 'test_date', 'height_measured_on',
                              'weight_measured_on', 'medications_as_of', 'conditions_as_of') if name in fields})

    @never_cache
    @login_required
    @permission_required(READ[label], raise_exception=True)
    @require_http_methods(['GET', 'POST'])
    def view(request, pk, patient_pk=None):
        filters = {'pk': pk}
        if patient_pk is not None:
            filters['patient_id'] = patient_pk
        can_change = request.user.has_perm(f'{model._meta.app_label}.change_{model._meta.model_name}')
        if request.method == 'POST' and not can_change:
            raise PermissionDenied
        record = get_object_or_404(model, **filters)
        if label == 'labs.labreport' and record.has_foreign_replacement:
            return HttpResponse('Report unavailable: inconsistent patient links require review.',
                                status=409, content_type='text/plain; charset=utf-8')
        form = form_class(request.POST if request.method == 'POST' else None,
                          instance=record, initial={'revision': record.revision})
        status = 200
        archived = getattr(record, 'voided_at', None) or getattr(record, 'replaced_by_id', None)
        if request.method == 'POST' and not archived and form.is_valid():
            try:
                correct_record(model, record.pk, form.cleaned_data['revision'],
                               {name: form.cleaned_data[name] for name in fields},
                               form.cleaned_data['reason'], request.user)
            except StaleRecord as exc:
                form.add_error(None, str(exc))
                status = 409
            except ValidationError as exc:
                form.add_error(None, '; '.join(exc.messages))
            except OperationalError:
                form.add_error(None, 'Database busy or unavailable. Nothing confirmed; reload before retrying.')
                status = 503
            else:
                return redirect(request.path)
        # ModelForm validation mutates its instance; never display it as persisted data.
        record.refresh_from_db()
        if getattr(record, 'voided_at', None) or getattr(record, 'replaced_by_id', None):
            can_change = False
            if request.method == 'POST' and status == 200:
                status = 409
        history = None
        if can_review(request.user, record):
            events = RecordAudit.objects.filter(record_type=label, record_id=record.pk)
            history = Paginator(events, 25).get_page(request.GET.get('page'))
        return render(request, 'core/record_correction.html', {
            'record': record, 'form': form, 'can_change': can_change,
            'history': history, 'record_label': model._meta.verbose_name,
            'patient_id': record.pk if label == 'patients.patient' else record.patient_id,
        }, status=status)
    return view
