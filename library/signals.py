from django.db.models.signals import pre_save
from django.dispatch import receiver

from .models import BorrowRequest


@receiver(pre_save, sender=BorrowRequest)
def sync_book_copies(sender, instance, **kwargs):
    if not instance.pk:
        return

    previous = BorrowRequest.objects.select_related("book").get(pk=instance.pk)
    if previous.status == instance.status:
        return

    book = instance.book
    if (
        previous.status == BorrowRequest.Status.PENDING
        and instance.status == BorrowRequest.Status.APPROVED
    ):
        book.available_copies = max(book.available_copies - 1, 0)
        book.save(update_fields=["available_copies"])
    elif (
        previous.status == BorrowRequest.Status.APPROVED
        and instance.status == BorrowRequest.Status.RETURNED
    ):
        book.available_copies = min(book.available_copies + 1, book.total_copies)
        book.save(update_fields=["available_copies"])
