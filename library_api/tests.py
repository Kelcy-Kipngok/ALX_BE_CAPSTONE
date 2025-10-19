import requests
from requests.auth import HTTPBasicAuth
from datetime import date, timedelta

# -----------------------------
# Configuration
# -----------------------------
BASE_URL = "https://kelcy.pythonanywhere.com"
API_URL = f"{BASE_URL}/api/v1/"

USERNAME = "joy"
PASSWORD = "ainamoi@50"

auth = HTTPBasicAuth(USERNAME, PASSWORD)

# -----------------------------
# Helper functions
# -----------------------------
def checkout_book(book_id, due_date=None):
    url = f"{API_URL}books/{book_id}/checkout/"
    data = {}
    if due_date:
        data['due_date'] = due_date
    response = requests.post(url, json=data, auth=auth)
    if response.status_code == 201:
        print(f"✅ Checked out book {book_id}: {response.json()['book']['title']} (due {due_date})")
    else:
        print(f"❌ Failed to checkout book {book_id}: {response.status_code} {response.text}")

def return_book(book_id):
    url = f"{API_URL}books/{book_id}/return_book/"
    response = requests.post(url, auth=auth)
    if response.status_code == 200:
        print(f"✅ Returned book {book_id} successfully")
    else:
        print(f"❌ Failed to return book {book_id}: {response.status_code} {response.text}")

def list_transactions():
    url = f"{API_URL}transactions/"
    response = requests.get(url, auth=auth)
    if response.status_code == 200:
        print("\n📚 Transactions for user:")
        for tx in response.json().get('results', []):
            status = "OVERDUE" if tx['due_date'] and date.fromisoformat(tx['due_date']) < date.today() and not tx['returned'] else ""
            print(f" - {tx['transaction_type']} {tx['book']['title']} | due: {tx['due_date']} {status}")
    else:
        print(f"❌ Failed to get transactions: {response.status_code} {response.text}")

# -----------------------------
# Test Scenario
# -----------------------------
# 1. Checkout 2 books
checkout_book(book_id=1, due_date=str(date.today() + timedelta(days=7)))   # due in 7 days
checkout_book(book_id=2, due_date=str(date.today() - timedelta(days=3)))   # overdue (past date)

# 2. List transactions (should show one overdue)
list_transactions()

# 3. Return book 1 (on-time return)
return_book(book_id=1)

# 4. List transactions again
list_transactions()
