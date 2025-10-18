from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.db import transaction as db_transaction
from .models import Book, Transaction
from .serializers import BookSerializer, TransactionSerializer, UserSerializer
from .permissions import IsAdminOrReadOnly
from django.contrib.auth.models import User
from rest_framework.permissions import IsAuthenticated

class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.all().order_by('title')
    serializer_class = BookSerializer
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [filters.SearchFilter]
    search_fields = ['title', 'author', 'isbn']

    def get_queryset(self):
        qs = super().get_queryset()
        # optional ?available=true filter
        available = self.request.query_params.get('available')
        if available is not None:
            if available.lower() in ['1','true','yes']:
                qs = qs.filter(available_copies__gt=0)
            else:
                qs = qs.filter(available_copies__lte=0)
        return qs

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def checkout(self, request, pk=None):
        """
        Endpoint: POST /books/{id}/checkout/
        Body may include optional due_date (YYYY-MM-DD)
        """
        book = self.get_object()
        user = request.user

        # Check if user already has a copy of this book checked out and not returned
        existing = Transaction.objects.filter(user=user, book=book, transaction_type=Transaction.CHECKOUT, returned=False).exists()
        if existing:
            return Response({"detail":"You already have this book checked out."}, status=status.HTTP_400_BAD_REQUEST)

        if book.available_copies < 1:
            return Response({"detail":"No copies available."}, status=status.HTTP_400_BAD_REQUEST)

        with db_transaction.atomic():
            book.available_copies -= 1
            book.save()
            due_date = request.data.get('due_date', None)
            tx = Transaction.objects.create(user=user, book=book, transaction_type=Transaction.CHECKOUT, due_date=due_date, returned=False)
            serializer = TransactionSerializer(tx)
            return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def return_book(self, request, pk=None):
        """
        POST /books/{id}/return_book/
        """
        book = self.get_object()
        user = request.user

        # find the outstanding checkout transaction
        try:
            tx = Transaction.objects.filter(user=user, book=book, transaction_type=Transaction.CHECKOUT, returned=False).earliest('timestamp')
        except Transaction.DoesNotExist:
            return Response({"detail":"No outstanding checkout found for this user and book."}, status=status.HTTP_400_BAD_REQUEST)

        with db_transaction.atomic():
            tx.returned = True
            tx.save()
            # create a return transaction (optional)
            Transaction.objects.create(user=user, book=book, transaction_type=Transaction.RETURN, returned=True)
            book.available_copies += 1
            # ensure available_copies doesn't exceed total_copies
            if book.available_copies > book.total_copies:
                book.available_copies = book.total_copies
            book.save()
            return Response({"detail":"Book returned successfully."}, status=status.HTTP_200_OK)


class TransactionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Transaction.objects.select_related('user','book').all().order_by('-timestamp')
    serializer_class = TransactionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        # users can see their own transactions; staff can see all
        if self.request.user.is_staff:
            return qs
        return qs.filter(user=self.request.user)
