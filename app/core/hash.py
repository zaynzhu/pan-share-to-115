from __future__ import annotations

import hashlib
from typing import Iterable, Tuple


def sha1_and_head_sha1(chunks: Iterable[bytes], head_size: int = 256 * 1024) -> Tuple[str, str]:
    sha1 = hashlib.sha1()
    head_sha1 = hashlib.sha1()
    remaining = head_size
    for chunk in chunks:
        if not chunk:
            continue
        sha1.update(chunk)
        if remaining > 0:
            head_part = chunk[:remaining]
            head_sha1.update(head_part)
            remaining -= len(head_part)
    return sha1.hexdigest(), head_sha1.hexdigest()
