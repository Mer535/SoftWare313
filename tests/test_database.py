
import unittest
from student1_auth.auth import hash_password, verify_password


class TestPassword(unittest.TestCase):

    def test_password_is_hashed(self):
        password = "Student123"
        hashed = hash_password(password)

        self.assertNotEqual(password, hashed)

    def test_correct_password(self):
        hashed = hash_password("Student123")

        self.assertTrue(verify_password("Student123", hashed))

    def test_wrong_password(self):
        hashed = hash_password("Student123")

        self.assertFalse(verify_password("Wrong123", hashed))


if __name__ == "__main__":
    unittest.main()
