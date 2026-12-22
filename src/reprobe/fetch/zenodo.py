"""Zenodo fetcher. Resolves a Zenodo record (or a 10.5281/zenodo.<id> DOI) via
the public REST API, downloads its files, and verifies md5 checksums. The pin is
the version DOI — exactly what the Available badge should attest."""

from __future__ import annotations

import re
from pathlib import Path

from ..models import FetchResult, Pin
from .base import (
    FetchError,
    checksum_verdict,
    download,
    download_all,
    get,
    maybe_unzip,
    new_checksum_stats,
    safe_join,
)

_ID_RE = re.compile(r"(?:zenodo\.org/records?/|10\.5281/zenodo\.)(\d+)", re.I)


class ZenodoFetcher:
    name = "zenodo"

    def can_handle(self, ref: str) -> bool:
        return bool(_ID_RE.search(ref))

    def fetch(self, ref: str, dest: Path) -> FetchResult:
        m = _ID_RE.search(ref)
        if not m:
            raise FetchError("not a Zenodo reference")
        rec_id = m.group(1)
        dest.mkdir(parents=True, exist_ok=True)
        try:
            api = get(f"https://zenodo.org/api/records/{rec_id}", timeout=60)
            api.raise_for_status()
            meta = api.json()
        except Exception as e:
            raise FetchError(f"Zenodo API error: {e}")

        doi = str(meta.get("doi") or f"10.5281/zenodo.{rec_id}")
        files = meta.get("files", []) or []
        warnings = []
        pin = Pin(kind="version_doi", value=doi)
        if not files:
            access = str((meta.get("metadata") or {}).get("access_right") or "")
            warnings.append(f"Zenodo record {rec_id} offers no files to download"
                            + (f" (access: {access})" if access and access != "open" else "")
                            + "; nothing was fetched")
            pin = Pin(kind="none", value=f"zenodo.org/records/{rec_id}")
        elif not doi.lower().startswith("10.5281/zenodo."):
            warnings.append(f"the record's DOI {doi} was not minted by Zenodo: it may name the "
                            f"publication, not these files (zenodo.org/records/{rec_id})")
        stats = new_checksum_stats()
        jobs = []
        for f in files:
            url = (f.get("links") or {}).get("self") or (f.get("links") or {}).get("download")
            key = f.get("key") or f.get("filename") or "file"
            md5 = f.get("checksum")
            if not url:
                warnings.append(f"no download link for {key}")
                continue
            jobs.append((key, url, safe_join(dest, key), {"expected_md5": md5}))
        download_all(download, jobs, stats, warnings)
        verified = checksum_verdict(stats, warnings) if files else False

        # auto-unzip a single archive for convenience — through the shared helper,
        # so a Zenodo zip gets the same bomb/member caps as every other deposit
        maybe_unzip(dest, warnings)

        return FetchResult(
            input=ref, resolved_type="zenodo", src_dir=str(dest),
            pin=pin,
            fetch_layer="zenodo-api", checksum_verified=verified,
            warnings=warnings,
            metadata={"record_id": rec_id, "title": meta.get("metadata", {}).get("title"),
                      "license": (meta.get("metadata", {}).get("license") or {}),
                      "checksums": stats,
                      # when the record was deposited (`publication_date` is free text the
                      # uploader sets); the install phase's artifact date
                      "artifact_date": str(meta.get("created") or "")[:10] or None,
                      "artifact_date_source": "Zenodo record creation date"},
        )

