"""Write release_manifest.json, which the updater (kcauto/cui/updater.py) needs. Standard library only.

python make_manifest.py version          print the version in kcauto/version.py
python make_manifest.py write VERSION    hash the files to ship; run it right before archiving
"""

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = "release_manifest.json"
# Replaced as a whole by the updater (kcauto_custom is the Linux link into bin/)
SKIPPED = {"bin", "kcauto_cui", "kcauto_cui.exe", "kcauto_custom", MANIFEST}


def read_version(root: Path) -> str:
    text = (root / "kcauto" / "version.py").read_text(encoding="utf-8")
    match = re.search(r'^__version__ = "([^"]+)"', text, re.MULTILINE)
    if match is None:
        raise SystemExit("Error: no __version__ in kcauto/version.py")
    return match.group(1)


def collect(root: Path) -> dict[str, str]:
    files = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if rel.parts[0] in SKIPPED or "__pycache__" in rel.parts or not path.is_file():
            continue
        files[rel.as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return files


def main(argv: list[str]) -> None:
    if argv == ["version"]:
        print(read_version(ROOT))
    elif len(argv) == 2 and argv[0] == "write":
        files = collect(ROOT)
        data = {"version": argv[1], "files": files}
        (ROOT / MANIFEST).write_text(json.dumps(data, indent=2), encoding="utf-8")
        print(f"{MANIFEST}: version {argv[1]}, {len(files)} files")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
