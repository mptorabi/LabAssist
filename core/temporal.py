"""Calendar days only. Never parse raw collection or receipt text."""
from datetime import date
from django.utils import timezone


BEFORE_BIRTH = 'Date cannot be before the date of birth.'
AFTER_ISSUE = 'Test date cannot be after the report issue date.'
LINKED_CONFLICT = 'Date conflicts with a linked record. Verify the source dates with an authorized reviewer.'


def is_day(value):
    return type(value) is date


def order_error(day, birth, issue=None):
    if is_day(day):
        if is_day(birth) and day < birth:
            return BEFORE_BIRTH
        if is_day(issue) and day > issue:
            return AFTER_ISSUE


def changed(record, *fields):
    """Revalidate a rule when one of its inputs changes, not on unrelated edits."""
    if record._state.adding or not record.pk:
        return True
    previous = type(record).objects.filter(pk=record.pk).values(*fields).first()
    return not previous or any(previous[name] != getattr(record, name) for name in fields)


def validate_day(day, label, birth, issue=None):
    if is_day(day) and day > timezone.localdate():
        return f'{label} cannot be in the future.'
    return order_error(day, birth, issue)
