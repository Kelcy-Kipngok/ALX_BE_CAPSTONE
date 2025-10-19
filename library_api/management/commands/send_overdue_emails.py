from django.core.management.base import BaseCommand
from library_api.models import Transaction
from library_api.views import send_overdue_email

class Command(BaseCommand):
    help = "Send overdue email notifications to users"

    def handle(self, *args, **kwargs):
        overdue_transactions = Transaction.objects.filter(returned=False)
        for tx in overdue_transactions:
            if tx.is_overdue:
                send_overdue_email(tx)
        self.stdout.write(self.style.SUCCESS('Overdue emails sent successfully'))
