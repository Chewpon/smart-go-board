import os
import unittest
from unittest.mock import patch
import auth_utils

class TestCredentialManagement(unittest.TestCase):
    
    @patch.dict(os.environ, {"APP_USERNAME": "testuser", "APP_PASSWORD": "testpassword"}, clear=True)
    def test_get_credentials_from_env(self):
        """Test that credentials are read from environment variables."""
        username, password = auth_utils.get_credentials()
        self.assertEqual(username, "testuser")
        self.assertEqual(password, "testpassword")

    @patch.dict(os.environ, {}, clear=True)
    def test_get_credentials_generated(self):
        """Test that credentials are generated if environment variables are missing."""
        username, password = auth_utils.get_credentials()
        self.assertTrue(len(username) > 0)
        self.assertTrue(len(password) >= 12) # Assuming generated password is secure/long enough
        self.assertNotEqual(password, "default") # Should not be a static default

if __name__ == "__main__":
    unittest.main()
