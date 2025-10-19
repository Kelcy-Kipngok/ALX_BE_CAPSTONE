from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction as db_transaction
from django.utils import timezone
from django.core.mail import send_mail
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.models import User
from django.conf import settings
from django_filters.rest_framework import DjangoFilterBackend

from .models import Book, Transaction, LibraryUser
from .serializers import (
    BookSerializer,
    CreateBookSerializer,
    TransactionSerializer,
    UserSerializer,
    LibraryUserSerializer,
)
from .permissions import IsAdminOrReadOnly


# ========================
# HELPER FUNCTION
# ========================
def send_overdue_email(transaction: Transaction):
    """Send email notification to user for overdue books"""
    if not transaction.user.email:
        return

    subject = f"Overdue Book Reminder: {transaction.book.title}"
    message = (
        f"Dear {transaction.user.username},\n\n"
        f"The book '{transaction.book.title}' you checked out is overdue by {transaction.days_overdue} day(s).\n"
        f"Current penalty: Sh {transaction.penalty}\n"
        f"Please return the book and/or pay the penalty to avoid further charges.\n\n"
        "Thank you,\nLibrary Team"
    )
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [transaction.user.email])


# ========================
# BOOK VIEWSET
# ========================
class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.all().order_by('title')
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['available_copies']  # exact filtering if needed
    search_fields = ['title', 'author', 'isbn']
    ordering_fields = ['title', 'author', 'isbn', 'total_copies', 'available_copies']

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return CreateBookSerializer
        return BookSerializer

    def get_queryset(self):
        qs = super().get_queryset()

        # Filter by availability
        available = self.request.query_params.get('available')
        if available:
            if available.lower() in ['1', 'true', 'yes']:
                qs = qs.filter(available_copies__gt=0)
            elif available.lower() in ['0', 'false', 'no']:
                qs = qs.filter(available_copies__lte=0)

        # Additional filters by table-style columns
        title = self.request.query_params.get('title')
        author = self.request.query_params.get('author')
        isbn = self.request.query_params.get('isbn')

        if title:
            qs = qs.filter(title__icontains=title)
        if author:
            qs = qs.filter(author__icontains=author)
        if isbn:
            qs = qs.filter(isbn__icontains=isbn)

        return qs

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def available(self, request):
        """GET /books/available/ - Only books with available copies"""
        qs = self.get_queryset().filter(available_copies__gt=0)
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def checkout(self, request, pk=None):
        book = self.get_object()
        user = request.user

        # Prevent multiple active checkouts
        if Transaction.objects.filter(user=user, transaction_type=Transaction.CHECKOUT, returned=False).exists():
            return Response(
                {"detail": "Cannot checkout this book because you have another book not returned."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if book.available_copies < 1:
            return Response({"detail": "No copies available."}, status=status.HTTP_400_BAD_REQUEST)

        # Optional due_date input
        due_date_input = request.data.get('due_date')
        if due_date_input:
            try:
                due_date = timezone.datetime.strptime(due_date_input, "%Y-%m-%d").date()
                if due_date < timezone.now().date():
                    return Response({"detail": "Due date cannot be in the past."}, status=status.HTTP_400_BAD_REQUEST)
            except ValueError:
                return Response({"detail": "Invalid due date format. Use YYYY-MM-DD."}, status=status.HTTP_400_BAD_REQUEST)
        else:
            due_date = timezone.now().date() + timezone.timedelta(days=14)

        with db_transaction.atomic():
            book.available_copies -= 1
            book.save()
            tx = Transaction.objects.create(
                user=user,
                book=book,
                transaction_type=Transaction.CHECKOUT,
                due_date=due_date,
                returned=False
            )
            serializer = TransactionSerializer(tx, context={'request': request})
            return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def return_book(self, request, pk=None):
        book = self.get_object()
        user = request.user

        tx = Transaction.objects.filter(user=user, book=book, transaction_type=Transaction.CHECKOUT, returned=False).first()
        if not tx:
            return Response({"detail": "No active checkout found for this book."}, status=status.HTTP_400_BAD_REQUEST)

        # Check for unpaid penalty
        penalty = tx.penalty
        if penalty > 0 and not tx.penalty_paid:
            return Response(
                {"detail": f"Cannot return book. Pending penalty: Sh {penalty}."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with db_transaction.atomic():
            tx.returned = True
            tx.return_date = timezone.now().date()
            tx.save()

            # Log return transaction
            Transaction.objects.create(user=user, book=book, transaction_type=Transaction.RETURN, returned=True)

            book.available_copies = min(book.total_copies, book.available_copies + 1)
            book.save()

            return Response({"detail": "Book returned successfully."}, status=status.HTTP_200_OK)


# ========================
# TRANSACTION VIEWSET
# ========================
class TransactionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = TransactionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['transaction_type', 'returned']
    search_fields = ['book__title', 'user__username']
    ordering_fields = ['timestamp', 'due_date']

    def get_queryset(self):
        qs = Transaction.objects.select_related('user', 'book').order_by('-timestamp')

        # Send overdue email notifications for overdue books
        if not self.request.user.is_staff:
            for tx in qs.filter(user=self.request.user, returned=False):
                if tx.is_overdue:
                    send_overdue_email(tx)
            return qs.filter(user=self.request.user)
        else:
            return qs


# ========================
# USER VIEWSET
# ========================
class UserViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = User.objects.all().order_by('username')
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]


# ========================
# LIBRARY USER VIEWSET
# ========================
class LibraryUserViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = LibraryUser.objects.select_related('user').all()
    serializer_class = LibraryUserSerializer
    permission_classes = [IsAuthenticated]