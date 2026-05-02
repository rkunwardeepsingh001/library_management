from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Author, Book, BookReview, BorrowRequest, Genre

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ("id", "username", "email", "password", "first_name", "last_name", "role")

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Author
        fields = ("id", "name", "bio")


class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ("id", "name")


class BookSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(read_only=True)
    genres = GenreSerializer(many=True, read_only=True)
    author_id = serializers.PrimaryKeyRelatedField(
        queryset=Author.objects.all(), source="author", write_only=True
    )
    genre_ids = serializers.PrimaryKeyRelatedField(
        queryset=Genre.objects.all(), source="genres", write_only=True, many=True, required=False
    )

    class Meta:
        model = Book
        fields = (
            "id",
            "title",
            "author",
            "author_id",
            "genres",
            "genre_ids",
            "ISBN",
            "available_copies",
            "total_copies",
        )

    def validate(self, attrs):
        total_copies = attrs.get("total_copies", getattr(self.instance, "total_copies", 0))
        available_copies = attrs.get(
            "available_copies", getattr(self.instance, "available_copies", 0)
        )
        if available_copies > total_copies:
            raise serializers.ValidationError(
                {"available_copies": "Available copies cannot exceed total copies."}
            )
        return attrs


class BorrowRequestSerializer(serializers.ModelSerializer):
    book_detail = BookSerializer(source="book", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = BorrowRequest
        fields = (
            "id",
            "book",
            "book_detail",
            "user",
            "username",
            "status",
            "requested_at",
            "approved_at",
            "returned_at",
        )
        read_only_fields = (
            "user",
            "status",
            "requested_at",
            "approved_at",
            "returned_at",
        )

    def validate_book(self, book):
        if book.available_copies < 1:
            raise serializers.ValidationError("This book has no available copies.")
        return book


class BookReviewSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = BookReview
        fields = ("id", "user", "username", "book", "rating", "comment", "created_at")
        read_only_fields = ("user", "book", "created_at")
