import os
from pathlib import Path
import subprocess
import tempfile
import unittest


HOOK = Path(__file__).resolve().parents[2] / ".githooks" / "leakcheck"
PRIMARY = "owner@users.noreply.github.com"
HISTORY = "123+owner@users.noreply.github.com"
OTHER = "456+other@users.noreply.github.com"


class LeakcheckIdentityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "repo"
        self.root.mkdir()
        self.denylist = Path(self.temp.name) / "denylist"
        self.denylist.touch()
        self.env = {
            **os.environ,
            "DOTFILES_DENYLIST": str(self.denylist),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_AUTHOR_NAME": "Owner",
            "GIT_AUTHOR_EMAIL": PRIMARY,
            "GIT_COMMITTER_NAME": "Owner",
            "GIT_COMMITTER_EMAIL": PRIMARY,
        }
        self.git("init", "--quiet")
        (self.root / ".git-public-identity").write_text(
            "[user]\n"
            "\tname = Owner\n"
            f"\temail = {PRIMARY}\n"
            f"\thistoryEmail = {HISTORY}\n"
        )
        self.git("add", ".git-public-identity")
        self.git("commit", "--quiet", "-m", "Initial")

    def git(self, *args, env=None):
        return subprocess.run(
            ["git", *args], cwd=self.root, env=env or self.env, check=True,
            capture_output=True, text=True,
        )

    def check_hook(self, mode, env=None):
        return subprocess.run(
            [str(HOOK), mode], cwd=self.root, env=env or self.env,
            capture_output=True, text=True,
        )

    def commit_with_email(self, author, committer=PRIMARY):
        env = {**self.env, "GIT_AUTHOR_EMAIL": author, "GIT_COMMITTER_EMAIL": committer}
        self.git("commit", "--quiet", "--allow-empty", "-m", "History", env=env)

    def test_explicit_alternate_email_is_allowed_in_history(self):
        self.commit_with_email(HISTORY, HISTORY)
        result = self.check_hook("--all")
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)

    def test_unlisted_noreply_identity_is_blocked_in_history(self):
        self.commit_with_email(OTHER)
        result = self.check_hook("--all")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("[identity]", result.stdout)

    def test_unlisted_committer_is_blocked_in_history(self):
        self.commit_with_email(PRIMARY, OTHER)
        result = self.check_hook("--all")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("[identity]", result.stdout)

    def test_alternate_email_is_not_allowed_for_new_commits(self):
        result = self.check_hook("--staged", {**self.env, "GIT_AUTHOR_EMAIL": HISTORY})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("commit author would be", result.stderr)

    def test_primary_identity_is_allowed_for_new_commits(self):
        result = self.check_hook("--staged")
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)

    def test_alternate_committer_email_is_not_allowed_for_new_commits(self):
        result = self.check_hook("--staged", {**self.env, "GIT_COMMITTER_EMAIL": HISTORY})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("commit committer would be", result.stderr)

    def test_missing_optional_alternate_does_not_allow_it(self):
        self.git("config", "-f", ".git-public-identity", "--unset", "user.historyEmail")
        self.commit_with_email(HISTORY)
        result = self.check_hook("--all")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("[identity]", result.stdout)


if __name__ == "__main__":
    unittest.main()
