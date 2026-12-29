#!/usr/bin/env python3
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SERVICE = ROOT / "home/dot_config/systemd/user/emacs.service.tmpl"
CONFIG = ROOT / "home/.chezmoi.toml.tmpl"
CHEZMOI = os.environ.get("CHEZMOI") or shutil.which("chezmoi")


@unittest.skipUnless(CHEZMOI, "chezmoi is required for template tests")
class EmacsServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.env = {**os.environ, "HOME": self.temp.name,
                    "XDG_CONFIG_HOME": self.temp.name + "/config",
                    "XDG_CACHE_HOME": self.temp.name + "/cache"}

    def render(self, path, *args):
        return subprocess.run(
            [CHEZMOI, "--config", "/dev/null", "--config-format", "toml",
             "execute-template", *args, "--file", str(path)],
            text=True, capture_output=True, env=self.env, check=False,
        )

    def test_existing_config_defaults_to_snap(self):
        result = self.render(SERVICE)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ExecStart=/snap/bin/emacs --fg-daemon", result.stdout)
        self.assertNotIn("ExecStart=/usr/bin/emacs", result.stdout)

    def test_explicit_builds(self):
        for build, path in (("snap", "/snap/bin/emacs"),
                            ("debian", "/usr/bin/emacs")):
            with self.subTest(build=build):
                result = self.render(SERVICE, "--override-data",
                                     '{"emacs_build":"' + build + '"}')
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(f"ExecStart={path} --fg-daemon", result.stdout)
                self.assertEqual(result.stdout.count("ExecStart="), 1)

    def test_unknown_build_is_rejected(self):
        result = self.render(SERVICE, "--override-data",
                             '{"emacs_build":"unknown"}')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unsupported emacs_build", result.stderr)

    def test_new_server_choice(self):
        result = self.render(
            CONFIG, "--init", "--promptChoice", "profile=server",
            "--promptChoice", "emacs_build=debian",
            "--promptBool", "tmux_autoattach=false",
            "--promptString", "git_name=Example",
            "--promptString", "git_email=example@example.invalid",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('profile = "server"', result.stdout)
        self.assertIn('emacs_build = "debian"', result.stdout)

    def test_non_server_does_not_prompt_for_build(self):
        result = self.render(
            CONFIG, "--init", "--promptChoice", "profile=general",
            "--promptBool", "tmux_autoattach=false",
            "--promptString", "git_name=Example",
            "--promptString", "git_email=example@example.invalid",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('profile = "general"', result.stdout)


if __name__ == "__main__":
    unittest.main()
