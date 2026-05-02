from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Author, Book, BorrowRequest, Genre

User = get_user_model()


class LibraryApiTests(APITestCase):
    def setUp(self):
        self.student = User.objects.create_user(
            username="student",
            password="password123",
            role=User.Role.STUDENT,
        )
        self.librarian = User.objects.create_user(
            username="librarian",
            password="password123",
            role=User.Role.LIBRARIAN,
        )
        self.author = Author.objects.create(name="Octavia Butler")
        self.genre = Genre.objects.create(name="Science Fiction")
        self.book = Book.objects.create(
            title="Kindred",
            author=self.author,
            ISBN="9780807083697",
            available_copies=2,
            total_copies=2,
        )
        self.book.genres.add(self.genre)

    def test_student_cannot_create_book(self):
        self.client.force_authenticate(self.student)
        response = self.client.post(
            "/api/books/",
            {
                "title": "Parable of the Sower",
                "author_id": self.author.id,
                "genre_ids": [self.genre.id],
                "ISBN": "9780446675505",
                "available_copies": 1,
                "total_copies": 1,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_librarian_can_create_book(self):
        self.client.force_authenticate(self.librarian)
        response = self.client.post(
            "/api/books/",
            {
                "title": "Parable of the Sower",
                "author_id": self.author.id,
                "genre_ids": [self.genre.id],
                "ISBN": "9780446675505",
                "available_copies": 1,
                "total_copies": 1,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["author"]["name"], self.author.name)
        self.assertEqual(response.data["genres"][0]["name"], self.genre.name)

    def test_approve_and_return_borrow_request_updates_available_copies(self):
        borrow_request = BorrowRequest.objects.create(book=self.book, user=self.student)

        self.client.force_authenticate(self.librarian)
        approve_response = self.client.patch(f"/api/borrow/{borrow_request.id}/approve/")
        self.book.refresh_from_db()
        borrow_request.refresh_from_db()

        self.assertEqual(approve_response.status_code, status.HTTP_200_OK)
        self.assertEqual(borrow_request.status, BorrowRequest.Status.APPROVED)
        self.assertEqual(self.book.available_copies, 1)

        return_response = self.client.patch(f"/api/borrow/{borrow_request.id}/return/")
        self.book.refresh_from_db()
        borrow_request.refresh_from_db()

        self.assertEqual(return_response.status_code, status.HTTP_200_OK)
        self.assertEqual(borrow_request.status, BorrowRequest.Status.RETURNED)
        self.assertEqual(self.book.available_copies, 2)

    def test_student_can_create_review(self):
        self.client.force_authenticate(self.student)
        response = self.client.post(
            f"/api/books/{self.book.id}/reviews/",
            {"rating": 5, "comment": "Excellent."},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["rating"], 5)
