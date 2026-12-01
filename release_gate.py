"""Offline comparison of a release request with a trusted model approval record."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class ReleaseCandidate:
    package_version: str
    image_digest: str
    artifact_digest: str
    endpoint: str


def may_promote(requested: ReleaseCandidate, approved: ReleaseCandidate, status: str) -> bool:
    """The release service must fetch approved and status from its trusted registry."""
    digest_pattern = r"sha256:[0-9a-f]{64}"
    return bool(
        status == "Approved"
        and requested == approved
        and approved.package_version
        and approved.endpoint
        and re.fullmatch(digest_pattern, approved.image_digest)
        and re.fullmatch(digest_pattern, approved.artifact_digest)
    )
