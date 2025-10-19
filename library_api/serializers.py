from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Book, Transaction, LibraryUser


# ========================
# USER SERIALIZER
# ========================
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email']


# ========================
# BOOK SERIALIZERS
# ========================
class BookSerializer(serializers.ModelSerializer):
    class Meta:
        model = Book
        fields = [
            'id',
            'title',
            'author',
            'isbn',
            'published_date',
            'total_copies',
            'available_copies',
            'created_at',
            'updated_at',
        ]


class CreateBookSerializer(serializers.ModelSerializer):
    class Meta:
        model = Book
        fields = [
            'title',
            'author',
            'isbn',
            'published_date',
            'total_copies',
            'available_copies',
        ]

    def validate(self, data):
        """Ensure available_copies does not exceed total_copies."""
        if data.get('available_copies', 0) > data.get('total_copies', 0):
            raise serializers.ValidationError(
                {"available_copies": "Cannot exceed total copies."}
            )
        return data


# ========================
# TRANSACTION SERIALIZER
# ========================
class TransactionSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    book = BookSerializer(read_only=True)
    book_id = serializers.PrimaryKeyRelatedField(
        queryset=Book.objects.all(), source='book', write_only=True
    )
    days_overdue = serializers.IntegerField(read_only=True, source='days_overdue')
    penalty_amount = serializers.DecimalField(
        max_digits=6, decimal_places=2, read_only=True, source='penalty_amount'
    )
    penalty_paid = serializers.BooleanField(write_only=True, required=False)

    class Meta:
        model = Transaction
        fields = [
            'id',
            'user',
            'book',
            'book_id',
            'transaction_type',
            'timestamp',
            'due_date',
            'returned',
            'days_overdue',
            'penalty_amount',
            'penalty_paid',
        ]
        read_only_fields = ['timestamp', 'user', 'returned', 'days_overdue', 'penalty_amount']

    def validate(self, data):
        """Ensure that a user cannot checkout a new book if another is not returned."""
        request = self.context.get('request')
        user = request.user if request else None

        if data['transaction_type'] == Transaction.CHECKOUT and user:
            active_checkout = Transaction.objects.filter(
                user=user, transaction_type=Transaction.CHECKOUT, returned=False
            ).first()
            if active_checkout:
                raise serializers.ValidationError(
                    f"You must return '{active_checkout.book.title}' before checking out a new book."
                )

        if data['transaction_type'] == Transaction.RETURN and user:
            # Check if penalty must be paid
            active_checkout = Transaction.objects.filter(
                user=user,
                book=data['book'],
                transaction_type=Transaction.CHECKOUT,
                returned=False
            ).first()
            if active_checkout and active_checkout.penalty_amount > 0 and not data.get('penalty_paid', False):
                raise serializers.ValidationError(
                    f"Penalty of Sh {active_checkout.penalty_amount} not paid. Cannot return the book."
                )

        return data

    def create(self, validated_data):
        """Automatically assign logged-in user when creating a transaction."""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['user'] = request.user
        return super().create(validated_data)


# ========================
# LIBRARY USER SERIALIZER
# ========================
class LibraryUserSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = LibraryUser
        fields = ['id', 'user', 'date_of_membership', 'is_active_member']
