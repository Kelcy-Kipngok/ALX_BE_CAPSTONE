from django.contrib import admin
from .models import Book, LibraryUser, Transaction

# ========================
# BOOK AVAILABILITY FILTER
# ========================
class AvailabilityFilter(admin.SimpleListFilter):
    title = 'Availability'
    parameter_name = 'available'

    def lookups(self, request, model_admin):
        return (
            ('available', 'Available'),
            ('not_available', 'Not Available'),
        )

    def queryset(self, request, queryset):
        if self.value() == 'available':
            return queryset.filter(available_copies__gt=0)
        if self.value() == 'not_available':
            return queryset.filter(available_copies__lte=0)
        return queryset

# ========================
# BOOK ADMIN
# ========================
@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'isbn', 'total_copies', 'available_copies', 'is_available')
    search_fields = ('title', 'author', 'isbn')
    list_filter = (AvailabilityFilter, 'total_copies')  # Added AvailabilityFilter
    ordering = ('title',)

    def is_available(self, obj):
        return obj.available_copies > 0
    is_available.boolean = True
    is_available.short_description = 'Available?'

# ========================
# LIBRARY USER ADMIN
# ========================
@admin.register(LibraryUser)
class LibraryUserAdmin(admin.ModelAdmin):
    list_display = ('user', 'date_of_membership', 'is_active_member')
    search_fields = ('user__username',)

# ========================
# TRANSACTION ADMIN
# ========================
@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('user', 'book', 'transaction_type', 'timestamp', 'returned', 'days_overdue_display', 'penalty_display')
    list_filter = ('transaction_type', 'returned')
    search_fields = ('user__username', 'book__title', 'book__isbn')
    ordering = ('-timestamp',)

    def days_overdue_display(self, obj):
        return obj.days_overdue
    days_overdue_display.short_description = 'Days Overdue'

    def penalty_display(self, obj):
        return obj.penalty
    penalty_display.short_description = 'Penalty'