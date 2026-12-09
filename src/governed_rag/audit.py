"""Hash-chained audit log.

Each entry commits to the previous entry's hash, so removing or editing a
record breaks every later hash and verify() reports where. JSONL, standard
library only, so it runs in an air-gapped deployment.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class ChainBroken(Exception):
    """Raised when the log's hash chain does not verify."""


GENESIS = "0" * 64


def _digest(prev: str, payload: dict[str, Any]) -> str:
    body = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(prev.encode() + body).hexdigest()


@dataclass
class AuditLog:
    path: Path

    def __post_init__(self) -> None:
        self.path = Path(self.path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.touch()

    def _tail(self) -> str:
        last = GENESIS
        with self.path.open() as fh:
            for line in fh:
                line = line.strip()
                if line:
                    last = json.loads(line)["hash"]
        return last

    def append(self, event: str, **fields: Any) -> dict[str, Any]:
        payload = {
            "event": event,
            "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            **fields,
        }
        prev = self._tail()
        record = {"prev": prev, **payload}
        record["hash"] = _digest(prev, payload)
        with self.path.open("a") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")
        return record

    def verify(self) -> int:
        """Return the number of entries, raising ChainBroken on any mismatch."""
        prev = GENESIS
        count = 0
        with self.path.open() as fh:
            for lineno, line in enumerate(fh, start=1):
                line = line.strip()
                if not line:
                    continue
                record = json.loads(line)
                claimed = record.pop("hash")
                if record.get("prev") != prev:
                    raise ChainBroken(f"entry {lineno}: prev hash mismatch")
                payload = {k: v for k, v in record.items() if k != "prev"}
                if _digest(prev, payload) != claimed:
                    raise ChainBroken(f"entry {lineno}: content altered")
                prev = claimed
                count += 1
        return count
