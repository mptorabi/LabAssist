"""Clinical records are view-only in admin; use attributed application forms."""
from .access import AUDIT_READ, PATIENT_READ, REPORT_READ


class ClinicalReadOnlyAdminMixin:
    def has_view_permission(self, request, obj=None):
        # Admin exposes creator fields and may list linked and standalone
        # results together. Require the full scope even on the changelist.
        required = {
            'patients.patient': PATIENT_READ,
            'labs.labresult': REPORT_READ,
        }[self.model._meta.label_lower]
        return request.user.has_perms((*required, AUDIT_READ))

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
