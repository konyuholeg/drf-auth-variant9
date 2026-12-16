from rest_framework.pagination import PageNumberPagination


class RoleBasedPageNumberPagination(PageNumberPagination):
    """I4: розмір сторінки залежить від того, хто питає: анонім 5, автентифікований 20."""

    anonymous_page_size = 5
    authenticated_page_size = 20

    def get_page_size(self, request):
        if request.user and request.user.is_authenticated:
            return self.authenticated_page_size
        return self.anonymous_page_size
