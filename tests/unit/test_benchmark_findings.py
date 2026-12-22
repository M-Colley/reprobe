"""Defects the ACM-badged benchmark (benchmarks/acm-badged.csv) found in reprobe."""

import json
import zipfile

from reprobe.detect import detect
from reprobe.fetch import base

NB = json.dumps({"nbformat": 4, "nbformat_minor": 5,
                 "metadata": {"kernelspec": {"name": "python3", "language": "python"}},
                 "cells": [{"cell_type": "code", "metadata": {}, "execution_count": None,
                            "outputs": [], "source": ["print(1)"]}]})


def _tree(root, files):
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")


def _zip(path, members):
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as z:
        for name, text in members.items():
            z.writestr(name, text)


def test_a_deposit_that_is_one_archive_one_folder_down_is_extracted(tmp_path):
    """Zenodo's GitHub integration names the file `Owner/repo-tag.zip`."""
    _zip(tmp_path / "Owner" / "repo-v1.zip", {"repo-v1/main.py": "print(1)\n"})
    warnings: list[str] = []
    base.maybe_unzip(tmp_path, warnings)
    assert (tmp_path / "repo-v1" / "main.py").is_file() and not warnings


def test_one_release_in_two_formats_is_extracted_once(tmp_path):
    import tarfile
    _zip(tmp_path / "Tool-0.1.zip", {"Tool-0.1/main.py": "print(1)\n"})
    with tarfile.open(tmp_path / "Tool-0.1.tar.gz", "w:gz"):
        pass
    warnings: list[str] = []
    base.maybe_unzip(tmp_path, warnings)
    assert (tmp_path / "Tool-0.1" / "main.py").is_file()
    assert warnings and "Tool-0.1.zip was extracted" in warnings[0]


def test_two_different_archives_are_still_left_alone(tmp_path):
    _zip(tmp_path / "a" / "x.zip", {"x/main.py": ""})
    _zip(tmp_path / "b" / "y.zip", {"y/main.py": ""})
    base.maybe_unzip(tmp_path, [])
    assert not (tmp_path / "x").exists() and not (tmp_path / "y").exists()


def test_macos_zip_metadata_is_never_a_step(tmp_path):
    """zenodo.23205571 ran 26 `__MACOSX/.../._x.ipynb` resource forks as notebooks."""
    _tree(tmp_path, {"a.ipynb": NB, "__MACOSX/code/._a.ipynb": "\x00\x05\x16\x07",
                     "code/._b.ipynb": "\x00\x05\x16\x07"})
    res, _ = detect(tmp_path)
    assert [s.target for s in res.steps] == ["a.ipynb"]


def test_notebooks_under_docs_are_documentation_when_there_is_more(tmp_path):
    _tree(tmp_path, {"analysis.ipynb": NB, "code/docs/backend/api.ipynb": NB, "docs/tour.ipynb": NB})
    res, _ = detect(tmp_path)
    assert [s.target for s in res.steps] == ["analysis.ipynb"]
    assert any("under docs/" in n and "code/docs/backend/api.ipynb" in n for n in res.notes)
    res, _ = detect(_only_docs(tmp_path))
    assert [s.target for s in res.steps] == ["docs/tour.ipynb"]


def _only_docs(tmp_path):
    d = tmp_path / "only"
    _tree(d, {"docs/tour.ipynb": NB})
    return d


def test_nothing_run_is_not_explained_by_other_scripts(tmp_path):
    """14 artifacts were told their scripts were skipped because "other scripts
    were found to run the analysis" — when nothing ran at all."""
    _tree(tmp_path, {"tool/maian.py": "print(1)\n", "tool/blockchain.py": "print(1)\n"})
    res, _ = detect(tmp_path)
    assert not res.steps
    note = next(n for n in res.notes if "NOT run" in n)
    assert "no entry point could be identified" in note and "other scripts" not in note


def test_a_script_importing_its_own_package_from_an_ancestor_gets_that_folder(tmp_path):
    _tree(tmp_path, {"dcp-main/dcp/__init__.py": "", "dcp-main/dcp/utils.py": "",
                     "dcp-main/dcp/core/pipeline.py": "import os\nfrom dcp.utils import x\n",
                     "dcp-main/main.py": "import numpy\n"})
    from reprobe.detect.signatures import import_root
    root = tmp_path.resolve()
    assert import_root(root / "dcp-main/dcp/core/pipeline.py", root) == "dcp-main"
    # its own folder is already on sys.path; stdlib and PyPI names are not the artifact's
    assert import_root(root / "dcp-main/main.py", root) is None


def test_an_import_its_own_folder_satisfies_needs_no_path(tmp_path):
    _tree(tmp_path, {"s/run.py": "import helper\n", "s/helper.py": "", "helper.py": ""})
    from reprobe.detect.signatures import import_root
    assert import_root((tmp_path / "s/run.py").resolve(), tmp_path.resolve()) is None


def test_package_modules_are_named_when_nothing_runs(tmp_path):
    """JStap (ACSAC 2019): 26 Python files, all in packages, reported as "1 document"."""
    _tree(tmp_path, {"classification/__init__.py": "", "classification/learner.py": "print(1)\n",
                     "README.md": "x"})
    res, _ = detect(tmp_path)
    assert "python" in res.artifact_types and not res.steps
    assert any("modules of a package" in n and "classification/learner.py" in n for n in res.notes)


def test_keras_alone_brings_its_tensorflow_backend(tmp_path):
    from reprobe.detect.signatures import scan_py_packages
    (tmp_path / "a.py").write_text("import keras\nimport numpy\n", encoding="utf-8")
    assert "tensorflow" in scan_py_packages(tmp_path, [tmp_path / "a.py"])
    (tmp_path / "b.py").write_text("import keras\nimport torch\n", encoding="utf-8")
    assert "tensorflow" not in scan_py_packages(tmp_path, [tmp_path / "b.py"])


FAKE_PIP = """\
import os, sys
a = sys.argv[1:]
open(os.environ["LOG"], "a").write(" ".join(a) + "\\n")
if a[0] == "download":
    if "--help" in a:
        print("--uploaded-prior-to")
        sys.exit(0)
    names = [x for x in a[1:] if not x.startswith("-") and "://" not in x and x != os.environ["W"]]
    old = any("prior" in x for x in a)
    os.makedirs(os.environ["W"], exist_ok=True)
    for n in names:
        # "delta" has no wheel that old: under a version limit or the date
        if (n.startswith("delta") and ("<=" in n or old)) or (n.startswith("eps") and old) or n == "nowhere":
            sys.exit(1)
    # like opencv and numpy: the newest "cv" excludes the pinned "np", an older one does not
    if "cv" in names and "np==1" in names:
        open(os.path.join(os.environ["W"], "cv-old"), "w").close()
    sys.exit(0)
pkgs = [x for x in a[1:] if not x.startswith("-") and x != os.environ["W"]]
if "alpha" in pkgs and "beta" in pkgs:
    sys.exit(1)  # ResolutionImpossible
if "cv" in pkgs and "np==1" in pkgs and not os.path.exists(os.path.join(os.environ["W"], "cv-old")):
    sys.exit(1)
if "--dry-run" not in a:
    t = next(x.split("=", 1)[1] for x in a if x.startswith("--target="))
    os.makedirs(t, exist_ok=True)
    for p in pkgs:
        open(os.path.join(t, p), "w").close()
sys.exit(0)
"""


def _run_scanned(tmp_path, dists, versions=None, cutoff=None):
    import subprocess
    import sys

    from reprobe.envbuild.base import _py_detected_install_command
    cmd = _py_detected_install_command(dists, None, versions, cutoff)
    code = cmd.split(" -c '", 1)[1][:-1]
    fake = tmp_path / "fakepip.py"
    fake.write_text(FAKE_PIP, encoding="utf-8")
    w, deps = (tmp_path / "wheels").as_posix(), (tmp_path / "deps").as_posix()
    code = (code.replace('[sys.executable, "-I", "-m", "pip", *a]', f'[sys.executable, "{fake.as_posix()}", *a]')
            .replace('[sys.executable, "-I", "-m", "pip", "download", "--help"]',
                     f'[sys.executable, "{fake.as_posix()}", "download", "--help"]')
            .replace("/work/.reprobe_deps", deps).replace("/var/tmp/reprobe-wheels", w)
            .replace("/var/tmp/reprobe-pip", (tmp_path / "cwd").as_posix())
            # what this test interpreter happens to have installed is not the question
            .replace("(u.find_spec(m) is None and norm(d) not in have)", "True"))
    out = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True,
                         env={**__import__("os").environ, "W": w, "LOG": str(tmp_path / "pip.log")},
                         check=True).stdout
    return out, sorted(__import__("os").listdir(deps)) if (tmp_path / "deps").exists() else []


def test_torch_comes_as_the_cpu_build_and_nothing_else_from_that_index(tmp_path):
    """SV2TTS and CacheSched (rows 16, 18): PyPI's torch filled the disk with CUDA wheels."""
    from reprobe.envbuild.base import TORCH_CPU_INDEX
    out, installed = _run_scanned(tmp_path, ["gamma", "torch", "torchaudio"])
    assert installed == ["gamma", "torch", "torchaudio"]
    assert "CPU builds (no GPU in the sandbox): ['torch', 'torchaudio']" in out
    calls = (tmp_path / "pip.log").read_text().splitlines()
    from_cpu = [c for c in calls if TORCH_CPU_INDEX in c]
    assert [c.split()[-1] for c in from_cpu] == ["torch", "torchaudio"]
    assert all("--no-deps" in c for c in from_cpu)
    # the PyPI downloads see the CPU wheels already in the wheel dir
    assert all("--find-links" in c for c in calls if c.startswith("download") and c not in from_cpu)


def test_one_conflicting_import_no_longer_blocks_all_the_others(tmp_path):
    """Row 18 (CacheSched): guidance vs. vllm left all 60 scanned imports uninstalled."""
    out, installed = _run_scanned(tmp_path, ["alpha", "beta", "gamma"])
    assert installed == ["alpha", "gamma"]
    assert "left out, they conflict with the imports kept: ['beta']" in out
    assert "could NOT install (reported, not faked): ['beta']" in out


def test_imports_without_conflict_install_in_one_step(tmp_path):
    out, installed = _run_scanned(tmp_path, ["alpha", "gamma"])
    assert installed == ["alpha", "gamma"] and "left out" not in out
    assert "could NOT install (reported, not faked): none" in out


def test_all_imports_are_downloaded_in_one_resolution(tmp_path):
    """One pip process for all names, not one each, and versions that fit one another."""
    out, installed = _run_scanned(tmp_path, ["cv", "gamma", "np"], {"np": "==1"})
    assert installed == ["cv", "gamma", "np==1"]
    calls = [c for c in (tmp_path / "pip.log").read_text().splitlines() if c.startswith("download")]
    assert len(calls) == 1 and calls[0].endswith("cv gamma np==1")


def test_a_name_pypi_lacks_does_not_undo_the_joint_resolution(tmp_path):
    """scalingattacks (row 15): `usenix` is not on PyPI, so opencv was downloaded alone,
    as a release that the pinned numpy excludes, and was left out."""
    out, installed = _run_scanned(tmp_path, ["cv", "nowhere", "np"], {"np": "==1"})
    assert installed == ["cv", "np==1"] and "left out" not in out
    assert "could NOT install (reported, not faked): ['nowhere']" in out


def test_scripts_deeper_than_one_folder_are_named_when_nothing_runs(tmp_path):
    """sosp-paper211-ae and phoenix (SOSP 2021): `scripts/multi/multi-kvm.py` and
    `experiments/redis/finddrop.py` went unmentioned under "no runnable analyses"."""
    _tree(tmp_path, {"scripts/multi/multi-kvm.py": "import sys\n", "README.md": "x"})
    res, _ = detect(tmp_path)
    assert not res.steps
    assert any("NOT run" in n and "scripts/multi/multi-kvm.py" in n for n in res.notes)


def test_a_name_with_no_wheel_as_of_the_date_falls_back_to_its_current_one(tmp_path):
    """Rows 16, 20, 30: lws 1.2.7, apache-beam 2.29 (avro-python3), future 0.18.2 are
    source only; the as-of install left them out entirely."""
    out, installed = _run_scanned(tmp_path, ["delta", "eps", "gamma"],
                                  {"delta": "<=1.0", "eps": "==3.0", "gamma": "==2.0"}, "2021-01-01T00:00:00Z")
    # eps keeps its pin with current dependencies; delta has no old wheel at all
    assert installed == ["delta", "eps==3.0", "gamma==2.0"]
    assert "or as the current release: ['delta', 'eps']" in out
    calls = (tmp_path / "pip.log").read_text().splitlines()
    assert any(c.startswith("download") and "--uploaded-prior-to=2021-01-01T00:00:00Z" in c
               and c.endswith("gamma==2.0") for c in calls)
