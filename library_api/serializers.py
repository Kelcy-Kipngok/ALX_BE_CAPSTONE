from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Book, Transaction, LibraryUser

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email']

class BookSerializer(serializers.ModelSerializer):
    class Meta:
        model = Book
        fields = ['id','title','author','isbn','published_date','total_copies','available_copies']

class CreateBookSerializer(serializers.ModelSerializer):
    class Meta:
        model = Book
        fields = ['title','author','isbn','published_date','total_copies','available_copies']

class TransactionSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    book = BookSerializer(read_only=True)
    book_id = serializers.PrimaryKeyRelatedField(queryset=Book.objects.all(), source='book', write_only=True)

    class Meta:
        model = Transaction
        fields = ['id','user','book','book_id','transaction_type','timestamp','due_date','returned']
        read_only_fields = ['timestamp','user','book','returned']
