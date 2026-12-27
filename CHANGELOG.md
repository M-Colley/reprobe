# Changelog

## Unreleased — dependency upgrade and code review, December 2026

Regression tests are in `tests/unit/test_review_2026_12.py` unless named otherwise.

### Reports that said something false

- **Changed row labels were "equivalent".** pandas turns labels 2000, 2001 into a
  `RangeIndex`, which `compare.py` read as "no labels".
- **Only the last of two Parquet columns with one name was compared.**
- The text comparison counted lines that differ only within numeric tolerance.
- Every R Markdown report said a PDF was rendered as HTML: the marker text is in
  the logged docker command.
- An out-of-memory kill could be reported as a plain SIGKILL, because containerd
  can lose the event Docker relies on. The container now reads the kernel's own
  counter (`memory.events`) after a failed command.
- After a crashed re-run the previous report stayed in place, and `--resume`
  reused it.
- A figure such as `plots/main_effect.pdf` could be taken for the paper.
- A deleted Zenodo record (HTTP 410) was reported as available. A restricted one
  gave an archival pin and an empty tree without a warning.
- The requirements check said that `argparse`, `typing` and others were never on
  PyPI.
- `Pipfile`, `setup.py`, `poetry.lock` and similar files were ignored without a
  word. `binder/requirements.txt` is now installed; the others are named.
- An R package whose attach hook fails (`.onAttach failed`) is installed. The report
  now says so. The model had advised to update the package, three times across the
  benchmark. The fix was written in August and never merged (`test_known_failures.py`).
- The LLM guard rejected words that end in "nc " ("Acme Inc revenue"), and
  `1,234`, `−0.53` and `0.5-0.7` were not found in the run's output.

### The boundary

- `reprobe detect` fetched the manifest's `data_sources` as the operator's own, so
  a manifest could name a local directory. `run` already refused that.
- A config directory without `limits.yaml` ran code with no limits. It is an error.
- A conda spec `user:namespace:name` passed the channel allow-list.
- LLM text and file names could add headings and HTML to `report.md`.
- `import docx`, `grpc`, `whisper`, `faiss` and others asked PyPI for a different
  project, or for a name nobody owns. Modules removed from the standard library
  (`imp`, `cgi`) were asked for too; `stdlib-list` now supplies all versions.

### Wrong code or data fetched

- `/tree/release/v1` checked out nothing when a folder `release/` existed, and the
  report pinned another commit. Refs are now resolved to a commit first.
- A release asset, source archive or raw file on a git host, given as a data
  source, cloned the repository. It is now downloaded.
- Files in OSF components were skipped silently. They are fetched, each component
  into a folder of its title (up to 50).
- Software Heritage bundles could not be extracted on Windows.

### Dependencies of old artifacts

- The as-of-date environment uses the newest Python that existed on the
  artifact's date. MAIAN (2018) got Python 3.13.
- Scanned imports are downloaded in one resolution with the author's pins, and
  name by name only if that fails. Each name alone could give releases that
  exclude one another (scalingattacks: opencv 4.8 and `numpy==1.16.3`).
- UTF-16 and byte-order-marked files keep their requirements and first import.
- `libsndfile` and PortAudio are added to an artifact's own Python environment when
  it uses `soundfile`, `librosa` or `sounddevice`, and the report says so. Their Linux
  wheels lack these libraries (`soundfile` before 0.12). SV2TTS failed with "sndfile
  library not found" once its UTF-16 pins were read (`test_pyversion.py`).

### Other fixes

- An impossible date or deep nesting in a YAML file, a NUL in an include path
  (Python 3.14) and `[/b]` in a step path no longer crash the run.
- `setup.py` and `conftest.py` are not analysis steps. A README that names
  `load_data.py` no longer orders `data.py`. `scripts\a.py` in a manifest works.
- A quoted CSV cell keeps the line break between two deposits.

### Speed

- Detection on 1,500 files, files cached: Python 7.1 s to 3.8 s, R 5.2 s to 3.5 s.
- The files of a deposit download four at a time. The DNS pin of the SSRF guard is
  now per thread.
- The install phase starts one pip process for all scanned imports, not one each.

### Versions

- Lower bounds were wrong: the CLI failed with `typer` 0.9. All are raised, and a
  CI job installs exactly the lower bounds and runs the suite.
- CI runs on Python 3.11, 3.13, 3.14 and 3.15. Ollama 0.33.3 to 0.40.25,
  repo2docker 2024.07.0 to 2026.12.0, conda-lock 4.0.3 to 4.1.0.
- The LLM is pinned by digest (`llm.model_digest`) and runs with a fixed seed and
  an 8,192-token context. A report made with other weights carries a warning.
- Dependabot opens monthly pull requests.
- **Base images 2026.7**: both locks re-solved (numpy 2.5.5, pandas 3.1.2,
  scikit-learn 1.10, pytorch 2.15; Python stays 3.13, R stays 4.4.3), micromamba
  1.5.10 to 2.10.0, controller on Python 3.15, CRAN snapshot 2026-12-18.
- `build-images.sh` builds from the committed locks. It re-solved them with
  conda-lock's default profile, which claims a CUDA GPU and changed the packages.
  `lock-add.py --refresh` re-solves everything for the real platform.
- `build-base-images` runs the end-to-end tests in the new images before it pushes,
  and pushes only with `publish`.
- The pipreqs table is refreshed with `python -m reprobe.detect.vendor_pipreqs`. The
  script lists the 26 names in it that PyPI does not have; they are never requested.

## Unreleased — the trust boundary, and what a report may claim

Found by reviewing the harness against its own two promises: untrusted author
input never reaches the trusted host, and a report says only true things.

### The boundary

- **A manifest can no longer pull a host directory into the sandbox.**
  `data_sources:` in an author's manifest went through the same fetcher registry
  as the operator's `--data`, whose catch-all local fetcher accepts any existing
  path — `{source: ~/.ssh}` copied the chair's own directory into a tree whose
  install phase has network. Author-declared sources are now fetched
  `untrusted`: no local paths, no `ssh://` / scp-style git (which would clone with
  the chair's keys), no internal hosts. A refusal is reported as a decision, with
  the `--data` flag the chair can use instead.
- **The install phase no longer runs the artifact's code.** It is the one phase
  with network. `install.R` is not executed (its `install.packages()` lists are
  read and installed from the pinned snapshot); dependency files are reduced to
  plain requirements — no `-e .`, `git+`/URL/archive requirements, custom indexes,
  pip options, conda channels outside `install.conda_channels`, URL conda specs,
  or non-CRAN `renv.lock` sources — and every dropped line is named with its
  reason. Harness Python runs `-I`, Rscript `--vanilla`, and pip/micromamba read
  neither the artifact's `HOME` nor its config. Packages reprobe *inferred* from
  imports are installed wheels-only, so a squatted name runs no code while the
  network is open. The sanitiser uses `packaging` for PEP 508, and rejects
  archive-suffixed requirements before parsing: `pkg-1.0.tar.gz` is a valid
  *name*, but pip reads it as a local sdist when one is in its cwd.
- **Links are never followed.** The run-tree copy, the deposit merge, artifact
  collection and the produced-text reader no longer follow symlinks (a committed
  `leak -> ~/.aws`, or a step writing `x.executed.ipynb -> /proc/self/environ`).
  Author-supplied `.reprobe_*` paths are not copied in.
- **SSRF guard**: CGNAT (`100.64.0.0/10`, Alibaba's metadata service, Tailscale)
  and IPv6 wrappers (6to4, NAT64) are internal; probes re-check every redirect hop;
  DOIs resolve through the doi.org handle API instead of fetching the registrant's
  landing page; a Dataverse host is judged by its real hostname (not `user@`
  tricks) and its DOI is only an archival pin if doi.org says it points there.
- **git runs as nobody**: no credential helper, no `~/.gitconfig`, no inherited
  `GIT_*` credentials, `core.symlinks=false`.
- **Archives**: tar extraction is the stdlib `data` filter only (the hand-written
  fallback was walked out of with a symlink chain; Python >= 3.11.4 required);
  Zenodo zips now get the zip-bomb guard like every other deposit.
- **Paper finder**: a manifest `paper.pdf` must stay inside the repository; PDFs
  are parsed in a time-boxed `python -I` child (pypdf has a run of 2026 DoS
  advisories; `reprobe[paper]` now needs >= 6.14); a README Zenodo badge is no
  longer read as `...zenodo.1234567.svg`, and `preferred-citation` beats the
  software DOI.
- **Sandbox**: on Linux the container runs as the host user's uid:gid (never
  root), so the bind-mounted run dir is writable — uid 57439 could not write a
  single output there. The host-wide `nproc` ulimit is dropped under that mapping,
  `--cpus` is clamped to the daemon, containers are labelled and a later run
  reaps what a hard-killed one left, SIGTERM stops the container, and the
  watchdog caps console output and `/work` size (`limits.yaml: log_max`,
  `work_max`). A new `sandbox` CI job checks the envelope against a real daemon.

### What a report may claim

- **A dry run is no longer a result.** It wrote "ran to completion (exit 0)",
  verdict `runs` and a Functional candidate, and `batch --resume` then reused it.
  It is now `not-run`, labelled, and never resumed; `--resume` only reuses a report
  made by the same harness version, config files and run options.
- **Budgets are not failures.** A timeout, an out-of-memory kill (docker's own
  `OOMKilled` flag, not a bare 137), or a console/disk cap is `resource-limit`,
  not `runs-with-failures`; and `sys.exit(125)` from an artifact is no longer a
  broken image (only the docker CLI's own message says that).
- **Whose install failed.** Each install command carries an origin. The
  artifact's own declared environment failing to install is a finding about the
  artifact (and is no longer retried forever as `infra-error`); a package reprobe
  inferred failing, or network trouble, is ours.
- **Planned steps that never ran** (no runner, a failed structural check) now
  show in the verdict instead of reading "all declared steps ran".
- **Regenerated outputs are compared with the committed ones** (`compare.py`,
  pandas/numpy): identical, equivalent within a tolerance, differs, or not
  compared — evidence for the reviewer, never a badge.
- **The LLM is held to its own rules**: responses are validated against their
  JSON schemas (and sent to Ollama as its structured-output format); the
  confidence threshold is enforced; a value the model says the run produced must
  occur in the output or its match/mismatch becomes `unclear`.
- **Available notes tell the truth**: Dryad, Dataverse and Software Heritage
  deposits verify per-file digests / re-hash the tree (`reprobe[swh]`), so an
  archival pin can actually be granted; an OSF project with no DOI is not told it
  has one; an `--allow-repo2docker` plan no longer claims a build that never ran.
- `report.json` is validated against `report.schema.json` for every kind of
  report (every fetch-failed report violated it before).

### After two adversarial reviews of the above

Both reviews reproduced their findings against this branch; every fix carries a
regression test built from the reviewer's input (`tests/unit/test_review_regressions.py`,
`tests/unit/test_honesty_regressions.py`).

- **The sanitiser let committed archives through**: `evil-1.0.tar.gz ; marker`,
  `evil-1.0.tar.gz[x]`, and `.tbz`/`.txz`/`.tlz`/`.tar.lz`/`.tar.lzma` survived, and pip
  builds such a file from its cwd. Archives are now refused by pip's full suffix
  list on both the raw token and the parsed name, and pip runs from a directory
  that holds only the sanitised request.
- **SSRF**: `http://127.0.0.1:80\@8.8.8.8/` is host 8.8.8.8 to `urlparse` and
  127.0.0.1 to urllib3. URLs with a backslash, whitespace, control characters or
  a non-ASCII host are refused, the two parsers must agree, every redirect hop is
  re-checked, and the DNS pin matches the host however urllib3 spells it.
- **"Wheels run no code" was false in a conda env**: a wheel's `.pth` runs at the
  next interpreter start, and one pip process per package gave it one. Inferred
  packages are now downloaded first and installed in a single pip run.
- **The install phase no longer uses `/work` as `HOME`** (`~/.R/Makevars` is run by
  make; `~/.pydistutils.cfg`, `~/.condarc`, pip's cache), exports no `PYTHONPATH`,
  and each command runs in its own `bash -ec`: bash ignores `set -e` inside a
  subshell that is part of an `||` list, so "stop at the first failure" never held.
- **Host-side reads of author-named files are contained**: a manifest
  `dependencies:` path outside the tree (its first lines were echoed into the
  report), a symlinked requirements file, a dataset written into `.reprobe_*`
  (also matched case-insensitively), and YAML alias bombs (only plain strings are
  read). `renv.lock` duplicate keys are refused; foreign repositories excluded;
  conda bracket specs dropped.
- **Linear scans** of R sources, R Markdown fences and README URLs (inputs that
  took 12–34 s now take under 0.2 s); install logs are parsed in constant memory;
  `git clone` stops past 20 GiB on disk.
- **Install attribution**: a container that dies with no failing command marked
  (a cap, docker exit 125, a killed shell) is the harness's failure — it was
  falling through to the artifact. Network trouble is judged per command from its
  own output, so one command's retry warning no longer excuses another's broken
  `requirements.txt`; an unreachable index during the import install is ours.
- **Report honesty**: steps that passed only against the base image (the declared
  environment did not install) are `runs-with-warnings`; the badge and verdict
  agree when an infrastructure error and a declaration failure coincide; a step
  that did not finish regenerated nothing; directory/glob outputs are collected;
  the timeout reported is the one enforced; an OOM flag on a clean exit is not a
  failure; a failed version listing is not hashed as "resolved versions"; the
  dry-run note no longer claims containers were planned.
- **Comparison**: whole numbers on both sides are exact however a writer spelled
  them (1234567 vs 1234568.0 differs); `atol` is 1e-12 (p = 1e-10 vs 9e-10 differed
  only ninefold and read as equal); HTML whose embedded plots changed is
  `not-compared`, not `equivalent`. An LLM "match" that quotes no number in the
  output is `unclear`.
- **Tests**: a resume test that passed for the wrong reason now exercises the
  retry rule (mutation-checked); new extras `parquet` and the `paper`/`swh` real
  libraries are installed in CI; the sandbox CPU check follows the daemon clamp.

### Steps, verdicts, exit codes

- **A manifest step must name a file inside the deposit.** `run: steps:` targets
  are verbatim strings: `/usr/lib/python3/this.py`, `../x.py` or a symlink out of
  the tree ran code the deposit does not contain — and could pass, crediting the
  artifact with someone else's file. A missing path failed with an interpreter
  error that read like the artifact's own. Both are now refused before any
  container starts, with the reason in the verdict note.
- **A run where nothing ran is `nothing-executed`, not `structural-only`.** The
  orchestrator records unrun steps (no runner, refused path) with
  `executed=False`, which left no runnable step and fell through to the Unity
  structural verdict. Only a host-only check that actually ran is structural.
- **renv libraries survive into the run phase.** renv installs into its global
  cache and symlinks the project library to it; the cache was in the install
  container's HOME (or the `--reuse-downloads` mount), so the offline run saw
  dangling links and failed with "there is no package called ..." — read as the
  artifact's fault. Restores now copy (`RENV_CONFIG_CACHE_SYMLINKS=FALSE`, and no
  cache at all without `--reuse-downloads`). New e2e fixture `r-renv`.
- **An renv project is restored into its own library.** Restored with `--vanilla`
  (its `.Rprofile` is not run in the network phase), renv put every package in
  the first library on the path — the harness's — and the project's
  `activate.R`, which the run does source, drops that library from the path:
  every restored package was invisible ("there is no package called ...").
  Found by the new e2e fixture on the published images, reproduced against
  renv 1.3.1, fixed by restoring into `renv::paths$library()` when the project
  activates renv — and installing renv itself there, at the version the
  project's `activate.R` asks for: `activate.R` loads renv from the project
  library and otherwise tries to download it, which the offline run cannot.
  Fixtures `r-renv` (a real activated project) and
  `r-renv-plain` (a lockfile alone) cover both shapes.
- R steps get a writable `HOME` and cache like Python steps (`R_user_dir`,
  knitr and renv write there). Python steps run unbuffered, so a step killed at
  the time budget keeps its last output for the diagnosis, and an empty
  `PYTHONPATH` no longer leaves a trailing `:` that put the cwd on `sys.path`.
- **Exit status:** `run` and `batch` exit 3 when the harness made no statement
  (`infra-error`) and, with `--strict`, 1 when a verdict needs human review;
  otherwise 0. A finding about the artifact is the tool's output, not its failure.
- **`batch` CSV:** a header-less `url,data` file lost its first submission
  (taken for the header); a header without a `url` column batched its first
  column; `#` rows were read as URLs in CSV form. All three fixed — a header
  without `url` is now an error.
- `reprobe run .` with the default `--workroot work` copied the tree into
  itself; the in-tree work directory is now left out (and named), and the
  GitHub Action keeps its work dir in `$RUNNER_TEMP`.

### Notebooks, R Markdown, the smoke test

- **A notebook runs in the image for its kernel language.** Every notebook went
  to base-py, so an R-kernel notebook failed with "No such kernel" — reported as
  the artifact failing — and, counted as `jupyter` rather than R, never had its
  scanned R packages installed. Detection now records each notebook's kernel
  language (manifest-declared notebooks too): R notebooks run in base-r under
  IRkernel with the R library path, and plan R installs. A language no image has
  a kernel for (Julia, ...) is skipped with that reason instead of failing.
- **The kernel is named, not taken from the notebook.** A kernelspec name is
  whatever the author's machine called it (`conda-env-study-py`, `myenv`), and
  papermill's "No such kernel" for it read as the artifact failing. Python
  notebooks run under `python3`, R notebooks under `ir`.
- An image with no notebook executor at all is a harness error
  (`infra-error`), not a failed notebook.
- base-r gains papermill (it had IRkernel but nothing to drive it), and its
  build fails if the `ir` kernel is not registered. The lock was extended by
  `images/lock-add.py` (via the `lock-base-images` workflow), which holds every
  locked package at its exact build: all 361 keep their URL and sha256, so the
  R stack is the one `2026.4` reports were made with. A plain `conda-lock` would
  have re-solved the whole stack to add one package.
- **An R Markdown document that asks for PDF is rendered as HTML when the image
  has no LaTeX**, and the step records the substitution. The render used to fail
  after every chunk had run — a typesetting failure read as the analysis
  failing. The code runs the same; the typesetting is listed as not verified.
- **`doctor --smoke` checks the sandbox inside each pinned base image** under the
  run-phase envelope, mounting a directory from `--workroot` exactly as a run
  does: `/work` writable by the mapped user, root filesystem read-only, not root,
  no network, the runtime starts. It ran `hello-world`, which proved only that a
  container starts. An e2e test runs it on CI.
- Controller mode (Docker-out-of-Docker) documented with the two things that
  make every artifact fail if wrong: the workroot must be the same path inside
  and outside the controller, and the controller must run as the invoking user.
- Docs: `--reuse-downloads` (the cache was described under `HOME=/work`),
  `environment.r_packages` (combined with detected packages, not an override),
  and DESIGN's pipeline no longer names JSON files the harness never writes.

### RStudio-only scripts: an assisted retry

- An R script that fails only because it asks a running RStudio which file is
  open (`setwd(dirname(rstudioapi::getActiveDocumentContext()$path))`) is now
  re-run once with that answer supplied — the script's own path, as the IDE
  would give it — and nothing else changed: the author's file is not edited, and
  the script sees the same `commandArgs()` as under `Rscript`.
- The retry is evidence, not the verdict. The deposit as submitted does not run
  with `Rscript`, and the step and verdict still say so. What the retry adds is
  whether the IDE call was the only thing in the way (a one-line fix) or the
  script fails next on something else, which it names. It runs in a scratch copy
  of the run directory, so its outputs never reach the report's artifacts or a
  later step; it is skipped for run directories over 2 GiB.

### Images pinned by digest

- `2026.5` is published (base-py, base-r, controller) and every run now uses
  `<tag>@<digest>` from `base_image_digests` in `pins.yaml`: docker runs exactly
  the published bytes even if a tag were ever overwritten. The map is keyed by
  the full tag, so after a republish an old digest stops applying instead of
  pinning a new tag to old bytes; `build-base-images` prints the lines to paste.
- Regenerated CSVs are parsed exactly on every pandas: before 3.1 the C
  parser's default is lossy (measured on 40,000 doubles: 8,888 off by an ulp)
  and `round_trip` is kept; from 3.1 the default is exact and the deprecated
  argument is dropped. A test checks exactness on whatever is installed.
- `micromamba_base` is pinned to its multi-arch index digest, so a rebuild from
  the committed locks starts from the same base.

### Third review: the trust boundary

- An `renv.lock` record whose key is not an R package name, or disagrees with its
  own `Package` field, could slip past the exclusion of non-CRAN sources and be
  fetched from wherever it says, with network. Such a lockfile is now refused.
- renv restores from a clean temporary project holding only a copy of the
  lockfile, into a library named explicitly: the artifact's own `renv/` folder
  (`settings.json`, a profile switching the lockfile) no longer steers a step
  that has network. (Tested on renv 1.3.1: a tarball planted in `renv/cellar` is
  NOT used for a CRAN record, binary or source — the review over-stated that.)
- `git checkout` of the submitted ref, and `git lfs pull`, are size-capped like
  the clone: a tree pointing one compressible blob at many paths is small in the
  pack and large on disk.
- Downloads from URLs a platform API returned (figshare link-only files, an
  absolute Dryad href, Zenodo, OSF, Software Heritage, anonymous GitHub) get the
  per-hop public-address check. Untrusted URLs use a session that ignores
  `HTTP(S)_PROXY` (a proxy re-resolves the host, defeating the DNS pin) and
  `~/.netrc` (which would hand stored credentials to the author's host).
- Archive member caps apply while headers are read: tar members are streamed
  and refused past the cap, and a zip's declared entry count is read from its
  end-of-central-directory record before `ZipFile()` parses the directory.
- The RStudio retry's copy skips FIFOs and device nodes author code may leave,
  and a failed copy is recorded as "not attempted" instead of ending the run.

### Third review: what a report may claim

Each confirmed by a snippet against the real code before it was fixed.

- **A skipped main step blocks the Functional candidate.** Skipped steps (no
  runner, a refused manifest path, a kernel no image has) dropped out of the
  primary steps, so a passing helper earned the candidate while the analysis
  never ran.
- **`runs` needs every declared output.** One produced output was enough; a
  declared figure no step ever wrote now makes it `runs-with-warnings`, named.
- **An install failure excuses only the steps that ran against it.** A failed R
  install turned an unrelated Python SyntaxError into `infra-error` — "no
  statement about the artifact".
- **Exit 126/127 is the harness's only on the launcher's own evidence** (bash
  naming the interpreter, or the runtime finding no shell). A missing tool the
  author's code shelled out to is the artifact's failure.
- **"could not find function" claims only what the error proves.** It said the
  package "is present — the install phase put it there" without looking, and
  named an author's own undefined function "an installed package". Unknown
  names now get no deterministic diagnosis; known ones say the package was not
  attached, and leave installation to the install section.
- **Outputs are compared and collected as their last FINISHED writer left them.**
  A later step that crashed while rewriting `out.csv` had its half-written file
  compared ("different values") and filed as the earlier step's output. Data
  merged from a deposit is never compared as a committed output.
- The RStudio retry keeps `--allow-net`, and a harness failure during it says
  so instead of "still failed"; the offline-network diagnosis is not given for a
  run that had network.
- The harness's own executed notebook never satisfies a declared directory or
  glob output.
- R installs never run in the generic Python fallback image, where a missing
  `Rscript` read as the author's lockfile failing.

### Third review: planning realistic repositories

All ten claims reproduced against the real detector and planner first.

- **Unnumbered steps follow their stage before their language.** Grouped by
  runner, `results.ipynb` ran before `train.py` and `report.Rmd` before the
  script that writes its data. Names now order prep, model fitting, other,
  evaluation, then analysis/plots/reports; at equal stage an R Markdown report
  renders last. The "order is inferred" note covers every multi-step plan.
- **Numbered scripts are always steps** (up to one directory down), added to
  whatever else runs: `01_clean_data.py` beside notebooks, and `01_prep.R`
  beside an entry-named `analysis_plots.R`, were dropped.
- **Scripts one directory down are named when not run** (they were dropped
  without a word), and `src/01_clean.py` + `src/02_model.py` alone no longer read
  as "no runnable analyses".
- **knitr children and bookdown chapters are not rendered on their own**; they
  failed without the parent's objects, blamed on the artifact. A bookdown book
  is named as not rendered.
- **Quarto documents are named as not run**, and their R packages are scanned
  and installed (they were filtered out of the scan).
- **An R helper `source()`d only by an R Markdown or Quarto document** is not a
  step of its own; **vendored third-party directories** never are.
- **Packages loaded through a vector** — `lapply(pkgs, library, character.only =
  TRUE)`, `sapply(c(...), require, ...)`, `for (p in pkgs) library(p, ...)`,
  `pacman::p_load(char = pkgs)` — are detected and installed.
- **An R script in an RStudio project folder runs from that folder** (the
  nearest `*.Rproj` between it and the root), as it did for its author; its
  `source()`d helpers resolve there too. New e2e fixture `r-rproj`.
- **A conda environment that declares R is used by R steps** (it was built and
  then ignored), without the base image's R library on its path.
- **`pyproject.toml` dependencies are installed** (PEP 621, through the same
  filter as requirements.txt; Poetry and dynamic dependencies are named, not
  installed), and **the artifact's own package goes on PYTHONPATH** as `pip
  install -e .` would make it importable — the project is never built. New e2e
  fixture `py-srclayout`.
- **A dependency file beside the code** (`code/requirements.txt`) is used when
  the root has none, and its presence stops the false "declares NO dependency
  manifest" finding.

### Install attribution the build code cannot forge

- **Each install command runs in a container of its own, and the host records
  who asked for it and how it exited.** Attribution used to be printed by a
  wrapper inside one shared container, where third-party package build code runs
  as the same user — it could print a "failed" line for any command, and a nonce
  there would have been readable from the wrapper's command line or memory. Now
  the markers are written by the host from each container's exit code (the one
  channel that code cannot write), bound to a random per-log nonce that never
  enters a container (the log directory is not mounted), and marker-shaped
  output is defused besides. A container docker could not start, or one where
  bash could not find the installer, is the harness's failure, not the command's.
  The phase keeps one shared wall-clock budget. (This was listed under Known
  limits; it is no longer one.)

### Python notebooks that drive R (rpy2)

- A Python notebook that loads `rpy2.ipython` and runs `%%R` cells ran in base-py,
  which had no R: it failed for the harness's reason, and the packages its R
  cells load were found by neither scanner. Detection now flags rpy2 use and
  scans `%%R` cells; base-py (`2026.6`) carries R 4.4.3 — the same build as
  base-r's — and rpy2; and the notebook's R packages are resolved against
  base-py's own R (install commands now name the image they run in), so what
  that R lacks, dependencies included, lands in the library it reads. New e2e
  fixture `py-rpy2`.
- `images/lock-add.py` solves for the image's real platform (glibc 2.39, no
  CUDA) instead of conda-lock's default profile, which claims CUDA 11.4 and
  glibc 2.17 and so contradicted base-py's own locked packages.

### Fourth review: the new code, reviewed

Three independent reviews of everything changed since the third; each finding
reproduced against the real code before it was fixed.

- **Planning regressions of the third round.** Numbered files in `docs/`,
  `tests/`, `examples/` or `data/` ran as pipeline steps (ahead of `main.py`,
  and pulling in `examples/requirements.txt`): a step number now counts only at
  the root or in a script folder, must end at a separator (`3d_plot` is not
  step 3) and is never a year. A helper sourced only by an unrendered Quarto
  file or bookdown chapter was dropped as "run by it". `output:
  bookdown::html_document2` was taken for a book and dropped every document
  beside it. The first stage word now decides (`clean_results` cleans). A loop
  over variable names in a file that loads packages elsewhere "installed"
  `age` and `gender` from CRAN. `child=` inside an HTML comment, and an
  `external/` folder, dropped the author's own files. A root `pyproject.toml`
  lost to a `requirements.txt` beside one script.
- **Blame after the install rewrite.** A missing interpreter in the artifact's
  own conda env (it failed to build) read as "the harness could not start the
  command", dropping the artifact's finding; a stopped conda build no longer
  excused the R step that ran in it, nor a failed R install the rpy2 notebook
  that reads it; only version listings left at the deadline read as a
  timeout. Launcher evidence is read from the start of a command's output.
- **renv restored a different lockfile than it checked** (a clean
  `sub/renv.lock` in the manifest; the restore copied the root one, unchecked,
  with network). It now restores the path it classified, and a record whose
  Remote* fields point elsewhere is excluded whatever its Source says.
- **Host memory and CPU:** a zip whose end record understates its entries is
  refused by the central directory's byte size; a tar long-name or PAX header
  is refused before tarfile reads it whole (a 199 KB .tar.gz took 400 MB);
  dependency files over 2 MB are not parsed (a 33 MB pyproject.toml took 92 s).
- **The artifact's own package is searched last.** Its root went on
  PYTHONPATH, ahead of the standard library: a root `numbers.py` beside the
  package killed every script in a subfolder at `import numpy`. A harness
  `sitecustomize.py` now appends it after the standard library and
  site-packages, where `pip install -e .` puts it.
- **R packages install only where an R loads them.** An rpy2-only artifact
  also pulled base-r to install the same tree again, for no step; base-r now
  gets the CRAN installs only when an R script, R Markdown file or R notebook
  runs.
- **The generic fallback replaces base-py only.** With base-py missing, every
  step ran in `python:3.13-slim` — R steps too, failing on a missing Rscript
  while base-r was there. R steps now run in base-r; an rpy2 notebook, which
  no image present can run, is skipped with the reason, and its R installs
  are not sent to the R-less fallback.
- **Found by the ACM-badged benchmark** (36 artifacts, baseline at 44555a0:
  4 ran cleanly, 14 ran nothing; `benchmarks/results/`):
  - a deposit that is one archive one folder down (Zenodo's GitHub
    integration names it `Owner/repo-tag.zip`) was never extracted, and a
    release offered as both `.zip` and `.tar.gz` neither — "no runnable
    analyses" for three artifacts;
  - `__MACOSX/` and `._*` AppleDouble files ran as 26 notebook steps;
  - notebooks under `docs/` (a bundled framework's documentation) ran as the
    analysis; they are documentation when anything else is there;
  - a script inside its project (`dcp-main/dcp/core/pipeline.py`, `from dcp…`)
    failed on its own package: the nearest ancestor folder that provides it is
    made importable, as running from there would;
  - a deposit whose Python files are all package modules (JStap, 26 files)
    was reported as "1 document", without a word about them;
  - `import keras` alone installed Keras 3 without the TensorFlow backend
    the code was written for;
  - with nothing run, scripts were said to be skipped because "other scripts
    were found to run the analysis", and the verdict carried no note;
  - one conflict among scanned imports (CacheSched: `guidance` vs. `vllm`)
    left all 60 uninstalled. When the joint install changed nothing, each
    import that still resolves with those kept before it is kept (pip
    `--dry-run`, which installs nothing), the rest are named, and one install
    follows;
  - `import cv2` installed `opencv-python`, whose GUI build needs libxcb and
    libGL; it is `opencv-python-headless` now;
  - Python 3.7 is a candidate (TensorFlow 1.13 ships wheels up to cp37); the
    scanned-import install no longer needs `importlib.metadata` (e2e
    `py37-notebook`).
- **An old artifact's open dependencies are installed as of its date.** Unpinned
  requirements and undeclared imports got today's releases into the base image:
  pandas 3 without `DataFrame.first`, Keras 3 without `np_utils`, matplotlib without
  `font_manager._rebuild` (benchmark: cluster-resource-forecast, STRIP, POP). The
  fetch now records the artifact's date (the fetched commit's date; a Zenodo
  record's creation date; other hosts: none yet). An artifact at least
  `install.as_of_min_age_days` (365) old gets a fresh micromamba environment; each
  open name is held to the newest final release PyPI had before that date (pip
  constraints for requirement files, `name==version` for detected imports, exact
  pins untouched); the Python is the newest those releases ship wheels for; their
  own dependencies resolve as of the same date where pip has
  `--uploaded-prior-to` (Python 3.9+). The report lists the versions and the date
  (`environment.dependencies_as_of`).
  The first benchmark run with it (9929e71) recovered nothing and lost two steps;
  fixed:
  - the date is the last commit changing more than documentation (STRIP: code
    from 2019, a README edit from 2024);
  - the as-of releases are upper bounds (`<=`), not pins: each held separately at
    its newest, TensorFlow 2.18 and numpy 2.1.3 could not install together;
  - the author's exact pins choose the Python and the as-of releases only break
    ties (an as-of ipython 8.14 forced Python 3.9, where the pinned scikit-learn
    0.23.2 has no wheel); detected imports keep the author's exact pins too;
  - environments on Python 3.9+ get pip ≥ 26, so `--uploaded-prior-to` applies
    (conda-forge solved an older pip, and a 2021 artifact got numpy 2);
  - a detected import with no wheel that old (lws 1.2.7, apache-beam 2.29 via
    avro-python3, future 0.18.2) keeps its limit with current dependencies, else
    gets its current wheel; the install log names each one.
- **The LLM's run-order proposal names only files reprobe runs** (`.py`, `.ipynb`,
  `.R`, `.Rmd`), and reads the README of a deposit that holds the repository one
  folder down. In the plan-only benchmark 8 of 20 proposals named README.md, LICENSE,
  requirements.txt, a Dockerfile or a results .json. (`.qmd` was briefly accepted
  too; there is no Quarto runner, so such a step was only skipped.)
- **`--assisted` runs the LLM's proposal, with arguments, and never counts it.** The
  proposal now carries each file's command-line arguments from the README (at most 20,
  200 characters each, screened by the guard, passed quoted). After the verdict, the
  badges and the summary are decided, `run`/`batch --assisted` runs the proposed steps
  in the same sandbox (installing dependencies first when nothing else ran) and
  records them under `llm.assisted_run` with `counted_in_verdict: false`. It answers
  what the verdict cannot: whether the artifact runs once someone follows its README.
  Without arguments, none of the 20 plan-only proposals could have run (MAIAN, JStap,
  OAuthpaper, CacheSched need them). Off by default; needs the LLM and a run.
- **Guessed `torch`, `torchvision` and `torchaudio` imports get the CPU builds.** No
  container gets a GPU, and PyPI's Linux torch brings ~3 GB of CUDA wheels: two
  benchmark artifacts (SV2TTS, CacheSched) filled the runner's disk with them. The
  three are downloaded from PyTorch's CPU index with `--no-deps`, so that index
  supplies nothing else (dependency confusion, `torchtriton` 2022); the PyPI
  downloads that follow see them through `--find-links`. A requirements file's own
  torch pin is installed as declared.
- **An OOM kill is also read from the daemon's event log.** Moby can reset
  `State.OOMKilled` to false when it processes the exit after the OOM event;
  the CI sandbox job saw a kill at the 128 MiB cap read false through every
  re-inspection. A SIGKILL exit now also asks `docker events` for an `oom`
  event of that container.
- **Old pins get the Python, and the dependencies, of their day.** base-py has
  one Python (3.13), and a 2022 artifact pinning `scikit-learn==1.1.2` and
  `pandas==1.4.3` failed to install — no wheels past CPython 3.10, and the
  source build fails on 3.13 (zenodo.7143413, EuroSys 2023). From PyPI's file
  lists for the *exactly* pinned releases (and `.python-version`,
  `runtime.txt`, `requires-python`), the newest Python every pin ships wheels
  for is built with micromamba, and requirements the pins leave open resolve
  as of the day after the newest pinned upload (`pip --uploaded-prior-to`), so
  pandas 1.4.3 does not meet numpy 2. Recorded as `environment.python_version`
  with the reason; e2e `py-oldpins`. Configured by `install.python_versions`.
- **An OOM kill is read even when the daemon reports it late.** Inspected
  straight after a 0.24 s run, a kill at the memory cap read OOMKilled=false
  (CI sandbox job); a SIGKILL exit is asked again for up to 2 s.
- **R plots no device was opened for are drawn with cairo_pdf.** Rscript's
  default pdf() device knows only its built-in font families, so
  `family = "Arial"` stopped the script ("invalid font type") where RStudio,
  which substitutes a font, draws it. Found by the ACM-badged benchmark
  (RE-Tool-Usability-Artifacts, ACSAC 2022); e2e `r-font`.
- **An rpy2 notebook with an renv.lock** (e2e `py-rpy2-renv`): base-py has no
  renv, so the lockfile is restored in base-r into the shared library; the
  test pins an older compiled package and checks base-py's R loads that one.

### Known limits

- **The sandbox envelope is verified on a real daemon** (CI `sandbox` job, 29 tests:
  no network, no capabilities, seccomp, read-only rootfs, the Linux host-user
  mapping, OOM detection, timeout kill with no orphan). The install phase inside
  the real base images now has end-to-end tests (`tests/e2e`: a pip deposit with
  `-e .`, a CRAN deposit, a deposit whose declared environment cannot install),
  run on every push to main, on the published `2026.5` images. (`2026.4` became
  unpullable — `MANIFEST_UNKNOWN`, its per-platform manifests deleted from GHCR —
  so `2026.5` was built by the new `build-base-images` workflow, which publishes
  one plain manifest per tag and refuses to overwrite a tag that exists.)
- Third-party package build code (an sdist's `setup.py`, a conda post-link script)
  from the allowed indexes still runs with network; closing that needs an
  allow-listing egress proxy.

### Detection

- Python imports come from `ast`, not a regex: `import os, yaml`, docstrings,
  optional `try/except ImportError` imports, `TYPE_CHECKING`, IPython magics, and
  the deposit's own modules (any directory above a `.py`, so `src/` layouts and
  namespace packages) are handled. Import names map to distributions through
  reprobe's own table over the vendored pipreqs mapping (Apache-2.0,
  `detect/LICENSE.pipreqs`); `tables -> pytables` (not a PyPI name) is fixed.
- R scanning ignores comments, string contents and R Markdown prose, reads
  `pacman::p_load`, skips `character.only` variables, and scans `.qmd` chunks.
- The run plan is one order across languages: `01_prep.py`, `02_model.R`,
  `03_report.R` run in that order (they used to run grouped by language). Only a
  *leading* number is a step number, so `plot_study2.R` no longer sorts as step 2.
  An R entry name needs a word boundary (`runtime_utils.R` is not `run`).
- Files that are not analysis steps are not run as steps: R files another script
  `source()`s (comments ignored), `R/` in an R package, and modules inside a
  Python package.
- Scripts that are not run are always named in a note ("N R scripts present but
  NOT run: ..."), even when an entry point was found — before, a deposit with
  `analysis.R` silently skipped its numbered scripts.
- An R error that only names a file (`cannot open file 'x.csv'`) is no longer
  diagnosed as a missing output directory: the open mode decides between "an
  input is missing" (with a pointer to `data_sources` / `--data`) and "an output
  directory is missing", and no mode means no diagnosis.

### Also

- The pinned Ollama (`0.12.5`) could not pull `gemma4:e4b`; now `0.33.3`, pinned
  by digest, and a test keeps the compose file in step with `pins.yaml`.
- The GitHub Action: inputs no longer interpolate into the shell, and it uploads
  `work/*/report/` (it uploaded a directory that has not existed since the
  `out/` -> `report/` rename).
- Golden values for dry runs are now `skipped` / `not-run`; detection and
  install-command goldens are unchanged in meaning.

## Unreleased — a report must distinguish our failure from theirs

Found by running two AutomotiveUI '26 artifacts and re-reading what the reports
claimed rather than whether they rendered.

- **A killed install phase no longer produces a verdict about the artifact.** No
  author code runs in that container, so when it is killed the step that then
  dies on `ModuleNotFoundError` is reporting the harness's missing install — and
  it is indistinguishable from an artifact that genuinely failed to declare the
  dependency, which is the very distinction the install phase exists to draw. The
  verdict is now `infra-error` naming the cause, and Functional is
  `not-evaluated`. A run whose steps all passed is left alone. The install phase
  also got **7200s** (an hour was not enough to `micromamba create` an
  environment.yml that reaches torch's CUDA wheels).
- **A `--data` deposit is reported even when the code fetch fails first.** A
  paper citing a 404 repo and a deposit embargoed until a known date is a
  different finding from one citing nothing at all, and only the second half was
  reaching the report. Deposits are now probed for state — metadata only, nothing
  downloaded.
- **Clone failures name the finding, not git's plumbing.** `could not read
  Username … terminal prompts disabled` says our host has no credentials; a host
  answers exactly that for a private repo and for one that never existed. The
  report now states the repository is not publicly reachable, with an
  unauthenticated status code as evidence.
- **`--reuse-downloads`** reuses pip/conda downloads across runs. Off by default:
  the cache is shared between submissions.
- Submission directories no longer start with `-` (every CLI tool read
  `work/-github-com-…` as flags).
- **`reprobe batch` accepts a `data` column**, and the other run flags
  (`--timeout`, `--no-install`, `--no-functional`, `--allow-lfs`,
  `--reuse-downloads`). `--data` exists for artifacts that declare their deposit
  nowhere a machine can read it, and that shape was reviewable one submission at
  a time but not at the scale a chair actually works at. The column was
  previously read and discarded without a word.
- **The Available note no longer claims "no archival persistent identifier
  found" for an OSF DOI that resolves.** It resolves; it just names storage the
  depositor can still change. The old wording sent an author looking for a DOI
  they already had.
- **Tests for what was untested**: the deposit fetchers' `fetch()` bodies
  (24–48% → 83–96%) and the advisory paper-claims comparison, which every other
  test skipped via `use_llm=False` — the one place the harness writes a statement
  about someone's *published* work.
- **A lint gate in CI** (`ruff`, bug-finding rules only). It immediately found a
  dead function in the CODECHECK manifest path and an annotation referring to a
  module that was never imported.

## Earlier unreleased — the environment an artifact declared is the one it gets

A real submission (`ciao-group/PerceivedRisk`, 2026-07) declared
`environment.yml` and was failed for `ModuleNotFoundError: torch` — a module its
own manifest pulls in via `ultralytics`. The builder had detected the file,
warned that it was "NOT installed", and run the code against the bare base image
anyway. The warning was honest; the outcome still read as broken code.

- **`environment.yml` is now built, not just warned about.** The pinned base *is*
  a micromamba image, so the artifact's declared conda environment is created in
  the same sanctioned egress phase that already installs pip and CRAN deps, and
  the analysis runs with that interpreter (its `bin/` goes first on `PATH`).
  Works for a manifest-declared `dependencies:` and for auto-detected
  `environment.yml` / `binder/environment.yml`.
- **Built is not the same as faithful, and the report says so**: conda `activate`
  hooks and env vars are not applied, channels resolve fresh with no lock, and
  when a notebook step exists the harness adds papermill/ipykernel/nbconvert to
  the artifact's environment (otherwise the notebook runner finds the *base*
  image's papermill and executes against the interpreter the environment.yml
  existed to replace). An `defaults`-channel environment is flagged for
  Anaconda's terms of service.
- **A repo shipping both `environment.yml` and `requirements.txt` installs both
  into the env.** The old `pip install --target=/work/.reprobe_deps` lands on
  `PYTHONPATH`, which precedes `site-packages` — it would have shadowed the very
  environment the artifact declared.
- **CPU-only `pytorch` + `torchvision` added to `base-py`.** Torch-importing
  submissions are the norm at this venue and were all failing the same way.
  CPU-only is deliberate: `docker_exec` never passes `--gpus`, so a CUDA build
  would be gigabytes that cannot execute. **Base images republished as `2026.4`;
  run `bash images/build-images.sh` before the next run.**
- **micromamba's package cache never goes on `/work`.** `/work` is a host bind
  mount, and on a Windows or macOS host that filesystem folds case — while the
  package cache is integrity-checked file-for-file. ncurses (a CPython
  dependency) ships `share/terminfo/N` and `.../n`, which merge into one entry,
  and the build then dies with *"Cannot find a valid extracted directory cache
  for ncurses"*. Found by running it, not by reading it. The cache now lives on
  the install container's own filesystem — not `/tmp`, which is a 4 GB tmpfs a
  torch-sized download would overflow. On a case-folding host the report also
  discloses that the built environment is close to, but not byte-identical with,
  the one that was solved.
- **The harness's own scratch dirs are no longer counted as artifact output.**
  `snapshot()` walked `.reprobe_deps` / `.reprobe_cache`; a built conda env is
  ~50k more files, snapshotted twice per step and reported as files the run
  "produced".
- **A data deposit's PDFs can no longer be mistaken for the paper.** Merging a
  deposit put its figures in reach of the paper finder, and an OSF heatmap was
  reported as "full text of … (committed in the repository)" — wrong twice over.
  Files merged from a deposit are now excluded from the search; an explicit
  `paper.pdf` in the manifest still wins.

## 0.3.0 — the artifact is not always one repository

### Composite artifacts: code in git, data on OSF

The common shape of a real submission is two deposits: the code in a git repo
and the data in a repository (OSF, Zenodo, Dryad, ...) that the README links to
in prose. reprobe could fetch either half and neither combination — point it at
the code and every step dies at the first `read_csv`; point it at the data and
there is nothing to run. Both outcomes were reported as if they said something
about the artifact.

- **`--data URL[::SUBDIR]` (repeatable) merges a second deposit into the
  artifact tree.** Sources go through the SAME fetcher registry as a submission,
  so OSF / Zenodo / Dryad / figshare / Dataverse / git / local paths all work.
  `::subdir` places the deposit where the code expects it; the default merges at
  the tree root. Merging happens BEFORE detection, so the data is part of the
  inventory, the run plan, and the tree that reaches the container — data that
  appeared only at run time would be missing from every statement the report
  makes about what the artifact contains.
- **Manifest `data_sources:`** declares the same thing permanently, so the
  artifact carries its own data provenance instead of relying on the chair
  knowing. (`data:` is unchanged — it stays the per-file, checksummed form.)
- **A data source can never overwrite the code.** Collisions are skipped and
  named in the report; silently replacing a script would mean the code reviewed
  is not the code submitted.
- **A data source never strengthens Available.** It is author-controlled bytes
  fetched at review time, recorded with its own (usually `none`) pin. The badge
  still follows the primary source alone.
- **Bare http(s) data URLs are supported** — READMEs paste OSF `?zip=` bundle
  links, not API references. They reuse the existing SSRF guard, byte caps and
  zip-bomb guards, and the archive is unpacked and removed. This is deliberately
  data-only: a bare URL as a *submission* still fails with the supported-sources
  list, because a submission needs a pin and a URL has none.
- **Prose-only data links are now a stated finding.** When the documentation
  points at a data repository and nothing declares it machine-readably, the
  report says so and prints the `--data` command that fixes it, instead of
  letting the run fail on missing inputs and read like broken code.
- **The OSF fetcher stopped claiming links it could not resolve.** `"osf.io"` is
  a substring of `files.de-1.osf.io`, OSF's own bundle host, so pasting the URL
  from a README produced `could not parse OSF guid` — a usable download turned
  into an unfetchable source. It now claims only refs carrying a real guid.
- **`.reprobe.yaml` is read as a manifest.** The report told authors to "declare
  `steps:` in .reprobe.yaml" while the loader only looked for `autoui-repro.yml`,
  so following the advice produced a file nothing would ever load.

### `reprobe doctor` no longer vouches for a path it did not look at

The config-dir row printed a hardcoded "ok". A non-editable install resolves its
config to `<prefix>/Lib/config`, which exists for nobody — and the one check that
could have caught it confirmed it instead, leaving `pins.yaml FAIL year=None` and
two `base image FAIL None` rows to be explained some other way. The row now stats
the directory, fails loudly, and names the cause when the package is installed
outside a checkout.

### stop blaming the artifact for the harness's gaps

Findings from a real submission (`PDRA_XAI_OS`, 2026-07): of five notebooks, two
were failed for a package the *base image* lacked, one was killed by a budget
tuned for scripts rather than model fitting, and the one that passed was reported
without mentioning that everything it imported came from reprobe rather than from
the artifact. Every item below comes from that run.

- **The base image can now read the formats the detector advertises.** `base-py`
  gains `pyarrow`, `openpyxl`, `xlrd`, `pytables`, `netcdf4` and `pyreadstat`.
  `detect/signatures.py` inventories `.parquet`/`.xlsx`/`.h5` as *dataset* files,
  but pandas in the image could open none of them — artifacts died with
  `ImportError: Unable to find a usable engine` and were scored as broken code.
  A unit test now fails if an extension is added on one side and not the other.
  **Base images republished as `2026.3`; run `bash images/build-images.sh`.**
- **`build-images.sh` refuses to build on a stale lock.** The Dockerfile prefers
  `conda-lock.yml` over `env.yaml`, so a leftover lock silently outvoted a
  freshly added dependency — you got an image missing the package you just added,
  tagged as though it had it.
- **A timeout now reports evidence.** It keeps the log tail and the partially
  executed notebook (papermill checkpoints after every cell), where before it
  recorded neither and was indistinguishable from a harness bug.
- **Notebooks are executed with `papermill --log-output`.** papermill's default is
  silent, so a notebook that hung for the entire budget emitted one line and the
  log could not say which cell stalled. Cell boundaries are now logged.
- **The LLM diagnoser is never asked to explain an empty log.** Given nothing it
  narrated the absence, quoted the harness's own untrusted-data fences back into
  the report, and invented fixes. Steps with no output get a clearly-labelled
  deterministic note instead.
- **Notebook budgets raised to 90 min** (`jupyter`, `rmarkdown`), and
  `reprobe run --timeout N` overrides per run — clamped to the new
  `limits.yaml:max_timeout_s` ceiling, which also closes a gap where a runner's
  `ContainerSpec` timeout request was applied unclamped. A non-default budget is
  recorded in the report.
- **Inferred run order is stated, and downstream steps run last.** Plain
  alphabetical ordering ran `analyse_combined_*.ipynb` *before* the models it
  aggregates, so it would have read the committed outputs of steps that had not
  re-run — a pass on stale data. Numeric prefixes and README order still win; the
  name heuristic only breaks ties, and the report says when order was inferred.
- **"Declares no dependencies at all" is now a stated finding.** Previously that
  case produced an empty warnings list and a green step, which reads as
  self-contained. It is the artifact's most consequential reproducibility defect
  and is now named as one.
- **FAIR `reusable` counts a `LICENSE` file and a dependency manifest.** It scored
  licensing purely from fetcher metadata, which `git clone` never populates — so
  every git-sourced artifact was marked unlicensed even with a LICENSE at the
  root. Rebuilding the environment is now also rewarded (`reward_dependency_manifest`).

### a dead daemon is not a broken artifact

A second run of the same submission lost the Docker engine 30 minutes into the
first notebook. The harness then produced five failure rows, four LLM diagnoses,
and a recommendation to check whether a base-image tag existed — for a tag that
was present locally and published on ghcr the whole time. One host outage, five
statements that read as findings about the artifact.

- **Exit 125 is no longer read as "the base image is broken".** `docker run`
  returns 125 both when a container fails to start *and* when the daemon dies
  under a running one; the harness assumed the first and told the operator to
  check the image, for a step that had been fitting models for 1798s. It now
  separates the two by the CLI's own disconnect wording (`error waiting for
  container: unexpected EOF`) and by re-probing the daemon, and reports
  `docker-daemon-lost` with the elapsed time.
- **A missing image is only claimed when the daemon can answer.** `docker image
  inspect` fails identically for "no such image" and "no daemon", so every step
  after the crash was reported as `image-not-present` with a `docker pull`
  instruction that would have changed nothing. That path now checks the daemon
  first and reports `docker-unavailable`.
- **The pipeline stops when the daemon goes.** Remaining steps are recorded as
  `skipped — not attempted`, instead of four identical infra failures that read
  like independent findings.
- **Infrastructure failures never reach the LLM diagnoser.** Handed a log full of
  the artifact's own healthy output, the model explained the *artifact* — it
  advised verifying a published image tag and speculated about the notebook
  hanging. The harness already knows these causes exactly, so it states them and
  asks nothing.
- **A harness error keeps the evidence of a container that did run.** The
  daemon-loss case now carries the log tail and the checkpointed notebook, the
  same way a timeout does; before, a 30-minute partial run was indistinguishable
  from one that never started.

### results vs the paper (advisory)

Until now a report could say "the code ran and produced its declared outputs"
but never touched the question a reviewer actually cares about: *do the numbers
still match the paper?* That stays a human judgement — but the harness can now
put the comparison in front of the human instead of making them do it cold.

- **New advisory check: produced results vs the paper's claims.** reprobe locates
  the paper two ways — a **PDF committed in the repo** (best: full text, no
  network) or a **DOI** taken from the manifest, `CITATION.cff`, the README or
  the archival pin. A DOI is resolved through OpenAlex to an open-access full
  text when one is genuinely downloadable, and to the abstract otherwise. A local
  LLM then compares claim by claim and the report renders a table of
  paper value vs reproduced value with a verdict of
  `match` / `mismatch` / `unclear` / `not-reported`.
- **It never grants a badge.** `results_reproduced` stays `not-evaluated`
  whatever the model says — the LLM is told it cannot change decisions, and that
  stays true. A `mismatch` only adds a line to "what was NOT checked" for the
  human. Every rendering is labelled advisory.
- **Coverage is stated, never implied.** The report says whether it compared
  against full text or *ABSTRACT ONLY*, because paywalled venues advertise an
  open-access PDF that then refuses automated requests (ACM returns 403), and an
  abstract states "significantly higher", not `F(1,16)=11.12`. Authors who want
  this check to be worth anything should commit the paper PDF or set
  `paper.pdf` in the manifest.
- **Bounded on every untrusted edge.** Only fixed metadata APIs are queried, with
  the DOI validated against the registered shape first; an advertised OA link
  must pass the SSRF guard, download under the byte cap, and actually begin with
  `%PDF` before it is parsed; PDF reading is capped by bytes, pages and
  characters and never raises. Paper text and the run's own output are both
  fenced as untrusted before reaching the model.
- Manifest gains `paper: {doi, pdf}`; PDF text extraction is the optional extra
  `pip install 'reprobe[paper]'` — without it the report says the PDF was **not
  read**, never that it matched.

### dependency & data provisioning

Real submissions failed for two mundane reasons: a needed R package wasn't in the
base image, and LFS-tracked datasets were never pulled. Both are now handled while
keeping the author analysis offline — the network stays in the sanctioned phases.

- **CRAN R packages installed automatically.** Detection statically discovers the
  R packages a repo needs (`library()`/`require()`/`requireNamespace()`/`pkg::`
  in `.R`/`.Rmd`/R-kernel notebooks, plus `DESCRIPTION` Imports/Depends, plus
  `setup.R`-style `install.packages(c(...))` lists — the only place on-demand
  dependencies like `FSA`/`Hmisc`/`rstatix` are ever named), and
  authors may also list them under `environment.r_packages` in the manifest. The
  **CRAN-available, not-already-present** subset is installed into `R_LIBS_USER`
  during the existing egress **install phase**; the author run still executes with
  `--network none`. Packages not on CRAN (e.g. a private package) are reported,
  never faked. Versions are pinned to a dated CRAN snapshot
  (`r.cran_snapshot` in `pins.yaml`, a Posit P3M date) for year-over-year
  reproducibility. Discovered names are validated to `[A-Za-z][A-Za-z0-9.]*` and
  the whole `install.packages()` call rides inside one single-quoted `-e`
  argument, so a hostile `library()` name cannot inject shell or R code.
  Two fixes make this actually build compiled packages: the dependency-install
  `/tmp` is now mounted **`exec`** (Docker's `--tmpfs` is `noexec` by default, so
  every source package's `./configure` previously failed with "exists but is not
  executable"), and the base-r image gains a **compiler toolchain**
  (`c-/cxx-/fortran-compiler`) so `Rcpp*`/`gmp`/`later`-style packages compile —
  rebuild it with `bash images/build-images.sh`. The CRAN step now also **exits
  non-zero when a CRAN-available package fails to build**, so the install phase is
  reported failed instead of a silent `ok`.
- **Author-declared datasets downloaded.** The manifest `data[]` array
  (`{path, source, checksum}`) is now consumed: each http(s) `source` is fetched
  into the run tree before the offline analysis, reusing `download()`'s byte cap,
  path containment, and checksum honesty, behind a hardened **SSRF guard** — the
  host must resolve to a public IP (loopback / link-local / `169.254.169.254` /
  RFC1918 and IPv4-mapped-IPv6 wrappers all refused), redirects are followed
  manually and re-checked per hop, and the validated IP is **pinned** for the
  connect so a name can't DNS-rebind to an internal address between check and use.
  Author data does not strengthen the Available badge.
- **Opt-in, hardened git-LFS (`--allow-lfs`).** Off by default (skip-smudge
  stays). When enabled, LFS data is pulled on the host through `run_git` (so
  `GIT_ALLOW_PROTOCOL` fences transports; `GIT_CONFIG_NOSYSTEM=1` now also set).
  The committed `.lfsconfig` is **neutralized** (renamed) before the pull rather
  than key-denylisted — git-lfs honors many endpoint/exec keys from it
  (`lfs.url`, `remote.*.lfsurl`, `lfs.pushurl`, custom transfer agents, and on old
  git-lfs `credential.helper`/`core.*`), so removing it and letting git-lfs derive
  the endpoint from the already-validated origin URL closes all of them at once.
  The origin host is re-checked public, and the aggregate declared LFS payload is
  byte-capped (git-lfs bypasses `download()`'s per-file cap). LFS objects are
  content-addressed, so pulled data is reproducibly pinned by the commit.
  (Residual: git-lfs still trusts the origin server's batch-API object hrefs —
  run `--allow-lfs` only on repos whose git host you trust.)

- **Base images republished as `2026.2`, and the lock is real now.** The base-r
  contents changed twice in this cycle while the tag stayed `2026.1`, so one tag
  named two different images — which breaks the promise that a stored report
  re-runs years later, since the digest it recorded no longer exists. `revision`
  is now `2` and the tags are `2026.2`; `2026.1` is left untouched for reports
  that already reference it. The runbook's rebuild rule now triggers on an
  `env.yaml` edit (not just a tag change) and requires bumping `revision` in the
  same edit. Related: `images/base-*/conda-lock.yml` are now actually **solved
  and committed** — four places claimed "the committed conda-lock.yml is the
  reproducibility pin" while no lock existed and both Dockerfiles silently fell
  back to the unpinned `env.yaml`.
- **Multi-step pipelines can earn the Functional candidate.** Detection
  broadcasts the manifest's `expected_outputs` onto every step, and a clean step
  producing none of them was marked `partial` — so a prep step that was never
  meant to produce the final artifacts failed `all_pass`, denied the Functional
  candidate and downgraded the verdict. `RunStep` now records whether its outputs
  were broadcast, and only step-declared outputs can make a step `partial`; a
  one-step plan still owns the manifest's outputs. Shipped with the guard that
  makes it safe: a pipeline where every step passes but **no** declared output is
  produced stays `runs-with-warnings` instead of becoming a green `runs`.
- **Phase disclosures are actually visible.** `environment.notes` — where the
  dependency-install, dataset-download and runtime-egress disclosures are
  written — was rendered by neither `report.md` nor `report.html`. The
  `--allow-net` statement ("badge confidence downgraded … this grants full egress
  for the run phase") was therefore invisible in the human-readable reports it
  exists to warn. Both renderers now emit it, and the egress disclosure is a
  **warning** rather than a note.
- **Declared install lists are scoped to the install call.** Harvesting every
  `c(...)` in a file that calls `install.packages` swept up unrelated character
  vectors: factor levels like `c("car","boot")` are real CRAN names and were
  installed for nothing, while `c("Male","Female")` became bogus "not on CRAN"
  noise. Only names reachable from an `install.packages()` argument are taken now
  — following the assignment chain (`install.packages(missing)` →
  `missing <- pkgs[…]` → `pkgs <- c(…)`).
- **The R version listing survives a failed install.** The phase runs under
  `set -e`, so the CRAN step's non-zero exit aborted the shell before the trailing
  `installed.packages()` listing could run — losing the record of what *is*
  installed in exactly the run a chair needs to diagnose. The CRAN script now
  prints it before quitting.
- **A submission can be re-run.** Every fetch now starts from a pristine
  `work/<sid>/src/`. Previously a second run of the same submission failed
  outright — `git clone` refused the existing directory ("destination path
  already exists and is not an empty directory"), so the work dir had to be
  deleted by hand, and `batch --resume` hit the same wall on exactly the
  `fetch-failed` submissions it exists to retry. The local fetcher had the
  quieter half: `copytree(dirs_exist_ok=True)` merged the old tree into the new
  one, so files deleted upstream lingered as ghosts. `src/` now uses the same
  freshness rule `run/` already had (Windows file-lock fallback to a uniquely
  named sibling instead of crashing mid-batch); `reprobe detect` too.

### security & robustness hardening

Findings from a full code review; the trust boundary is the fetch/detect stages
that handle untrusted submitter input on the host, *before* any container exists.

- **Git-clone host RCE closed (critical).** A crafted repo ref could select
  git's `ext::` remote-helper transport and run a command on the trusted
  orchestrator host. `run_git` now sets `GIT_ALLOW_PROTOCOL=http:https:git:ssh`
  (blocking `ext::`/`fd::`/`file::`), the git fetcher rejects refs that look like
  an option (`-…`) or carry a `::` transport marker or a non-network scheme, and
  the `clone` argv gets an explicit `--` end-of-options guard. Hostile-input
  tests added.
- **Host-DoS bounds on fetch.** `download()` enforces a byte cap (and rejects an
  oversized `Content-Length`); archive extraction rejects decompression bombs
  (declared-uncompressed-size and member-count caps) for both zip and tar; the
  anonymous-GitHub fetcher streams to disk instead of buffering the whole
  response in RAM.
- **Dataverse SSRF narrowed.** Dispatch now matches the actual host, not the
  substring `dataverse` appearing anywhere in the ref (which let an internal
  address route through the download path).
- **Untrusted-tree scan hardened.** Detection walks the fetched repo with
  `followlinks=False` (no symlink loops/escapes) and a file-count cap, so a
  hostile deposit can't hang the harness.
- **Manifest schema now ships in the wheel.** The JSON Schema moved under
  `reprobe/schemas/` and loads via `importlib.resources`; a non-editable install
  previously skipped schema validation of untrusted manifests silently.
- **Smaller hardening:** advisory-LLM `summarize()` now fences the report like
  the other roles; `badges.csv` neutralizes spreadsheet formula injection;
  `_read_refs` strips a UTF-8 BOM and no longer crashes on an empty CSV; the
  manifest `dependencies` filename is shell-quoted before the install phase; the
  Markdown report neutralizes raw HTML in untrusted free-text; log tails are read
  from a bounded window instead of loading the whole (uncapped) log into memory;
  digest pinning records every base image used in a mixed python+R run.

## 0.2.0 — chair quality-of-life wave

- **`reprobe pull`:** one-command new-machine bootstrap — pulls the pinned
  base images + smoke image from pins.yaml (controller stays build-only). The
  GitHub Action now uses it, and sets `REPROBE_CONFIG_DIR` to its own checkout
  (a non-editable pip install carries no `config/`, so doctor/run on a stock
  runner previously could not resolve pins.yaml).
- **Non-code artifact classification:** detection now inventories video /
  audio / dataset / document / 3D-model files (the AutoUI submission-form
  categories). A media-only deposit reads as what it is instead of
  "artifact types: (none)"; `artifact_types`, reports, the detect CLI, and a
  new dashboard **Types** column carry it. Advisory only — never affects badge
  decisions, never schedules a step; Unity project trees are excluded (engine
  assets are not research artifacts).
- **`reprobe batch --resume`:** reuses finished per-submission reports and
  retries only `fetch-failed` / `infra-error` ones — an interrupted season no
  longer restarts from zero.
- **`badges.csv`:** flat per-submission export (badges, FAIR, verdict, types,
  triage flags) next to `badges.json`, for spreadsheet reconciliation.
- **Feedback for authors:** every `report.md` now includes a copy-pasteable
  block after the badge section, restating only machine-checked facts.
- **Golden-report regression:** `reprobe doctor --golden` replays the bundled
  fixtures through the dry-run pipeline and diffs a machine-independent slice
  against `tests/golden/expected.json` (regenerate intentionally via
  `python -m reprobe.golden --update`); enforced in CI by the test suite. This
  ships the DESIGN §11 Phase-5 item.
- **Doctor digest advisories:** non-failing warnings when
  `base_images.micromamba_base` / `llm.ollama_image` are tag-only (pins.yaml
  asks for `@sha256:` digests after first pull).
- **Dashboard `no-checksum` triage flag** now actually emitted (the runbook
  documented it; the code never set it); flag logic shared with `badges.csv`.

## 0.1.1 — fix wave (post-review hardening)

- **Version stamped:** `__version__`/pyproject bumped to 0.1.1 (reports embed
  `harness_version`; it previously still said 0.1.0).
- **`doctor --smoke` exit code is now honest:** a failed smoke test fails the
  command (it previously exited 0). The pins-declared smoke image is pulled
  automatically when absent, so the smoke works on a fresh machine; author-code
  images are still never auto-pulled.
- **GitHub Action pulls the pinned base images** (read from the action's own
  `pins.yaml`) before `reprobe doctor` — on a stock runner doctor previously
  always failed.
- **image-not-present guidance:** doctor and the sandbox error now suggest
  `docker pull <published image>` first; building locally is the alternative.
- **DESIGN.md drift fixes:** §9.2 wrongly listed a bare commit SHA as an
  archival pin (code/config/README correctly treat it as candidate-only); the
  Action usage example still pointed at the old `autoui` namespace.

- **Python 3.13 is the default runtime** (was 3.11): `base-py` env, controller
  image, `fetch.fallback_python_image`, and the GitHub Action.
- **Harness now requires Python ≥ 3.11** (`requires-python`, was `>=3.10`): drops
  the oldest interpreter for the chair's orchestrator and moves the floor toward
  the safe `tarfile.extractall(filter="data")` backport (the manual member
  validator still covers 3.11.0–3.11.3).
- **GitHub Action:** installs reprobe from the action's own checkout
  (`$GITHUB_ACTION_PATH`), never the caller's workspace (which may hold an
  untrusted submission); `reprobe doctor` failures now fail the job instead of
  being swallowed by `|| true`.
- **docker-compose:** Ollama image pinned (new `llm.ollama_image` key in
  pins.yaml) instead of `:latest`; model pull parameterized via
  `REPROBE_LLM_MODEL` (default kept in sync with `llm.model`); model-pull now
  waits on an Ollama healthcheck instead of racing container start.
- **images/build-images.sh:** builds the controller image (repo-root context);
  no longer tells the chair to record local `.Id` digests in pins.yaml — the
  committed `conda-lock.yml` is the reproducibility pin for local builds.
- **CI:** new `.github/workflows/test.yml` runs the daemon-free unit suite on
  Python 3.11/3.13.
- **Docs truth pass:** removed the false "CI rebuilds images" claim (manual
  `images/build-images.sh` until the Phase-2 workflow ships); marked
  `reprobe unity-refresh` as Phase 3 / not implemented; trimmed dashboard
  triage flags to what the code emits (`warnings`, `anonymized`,
  `no-checksum`); README model name corrected to Gemma 4 (e4b); DESIGN §10 pin
  keys now match pins.yaml; runbook warns that controller mode's Docker-socket
  mount is host-root-equivalent.
- **Config honesty:** `limits.yaml` `allow_net_hosts` now states plainly that
  it is declared but not yet enforced.

## 0.1.0 — MVP (Phase 0 + Phase 1)

Initial scaffold of the AutoUI open-data reproducibility harness.

- **Safety substrate:** single `docker_exec` chokepoint; full sandbox envelope
  (`--network none`, non-root, `--cap-drop ALL`, `--read-only`, tmpfs, pids/mem/cpu
  caps, host-side hard timeout). Chokepoint enforced by a lint test.
- **Pipeline:** fetch → detect → plan-env → run → assess → report orchestrator.
- **Fetchers:** git hosts, Zenodo, figshare, Dryad, OSF (+ view-only tokens),
  Dataverse, Software Heritage (SWHID/vault), anonymous.4open.science, local
  paths, and resolvable DOIs (doi.org follow + re-dispatch).
- **Detection:** deterministic signatures + `autoui-repro.yml` / `codecheck.yml`
  manifest; LLM proposes alternative ordering only when ambiguous (advisory).
- **Runners:** python, jupyter (papermill/nbconvert), r, rmarkdown, unity (T0
  structural). Pluggable via entry points.
- **Local LLM:** Ollama + Gemma 4 (e4b), advisory roles only, data-in/JSON-out,
  `--no-llm` fully functional.
- **Reporting:** JSON + Markdown + single-file HTML; ACM/FAIR badge mapping
  (grant Available only, propose Functional); batch dashboard.
- **Reusability:** all knobs in `config/*.yaml`; `pins.yaml` is the yearly edit.
- Test suite: sandbox flags, detection, badges, guard, chokepoint, rendering.

### Not yet (see docs/DESIGN.md §11)
Phase 2: repo2docker fallback, FAIR refinements. Real base-image build (heavy
DS/R stacks). Unity T1/T2.
Phase 3: Unity T1 compile / T2 build (needs a Unity seat).
Phase 4/5: LLM polish, `doctor` golden-fixture regression, base-image publishing.
