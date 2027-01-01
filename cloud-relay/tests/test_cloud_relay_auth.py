#!/usr/bin/env python3
"""Offline unit tests for cloud-relay auth module (runs both with and without fastapi/jwt installed)."""

from datetime import timedelta
from pathlib import Path
import sys
import unittest

RELAY_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RELAY_DIR))

try:
    from fastapi import HTTPException
    from fastapi.security import HTTPAuthorizationCredentials
    from app import auth
    HAS_RUNTIME_DEPS = True
except ImportError:
    HAS_RUNTIME_DEPS = False


class TestCloudRelayAuth(unittest.TestCase):
    def test_auth_source_security_invariants(self) -> None:
        src = (RELAY_DIR / "app" / "auth.py").read_text(encoding="utf-8")
        for marker in (
            "hmac.compare_digest",
            "HTTPBearer",
            "jwt.decode",
            "HTTP_401_UNAUTHORIZED",
            "secrets.token_hex(32)",
        ):
            self.assertIn(marker, src, f"cloud-relay/app/auth.py must keep security guard: {marker}")

    @unittest.skipUnless(HAS_RUNTIME_DEPS, "fastapi/pyjwt not installed in this Python runtime")
    def test_create_and_verify_jwt_token(self) -> None:
        token = auth.create_access_token({"sub": "administrador"}, timedelta(minutes=5))
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        self.assertEqual(auth.get_current_user(creds), "administrador")

    @unittest.skipUnless(HAS_RUNTIME_DEPS, "fastapi/pyjwt not installed in this Python runtime")
    def test_missing_or_invalid_token_raises_401(self) -> None:
        with self.assertRaises(HTTPException) as ctx_missing:
            auth.get_current_user(None)
        self.assertEqual(ctx_missing.exception.status_code, 401)

        bad_creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="not-a-valid-jwt")
        with self.assertRaises(HTTPException) as ctx_bad:
            auth.get_current_user(bad_creds)
        self.assertEqual(ctx_bad.exception.status_code, 401)

    @unittest.skipUnless(HAS_RUNTIME_DEPS, "fastapi/pyjwt not installed in this Python runtime")
    def test_verify_admin_credentials_constant_time(self) -> None:
        self.assertTrue(auth.verify_admin_credentials(auth.ADMIN_USER, auth.ADMIN_PASSWORD_HASH))
        self.assertFalse(auth.verify_admin_credentials(auth.ADMIN_USER, "0" * 64))
        self.assertFalse(auth.verify_admin_credentials("wrong-user", auth.ADMIN_PASSWORD_HASH))


if __name__ == "__main__":
    unittest.main()
