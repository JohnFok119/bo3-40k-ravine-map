"""Guard local Treyarch tool sources against overwriting manual edits."""

import hashlib
import os
from pathlib import Path

DEFAULT = Path(os.getenv('ProgramFiles(x86)', 'C:/Program Files (x86)')) / 'Steam/steamapps/common/Call of Duty Black Ops III'


def verify_and_write(root, data, previous):
    for rel, content in data.items():
        target = root / rel
        if not target.resolve().is_relative_to(root.resolve()):
            raise ValueError(f'Path outside selected root: {target}')
        if target.exists():
            existing = target.read_bytes()
            if existing != content and hashlib.sha256(existing).hexdigest() != previous.get(rel.as_posix()):
                raise FileExistsError(f'Preserving existing edits to {target}')

    for rel, content in data.items():
        target = root / rel
        target.parent.mkdir(exist_ok=True, parents=True)
        if not target.exists() or target.read_bytes() != content:
            target.write_bytes(content)
