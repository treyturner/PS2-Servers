import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class AttributionWorkflowTests(unittest.TestCase):
    def push_step(self):
        bash = shutil.which("bash")
        if bash is None:
            self.skipTest("attribution workflow requires a POSIX shell")
        workflow = (ROOT / ".github" / "workflows" / "attribution-policy.yml").read_text(
            encoding="utf-8")
        step = workflow.split("      - name: Check pushed commit attribution\n", 1)[1]
        return bash, textwrap.dedent(step.split("        run: |\n", 1)[1])

    def test_tag_with_no_new_commits_does_not_fail_validation(self):
        bash, script = self.push_step()
        tag = f"attribution-empty-range-{os.getpid()}"
        try:
            subprocess.run(
                ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com",
                 "tag", "-a", tag, "-m", "attribution test", "HEAD"],
                cwd=ROOT, check=True, capture_output=True, text=True)
            after = subprocess.check_output(
                ["git", "rev-parse", tag], cwd=ROOT, text=True).strip()
            before = subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
            result = subprocess.run(
                [bash, "-c", script], cwd=ROOT,
                env=dict(os.environ, BEFORE=before, AFTER=after, DEFAULT_BRANCH="main"),
                capture_output=True, text=True, timeout=30)
        finally:
            subprocess.run(
                ["git", "tag", "-d", tag], cwd=ROOT,
                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("No new commit messages", result.stdout + result.stderr)

    def test_push_fetches_missing_previous_tip(self):
        bash, script = self.push_step()

        def git(cwd, *args):
            return subprocess.check_output(
                ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com",
                 "-c", "commit.gpgsign=false", *args], cwd=cwd, text=True,
                stderr=subprocess.PIPE).strip()

        with tempfile.TemporaryDirectory() as temp:
            origin = Path(temp, "origin")
            checkout = Path(temp, "checkout")
            git(temp, "init", "-q", "-b", "main", str(origin))
            git(origin, "commit", "--allow-empty", "-qm", "Common base")
            git(origin, "switch", "-qc", "previous")
            git(origin, "commit", "--allow-empty", "-qm", "Previous branch tip")
            before = git(origin, "rev-parse", "HEAD")
            git(origin, "switch", "-qc", "current", "main")
            git(origin, "commit", "--allow-empty", "-qm", "Rebased branch tip")
            after = git(origin, "rev-parse", "HEAD")

            git(temp, "init", "-q", str(checkout))
            git(checkout, "remote", "add", "origin", str(origin))
            git(checkout, "fetch", "--no-tags", "origin", after)
            with self.assertRaises(subprocess.CalledProcessError):
                git(checkout, "cat-file", "-e", before)
            validator = Path(".github/scripts/check_ai_attribution.py")
            (checkout / validator).parent.mkdir(parents=True)
            shutil.copy(ROOT / validator, checkout / validator)
            result = subprocess.run(
                [bash, "-e", "-c", 'python() { "$TEST_PYTHON" "$@"; }\n' + script],
                cwd=checkout,
                env=dict(os.environ, BEFORE=before, AFTER=after, DEFAULT_BRANCH="main",
                         TEST_PYTHON=sys.executable),
                capture_output=True, text=True, timeout=30)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("No prohibited AI attribution found in 1 artifact(s).", result.stdout)


if __name__ == "__main__":
    unittest.main()
