from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone

User = settings.AUTH_USER_MODEL

class Book(models.Model):
    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255)
    isbn = models.CharField(max_length=20, unique=True)
    published_date = models.DateField(null=True, blank=True)
    total_copies = models.PositiveIntegerField(default=1)
    available_copies = models.PositiveIntegerField(default=1)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def clean(self):
        if self.available_copies > self.total_copies:
            raise ValidationError("available_copies cannot exceed total_copies")

    def save(self, *args, **kwargs):
        if self.available_copies is None:
            self.available_copies = self.total_copies
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} by {self.author} (ISBN: {self.isbn})"


class LibraryUser(models.Model):
    # Optional: use Django User directly. This model extends for membership date and active flag.
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='library_profile')
    date_of_membership = models.DateField(default=timezone.now)
    is_active_member = models.BooleanField(default=True)

    def __str__(self):
        return self.user.username


class Transaction(models.Model):
    CHECKOUT = 'checkout'
    RETURN = 'return'
    TRANSACTION_TYPE_CHOICES = [
        (CHECKOUT, 'Checkout'),
        (RETURN, 'Return'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions')
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='transactions')
    transaction_type = models.CharField(max_length=10, choices=TRANSACTION_TYPE_CHOICES)
    timestamp = models.DateTimeField(auto_now_add=True)
    due_date = models.DateField(null=True, blank=True)  # optional due date
    returned = models.BooleanField(default=False)  # helpful for checkouts

    def __str__(self):
        return f"{self.user.username} {self.transaction_type} {self.book.title} @ {self.timestamp}"
