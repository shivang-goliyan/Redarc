import django_filters
from .models import Scan


class ScanFilter(django_filters.FilterSet):
    target = django_filters.UUIDFilter(field_name='target_id')
    status = django_filters.ChoiceFilter(choices=Scan.Status.choices)

    class Meta:
        model = Scan
        fields = ['target', 'status']
