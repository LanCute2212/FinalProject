import json
import os
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

from src.auth import PERMISSIONS, ROLES, LoginGuard, LoginSessions, User, authenticate, authentication_enabled, has_permission, hash_password, load_users, verify_password


class AuthenticationTests(unittest.TestCase):
    def test_password_hash_is_salted_and_verifies(self):
        encoded = hash_password("correct horse battery staple")
        self.assertTrue(verify_password("correct horse battery staple", encoded))
        self.assertFalse(verify_password("wrong password", encoded))
        self.assertNotEqual(encoded, hash_password("correct horse battery staple"))

    def test_authenticate_returns_user_only_for_valid_credentials(self):
        user = User("alice", "user", hash_password("password-123"))
        self.assertEqual(authenticate("alice", "password-123", {"alice": user}), user)
        self.assertIsNone(authenticate("alice", "wrong", {"alice": user}))

    def test_unknown_username_costs_the_same_password_check(self):
        with patch("src.auth.hashlib.pbkdf2_hmac", return_value=b"x" * 32) as derive:
            self.assertIsNone(authenticate("nobody", "password-123", {}))
        self.assertEqual(derive.call_count, 1)
        self.assertEqual(derive.call_args.args[3], 240_000)

    def test_repeated_wrong_passwords_pause_only_that_username(self):
        now = [0.0]
        guard = LoginGuard(attempts=3, lock_seconds=100, clock=lambda: now[0], max_names=2)
        for _ in range(3):
            self.assertEqual(guard.start("Alice"), 0)
        now[0] = 40
        self.assertEqual(guard.start(" alice "), 60)
        self.assertEqual(guard.start("bob"), 0)
        now[0] = 100
        self.assertEqual(guard.start("alice"), 0)
        guard.succeeded("alice")
        for _ in range(3):
            self.assertEqual(guard.start("alice"), 0)
        self.assertGreater(guard.start("alice"), 0)
        for name in ("c", "d", "e"):
            guard.start(name)
        self.assertLessEqual(len(guard._seen), 2)

    def test_sign_ins_are_independent_and_end_when_they_should(self):
        now = [0.0]
        alice, bob = User("alice", "user", "h1"), User("bob", "user", "h2")
        users = {"alice": alice, "bob": bob}
        sessions = LoginSessions(idle_seconds=100, clock=lambda: now[0], max_sessions=3)
        first, second, other = sessions.start(alice), sessions.start(alice), sessions.start(bob)
        self.assertEqual(len({first, second, other}), 3)
        self.assertEqual([sessions.user(token, users) for token in (first, second, other)], [alice, alice, bob])
        sessions.end(first)
        self.assertIsNone(sessions.user(first, users))
        self.assertEqual(sessions.user(second, users), alice)
        now[0] = 90
        sessions.user(second, users)
        now[0] = 150
        self.assertEqual(sessions.user(second, users), alice)  # used 60 s ago
        self.assertIsNone(sessions.user(other, users))  # idle for 150 s
        promoted = User("alice", "admin", "h1")
        self.assertEqual(sessions.user(second, {"alice": promoted}), promoted)
        self.assertIsNone(sessions.user(second, {"alice": User("alice", "user", "new password")}))
        self.assertIsNone(sessions.user(sessions.start(bob), {"alice": alice}))
        for guess in (None, "", "alice", 5):
            self.assertIsNone(sessions.user(guess, users))
        kept = [sessions.start(alice) for _ in range(4)]
        self.assertIsNone(sessions.user(kept[0], users))
        self.assertEqual(sessions.user(kept[3], users), alice)

    def test_reload_restores_the_sign_in_until_it_is_ended(self):
        from streamlit.testing.v1 import AppTest
        import app as website

        encoded = hash_password("password-123", iterations=1000)
        users = json.dumps([{"username": "alice", "role": "user", "password_hash": encoded}])
        script = "import app\nimport streamlit as st\n" \
                 "app.render_identity_sidebar() if app.current_user() else app.render_login()"
        sessions = LoginSessions()
        with patch.dict(os.environ, {"CVA_USERS_JSON": users}, clear=False), \
                patch.object(website, "login_sessions", sessions), \
                patch.object(website.st.context.__class__, "cookies", {}):
            token = sessions.start(load_users()["alice"])
            website.st.context.__class__.cookies[website.LOGIN_COOKIE] = token
            reloaded = AppTest.from_string(script, default_timeout=20).run()
            self.assertFalse(reloaded.exception)
            self.assertIn("alice", reloaded.caption[0].value)
            reloaded.button(key="logout").click().run()
            self.assertEqual(len(reloaded.text_input), 2)
            # The browser still sends the old cookie, but it opens nothing any more.
            again = AppTest.from_string(script, default_timeout=20).run()
            self.assertEqual(len(again.text_input), 2)

    def test_permissions_are_role_specific(self):
        self.assertEqual(ROLES, {"user", "admin"})
        for permission in ("view_reports", "export_reports", "collect_reviews", "edit_followups"):
            self.assertTrue(has_permission("user", permission), permission)
        for permission in ("admin_tools", "edit_annotations", "manage_models", "manage_collection_files"):
            self.assertFalse(has_permission("user", permission), permission)
        for permission in PERMISSIONS:
            self.assertTrue(has_permission("admin", permission), permission)

    def test_each_role_sees_exactly_its_own_menu(self):
        from streamlit.testing.v1 import AppTest
        import app as website

        encoded = hash_password("password-123", iterations=1000)
        users = json.dumps([{"username": role, "role": role, "password_hash": encoded} for role in ("user", "admin")])
        pages = ["Tổng quan", "Sản phẩm", "Đánh giá cần chú ý", "Tất cả đánh giá", "Thêm đánh giá"]
        with patch.dict(os.environ, {"CVA_USERS_JSON": users, "CVA_AUTH_ENABLED": "1"}, clear=False), \
                patch.object(website, "load_data", side_effect=RuntimeError("no database in this test")):
            for role, tools in (("user", None), ("admin", list(website.ADMIN_PAGE_PERMISSIONS))):
                with self.subTest(role=role):
                    app = AppTest.from_string("import app\napp.main()", default_timeout=20)
                    app.session_state["login_token"] = website.login_sessions.start(load_users()[role])
                    # A user cannot reach the tools by forcing the switch either.
                    app.session_state["admin_mode"] = True
                    app.run()
                    self.assertFalse(app.exception)
                    self.assertEqual(app.radio(key="seller_page").options, pages)
                    found = [box.options for box in app.selectbox if box.key == "admin_page"]
                    self.assertEqual(found, [tools] if tools else [])

    def test_users_json_is_validated_and_loaded(self):
        encoded = hash_password("password-123")
        payload = json.dumps({"users": [{"username": "alice", "role": "user", "password_hash": encoded}]})
        with patch.dict(os.environ, {"CVA_USERS_JSON": payload}, clear=True):
            users = load_users()
        self.assertEqual(users["alice"].role, "user")

    def test_changing_a_password_keeps_the_other_accounts(self):
        from scripts.set_password import set_password

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "users.json"
            path.write_text(json.dumps({"users": [
                {"username": name, "role": "user", "password_hash": hash_password("old-password")} for name in ("alice", "bob")
            ]}), encoding="utf-8")
            with patch.dict(os.environ, {"CVA_USERS_JSON": "", "CVA_USERS_FILE": str(path)}, clear=False):
                set_password(path, "alice", "new-password")
                self.assertIsNone(authenticate("alice", "old-password"))
                self.assertIsNotNone(authenticate("alice", "new-password"))
                self.assertIsNotNone(authenticate("bob", "old-password"))
                before = path.read_bytes()
                for name, password in (("carol", "new-password"), ("alice", "short")):
                    with self.assertRaises(ValueError):
                        set_password(path, name, password)
                self.assertEqual(path.read_bytes(), before)

    def test_only_an_explicit_off_value_disables_login(self):
        encoded = hash_password("password-123")
        users = json.dumps([{"username": "alice", "role": "user", "password_hash": encoded}])
        for value in ("1", "true", "ON", "enabled", "bật", "bat", "ture"):
            for payload in (users, ""):
                with self.subTest(value=value), patch.dict(
                        os.environ, {"CVA_USERS_JSON": payload, "CVA_AUTH_ENABLED": value}, clear=True):
                    self.assertTrue(authentication_enabled())
        for value in ("0", "false", " No ", "OFF"):
            with self.subTest(value=value), patch.dict(
                    os.environ, {"CVA_USERS_JSON": users, "CVA_AUTH_ENABLED": value}, clear=True):
                self.assertFalse(authentication_enabled())
        with patch.dict(os.environ, {"CVA_USERS_JSON": users}, clear=True):
            self.assertTrue(authentication_enabled())
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(authentication_enabled())

    def test_login_screen_hides_config_details_pauses_guessing_and_starts_clean(self):
        from streamlit.testing.v1 import AppTest
        import src.auth

        encoded = hash_password("password-123", iterations=1000)
        users = json.dumps([{"username": "alice", "role": "user", "password_hash": encoded}])
        script = "import app\nimport streamlit as st\n" \
                 "app.render_identity_sidebar() if app.current_user() else app.render_login()"

        def attempt(app, password):
            app.text_input[0].input("alice")
            app.text_input[1].input(password)
            return app.button[0].click().run()

        with patch.object(src.auth, "PBKDF2_ITERATIONS", 1000), patch.dict(os.environ, {"CVA_USERS_JSON": users}, clear=False):
            import app as website
            with patch.object(website, "login_guard", LoginGuard(attempts=2, lock_seconds=100)):
                app = AppTest.from_string(script, default_timeout=20).run()
                app.session_state["risk_review_search"] = "của người trước"
                attempt(app, "password-123")
                self.assertFalse(app.exception)
                self.assertIn("alice", app.caption[0].value)
                token = app.session_state["login_token"]
                self.assertNotIn("risk_review_search", app.session_state)
                app.session_state["all_reviews_drafts"] = {"x": 1}
                app.button(key="logout").click().run()
                self.assertFalse(app.exception)
                self.assertNotIn("all_reviews_drafts", app.session_state)
                self.assertNotIn("login_token", app.session_state)
                self.assertIsNone(website.login_sessions.user(token, load_users()))
                for _ in range(2):
                    attempt(app, "wrong-password")
                    self.assertIn("không đúng", app.error[0].value)
                attempt(app, "password-123")
                self.assertIn("thử lại sau", app.error[0].value)
                self.assertNotIn("login_token", app.session_state)
        with patch.dict(os.environ, {"CVA_USERS_JSON": "", "CVA_USERS_FILE": "E:/private/users.json"}, clear=False):
            app = AppTest.from_string(script, default_timeout=20).run()
            self.assertEqual(len(app.error), 1)
            self.assertNotIn("private", app.error[0].value)

    def test_site_listens_on_this_computer_only_by_default(self):
        config = tomllib.loads((Path(__file__).parents[1] / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
        self.assertIn(config["server"]["address"], ("localhost", "127.0.0.1"))


if __name__ == "__main__":
    unittest.main()
