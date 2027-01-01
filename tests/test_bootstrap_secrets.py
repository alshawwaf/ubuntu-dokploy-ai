"""Run with: python3 -m unittest discover -s tests"""
import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "automation"))
import bootstrap_secrets as bs

KEY = "DEVHUB_MCP_TOKEN"


def read(path):
    return bs.read_env_file(path)


class DevHubKeyTest(unittest.TestCase):
    """The Dev Hub accepts an API key only when it starts with devhub_."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.store = os.path.join(self.dir.name, "secrets.env")
        self.answers = os.path.join(self.dir.name, "answers.env")
        self._saved = os.environ.pop(KEY, None)
        self.addCleanup(lambda: self._saved is not None and os.environ.__setitem__(KEY, self._saved))

    def resolve(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            resolved = bs.resolve("example.com", self.answers, self.store)[0]
        return resolved, err.getvalue()

    def write(self, path, text):
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)

    def test_a_new_key_has_the_start_the_hub_requires(self):
        resolved, _ = self.resolve()
        self.assertTrue(resolved[KEY].startswith("devhub_"))
        self.assertGreaterEqual(len(resolved[KEY]), len("devhub_") + 40)
        self.assertEqual(read(self.store)[KEY], resolved[KEY])

    def test_a_good_stored_key_is_kept(self):
        first, _ = self.resolve()
        second, _ = self.resolve()
        self.assertEqual(first[KEY], second[KEY])

    def test_a_stored_key_of_the_old_form_is_replaced(self):
        self.write(self.store, f"{KEY}=abcDEF123-old-form-without-the-start\nPOSTGRES_PASSWORD=keepme\n")
        resolved, _ = self.resolve()
        self.assertTrue(resolved[KEY].startswith("devhub_"))
        self.assertEqual(read(self.store)[KEY], resolved[KEY])
        self.assertEqual(resolved["POSTGRES_PASSWORD"], "keepme")

    def test_your_own_value_is_used_as_given_with_a_warning(self):
        self.write(self.answers, f"{KEY}=my-own-value\n")
        resolved, err = self.resolve()
        self.assertEqual(resolved[KEY], "my-own-value")
        self.assertIn("does not start with devhub_", err)

    def test_your_own_value_with_the_start_gives_no_warning(self):
        self.write(self.answers, f"{KEY}=devhub_my-own-value\n")
        resolved, err = self.resolve()
        self.assertEqual(resolved[KEY], "devhub_my-own-value")
        self.assertEqual(err, "")

    def test_other_tokens_keep_their_form(self):
        resolved, _ = self.resolve()
        self.assertFalse(resolved["PILOT_MCP_TOKEN"].startswith("devhub_"))


if __name__ == "__main__":
    unittest.main()
