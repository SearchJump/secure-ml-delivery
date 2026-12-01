import unittest
from dataclasses import replace

from release_gate import ReleaseCandidate, may_promote


class ReleaseGateTests(unittest.TestCase):
    def setUp(self):
        self.record = ReleaseCandidate("model-package/4", "sha256:" + "a" * 64,
                                       "sha256:" + "b" * 64, "inference-blue")

    def test_exact_approved_candidate(self):
        self.assertTrue(may_promote(self.record, self.record, "Approved"))

    def test_pending_or_rejected_package(self):
        for status in ("PendingManualApproval", "Rejected", ""):
            with self.subTest(status=status):
                self.assertFalse(may_promote(self.record, self.record, status))

    def test_different_artifact_image_package_or_endpoint(self):
        for field, value in {
            "artifact_digest": "sha256:" + "c" * 64,
            "image_digest": "sha256:" + "d" * 64,
            "package_version": "model-package/5",
            "endpoint": "another-endpoint",
        }.items():
            with self.subTest(field=field):
                request = replace(self.record, **{field: value})
                self.assertFalse(may_promote(request, self.record, "Approved"))

    def test_mutable_image_tag_or_missing_digest(self):
        for field, value in {"artifact_digest": "", "image_digest": "latest"}.items():
            with self.subTest(field=field):
                invalid = replace(self.record, **{field: value})
                self.assertFalse(may_promote(invalid, invalid, "Approved"))


if __name__ == "__main__":
    unittest.main()
