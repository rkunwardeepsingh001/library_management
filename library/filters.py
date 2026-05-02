import django_filters

from .models import Book


class BookFilter(django_filters.FilterSet):
    author = django_filters.NumberFilter(field_name="author_id")
    genre = django_filters.NumberFilter(field_name="genres__id")
    title = django_filters.CharFilter(field_name="title", lookup_expr="icontains")

    class Meta:
        model = Book
        fields = ("author", "genre", "title")
