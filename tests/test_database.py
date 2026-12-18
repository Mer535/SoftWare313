import unittest
from student1_auth.auth import hash_password, verify_password

class PasswordTests(unittest.TestCase):
    def test_password_hash_and_verify(self):
        password = 'ExamplePass123'
        hashed = hash_password(password)
        self.assertNotEqual(password, hashed)
        self.assertTrue(verify_password(password, hashed))
        self.assertFalse(verify_password('wrong-password', hashed))

if __name__ == '__main__':
    unittest.main()