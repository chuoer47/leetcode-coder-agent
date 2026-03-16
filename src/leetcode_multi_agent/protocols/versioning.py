from __future__ import annotations

PROTOCOL_SCHEMA_VERSION = "v1"


def coerce_schema_version(response: dict) -> str:
    value = response.get("schema_version", PROTOCOL_SCHEMA_VERSION)
    return str(value).strip() or PROTOCOL_SCHEMA_VERSION
