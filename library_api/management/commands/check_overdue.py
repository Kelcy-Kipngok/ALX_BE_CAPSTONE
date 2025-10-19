from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.utils import timezone
from library_api.models import Transaction
from django.conf import settings

class Command(BaseCommand):
    help = 'Check for overdue books, apply penalties, and notify users via email'

    def handle(self, *args, **kwargs):
        today = timezone.localdate()
        overdue_transactions = Transaction.objects.filter(due_date__lt=today, returned=False)

        if not overdue_transactions.exists():
            self.stdout.write("No overdue books found.")
            return

        for tx in overdue_transactions:
            overdue_days = (today - tx.due_date).days
            tx.penalty_amount = overdue_days * 100.00  # Sh 100 per day
            tx.save(update_fields=['penalty_amount'])

            # Send email to the user
            subject = f"Overdue Book Notice: {tx.book.title}"
            message = (
                f"Dear {tx.user.username},\n\n"
                f"The book '{tx.book.title}' you borrowed is overdue by {overdue_days} day(s).\n"
                f"Current penalty: Sh {tx.penalty_amount}.\n"
                f"Please return the book as soon as possible or pay the penalty to avoid further issues.\n\n"
                f"Thank you,\n"
                f"Library Management"
            )
            recipient_list = [tx.user.email]
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                recipient_list,
                fail_silently=False,
            )

            self.stdout.write(
                f"Overdue: {tx.user.username} | {tx.book.title} | "
                f"{overdue_days} days overdue | Penalty: Sh {tx.penalty_amount} | Email sent"
            )
