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

    class Meta:
        ordering = ["title", "author"]

    def clean(self):
        if self.available_copies > self.total_copies:
            raise ValidationError("Available copies cannot exceed total copies.")

    def save(self, *args, **kwargs):
        if self.available_copies is None:
            self.available_copies = self.total_copies
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def is_available(self):
        return self.available_copies > 0

    def __str__(self):
        return f"{self.title} by {self.author} (ISBN: {self.isbn})"


class LibraryUser(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='library_profile')
    date_of_membership = models.DateField(default=timezone.now)
    is_active_member = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.user.username} (Active: {self.is_active_member})"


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
    due_date = models.DateField(null=True, blank=True)
    returned = models.BooleanField(default=False)
    return_date = models.DateField(null=True, blank=True)
    penalty_amount = models.DecimalField(max_digits=6, decimal_places=2, default=0.00)
    penalty_paid = models.BooleanField(default=False)

    class Meta:
        ordering = ["-timestamp"]

    def clean(self):
        """Custom validation for checkout and return."""
        if self.transaction_type == self.CHECKOUT:
            active_checkout = Transaction.objects.filter(
                user=self.user, transaction_type=self.CHECKOUT, returned=False
            ).exclude(pk=self.pk).first()
            if active_checkout:
                raise ValidationError(
                    f"Cannot checkout '{self.book.title}' because another book "
                    f"('{active_checkout.book.title}') has not been returned."
                )
            if self.book.available_copies <= 0:
                raise ValidationError(f"'{self.book.title}' is currently unavailable.")

        elif self.transaction_type == self.RETURN:
            active_checkout = Transaction.objects.filter(
                user=self.user, book=self.book, transaction_type=self.CHECKOUT, returned=False
            ).first()
            if not active_checkout:
                raise ValidationError(f"No active checkout found for '{self.book.title}'.")

            if active_checkout.due_date and timezone.now().date() > active_checkout.due_date:
                overdue_days = (timezone.now().date() - active_checkout.due_date).days
                active_checkout.penalty_amount = overdue_days * 100.00
                if active_checkout.penalty_amount > 0 and not active_checkout.penalty_paid:
                    raise ValidationError(
                        f"Penalty of Sh {active_checkout.penalty_amount} not paid. Book return pending."
                    )

    def save(self, *args, **kwargs):
        self.full_clean()  # Ensure validation runs

        if not self.pk:  # Only apply logic on first save
            if self.transaction_type == self.CHECKOUT:
                # Set default due date 14 days ahead
                if not self.due_date:
                    self.due_date = timezone.now().date() + timezone.timedelta(days=14)
                self.book.available_copies -= 1
                self.book.save()
                self.returned = False

            elif self.transaction_type == self.RETURN:
                active_checkout = Transaction.objects.filter(
                    user=self.user, book=self.book, transaction_type=self.CHECKOUT, returned=False
                ).first()
                if active_checkout:
                    # Mark as returned
                    active_checkout.returned = True
                    active_checkout.return_date = timezone.now().date()
                    active_checkout.save()

                    self.book.available_copies += 1
                    if self.book.available_copies > self.book.total_copies:
                        self.book.available_copies = self.book.total_copies
                    self.book.save()
                    self.returned = True

        super().save(*args, **kwargs)

    @property
    def days_overdue(self):
        if self.transaction_type == self.CHECKOUT and self.due_date:
            today = timezone.now().date()
            compare_date = self.return_date if self.returned and self.return_date else today
            if compare_date > self.due_date:
                return (compare_date - self.due_date).days
        return 0

    @property
    def is_overdue(self):
        return self.days_overdue > 0

    @property
    def penalty(self):
        """Return current penalty amount."""
        if self.returned:
            return self.penalty_amount
        if self.transaction_type == self.CHECKOUT and self.due_date:
            today = timezone.now().date()
            if today > self.due_date:
                return (today - self.due_date).days * 100.00
        return 0

    def __str__(self):
        return f"{self.user.username} {self.transaction_type} {self.book.title} on {self.timestamp:%Y-%m-%d}"