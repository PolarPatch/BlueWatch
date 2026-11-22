"""HTTPS certificates (tls.py)."""

import os
import ssl
import tempfile
import unittest
from pathlib import Path
from unittest import mock


class TlsTest(unittest.TestCase):
    def test_self_signed_loads(self):
        from bluewatch import tls
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            with mock.patch.multiple(tls, TLS_DIR=d, SELF_CERT=d / "s.crt", SELF_KEY=d / "s.key"):
                cert, key = tls.make_self_signed(days=3)
                ssl.create_default_context(ssl.Purpose.CLIENT_AUTH).load_cert_chain(cert, key)
                info = tls.describe("self-signed")
                self.assertIn("127.0.0.1", info["names"])
                self.assertEqual(oct(os.stat(key).st_mode & 0o777), "0o600")

    def test_own_rejects_mismatch(self):
        from bluewatch import tls
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            with mock.patch.multiple(tls, TLS_DIR=d, SELF_CERT=d / "s.crt", SELF_KEY=d / "s.key",
                                     OWN_CERT=d / "o.crt", OWN_KEY=d / "o.key"):
                tls.make_self_signed(days=3)
                cert = (d / "s.crt").read_text()
                key1 = (d / "s.key").read_text()
                tls.make_self_signed(days=3)            # new key: no longer matches cert
                with self.assertRaises(ValueError):
                    tls.save_own(cert, (d / "s.key").read_text())
                tls.save_own(cert, key1)
                self.assertTrue((d / "o.crt").exists())


if __name__ == "__main__":
    unittest.main()
