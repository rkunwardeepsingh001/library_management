from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Author, Book, BookReview, BorrowRequest, Genre, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Library", {"fields": ("role",)}),)
    list_display = ("username", "email", "role", "is_staff", "is_active")


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "ISBN", "available_copies", "total_copies")
    list_filter = ("author", "genres")
    search_fields = ("title", "ISBN", "author__name")


@admin.register(BorrowRequest)
class BorrowRequestAdmin(admin.ModelAdmin):
    list_display = ("book", "user", "status", "requested_at", "approved_at", "returned_at")
    list_filter = ("status", "requested_at")
    search_fields = ("book__title", "user__username")


@admin.register(BookReview)
class BookReviewAdmin(admin.ModelAdmin):
    list_display = ("book", "user", "rating", "created_at")
    list_filter = ("rating", "created_at")
