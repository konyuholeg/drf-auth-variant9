from rest_framework import filters, permissions, status, viewsets
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Author, Book
from .pagination import RoleBasedPageNumberPagination
from .permissions import IsEduUserOrReadOnly
from .serializers import AuthorSerializer, BookSerializer
from .throttling import LoginRateThrottle


class LoginView(ObtainAuthToken):
    """Стандартний ObtainAuthToken має порожні throttle_classes, тому додаємо свій ліміт."""

    throttle_classes = [LoginRateThrottle]


class LogoutView(APIView):
    """Вихід: видаляє токен, яким підписано запит, і той перестає діяти."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        request.auth.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AuthorViewSet(viewsets.ReadOnlyModelViewSet):
    """Публічний довідник авторів: читати може будь-хто. Не змінюйте права тут."""

    queryset = Author.objects.order_by("id")  # без порядку пагінація нестабільна
    serializer_class = AuthorSerializer
    permission_classes = [permissions.AllowAny]


class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.all()
    serializer_class = BookSerializer
    permission_classes = [IsEduUserOrReadOnly]
    pagination_class = RoleBasedPageNumberPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["title", "author__name"]
    ordering_fields = ["price", "title"]

    def perform_create(self, serializer):
        # Сюди доходять лише автентифіковані: анонімний запис відсікає право доступу.
        serializer.save(owner=self.request.user)
