from django.contrib import admin
from django.urls import path, include
from django.http import HttpResponse, JsonResponse
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
# -------------------------------
# Home / API Root
# -------------------------------
def home(request):
    return HttpResponse("""
        <h1>📚 Library Management System API</h1>
        <p>Django is running successfully on PythonAnywhere!</p>
        <p>Available endpoints (v1):</p>
        <ul>
            <li><a href="/api/v1/books/">/api/v1/books/</a></li>
            <li><a href="/api/v1/transactions/">/api/v1/transactions/</a></li>
            <li><a href="/api/v1/users/">/api/v1/users/</a></li>
            <li><a href="/api/v1/library-users/">/api/v1/library-users/</a></li>
            <li><a href="/admin/">/admin/</a></li>
        </ul>
    """)

# -------------------------------
# Health check endpoint
# -------------------------------
def health_check(request):
    return JsonResponse({"status": "ok", "message": "Library API is running!"})

# -------------------------------
# 404 fallback
# -------------------------------
def fallback_404(request, exception=None):
    return HttpResponse("<h1>404 Not Found</h1><p>The requested resource does not exist.</p>", status=404)


# -------------------------------
# URL Patterns
# -------------------------------
urlpatterns = [
    path('', home, name='home'),
    path('admin/', admin.site.urls),
    path('health/', health_check, name='health-check'),
    path('api/v1/', include('library_api.urls')),
     path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]

# Custom 404 handler
handler404 = fallback_404
