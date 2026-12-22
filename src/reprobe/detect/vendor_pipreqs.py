"""Refresh _pipreqs_mapping.py from pipreqs: ``python -m reprobe.detect.vendor_pipreqs``.

Copies the table verbatim, records its commit, and asks PyPI which of its
distributions do not exist. Run it once a year, then the test suite."""

from __future__ import annotations

import hashlib
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

_REPO = "bndr/pipreqs"
_TARGET = Path(__file__).with_name("_pipreqs_mapping.py")


def _exists(dist: str) -> bool:
    r = requests.get(f"https://pypi.org/simple/{dist}/", timeout=30, stream=True)
    r.close()
    if r.status_code not in (200, 404):
        raise SystemExit(f"PyPI answered HTTP {r.status_code} for {dist}; nothing was written")
    return r.status_code == 200


def main() -> None:
    head = requests.get(f"https://api.github.com/repos/{_REPO}/commits",
                        params={"path": "pipreqs/mapping", "per_page": 1}, timeout=30).json()[0]
    sha, date = head["sha"], head["commit"]["committer"]["date"][:10]
    r = requests.get(f"https://raw.githubusercontent.com/{_REPO}/{sha}/pipreqs/mapping", timeout=30)
    r.raise_for_status()
    text = r.text if r.text.endswith("\n") else r.text + "\n"
    if '"""' in text or "\\" in text:
        raise SystemExit("the table holds a quote or backslash this script does not expect")
    dists = sorted({ln.partition(":")[2].strip() for ln in text.splitlines() if ":" in ln})
    with ThreadPoolExecutor(8) as pool:
        missing = [d for d, ok in zip(dists, pool.map(_exists, dists), strict=True) if not ok]
    header = _TARGET.read_text(encoding="utf-8").split("MAPPING = ", 1)[0]
    header = re.sub(r"Commit: .*", f"Commit:  {sha} ({date})", header)
    header = re.sub(r"SHA-256 of the vendored text: \w+",
                    f"SHA-256 of the vendored text: {hashlib.sha256(text.encode()).hexdigest()}", header)
    names = "".join(f'    "{d}",\n' for d in missing)
    _TARGET.write_text(f'{header}MAPPING = """{text}"""\n\n'
                       "#: Distributions in the table that PyPI did not have when it was vendored. Anyone\n"
                       "#: can register such a name, so it is never asked for.\n"
                       f"NOT_ON_PYPI = frozenset({{\n{names}}})\n", encoding="utf-8", newline="\n")
    print(f"{len(dists)} distributions at {sha[:10]}, {len(missing)} not on PyPI")


if __name__ == "__main__":
    main()
