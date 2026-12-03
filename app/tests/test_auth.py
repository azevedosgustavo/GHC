import json
import os
import sys
import tempfile
import unittest
from unittest import mock

from harness import auth
from harness.dpapi import protect_data, unprotect_data
from harness.storage import Store


class AuthStorageTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = temporary.name
        self.db_path = os.path.join(self.directory, "ghc.sqlite3")
        self.legacy_path = os.path.join(self.directory, "token.json")
        self.missing_chats = os.path.join(self.directory, "missing-chats.json")
        patches = (
            mock.patch.object(auth, "_open_token_store", self.open_store),
            mock.patch.object(auth, "TOKEN_FILE", self.legacy_path),
            mock.patch.dict(os.environ, {"GITHUB_TOKEN": "", "GH_TOKEN": ""}),
        )
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def open_store(self):
        return Store(self.db_path, self.missing_chats)

    @mock.patch.object(auth, "protect_data", side_effect=lambda data: b"protected:" + data)
    @mock.patch.object(auth, "unprotect_data", side_effect=lambda blob: blob[len(b"protected:"):])
    def test_token_is_saved_as_blob_and_loaded(self, _unprotect, _protect):
        auth.save_token("test-token")
        store = self.open_store()
        self.addCleanup(store.close)
        self.assertEqual(store.github_token_blob(), b"protected:test-token")
        self.assertEqual(auth.load_github_token(), "test-token")
        self.assertFalse(os.path.exists(self.legacy_path))

    @mock.patch.object(auth, "protect_data", side_effect=lambda data: b"protected:" + data)
    @mock.patch.object(auth, "unprotect_data", side_effect=lambda blob: blob[len(b"protected:"):])
    def test_legacy_token_is_migrated_and_removed(self, _unprotect, _protect):
        with open(self.legacy_path, "w", encoding="utf-8") as f:
            json.dump({"github_token": "legacy-token"}, f)
        self.assertEqual(auth.load_github_token(), "legacy-token")
        self.assertFalse(os.path.exists(self.legacy_path))
        store = self.open_store()
        self.addCleanup(store.close)
        self.assertEqual(store.github_token_blob(), b"protected:legacy-token")

    @unittest.skipUnless(sys.platform == "win32", "DPAPI do Windows")
    def test_windows_dpapi_round_trip(self):
        secret = b"token-de-teste"
        protected = protect_data(secret)
        self.assertNotEqual(protected, secret)
        self.assertEqual(unprotect_data(protected), secret)


if __name__ == "__main__":
    unittest.main()
