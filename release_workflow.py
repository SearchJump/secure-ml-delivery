"""Offline orchestration example. Tests supply the SageMaker interface.

The release service, not the request, supplies VerifiedManifest after verifying
artifact bytes and the endpoint configuration's immutable deployment inputs.
"""

from dataclasses import dataclass

from release_gate import ReleaseCandidate, may_promote


@dataclass(frozen=True)
class VerifiedManifest:
    candidate: ReleaseCandidate
    endpoint_config: str


@dataclass(frozen=True)
class Change:
    endpoint: str
    previous_config: str
    promoted_config: str


def promote(client, requested, manifest):
    # Describe the trusted manifest's package; never choose approval via caller-supplied metadata.
    package = client.describe_model_package(ModelPackageName=manifest.candidate.package_version)
    if package.get("ModelPackageArn") != manifest.candidate.package_version:
        raise PermissionError("Registry returned a different package")
    if not may_promote(requested, manifest.candidate, package.get("ModelApprovalStatus")):
        raise PermissionError("Candidate does not match the approved release")
    if not manifest.endpoint_config:
        raise ValueError("Expected an immutable endpoint configuration")
    current = client.describe_endpoint(EndpointName=requested.endpoint)
    if current["EndpointStatus"] != "InService":
        raise RuntimeError("Endpoint is not ready for a change")
    previous = current["EndpointConfigName"]
    if previous != manifest.endpoint_config:
        client.update_endpoint(EndpointName=requested.endpoint, EndpointConfigName=manifest.endpoint_config)
    return Change(requested.endpoint, previous, manifest.endpoint_config)


def rollback(client, change):
    # A coordinator must serialize deploy/rollback operations for this endpoint.
    current = client.describe_endpoint(EndpointName=change.endpoint)
    if current["EndpointStatus"] != "InService":
        raise RuntimeError("Endpoint is not ready for rollback")
    if current["EndpointConfigName"] == change.previous_config:
        return
    if current["EndpointConfigName"] != change.promoted_config:
        raise RuntimeError("Endpoint has a different release")
    client.update_endpoint(EndpointName=change.endpoint, EndpointConfigName=change.previous_config)
