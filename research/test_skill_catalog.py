"""Keep the small set of written agent-guidance files navigable and readable."""

import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GUIDANCE = (
    ROOT / "README.md",
    ROOT / "skills/continuous-improvement/SKILL.md",
    ROOT / "skills/continuous-improvement/references/agent-operations.md",
    ROOT / "skills/continuous-improvement/references/context-management.md",
    ROOT / "skills/continuous-improvement/references/skill-evaluation.md",
    ROOT / "skills/continuous-improvement/references/repository-execution.md",
    ROOT / "reports/archive/README-research-history-2026-12-03.md",
)
HIDDEN_CONTROLS = {
    "\u200b", "\u200c", "\u200d", "\u200e", "\u200f",
    "\u202a", "\u202b", "\u202c", "\u202d", "\u202e",
    "\u2060", "\u2066", "\u2067", "\u2068", "\u2069", "\ufeff",
}


def local_links(path: Path, content: str):
    for match in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", content):
        target = match.group(1).split("#", 1)[0].split("?", 1)[0].strip()
        if target and not target.startswith(("https://", "http://", "mailto:", "/")):
            yield (path.parent / target).resolve()


class GuidanceFileTests(unittest.TestCase):
    def test_strategic_guidance_files_exist_and_local_links_resolve(self):
        for path in GUIDANCE:
            self.assertTrue(path.is_file(), f"Missing guidance file: {path}")
            content = path.read_text(encoding="utf-8")
            for target in local_links(path, content):
                self.assertTrue(target.is_file(), f"Broken guidance link: {path} -> {target}")

    def test_guidance_has_no_hidden_or_bidirectional_controls(self):
        for path in GUIDANCE:
            content = path.read_text(encoding="utf-8")
            hidden = sorted({char for char in content if char in HIDDEN_CONTROLS})
            self.assertFalse(
                hidden,
                f"Hidden/bidirectional control characters in {path}: "
                + ", ".join(f"U+{ord(char):04X}" for char in hidden),
            )


if __name__ == "__main__":
    unittest.main()
