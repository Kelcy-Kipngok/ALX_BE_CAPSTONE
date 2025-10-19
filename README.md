📚 Library Management System — ALX Backend Capstone

A full-stack Library Management System built with Django REST Framework (DRF) and React.
It allows librarians and users to manage books, track borrow/return transactions, handle penalties, and send automated overdue email reminders.

🚀 Features
🔸 Book Management

Add, edit, delete, and search for books.

Track total and available copies.

Automatic stock adjustment on checkout/return.

🔸 User Management

Supports Django’s built-in authentication.

Custom LibraryUser profiles for membership tracking.

Admins manage users, while regular users can only view their own transactions.

🔸 Transaction System

Borrow (checkout) and return (return) books.

Automatic due date (14 days) assignment.

Calculates penalties (Sh 100/day) for late returns.

Prevents users from borrowing if penalties are unpaid.

Checkbox for marking penalty paid (resets penalty to 0).

Ensures books are available before checkout.

🔸 Email Notifications

Sends automated overdue reminders to users.

Uses Django’s built-in email backend.

Template includes book details, overdue days, and penalty.

🔸 API Endpoints

Fully RESTful CRUD API for integration or frontend use.

Pagination, filtering, search, and ordering via Django Filters.

🧩 Tech Stack
Layer	Technology
Backend	Django & Django REST Framework (DRF)
Frontend	React.js (optional, for web interface)
Database	SQLite3 (default), supports PostgreSQL/MySQL
Deployment	PythonAnywhere / Render / Heroku
Version Control	Git & GitHub
⚙️ Installation & Setup
1️⃣ Clone the Repository
git clone https://github.com/Kelcy-Kipngok/ALX_BE_CAPSTONE.git
cd ALX_BE_CAPSTONE

2️⃣ Create Virtual Environment
python3 -m venv venv
source venv/bin/activate      # On Windows: venv\Scripts\activate

3️⃣ Install Dependencies
pip install -r requirements.txt

4️⃣ Run Migrations
python manage.py makemigrations
python manage.py migrate

5️⃣ Create Superuser (for Django admin)
python manage.py createsuperuser

6️⃣ Run the Development Server
python manage.py runserver


Access at: http://127.0.0.1:8000/

💡 API Usage (via DRF)
🔹 List Books

GET /api/books/

🔹 Checkout a Book

POST /api/books/{id}/checkout/

🔹 Return a Book

POST /api/books/{id}/return_book/

🔹 List Transactions

GET /api/transactions/

🔹 Get Overdue Notifications

Automatically triggered for overdue books in /transactions/.

🧠 Key Models Overview
Model	Description
Book	Stores title, author, ISBN, and available copies
LibraryUser	Extends User with membership data
Transaction	Logs checkouts and returns, handles penalties
📩 Email Setup (Overdue Notifications)

In your settings.py, configure:

EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = "smtp.gmail.com"
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = "your_email@gmail.com"
EMAIL_HOST_PASSWORD = "your_app_password"
DEFAULT_FROM_EMAIL = EMAIL_HOST_USER

🧪 Example Data Flow

User logs in and checks out a book (creates a Transaction).

The book’s available copies decrease.

After 14 days, overdue detection triggers penalty = 100 * days overdue.

User must mark Penalty Paid in admin to return.

On return, book availability increases, penalty resets to zero.
