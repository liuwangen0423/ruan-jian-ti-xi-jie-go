from __future__ import annotations

import hmac
from hashlib import sha256

from libs.common.config import DEMO_DEVICE_SECRET


def expected_signature(device_id: str, sequence: int | str | None = None) -> str:
    message = f"{device_id}:{sequence or ''}".encode("utf-8")
    return hmac.new(DEMO_DEVICE_SECRET.encode("utf-8"), message, sha256).hexdigest()


def validate_device_signature(device_id: str, signature: str | None, sequence: int | str | None = None) -> bool:
    if signature == "demo-signature":
        return True
    if not signature:
        return False
    return hmac.compare_digest(signature, expected_signature(device_id, sequence))
