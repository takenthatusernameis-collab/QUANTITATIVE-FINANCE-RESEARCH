from pathlib import Path
import unittest


class H8ControlBridgeTests(unittest.TestCase):
    def test_exact_owner_command_maps_to_h8_source_workflow(self):
        bridge = Path(".github/workflows/chatgpt-control-pr-dispatch.yml").read_text(encoding="utf-8")
        command = "/qfr-preflight-h8-credit-boc-fx-source"
        workflow = "h8-credit-boc-fx-source-preflight.yml"
        self.assertIn("github.event.comment.body == '" + command + "'", bridge)
        self.assertIn(command + ")", bridge)
        self.assertIn('workflow_id="' + workflow + '"', bridge)

    def test_h8_dispatch_is_source_sha_idempotent_and_passes_all_provenance(self):
        bridge = Path(".github/workflows/chatgpt-control-pr-dispatch.yml").read_text(encoding="utf-8")
        self.assertIn('if [ "$workflow_id" = "h8-credit-boc-fx-source-preflight.yml" ]', bridge)
        self.assertIn("contains($source_sha)", bridge)
        marker = 'elif [ "$workflow_id" = "h8-credit-boc-fx-source-preflight.yml" ]; then'
        self.assertIn(marker, bridge)
        block = bridge.split(marker, 1)[1].split("\n          elif ", 1)[0]
        for field in ("source_comment_id", "source_control_pr", "source_actor", "source_sha"):
            self.assertIn(field, block)

    def test_exact_sha_workflow_is_dispatch_only_and_metadata_persistence_is_guarded(self):
        workflow = Path(".github/workflows/h8-credit-boc-fx-source-preflight.yml").read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch:", workflow)
        self.assertIn("ref: ${{ inputs.source_sha }}", workflow)
        self.assertIn('test "$CHECKED_OUT_SHA" = "$SOURCE_SHA"', workflow)
        self.assertIn("if: always() && needs.preflight.outputs.execution_status == 'COMPLETED'", workflow)
        self.assertIn('if [ "$CURRENT_MAIN" != "$SOURCE_SHA" ]', workflow)
        self.assertIn("retention-days: 30", workflow)
        self.assertNotIn("preflight-output/raw", workflow.split("DEST=", 1)[-1])


if __name__ == "__main__":
    unittest.main()
