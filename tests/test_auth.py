import json
import os
import unittest
from unittest.mock import patch

from src.auth import User, authenticate, has_permission, hash_password, load_users, verify_password


class AuthenticationTests(unittest.TestCase):
    def test_password_hash_is_salted_and_verifies(self):
        encoded = hash_password("correct horse battery staple")
        self.assertTrue(verify_password("correct horse battery staple", encoded))
        self.assertFalse(verify_password("wrong password", encoded))
        self.assertNotEqual(encoded, hash_password("correct horse battery staple"))

    def test_authenticate_returns_user_only_for_valid_credentials(self):
        user = User("alice", "analyst", hash_password("password-123"))
        self.assertEqual(authenticate("alice", "password-123", {"alice": user}), user)
        self.assertIsNone(authenticate("alice", "wrong", {"alice": user}))

    def test_permissions_are_role_specific(self):
        self.assertTrue(has_permission("analyst", "view_reports"))
        self.assertFalse(has_permission("analyst", "edit_annotations"))
        self.assertFalse(has_permission("analyst", "collect_reviews"))
        self.assertTrue(has_permission("annotator", "edit_annotations"))
        self.assertFalse(has_permission("annotator", "manage_models"))
        self.assertTrue(has_permission("research_admin", "manage_models"))

    def test_users_json_is_validated_and_loaded(self):
        encoded = hash_password("password-123")
        payload = json.dumps({"users": [{"username": "alice", "role": "analyst", "password_hash": encoded}]})
        with patch.dict(os.environ, {"CVA_USERS_JSON": payload}, clear=True):
            users = load_users()
        self.assertEqual(users["alice"].role, "analyst")


if __name__ == "__main__":
    unittest.main()
