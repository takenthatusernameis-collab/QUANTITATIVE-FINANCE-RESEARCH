from pathlib import Path
import unittest


class H8ControlBridgeTests(unittest.TestCase):
    def test_closed_h8_boc_route_is_not_dispatchable(self):
        bridge = Path(".github/workflows/chatgpt-control-pr-dispatch.yml").read_text(encoding="utf-8")
        command = "/qfr-preflight-h8-credit-boc-fx-source"
        workflow = "h8-credit-boc-fx-source-preflight.yml"
        self.assertNotIn("github.event.comment.body == '" + command + "'", bridge)
        self.assertNotIn(command + ")", bridge)
        self.assertNotIn('workflow_id="' + workflow + '"', bridge)
        self.assertNotIn('if [ "$workflow_id" = "' + workflow + '" ]', bridge)
        self.assertFalse((Path(".github/workflows") / workflow).exists())
        readme = Path("README.md").read_text(encoding="utf-8")
        self.assertNotIn("| `" + command + "` |", readme)
        self.assertIn("H.8 / Bank of Canada FX source screen closed", readme)


if __name__ == "__main__":
    unittest.main()
