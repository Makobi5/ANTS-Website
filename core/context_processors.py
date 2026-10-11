from django.db.models import F, Q
from django.utils import timezone

from .models import PopupBanner, SeasonalHeroCampaign


def user_theme(request):
    if request.user.is_authenticated:
        try:
            return {'current_theme': request.user.profile.ui_theme}
        except:
            return {'current_theme': 'default'}
    return {'current_theme': 'default'}


def popup_banner(request):
    """Make the currently scheduled popup available on every page."""
    now = timezone.now()
    if request.path == '/' and SeasonalHeroCampaign.objects.filter(is_active=True).filter(
        Q(starts_at__isnull=True) | Q(starts_at__lte=now),
        Q(ends_at__isnull=True) | Q(ends_at__gte=now),
    ).exists():
        return {'popup_banner': None}

    popup = PopupBanner.objects.filter(is_active=True).filter(
        Q(starts_at__isnull=True) | Q(starts_at__lte=now),
        Q(ends_at__isnull=True) | Q(ends_at__gte=now),
    ).order_by(F('starts_at').desc(nulls_last=True), '-pk').first()
    return {'popup_banner': popup}