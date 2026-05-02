from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AuthorViewSet,
    BookReviewViewSet,
    BookViewSet,
    BorrowRequestViewSet,
    GenreViewSet,
)

router = DefaultRouter()
router.register("books", BookViewSet, basename="book")
router.register("authors", AuthorViewSet, basename="author")
router.register("genres", GenreViewSet, basename="genre")
router.register("borrow", BorrowRequestViewSet, basename="borrow")
router.register("reviews", BookReviewViewSet, basename="review")

urlpatterns = [
    path("", include(router.urls)),
]
