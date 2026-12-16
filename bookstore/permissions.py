from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsEduUserOrReadOnly(BasePermission):
    """P1: читання всім, запис лише автентифікованим із поштою в домені .edu.ua."""

    message = "Змінювати каталог можуть лише користувачі з поштою в домені .edu.ua."
    allowed_suffix = ".edu.ua"

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:  # GET, HEAD, OPTIONS
            return True
        if not (request.user and request.user.is_authenticated):
            return False  # DRF перетворить цю відмову на 401
        # Порівнюємо саме домен (після @), без урахування регістру.
        # Крапка на початку суфікса відсікає @notedu.ua.
        _, _, domain = request.user.email.rpartition("@")
        return domain.lower().endswith(self.allowed_suffix)
