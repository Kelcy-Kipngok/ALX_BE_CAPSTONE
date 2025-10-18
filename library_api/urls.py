from rest_framework.routers import DefaultRouter
from .views import BookViewSet, TransactionViewSet
from django.urls import path, include

router = DefaultRouter()
router.register('books', BookViewSet, basename='book')
router.register('transactions', TransactionViewSet, basename='transaction')

urlpatterns = [
    path('', include(router.urls)),
]
