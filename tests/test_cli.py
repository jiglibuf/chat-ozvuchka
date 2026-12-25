"""Тесты CLI-обёрток (только stdlib — идут в CI без тяжёлых зависимостей)."""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(*args):
    return subprocess.run([sys.executable, *map(str, args)], cwd=ROOT,
                          capture_output=True, text=True)


class TestSayCli(unittest.TestCase):
    def test_list(self):
        r = run("say.py", "-l")
        self.assertEqual(r.returncode, 0, r.stderr)
        for voice in ("aidar", "baya", "kseniya", "eugene", "xenia"):
            self.assertIn(voice, r.stdout)

    def test_bad_voice(self):
        r = run("say.py", "привет", "nosuchvoice")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("неизвестный голос", r.stderr + r.stdout)

    def test_no_args_shows_help(self):
        r = run("say.py")
        self.assertEqual(r.returncode, 2)


class TestWc3Cli(unittest.TestCase):
    def test_help(self):
        r = run("wc3.py", "--help")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Warcraft", r.stdout)

    def test_no_args_shows_help(self):
        r = run("wc3.py")
        self.assertEqual(r.returncode, 1)

    def test_file_without_voice_errors(self):
        r = run("wc3.py", "-f", "in.wav")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("голос", r.stderr + r.stdout)


if __name__ == "__main__":
    unittest.main()
