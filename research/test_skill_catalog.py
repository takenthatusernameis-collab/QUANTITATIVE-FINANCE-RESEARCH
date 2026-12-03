"""Structural, routing-metadata and reference-integrity checks for local agent skills."""

import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILLS_ROOT = ROOT / "skills"
KNOWN_STATUSES = {
    "OBSERVED",
    "PROVISIONAL",
    "VERIFIED",
    "REVIEW_REQUIRED",
    "DEPRECATED",
}
HIDDEN_OR_BIDI = {
    "\u200b",
    "\u200c",
    "\u200d",
    "\u200e",
    "\u200f",
    "\u202a",
    "\u202b",
    "\u202c",
    "\u202d",
    "\u202e",
    "\u2060",
    "\u2066",
    "\u2067",
    "\u2068",
    "\u2069",
    "\ufeff",
}


def parse_frontmatter(text: str) -> dict[str, str]:
    """Parse only the simple scalar metadata fields used by SKILL.md."""
    if not text.startswith("---\n"):
        raise ValueError("missing YAML frontmatter")
    closing = text.find("\n---\n", 4)
    if closing < 0:
        raise ValueError("unterminated YAML frontmatter")
    metadata: dict[str, str] = {}
    for line in text[4:closing].splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        if key.strip() in {"name", "description"}:
            metadata[key.strip()] = value.strip().strip('"').strip("'")
    return metadata


def markdown_local_targets(path: Path, text: str):
    for match in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", text):
        target = match.group(1).strip()
        if not target or target.startswith(("https://", "http://", "mailto:", "#")):
            continue
        target = target.split("#", 1)[0].split("?", 1)[0]
        if target:
            yield path.parent / target


class SkillCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill_files = sorted(SKILLS_ROOT.glob("*/SKILL.md"))
        cls.bundle_files = sorted(
            path for path in SKILLS_ROOT.rglob("*")
            if path.is_file() and path.suffix.lower() in {".md", ".json", ".py", ".sh"}
        )

    def test_skill_catalog_has_unique_names_and_discriminative_metadata(self):
        self.assertTrue(self.skill_files, "At least one repository-local skill must be discoverable.")
        names = []
        for path in self.skill_files:
            metadata = parse_frontmatter(path.read_text(encoding="utf-8"))
            self.assertTrue(metadata.get("name"), f"{path} has no name.")
            self.assertTrue(metadata.get("description"), f"{path} has no description.")
            self.assertLessEqual(len(metadata["description"]), 1024, f"{path} description is too long.")
            self.assertRegex(metadata["name"], r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
            names.append(metadata["name"])
            text = path.read_text(encoding="utf-8")
            status = re.search(r"(?m)^\*\*Status:\*\*\s+([A-Z_]+)", text)
            self.assertIsNotNone(status, f"{path} has no explicit maturity status.")
            self.assertIn(status.group(1), KNOWN_STATUSES, f"{path} uses an unknown status.")
        self.assertEqual(len(names), len(set(names)), "Skill names must be unique.")

    def test_local_skill_references_resolve_and_stay_shallow(self):
        for path in self.bundle_files:
            if path.suffix.lower() != ".md":
                continue
            text = path.read_text(encoding="utf-8")
            for target in markdown_local_targets(path, text):
                resolved = target.resolve()
                self.assertTrue(resolved.is_file(), f"Broken skill reference: {path} -> {target}")
                try:
                    skill_root = (SKILLS_ROOT / path.parts[len(SKILLS_ROOT.parts)]).resolve()
                    relative = resolved.relative_to(skill_root)
                except ValueError:
                    # Root-relative links to task files, reports and workflow artifacts are valid.
                    continue
                self.assertLessEqual(
                    len(relative.parts),
                    2,
                    f"Prefer one-level references; found nested resource {path} -> {target}",
                )

    def test_progressive_disclosure_and_archive_local_links_resolve(self):
        documents = (
            ROOT / "README.md",
            ROOT / "reports" / "archive" / "README-research-history-2026-12-03.md",
            SKILLS_ROOT / "continuous-improvement" / "references" / "repository-execution.md",
            SKILLS_ROOT / "continuous-improvement" / "SKILL.md",
            SKILLS_ROOT / "continuous-improvement" / "references" / "context-management.md",
            SKILLS_ROOT / "continuous-improvement" / "references" / "skill-evaluation.md",
            SKILLS_ROOT / "continuous-improvement" / "references" / "agent-operations.md",
        )
        archive_text = (ROOT / "reports" / "archive" / "README-research-history-2026-12-03.md").read_text(encoding="utf-8")
        self.assertIn("ofr-ecb-usd-fx-source-preflight/46815313608/preflight.json", archive_text)
        self.assertIn("ofr-ecb-usd-fx-source-preflight/46815553738/preflight.json", archive_text)
        for document in documents:
            self.assertTrue(document.is_file(), f"Missing progressive-disclosure document: {document}")
            content = document.read_text(encoding="utf-8")
            for target in markdown_local_targets(document, content):
                self.assertTrue(
                    target.resolve().is_file(),
                    f"Broken local Markdown link: {document} -> {target}",
                )

    def test_skill_bundle_contains_no_hidden_or_bidirectional_controls(self):
        for path in self.bundle_files:
            text = path.read_text(encoding="utf-8")
            offenders = sorted({ch for ch in text if ch in HIDDEN_OR_BIDI})
            self.assertFalse(
                offenders,
                f"Hidden/bidirectional control characters in {path}: "
                + ", ".join(f"U+{ord(ch):04X}" for ch in offenders),
            )


if __name__ == "__main__":
    unittest.main()
