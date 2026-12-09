"""Self-test for scripts/lint.py: the example passes, a bad draft fails for each reason."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "skills" / "marketing-loop"
LINT = ROOT / "scripts" / "lint.py"
EXAMPLE = ROOT / "examples" / "marketing"


def run(folder: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(LINT), str(folder)], capture_output=True, text=True)


class LintTest(unittest.TestCase):
    def test_example_is_clean(self) -> None:
        result = run(EXAMPLE)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("lint: clean", result.stdout)

    def test_bad_draft_and_shared_inbox_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in ("profile.json", "prospects.json"):
                shutil.copy(EXAMPLE / name, folder / name)
            prospects = json.loads((folder / "prospects.json").read_text())
            prospects["prospects"].append({"email": "customercare@examplesacco.co.ke", "name": "Jane Wanjiru"})
            (folder / "prospects.json").write_text(json.dumps(prospects))
            bad = "Hi Jane,\n\nI hope this email finds you well. Call 0712345678 or see https://other.example — [first name]. USD 5."
            drafts = {"drafts": [{"email": "customercare@examplesacco.co.ke", "angle": "x", "step": 0, "subject": "hello", "body": bad}], "posts": ["too short"]}
            (folder / "drafts.json").write_text(json.dumps(drafts))
            out = run(folder).stdout
        for expected in (
            "shared inbox", "needs 40-180", "link outside the profile website", "phone or account number",
            "placeholder", "finds you well", "em dash", "currency USD", "named greeting",
            "missing the opt-out line", "post has 2 words",
        ):
            self.assertIn(expected, out)


if __name__ == "__main__":
    unittest.main()
