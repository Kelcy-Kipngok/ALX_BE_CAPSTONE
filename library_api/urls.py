from rest_framework.routers import DefaultRouter
from .views import (
    BookViewSet,
    TransactionViewSet,
    UserViewSet,
    LibraryUserViewSet,
)

router = DefaultRouter()
router.register(r'books', BookViewSet, basename='book')
router.register(r'transactions', TransactionViewSet, basename='transaction')
router.register(r'users', UserViewSet, basename='user')
router.register(r'library-users', LibraryUserViewSet, basename='libraryuser')

urlpatterns = router.urls
