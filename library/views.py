from django.utils import timezone
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from .filters import BookFilter
from .models import Author, Book, BookReview, BorrowRequest, Genre
from .permissions import IsLibrarian, IsLibrarianOrReadOnly, IsOwnerOrReadOnly, IsStudent
from .serializers import (
    AuthorSerializer,
    BookReviewSerializer,
    BookSerializer,
    BorrowRequestSerializer,
    GenreSerializer,
    RegisterSerializer,
)


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class LogoutView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        refresh = request.data.get("refresh")
        if not refresh:
            return Response(
                {"detail": "Refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        token = RefreshToken(refresh)
        token.blacklist()
        return Response(status=status.HTTP_205_RESET_CONTENT)


class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.select_related("author").prefetch_related("genres")
    serializer_class = BookSerializer
    permission_classes = [IsLibrarianOrReadOnly]
    filterset_class = BookFilter
    search_fields = ("title", "ISBN", "author__name", "genres__name")
    ordering_fields = ("title", "available_copies", "total_copies", "author__name")
    ordering = ("title",)

    @action(
        detail=True,
        methods=["get", "post"],
        url_path="reviews",
        permission_classes=[permissions.IsAuthenticatedOrReadOnly],
    )
    def reviews(self, request, pk=None):
        book = self.get_object()
        if request.method == "GET":
            reviews = book.reviews.select_related("user")
            serializer = BookReviewSerializer(reviews, many=True)
            return Response(serializer.data)

        serializer = BookReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if BookReview.objects.filter(user=request.user, book=book).exists():
            return Response(
                {"detail": "You have already reviewed this book."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer.save(user=request.user, book=book)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class AuthorViewSet(viewsets.ModelViewSet):
    queryset = Author.objects.all().order_by("name")
    serializer_class = AuthorSerializer
    permission_classes = [IsLibrarianOrReadOnly]
    http_method_names = ["get", "post", "head", "options"]


class GenreViewSet(viewsets.ModelViewSet):
    queryset = Genre.objects.all().order_by("name")
    serializer_class = GenreSerializer
    permission_classes = [IsLibrarianOrReadOnly]
    http_method_names = ["get", "post", "head", "options"]


class BookReviewViewSet(viewsets.ModelViewSet):
    queryset = BookReview.objects.select_related("user", "book")
    serializer_class = BookReviewSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]
    http_method_names = ["get", "patch", "delete", "head", "options"]


class BorrowRequestViewSet(viewsets.ModelViewSet):
    serializer_class = BorrowRequestSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        queryset = (
            BorrowRequest.objects.select_related("book", "book__author", "user")
            .prefetch_related("book__genres")
        )
        if self.request.user.is_librarian:
            return queryset
        return queryset.filter(user=self.request.user)

    def get_permissions(self):
        if self.action == "create":
            return [IsStudent()]
        if self.action in ("approve", "reject"):
            return [IsLibrarian()]
        return super().get_permissions()

    def get_throttles(self):
        if self.action == "create":
            self.throttle_scope = "borrow"
            return super().get_throttles()
        return []

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=["patch"])
    def approve(self, request, pk=None):
        borrow_request = self.get_object()
        if borrow_request.status != BorrowRequest.Status.PENDING:
            return Response(
                {"detail": "Only pending requests can be approved."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if borrow_request.book.available_copies < 1:
            return Response(
                {"detail": "No copies are available."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        borrow_request.status = BorrowRequest.Status.APPROVED
        borrow_request.approved_at = timezone.now()
        borrow_request.save(update_fields=["status", "approved_at"])
        borrow_request.book.refresh_from_db()
        return Response(self.get_serializer(borrow_request).data)

    @action(detail=True, methods=["patch"])
    def reject(self, request, pk=None):
        borrow_request = self.get_object()
        if borrow_request.status != BorrowRequest.Status.PENDING:
            return Response(
                {"detail": "Only pending requests can be rejected."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        borrow_request.status = BorrowRequest.Status.REJECTED
        borrow_request.save(update_fields=["status"])
        return Response(self.get_serializer(borrow_request).data)

    @action(detail=True, methods=["patch"], url_path="return")
    def return_book(self, request, pk=None):
        borrow_request = self.get_object()
        if borrow_request.status != BorrowRequest.Status.APPROVED:
            return Response(
                {"detail": "Only approved requests can be returned."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not request.user.is_librarian and borrow_request.user != request.user:
            return Response(
                {"detail": "You cannot return another user's book."},
                status=status.HTTP_403_FORBIDDEN,
            )

        borrow_request.status = BorrowRequest.Status.RETURNED
        borrow_request.returned_at = timezone.now()
        borrow_request.save(update_fields=["status", "returned_at"])
        borrow_request.book.refresh_from_db()
        return Response(self.get_serializer(borrow_request).data)
