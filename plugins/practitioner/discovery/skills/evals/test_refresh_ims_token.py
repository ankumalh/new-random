import importlib.util
import io
import json
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().with_name("refresh_ims_token.py")


def load_module():
    spec = importlib.util.spec_from_file_location("refresh_ims_token", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeResponse:
    def __init__(self, payload: dict):
        self._payload = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._payload

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class RefreshImsTokenTests(unittest.TestCase):
    def setUp(self):
        self.module = load_module()
        self._env_backup = {
            key: __import__("os").environ.get(key)
            for key in ("IMS_CLIENT_ID", "IMS_CLIENT_SECRET", "IMS_SCOPES", "IMS_TOKEN_URL")
        }
        self.os = __import__("os")

    def tearDown(self):
        for key, value in self._env_backup.items():
            if value is None:
                self.os.environ.pop(key, None)
            else:
                self.os.environ[key] = value

    def _set_creds(self):
        self.os.environ["IMS_CLIENT_ID"] = "client-123"
        self.os.environ["IMS_CLIENT_SECRET"] = "secret-456"

    def test_mint_token_returns_access_token_and_expiry(self):
        self._set_creds()
        captured = {}

        def fake_urlopen(request, timeout=None):
            captured["url"] = request.full_url
            captured["body"] = request.data.decode("utf-8")
            captured["timeout"] = timeout
            return FakeResponse({"access_token": "tok-abc", "expires_in": 86400, "token_type": "bearer"})

        original = self.module.urllib.request.urlopen
        self.module.urllib.request.urlopen = fake_urlopen
        try:
            record = self.module.mint_token()
        finally:
            self.module.urllib.request.urlopen = original

        self.assertEqual(record["access_token"], "tok-abc")
        self.assertEqual(record["expires_in"], 86400)
        self.assertIn("grant_type=client_credentials", captured["body"])
        self.assertIn("client_id=client-123", captured["body"])
        self.assertEqual(captured["url"], self.module.DEFAULT_TOKEN_URL)

    def test_mint_token_missing_credentials_raises(self):
        self.os.environ.pop("IMS_CLIENT_ID", None)
        self.os.environ.pop("IMS_CLIENT_SECRET", None)
        with self.assertRaises(self.module.TokenError) as ctx:
            self.module.mint_token()
        self.assertIn("IMS_CLIENT_ID", str(ctx.exception))
        self.assertIn("IMS_CLIENT_SECRET", str(ctx.exception))

    def test_mint_token_missing_access_token_raises(self):
        self._set_creds()

        def fake_urlopen(request, timeout=None):
            return FakeResponse({"error": "invalid_scope", "error_description": "bad scope"})

        original = self.module.urllib.request.urlopen
        self.module.urllib.request.urlopen = fake_urlopen
        try:
            with self.assertRaises(self.module.TokenError):
                self.module.mint_token()
        finally:
            self.module.urllib.request.urlopen = original

    def test_resolve_scopes_defaults_and_override(self):
        self.os.environ.pop("IMS_SCOPES", None)
        self.assertEqual(self.module.resolve_scopes(), " ".join(self.module.DEFAULT_SCOPES))

        self.os.environ["IMS_SCOPES"] = "openid, AdobeID  aem.folders"
        self.assertEqual(self.module.resolve_scopes(), "openid AdobeID aem.folders")

    def test_main_stdout_token_prints_only_token(self):
        self._set_creds()

        def fake_urlopen(request, timeout=None):
            return FakeResponse({"access_token": "tok-xyz", "expires_in": 100})

        original = self.module.urllib.request.urlopen
        self.module.urllib.request.urlopen = fake_urlopen
        buffer = io.StringIO()
        from contextlib import redirect_stdout

        try:
            with redirect_stdout(buffer):
                code = self.module.main(["--stdout-token"])
        finally:
            self.module.urllib.request.urlopen = original

        self.assertEqual(code, 0)
        self.assertEqual(buffer.getvalue().strip(), "tok-xyz")


if __name__ == "__main__":
    unittest.main()
