"""Git host fetcher (GitHub / GitLab / Bitbucket / Codeberg / any .git URL).

Clones and pins the exact commit SHA. Authors overwhelmingly paste browser URLs
(…/tree/<branch>, …/blob/…, …/releases/tag/…), so known-host URLs are normalized
to a clone URL + checkout ref before cloning. An optional ``...@<ref>`` suffix
also checks out a specific commit or tag (then re-pins to the resolved SHA)."""

from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import unquote, urlparse

from ..models import FetchResult, Pin
from .base import (
    _MAX_CLONE_BYTES,
    _MAX_LFS_TOTAL_BYTES,
    FetchError,
    _resolve_public,
    assert_safe_url,
    probe_status,
    run_git,
)

_HOSTS = ("github.com", "gitlab.com", "bitbucket.org", "codeberg.org")

#: git asks for a username when a repo is private AND when it does not exist —
#: hosts answer both alike rather than leak which repos exist. With
#: GIT_TERMINAL_PROMPT=0 that surfaces as this, and nothing else.
_NEEDS_CREDENTIALS_RE = re.compile(
    r"could not read (Username|Password)|terminal prompts disabled|"
    r"Authentication failed|Invalid username or (password|token)", re.I)


#: Pathspecs a commit may touch and still leave the code as it was (git glob magic).
_DOC_ONLY = tuple(f":(exclude,glob)**/{g}" for g in (
    "*.md", "*.rst", "*.pdf", "*.bib", "*.png", "*.jpg", "*.jpeg", "*.gif", "*.svg",
    "LICENSE*", "CITATION*", "docs/**", ".github/**"))


def artifact_date(dest: Path) -> str:
    """What the install phase calls the artifact's date (YYYY-MM-DD, or ""): the
    last commit that changed more than documentation. STRIP (benchmark row 4) has
    code from 2019 and a README edit from 2024; dated 2024 it got Keras 3, which
    has no np_utils."""
    out = run_git(["log", "-1", "--format=%cI", "HEAD", "--", ".", *_DOC_ONLY], cwd=dest).stdout.strip()
    return (out or run_git(["log", "-1", "--format=%cI", "HEAD"], cwd=dest).stdout.strip())[:10]


def _clone_failure(url: str, stderr: str) -> str:
    """Turn a credential-prompt clone failure into the finding a reviewer needs.

    ``could not read Username for 'https://github.com': terminal prompts
    disabled`` is git plumbing: it says our host has no credentials, when what a
    chair must record is that the repository the paper cites cannot be reached by
    the public. Confirm that unauthenticated rather than assert it — the report
    then carries an observed status code, not our inference."""
    err = " ".join(stderr.split())[:300]
    if not _NEEDS_CREDENTIALS_RE.search(err):
        return f"git clone failed: {err}"
    return (f"repository is not publicly accessible: {url} — private, deleted, renamed, or "
            f"never created ({_public_probe(url)}). A host answers the same way to all of "
            "them, so which one it is cannot be determined from the outside.")


def _public_probe(url: str) -> str:
    """What an unauthenticated GET sees. Best-effort: this runs on a path that has
    already failed, so it must never raise and never be the reason a report is
    lost. ``probe_status`` SSRF-checks every redirect hop of a submitter-supplied
    URL, so the status echoed here is never an internal service's."""
    probe = url[:-4] if url.endswith(".git") else url
    try:
        return f"unauthenticated GET returned HTTP {probe_status(probe, timeout=20)}"
    except Exception as e:                       # noqa: BLE001 - diagnosis only
        return f"unauthenticated check could not complete: {type(e).__name__}"


def _lfs_tracked_files(dest: Path) -> tuple[bool, list[str]]:
    """(query_succeeded, LFS-tracked paths) for the checked-out ref.

    This is the ONLY sound test for "does this repo use LFS". ``git lfs version``
    merely proves the git-lfs CLI is installed on the *host* — using it as the
    gate made every fetch on an LFS-equipped machine warn about unsmudged data
    even for repos with no LFS at all."""
    res = run_git(["lfs", "ls-files", "-n"], cwd=dest)
    if res.returncode != 0:
        return (False, [])
    return (True, [ln.strip() for ln in res.stdout.splitlines() if ln.strip()])


def _declares_lfs_filter(dest: Path) -> bool:
    """Whether any committed .gitattributes routes files through the lfs filter —
    used only when ``git lfs ls-files`` could not run, so "we don't know" is
    never silently reported as "there was nothing to fetch"."""
    for ga in list(dest.rglob(".gitattributes"))[:50]:
        try:
            if "filter=lfs" in ga.read_text(encoding="utf-8", errors="replace"):
                return True
        except OSError:
            continue
    return False


def _lfs_declared_bytes(dest: Path, files: list[str]) -> tuple[int, int, int]:
    """(total_bytes, sized_count, unsized_count) from the repo's LFS pointers.
    git-lfs bypasses download()'s streaming cap, so bound the payload using the
    committed pointer ``size`` fields — authoritative because git-lfs verifies
    each object's oid after download, so a lie-small size can't smuggle a larger
    object through. ``unsized`` is reported separately so a size-accounting
    failure is never mistaken for "no data"."""
    total = sized = unsized = 0
    for rel in files:
        try:
            head = (dest / rel).read_text(encoding="utf-8", errors="replace")[:2048]
        except OSError:
            unsized += 1
            continue
        m = re.search(r"(?m)^\s*size\s+(\d+)\s*$", head)
        if m:
            total += int(m.group(1))
            sized += 1
        else:
            unsized += 1
    return (total, sized, unsized)


def _pull_lfs(dest: Path, warnings: list[str], files: list[str]) -> None:
    """Opt-in, hardened git-lfs smudge on the trusted host.

    The committed ``.lfsconfig`` is UNTRUSTED, and git-lfs honors many endpoint-
    and exec-setting keys from it (``lfs.url``/``lfs.pushurl``,
    ``remote.<n>.lfsurl``, ``customtransfer``/``standalonetransferagent``, and on
    old git-lfs ``credential.helper``/``core.*``). Rather than denylist keys, we
    NEUTRALIZE the whole file and let git-lfs derive the endpoint from the
    already-validated origin clone URL — then cap the payload and pull via
    ``run_git`` (so GIT_ALLOW_PROTOCOL / GIT_CONFIG_NOSYSTEM / no-credential-prompt
    all hold). Residual: git-lfs still contacts the origin LFS server's batch API,
    whose object hrefs it trusts; only run --allow-lfs on repos whose git host you
    trust."""
    cfg = dest / ".lfsconfig"
    if cfg.is_file():
        try:
            cfg.rename(cfg.with_name(".lfsconfig.reprobe-disabled"))
            warnings.append("git-lfs: ignored the repo's committed .lfsconfig "
                            "(untrusted LFS endpoint/agent config)")
        except OSError:
            warnings.append("git-lfs NOT pulled: could not neutralize the repo .lfsconfig")
            return
    # Defense in depth: the endpoint git-lfs will use derives from the origin
    # clone URL; refuse an http(s) origin that resolves to a non-public host.
    origin = run_git(["config", "--get", "remote.origin.url"], cwd=dest).stdout.strip()
    if origin.lower().startswith(("http://", "https://")):
        try:
            assert_safe_url(origin)
        except FetchError:
            warnings.append(f"git-lfs NOT pulled: origin resolves to a non-public host ({origin})")
            return
    total, sized, unsized = _lfs_declared_bytes(dest, files)
    if sized == 0:
        # Never report a size-accounting failure as "there was no data".
        warnings.append(f"git-lfs NOT pulled: none of the {len(files)} tracked file(s) had a "
                        "readable pointer size, so the download could not be bounded")
        return
    if unsized:
        warnings.append(f"git-lfs: {unsized} tracked file(s) had no readable pointer size and are "
                        "not counted toward the size cap")
    if total > _MAX_LFS_TOTAL_BYTES:
        warnings.append(f"git-lfs NOT pulled: declared LFS payload {total} bytes exceeds the "
                        f"{_MAX_LFS_TOTAL_BYTES}-byte cap (fetch the data manually)")
        return
    pull = run_git(["lfs", "pull"], cwd=dest, timeout=1800, watch=dest, max_bytes=_MAX_CLONE_BYTES)
    if pull.returncode == 0:
        warnings.append(f"git-lfs: pulled {sized} file(s) (~{total} bytes; LFS objects are "
                        "content-addressed, so this data is reproducibly pinned by the commit)")
    else:
        warnings.append(f"git-lfs pull failed: {pull.stderr.strip()[:200]}")


def normalize_browser_url(ref: str, hosts: tuple[str, ...] = _HOSTS) -> tuple[str, str | None]:
    """Translate a pasted browser URL on a known host into (clone_url, want_ref).

    Strips query/fragment; translates /tree/<ref>, /blob/<ref>/…, /commit/<sha>,
    /releases/tag/<tag> (and GitLab's /-/ variants, so nested groups survive).
    Unknown hosts and non-http refs pass through verbatim."""
    if not ref.startswith(("http://", "https://")):
        return ref, None
    p = urlparse(ref)
    host = p.netloc.lower()
    if host not in hosts:
        return ref, None
    path = p.path.strip("/")
    base = f"{p.scheme}://{p.netloc}"
    if "/-/" in path:                                   # GitLab browser URLs
        repo, _, rest = path.partition("/-/")
        return f"{base}/{repo}", (_ref_candidates(rest.split("/"), gitlab=True) or [None])[-1]
    segs = [s for s in path.split("/") if s]
    if len(segs) < 2:
        return ref, None                                # not a repo path; let git report it
    want = (_ref_candidates(segs[2:]) or [None])[-1]
    if "gitlab" in host and want is None:
        return f"{base}/{path}", None                   # nested group, no /-/ marker
    return f"{base}/{'/'.join(segs[:2])}", want


def _reject_unsafe_clone_url(url: str) -> None:
    """Refuse a clone URL that could be read as a git option or a dangerous
    transport. `git clone` runs on the trusted host (outside any sandbox), so a
    ref like ``ext::sh -c '…' #x.git`` — accepted by can_handle because it ends
    in ``.git`` — would otherwise reach git's ext remote-helper and execute a
    command on the host. Only vetted network URL shapes are allowed through."""
    if url.startswith("-"):
        raise FetchError(f"refusing git ref that looks like an option: {url!r}")
    if "::" in url:
        raise FetchError(f"refusing git ref with a transport marker '::' (e.g. ext::/fd::): {url!r}")
    if not (url.lower().startswith(("http://", "https://", "git://", "ssh://")) or url.startswith("git@")):
        raise FetchError(
            f"refusing git ref {url!r}: only http(s)://, git://, ssh:// or git@host:path URLs are cloned")


def _untrusted_clone_config(url: str) -> list[str]:
    """``git -c`` options that hold an author-chosen clone to the public host
    ``check_untrusted_ref`` approved.

    git resolves and connects by itself, so the Python-side DNS pin does not
    reach it. Instead: refuse redirects (a public host could 302 git to an
    internal one), and hand libcurl the addresses we validated
    (``http.curloptResolve``, git >= 2.37; older git ignores the key and keeps
    only the redirect fence) so the name cannot rebind between check and clone."""
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise FetchError(f"refusing author-declared git source {url!r}: only http(s) is cloned")
    port = p.port or (443 if p.scheme == "https" else 80)
    infos = _resolve_public(p.hostname, port)         # raises on any internal address
    addrs = sorted({str(ai[4][0]) for ai in infos})
    pinned = ",".join(f"[{a}]" if ":" in a else a for a in addrs)
    return ["-c", "http.followRedirects=false",
            "-c", f"http.curloptResolve={p.hostname}:{port}:{pinned}"]


def _reject_unsafe_ref(want_ref: str) -> None:
    """A checkout ref must never look like an option (argument injection into
    ``git checkout``); legitimate branch/tag/commit refs never start with '-'."""
    if want_ref.startswith("-"):
        raise FetchError(f"refusing git checkout ref that looks like an option: {want_ref!r}")


_ARCHIVE_SUFFIX = re.compile(r"\.(?:zip|tar|tar\.gz|tar\.bz2|tgz)$", re.I)


def _ref_candidates(segs: list[str], gitlab: bool = False) -> list[str]:
    """The refs the path after ``owner/repo`` can mean, longest first. A branch name
    may hold a slash (``tree/release/v1``), and only the repository knows where the
    name ends and a file path begins."""
    kind, parts = (segs[0], [unquote(s) for s in segs[1:]]) if segs else ("", [])
    if kind == "releases" and len(parts) > 1 and parts[0] in ("tag", "download"):
        return [parts[1]]
    if kind == "archive" and parts:
        parts = parts[:-1] if gitlab and len(parts) > 1 else [*parts[:-1], _ARCHIVE_SUFFIX.sub("", parts[-1])]
    elif kind not in ("tree", "blob", "commit", "raw", "tags"):
        return []
    if len(parts) > 2 and parts[0] == "refs" and parts[1] in ("heads", "tags"):
        parts = parts[2:]
    if kind == "archive":
        return ["/".join(parts)]
    return ["/".join(parts[:n]) for n in range(min(len(parts), 12), 0, -1)]


def _browser_ref_candidates(ref: str) -> list[str]:
    path = urlparse(ref).path.strip("/")
    if "/-/" in path:
        return _ref_candidates(path.partition("/-/")[2].split("/"), gitlab=True)
    return _ref_candidates([s for s in path.split("/") if s][2:])


def names_one_file(ref: str) -> bool:
    """Whether a git-host URL is a download of one file (a release asset, a source
    archive, a raw file) and not a page of the repository. As a data source it is
    that file; cloning the repository fetched something else and reported success."""
    if not ref.startswith(("http://", "https://")):
        return False
    path = urlparse(ref).path
    return bool(re.search(r"/releases/download/[^/]+/[^/]+|/(?:-/)?archive/.+|/(?:-/)?raw/[^/]+/.+", path))


def _resolve_commit(dest: Path, candidates: list[str]) -> tuple[str, str] | None:
    """``(ref, commit)`` for the first candidate the clone knows. `git checkout
    <name>` is no substitute: with a folder of that name it restores the folder,
    exits 0 and leaves another commit checked out."""
    for ref in candidates:
        for name in (ref, f"refs/remotes/origin/{ref}"):
            r = run_git(["rev-parse", "--verify", "--quiet", "--end-of-options", f"{name}^{{commit}}"], cwd=dest)
            if r.returncode == 0 and r.stdout.strip():
                return ref, r.stdout.strip()
    return None


class GitHostFetcher:
    name = "git"

    def __init__(self, extra_hosts: tuple[str, ...] = ()):
        # chair-supplied institutional hosts (config/pins.yaml fetch.extra_git_hosts)
        self.hosts = _HOSTS + tuple(h.lower() for h in extra_hosts)

    def can_handle(self, ref: str) -> bool:
        r = ref.lower()
        if r.endswith(".git"):
            return True
        if "anonymous.4open.science" in r:
            return False
        return any(h in r for h in self.hosts) and r.startswith(("http://", "https://", "git@"))

    def fetch(self, ref: str, dest: Path, *, allow_lfs: bool = False,
              untrusted: bool = False) -> FetchResult:
        url, want_ref = ref, None
        m = re.match(r"^(.*?)(?:@([^@/]+))$", ref)
        # only treat trailing @ref as a pin when it's not part of an scp-like git@ URL
        if m and not ref.startswith("git@") and "/" not in (m.group(2) or ""):
            url, want_ref = m.group(1), m.group(2)
        page = url
        url, browser_ref = normalize_browser_url(url, self.hosts)
        candidates = [want_ref] if want_ref else _browser_ref_candidates(page) if browser_ref else []
        want_ref = want_ref or browser_ref

        # Validate BEFORE touching git: the ref is untrusted submitter input.
        _reject_unsafe_clone_url(url)
        if want_ref:
            _reject_unsafe_ref(want_ref)
        guard = _untrusted_clone_config(url) if untrusted else []

        dest.mkdir(parents=True, exist_ok=True)
        # `--` ends option parsing so a URL/dest can never be read as a flag.
        clone = run_git([*guard, "clone", "--quiet", "--", url, str(dest)],
                        watch=dest, max_bytes=_MAX_CLONE_BYTES)
        if clone.returncode != 0:
            raise FetchError(_clone_failure(url, clone.stderr))

        if want_ref:
            # Watched like the clone: the ref is the submitter's choice, and a tree
            # that points one compressible blob at many paths is small in the pack
            # and far larger once written out.
            found = _resolve_commit(dest, candidates)
            if found is None:
                raise FetchError(f"git checkout {want_ref} failed: the repository has no branch, tag or "
                                 f"commit of that name")
            want_ref, commit = found
            co = run_git(["checkout", "--quiet", "--detach", commit, "--"], cwd=dest,
                         watch=dest, max_bytes=_MAX_CLONE_BYTES)
            if co.returncode != 0:
                raise FetchError(f"git checkout {want_ref} failed: {co.stderr.strip()[:200]}")

        sha = run_git(["rev-parse", "HEAD"], cwd=dest).stdout.strip()
        when = artifact_date(dest)
        warnings = []
        # Ask whether THIS REPO tracks files in LFS. The old gate was
        # `git lfs version`, which only proves the CLI exists on the host, so
        # every fetch on an LFS-equipped machine claimed data was left unsmudged
        # — even for repos (the common case) with no LFS at all.
        lfs_ok, lfs_files = _lfs_tracked_files(dest)
        if lfs_files:
            if allow_lfs:
                _pull_lfs(dest, warnings, lfs_files)
            else:
                warnings.append(f"{len(lfs_files)} git-lfs-tracked file(s) were not fetched "
                                "(skip-smudge) — re-run with --allow-lfs to pull them")
        elif not lfs_ok and _declares_lfs_filter(dest):
            # couldn't ask git-lfs, but the repo does route files through it
            warnings.append("repo declares a git-lfs filter but `git lfs ls-files` failed "
                            "(git-lfs installed?); LFS data was NOT fetched")

        return FetchResult(
            input=ref, resolved_type="git", src_dir=str(dest),
            pin=Pin(kind="git_sha", value=sha),
            fetch_layer="git-clone", checksum_verified=False,
            warnings=warnings, metadata={"url": url, "ref": want_ref, "artifact_date": when or None,
                                         "artifact_date_source": "date of the last commit changing more than documentation"},
        )
