"""Clinical access policy for attributed writes, review and read-only admin."""
PATIENT_READ = ('patients.view_patient',)
RESULT_READ = (*PATIENT_READ, 'labs.view_labresult')
REPORT_READ = (*RESULT_READ, 'labs.view_labreport')
AUDIT_READ = 'core.view_recordaudit'

READ = {
    'patients.patient': PATIENT_READ,
    'labs.labresult': RESULT_READ,
    'labs.labreport': REPORT_READ,
}
CREATE = {
    'patients.patient': (*PATIENT_READ, 'patients.add_patient'),
    'labs.labresult': (*RESULT_READ, 'labs.add_labresult'),
    # Entry does not authorize browsing existing reports.
    'labs.labreport': (*RESULT_READ, 'labs.add_labresult', 'labs.add_labreport'),
}


def can_review(user, record):
    label = record._meta.label_lower
    required = READ[label]
    # A linked result event may carry a report ID and replacement reason.
    if label == 'labs.labresult' and record.report_id is not None:
        required = REPORT_READ
    return user.has_perms((*required, AUDIT_READ))
