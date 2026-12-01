import json
import unittest
from pathlib import Path

ROOT = Path(__file__).parent / "identity"


class BuildIdentityTests(unittest.TestCase):
    def test_subject_is_one_branch_of_one_repository(self):
        policy = json.loads((ROOT / "build-trust.json").read_text())
        rule, = policy["Statement"]
        self.assertEqual(rule["Condition"], {"StringEquals": {
            "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
            "token.actions.githubusercontent.com:sub": "repo:SearchJump/secure-ml-delivery:ref:refs/heads/main"
        }})
        self.assertEqual(rule["Action"], "sts:AssumeRoleWithWebIdentity")

    def test_build_permissions_cannot_invoke_hosted_endpoint(self):
        policy = json.loads((ROOT / "build-permissions.json").read_text())
        allow, deny = policy["Statement"]
        self.assertEqual(allow["Effect"], "Allow")
        self.assertEqual(allow["Action"], "s3:GetObject")
        self.assertEqual(deny["Effect"], "Deny")
        self.assertIn("sagemaker:InvokeEndpoint", deny["Action"])
        self.assertEqual(deny["Resource"], "*")
