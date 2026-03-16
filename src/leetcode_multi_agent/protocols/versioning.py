from __future__ import annotations

from .errors import ProtocolVersionError

PROTOCOL_SCHEMA_VERSION = "v1"
SUPPORTED_PROTOCOL_SCHEMA_VERSIONS = {PROTOCOL_SCHEMA_VERSION}


def coerce_schema_version(response: dict) -> str:
    value = response.get("schema_version", PROTOCOL_SCHEMA_VERSION)
    version = str(value).strip() or PROTOCOL_SCHEMA_VERSION
    if version not in SUPPORTED_PROTOCOL_SCHEMA_VERSIONS:
        raise ProtocolVersionError(
            f"Unsupported schema_version: {version!r}, "
            f"expected one of {sorted(SUPPORTED_PROTOCOL_SCHEMA_VERSIONS)!r}"
        )
    return version


def with_schema_version(payload: dict) -> dict:
    merged = dict(payload)
    merged["schema_version"] = PROTOCOL_SCHEMA_VERSION
    return merged
