import unittest
from dataclasses import replace
from unittest.mock import Mock

from release_gate import ReleaseCandidate
from release_workflow import VerifiedManifest, promote, rollback


class ReleaseWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.candidate = ReleaseCandidate("package/7", "sha256:" + "a" * 64, "sha256:" + "b" * 64, "demo")
        self.manifest = VerifiedManifest(self.candidate, "config-7")
        self.client = Mock(spec=["describe_model_package", "describe_endpoint", "update_endpoint"])
        self.client.describe_model_package.return_value = {"ModelPackageArn": "package/7", "ModelApprovalStatus": "Approved"}
        self.client.describe_endpoint.return_value = {"EndpointStatus": "InService", "EndpointConfigName": "config-6"}

    def test_rejected_and_drifted_packages_cannot_start_deployment(self):
        for status, candidate in [("PendingManualApproval", self.candidate),
                                  ("Approved", replace(self.candidate, endpoint="other"))]:
            with self.subTest(status=status):
                self.client.describe_model_package.return_value["ModelApprovalStatus"] = status
                with self.assertRaises(PermissionError):
                    promote(self.client, candidate, self.manifest)
                self.client.update_endpoint.assert_not_called()

    def test_rollback_preserves_intervening_changes_and_can_be_retried(self):
        change = promote(self.client, self.candidate, self.manifest)
        self.client.update_endpoint.assert_called_once_with(EndpointName="demo", EndpointConfigName="config-7")
        self.client.update_endpoint.reset_mock()
        current = self.client.describe_endpoint.return_value
        current["EndpointConfigName"] = "config-8"
        with self.assertRaises(RuntimeError):
            rollback(self.client, change)
        self.client.update_endpoint.assert_not_called()
        current["EndpointConfigName"] = "config-7"
        rollback(self.client, change)
        current["EndpointConfigName"] = "config-6"
        rollback(self.client, change)
        self.client.update_endpoint.assert_called_once_with(EndpointName="demo", EndpointConfigName="config-6")
