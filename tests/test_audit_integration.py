import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from holaudit.audit import compare_refs
from holaudit.model import FindingStatus


class AuditIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        if os.environ.get("HOLAUDIT_CONTAINER_TESTS") != "1":
            self.skipTest("Git integration tests must run through scripts/test-in-docker.sh")

    def test_detects_same_line_with_weakened_blame_support(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            run(repo, "git", "init", "-b", "main")
            run(repo, "git", "config", "user.name", "Alice")
            run(repo, "git", "config", "user.email", "alice@example.test")
            (repo / "auth.txt").write_text("allow_admin(user)\n", encoding="utf-8")
            run(repo, "git", "add", "auth.txt")
            run(repo, "git", "commit", "-m", "security fix", "-m", "Reviewed-By: Bob")
            old_ref = run(repo, "git", "rev-parse", "HEAD").stdout.strip()

            run(repo, "git", "switch", "--orphan", "rewritten")
            (repo / "auth.txt").write_text("allow_admin(user)\n", encoding="utf-8")
            run(repo, "git", "config", "user.name", "Maintainer")
            run(repo, "git", "config", "user.email", "maintainer@example.test")
            run(repo, "git", "add", "auth.txt")
            run(repo, "git", "commit", "-m", "squashed rewrite")
            new_ref = run(repo, "git", "rev-parse", "HEAD").stdout.strip()

            findings = compare_refs(old_ref, new_ref, repo=repo, paths=["auth.txt"])

        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].status, FindingStatus.POSSIBLE_LAUNDERING)
        self.assertIn("origin", findings[0].defect.labels())
        self.assertIn("author", findings[0].defect.labels())
        self.assertIn("review", findings[0].defect.labels())


def run(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=cwd, check=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


if __name__ == "__main__":
    unittest.main()
