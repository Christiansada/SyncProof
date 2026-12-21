"""Find duplicate exports without parsing or modifying their contents."""

from collections import defaultdict
from hashlib import sha256
from pathlib import Path

CHUNK_SIZE = 64 * 1024


def _digest(path):
    digest = sha256()
    with Path(path).open("rb") as source:
        while chunk := source.read(CHUNK_SIZE):
            digest.update(chunk)
    return digest.digest()


def _same_bytes(first, second):
    with Path(first).open("rb") as left, Path(second).open("rb") as right:
        while True:
            chunk = left.read(CHUNK_SIZE)
            if chunk != right.read(CHUNK_SIZE):
                return False
            if not chunk:
                return True


def group_copies(paths):
    """Return groups of byte-identical paths in lexical order.

    Read each distinct path, propagating input errors even for unique sizes.
    Paths must stay unchanged during the scan. CSV values are not interpreted.
    """
    originals = {str(path): path for path in paths}
    candidates = defaultdict(list)
    for name in sorted(originals):
        path = originals[name]
        key = (Path(path).stat().st_size, _digest(path))
        groups = candidates[key]
        for group in groups:
            if _same_bytes(group[0], path):
                group.append(path)
                break
        else:
            groups.append([path])

    copies = [
        group for groups in candidates.values() for group in groups if len(group) > 1
    ]
    return sorted(copies, key=lambda group: str(group[0]))
