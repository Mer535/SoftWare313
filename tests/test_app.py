
import unittest
import tempfile
from pathlib import Path

import database
from app import create_app


class TestFindItApp(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()

        self.old_db = database.DB_PATH
        database.DB_PATH = Path(self.temp.name) / "test.db"

        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test"
        })

        self.client = self.app.test_client()

    def tearDown(self):
        database.DB_PATH = self.old_db
        self.temp.cleanup()

    def register(self):
        return self.client.post("/", data={
            "mode": "register",
            "full_name": "Test Student",
            "username": "student",
            "email": "student@nu.edu.eg",
            "phone": "01000000000",
            "password": "Student123",
            "confirm_password": "Student123"
        }, follow_redirects=True)

    def add_report(self):
        return self.client.post("/report", data={
            "item_type": "Lost",
            "title": "Blue Wallet",
            "description": "A blue wallet",
            "category": "Accessories",
            "location": "Library",
            "item_date": "2026-12-01"
        }, follow_redirects=True)

    def test_home_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

    def test_register(self):
        self.register()

        user = database.query_one(
            "SELECT id FROM users WHERE username='student'"
        )

        self.assertIsNotNone(user)

    def test_invalid_email(self):
        response = self.client.post("/", data={
            "mode": "register",
            "full_name": "Test Student",
            "username": "other",
            "email": "student@gmail.com",
            "password": "Student123",
            "confirm_password": "Student123"
        }, follow_redirects=True)

        self.assertIn(b"@nu.edu.eg", response.data)

    def test_dashboard_without_login(self):
        response = self.client.get("/dashboard")
        self.assertEqual(response.status_code, 302)

    def test_add_report(self):
        self.register()
        self.add_report()

        item = database.query_one(
            "SELECT id FROM items WHERE title='Blue Wallet'"
        )

        self.assertIsNotNone(item)

    def test_search_report(self):
        self.register()
        self.add_report()

        response = self.client.get("/dashboard?q=Wallet")

        self.assertIn(b"Blue Wallet", response.data)

    def test_update_profile(self):
        self.register()

        self.client.post("/profile", data={
            "full_name": "New Student Name",
            "phone": "01111111111"
        })

        user = database.query_one(
            "SELECT full_name FROM users WHERE username='student'"
        )

        self.assertEqual(user["full_name"], "New Student Name")

    def test_admin_without_permission(self):
        self.register()

        response = self.client.get("/admin")

        self.assertEqual(response.status_code, 302)


if __name__ == "__main__":
    unittest.main()
