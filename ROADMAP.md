# Cuppa roadmap

Living roadmap for **large features** in the cuppa repository.
Use this document to see what is shipped today, what is planned next, and what is explicitly out of scope.

**Audience:** maintainers and AI agents working on cuppa.
**Canonical product docs:** [https://ja11sop.github.io/cuppa/](https://ja11sop.github.io/cuppa/) under `docs/`.
**Agent notes:** [`AGENTS.md`](AGENTS.md).
**Release notes:** [`CHANGELOG.md`](CHANGELOG.md) (Keep a Changelog; SemVer via `cuppa/VERSION`).
**Design notes behind these entries:** [`design/README.md`](design/README.md).

When code and this roadmap disagree on *current* behaviour, **code and the Antora docs are authoritative**; update this file in the same change.

**As of:** 2026-11-30

---

## 1.17.0 cycle focus (open)

Minor cycle after **1.16.0**. Internal/side fixture actions and shareable
Antora supplemental UI are the near-term candidates; CMake Option E and
longer-running deferred items stay on the backlog as capacity allows.

| Area | Status in 1.17.0 |
|------|------------------|
| Internal / side actions (fixture graph) | **Candidate** — nodes pulled only by `Requires`/`Depends`, not `NotifyProgress`/`Finished`; keep `Run`/`Command` progress semantics — [`internal-side-actions.md`](design/plans/internal-side-actions.md) |
| Shareable Antora supplemental UI repo | **Candidate** — extract candy for multi-repo reuse; Cuppa keeps themes — [`antora-supplemental-ui-repo.md`](design/plans/antora-supplemental-ui-repo.md) |
| GitLab CMake staging / drive CMake | **Carry-forward** — Option E inplace + publish-cli: [`cmake-drive-and-package-staging.md`](design/plans/cmake-drive-and-package-staging.md) |
| Boost package identity (`-patched` / `-clean`) | **Deferred** — [`boost-updates.md`](design/plans/boost-updates.md) |
| Sconscript dynamic `Import(name)` / MSVC `/Fd` under `--parallel` | **Deferred** |

---

## 1.16.0 cycle focus (shipped 2026-11-30)

Minor cycle after **1.15.0**. Ships the package-runtime stage RPATH dual-action
fix ([#420](https://github.com/ja11sop/cuppa/pull/420)). Internal/side actions
and Antora supplemental UI extract carried to **1.17.0**; CMake Option E and
longer-running deferred items stay on the backlog.

| Area | Status in 1.16.0 |
|------|------------------|
| Package stage RPATH duplicate Build | **Shipped** — `Program()` `LINKFLAGS` carries `$ORIGIN` / `$ORIGIN/lib` so a second Build of the same target keeps an identical action — [#420](https://github.com/ja11sop/cuppa/pull/420) — [`package-runtime-deploy.md`](design/archive/package-runtime-deploy.md) |
| Internal / side actions (fixture graph) | **Carry-forward** → **1.17.0** — [`internal-side-actions.md`](design/plans/internal-side-actions.md) |
| Shareable Antora supplemental UI repo | **Carry-forward** → **1.17.0** — [`antora-supplemental-ui-repo.md`](design/plans/antora-supplemental-ui-repo.md) |
| GitLab CMake staging / drive CMake | **Carry-forward** — Option E inplace + publish-cli: [`cmake-drive-and-package-staging.md`](design/plans/cmake-drive-and-package-staging.md) |
| Boost package identity (`-patched` / `-clean`) | **Deferred** — [`boost-updates.md`](design/plans/boost-updates.md) |
| Sconscript dynamic `Import(name)` / MSVC `/Fd` under `--parallel` | **Deferred** |

---

## 1.15.0 cycle focus (shipped 2026-11-29)

Minor cycle after **1.14.2**. Durable CI console progress, pkg-config search
path for package deps, package runtime stage/collect, structured `cuppa help`
/ `--help-topic=`, and the terse+`-j` spurious-rebuild fix; design plans under
`design/archive/`. Internal/side actions and supplemental-ui extract carried
to **1.17.0**.

| Area | Status in 1.15.0 |
|------|------------------|
| CI / non-interactive console progress | **Shipped** — durable transcript on the pipe when `CUPPA_STDOUT_IS_TTY=0`; no `/dev/tty` sticky; launcher flush; interactive UX unchanged — [`ci-console-progress.md`](design/archive/ci-console-progress.md) |
| Pkg-config search path for package deps | **Shipped** — compose `--with-path` from the traveling closure; Antora `pkg_config_dir` vs `use_libs` — [#411](https://github.com/ja11sop/cuppa/pull/411) — [`pkgconfig-dependency-search-path.md`](design/archive/pkgconfig-dependency-search-path.md) |
| Package runtime stage / collect | **Shipped** — `StagePackageLibraries` / `CollectPackageLibraries` (copy) + default-on `env.Build` (`stage_package_libraries=False` to disable) — [#413](https://github.com/ja11sop/cuppa/pull/413) — [`package-runtime-deploy.md`](design/archive/package-runtime-deploy.md) |
| Topic / group / single-option `--help` | **Shipped** — additive `cuppa help` / `--help-topic=` (macros, tip nest, Antora map, opt-in pager, fuzzy); bare `--help` stays SCons dump + trailer — [#416](https://github.com/ja11sop/cuppa/pull/416) — [`cli-help-topics.md`](design/archive/cli-help-topics.md) |
| SCons `-j` spurious rebuilds on large C++ graphs | **Shipped** — skip terse `is_up_to_date` lookahead when `num_jobs > 1` — [#415](https://github.com/ja11sop/cuppa/pull/415) — [`parallel-scons-large-graph-rebuilds.md`](design/archive/parallel-scons-large-graph-rebuilds.md) |
| Shareable Antora supplemental UI repo | **Proposal** (carry-forward) — [`antora-supplemental-ui-repo.md`](design/plans/antora-supplemental-ui-repo.md) |
| Internal / side actions (fixture graph) | **Proposal** (carry-forward) — [`internal-side-actions.md`](design/plans/internal-side-actions.md) |
| GitLab CMake staging / drive CMake | **Carry-forward** — Option E inplace + publish-cli: [`cmake-drive-and-package-staging.md`](design/plans/cmake-drive-and-package-staging.md) |
| Boost package identity (`-patched` / `-clean`) | **Deferred** — [`boost-updates.md`](design/plans/boost-updates.md) |
| Sconscript dynamic `Import(name)` / MSVC `/Fd` under `--parallel` | **Deferred** |

---

## 1.14.2 cycle focus (shipped 2026-11-14)

Patch cycle after **1.14.1**. `--show-global-conf`, conf-show labels for
`gitlab_package_latest_*`, storage-legacy / CONFIGURE banner polish; design
plans under `design/archive/`. Topic help and supplemental-ui extract carried
to **1.15.0**.

| Area | Status in 1.14.2 |
|------|------------------|
| `--show-global-conf` | **Shipped** — [#407](https://github.com/ja11sop/cuppa/pull/407); inspect `~/.cuppaconfig` alone (pair with `--show-conf`) — [`show-global-conf.md`](design/archive/show-global-conf.md) |
| Conf-show labels for `gitlab_package_latest_*` | **Shipped** — [#407](https://github.com/ja11sop/cuppa/pull/407); display-only mapping under the equivalent `cuppa -D` line; remember-time label sidecar — [`show-conf-latest-labels.md`](design/archive/show-conf-latest-labels.md) |
| Topic / group / single-option `--help` | **Shipped in 1.15.0** — [`cli-help-topics.md`](design/archive/cli-help-topics.md) |
| Shareable Antora supplemental UI repo | **Carry-forward** → **1.15.0** — [`antora-supplemental-ui-repo.md`](design/plans/antora-supplemental-ui-repo.md) |
| SCons `-j` spurious rebuilds on large C++ graphs | **Shipped in 1.15.0** — [`parallel-scons-large-graph-rebuilds.md`](design/archive/parallel-scons-large-graph-rebuilds.md) |
| GitLab CMake staging / drive CMake | **Carry-forward** — Option E inplace + publish-cli: [`cmake-drive-and-package-staging.md`](design/plans/cmake-drive-and-package-staging.md) |
| Boost package identity (`-patched` / `-clean`) | **Deferred** — [`boost-updates.md`](design/plans/boost-updates.md) |
| Sconscript dynamic `Import(name)` / MSVC `/Fd` under `--parallel` | **Deferred** |

---

## 1.14.1 cycle focus (shipped 2026-11-13)

Patch cycle after **1.14.0**. Sticky terse `[....]` for long test / `env.Run`
children, CONOUT$ POSIX hygiene, and Antora NOTE for SCons `-j` spurious
rebuilds on large graphs; design plan under `design/archive/`.

| Area | Status in 1.14.1 |
|------|------------------|
| Terse test / Run keep-heartbeat | **Shipped** — [#405](https://github.com/ja11sop/cuppa/pull/405); sticky `running-test` / process captions no longer blank for the child lifetime — [`terse-test-keep-heartbeat.md`](design/archive/terse-test-keep-heartbeat.md) |
| SCons `-j` spurious rebuilds on large C++ graphs | **Shipped in 1.15.0** — [#415](https://github.com/ja11sop/cuppa/pull/415) — [`parallel-scons-large-graph-rebuilds.md`](design/archive/parallel-scons-large-graph-rebuilds.md) |
| GitLab CMake staging / drive CMake | **Carry-forward** — Option E inplace + publish-cli: [`cmake-drive-and-package-staging.md`](design/plans/cmake-drive-and-package-staging.md) |
| Boost package identity (`-patched` / `-clean`) | **Deferred** — [`boost-updates.md`](design/plans/boost-updates.md) |
| Sconscript dynamic `Import(name)` / MSVC `/Fd` under `--parallel` | **Deferred** |

---

## 1.14.0 cycle focus (shipped 2026-11-13)

Minor cycle after **1.13.0**. `--deep-clean`, package public defines + download
freshness, Options Error trees, coverage parallel, console heartbeat polish,
quiet/terse shear fixes, and action-tally integrity shipped; design plans under
`design/archive/`.

| Area | Status in 1.14.0 |
|------|------------------|
| Cascade option-compat / early refuse | **Shipped** — [#390](https://github.com/ja11sop/cuppa/pull/390); `check_options` + Options Error trees supersede soak leftover `opt-compat-early` — [`console-stop-error-reporting.md`](design/archive/console-stop-error-reporting.md) |
| Artefact removal / `deep-clean` [#135](https://github.com/ja11sop/cuppa/issues/135) | **Shipped** — [#399](https://github.com/ja11sop/cuppa/pull/399); `--deep-clean` + Boost/CMake native clean + terse `[clean]` summary; extract `b2` kept on `-c`, removed on `--deep-clean` — [`deep-clean.md`](design/archive/deep-clean.md) |
| Coverage parallel (`GCOV_PREFIX`) | **Shipped** — `--cov --test --parallel` is supported; per-test notes and per-program reports; the configure warning is removed — [`coverage-parallel.md`](design/archive/coverage-parallel.md) |
| Terse heartbeat chase | **Shipped** — [#395](https://github.com/ja11sop/cuppa/pull/395); dwell off; sticky chase-back preserves ECG phase — [`terse-heartbeat-chase.md`](design/archive/terse-heartbeat-chase.md) |
| Quiet heartbeat at exit | **Shipped** — [#393](https://github.com/ja11sop/cuppa/pull/393); exit promotes the last event INFO to a durable line and clears the status row — [`quiet-heartbeat-exit.md`](design/archive/quiet-heartbeat-exit.md) |
| Unverified registry `latest` | **Shipped** — consume reuses a remembered extract when the check cannot run. Terse keeps that on the `[version]` row. Normal output warns once at the decision. 404 and publish stay hard stops — [`unverified-latest.md`](design/archive/unverified-latest.md) |
| Package public compile defines | **Shipped** — `public_defines` on `BuildWith`, relocatable `.pc` after `CMakeInstall`, traveling `library_prefix` and `pkg_config_dir` — [#388](https://github.com/ja11sop/cuppa/pull/388) — [`package-public-defines.md`](design/archive/package-public-defines.md) |
| Package download freshness | **Shipped** — online HEAD before reuse so same-version retags are picked up; `--refresh-downloads` stays force — [#389](https://github.com/ja11sop/cuppa/pull/389) — [`package-download-freshness.md`](design/archive/package-download-freshness.md) |
| Terse refresh ledger | **Shipped** — [#397](https://github.com/ja11sop/cuppa/pull/397); durable `→ [refresh]` after force re-download; demote Stored/Downloading INFO under terse — [`terse-refresh-ledger.md`](design/archive/terse-refresh-ledger.md) |
| Terse quiet/parallel shear | **Shipped** — [#403](https://github.com/ja11sop/cuppa/pull/403); durable lines clear sticky `[....]` under `-Q --parallel`; owned TTY / erase prefix — Fixed in CHANGELOG |
| Terse action tally | **Shipped** — [#404](https://github.com/ja11sop/cuppa/pull/404); remapped-executor reuse keeps closing checkpoints at N/N — [`terse-action-tally-shortfall.md`](design/archive/terse-action-tally-shortfall.md) |
| GitLab CMake staging / drive CMake | **Carry-forward** — Option E inplace + publish-cli: [`cmake-drive-and-package-staging.md`](design/plans/cmake-drive-and-package-staging.md) |
| Boost package identity (`-patched` / `-clean`) | **Deferred** — [`boost-updates.md`](design/plans/boost-updates.md) |
| Sconscript dynamic `Import(name)` / MSVC `/Fd` under `--parallel` | **Deferred** |

---

## 1.13.0 cycle focus (shipped 2026-10-29)

Minor cycle after **1.12.0**. GitLab package named library groups, cascade
consume/build/amend/tip-local, terse `[....]` / Ctrl-C `[stopped]`,
`--skip-location-update`, `--parallel=N`, and Clang 23 currency shipped;
design plans under `design/archive/`.

| Area | Status in 1.13.0 |
|------|------------------|
| GitLab package named lib groups | **Shipped** — [`gitlab-package-lib-groups.md`](design/archive/gitlab-package-lib-groups.md); [#373](https://github.com/ja11sop/cuppa/pull/373); [#279](https://github.com/ja11sop/cuppa/issues/279) |
| Cascade tip-local / amend / build-deps / consume | **Shipped** — [#373](https://github.com/ja11sop/cuppa/pull/373) / [#376](https://github.com/ja11sop/cuppa/pull/376); plans under [`design/archive/`](design/archive/) |
| Terse in-progress compile + heartbeat / Ctrl-C `[stopped]` | **Shipped** — [#375](https://github.com/ja11sop/cuppa/pull/375) / [#381](https://github.com/ja11sop/cuppa/pull/381); [`terse-build-action-heartbeat.md`](design/archive/terse-build-action-heartbeat.md) |
| Toolchain version currency | **Shipped** — [#377](https://github.com/ja11sop/cuppa/pull/377); [`toolchain-version-currency.md`](design/archive/toolchain-version-currency.md) |
| `--skip-location-update` | **Shipped** — [#379](https://github.com/ja11sop/cuppa/pull/379); [`skip-location-update.md`](design/archive/skip-location-update.md) |
| `--parallel=N` CLI | **Shipped** — [#378](https://github.com/ja11sop/cuppa/pull/378) / [#298](https://github.com/ja11sop/cuppa/issues/298); [`parallel-job-count.md`](design/archive/parallel-job-count.md) |
| StopError `0m` ANSI highlight leak | **Shipped** — [#383](https://github.com/ja11sop/cuppa/pull/383) |
| Cascade option-compat / early refuse | **Shipped in 1.14.0** — [#390](https://github.com/ja11sop/cuppa/pull/390) |
| GitLab CMake staging / drive CMake | **Partial** — carry-forward (E inplace + publish-cli) |
| Boost / `deep-clean` / `Import`/`/Fd` | **deep-clean shipped in 1.14.0** (#399); Boost identity / Import/`/Fd` still deferred |

---

## 1.12.0 cycle focus (shipped 2026-10-13)

Minor cycle after **1.11.0**. Console bundle, transfer progress, cascade rename /
consume UX, transitive packages + version ranges shipped; design plans under
`design/archive/`.

| Area | Status in 1.12.0 |
|------|------------------|
| Console bundle (log hygiene, `--info`, terse / native / locations, heartbeat) | **Shipped** — plans under [`design/archive/`](design/archive/) |
| Transfer / archive progress + write ownership | **Shipped** — [#360](https://github.com/ja11sop/cuppa/pull/360) |
| Cascade enable rename + consume UX | **Shipped** — [#361](https://github.com/ja11sop/cuppa/pull/361), [#366](https://github.com/ja11sop/cuppa/pull/366)–[#368](https://github.com/ja11sop/cuppa/pull/368) |
| Transitive GitLab packages + version ranges | **Shipped** — [#279](https://github.com/ja11sop/cuppa/issues/279); lib-groups follow-on → **1.13.0** |
| GitLab CMake staging / drive CMake | **Partial** — carry-forward to 1.13.0 (E inplace + publish-cli) |
| Boost package identity / artefacts [#135](https://github.com/ja11sop/cuppa/issues/135) / `Import`/`/Fd` | **Deferred** (still) |

---

## 1.11.0 cycle focus (shipped 2026-09-28)

Minor cycle after **1.10.0**. Package workflow + contributor gate shipped; design plans
for that work are **`shipped`** under `design/archive/`. Console bundle and other
deferred rows moved to **1.12.0**.

| Area | Status in 1.11.0 |
|------|------------------|
| Package cascade / develop-local / refresh-downloads / amend / use_libs defaults | **Shipped** — plans under [`design/archive/`](design/archive/) |
| Location `--stage-develop` + plan | **Shipped** — [#313](https://github.com/ja11sop/cuppa/pull/313) / [#315](https://github.com/ja11sop/cuppa/pull/315); [`stage-develop-locations.md`](design/archive/stage-develop-locations.md) |
| `cuppa.run` import/auto_enable objects + preferred names | **Shipped** — [#276](https://github.com/ja11sop/cuppa/issues/276); [`run-default-dependency-objects.md`](design/archive/run-default-dependency-objects.md) |
| List-deps requires closure + Option A scopes + docs hubs | **Shipped** — [`list-deps-requires-closure.md`](design/archive/list-deps-requires-closure.md) / [`dependencies-docs-four-hubs.md`](design/archive/dependencies-docs-four-hubs.md) |
| `scripts.local_gate` + modest xdist | **Shipped** — [#343](https://github.com/ja11sop/cuppa/pull/343) / [#344](https://github.com/ja11sop/cuppa/pull/344) |
| Transitive GitLab packages (deeper graph) | **MVP shipped in 1.11.0**; version ranges shipped in **1.12.0**; lib-groups remain |
| GitLab CMake staging / drive CMake | **Partial** — accessors, Option B, lean Option C, prefix helpers done; E inplace + publish-cli later; archive progress spun out (shipped in 1.12.0) |
| Console bundle (`--terse-output`, log hygiene, `cuppa --info`) | **Shipped in 1.12.0** |
| Boost package identity (`-patched` / `-clean`) | **Still deferred** — [`boost-updates.md`](design/plans/boost-updates.md) |
| Artefact removal design [#135](https://github.com/ja11sop/cuppa/issues/135) | **Shipped in 1.14.0** (`deep-clean`) |
| Sconscript dynamic `Import(name)` / MSVC `/Fd` under `--parallel` | **Still deferred** |

---

## 1.10.0 cycle focus (shipped 2026-09-05)

Minor cycle after **1.9.1**. **`1.10.0`** is on PyPI / GitHub Releases (`v1.10.0`).

| Area | Status in 1.10.0 |
|------|------------------|
| GCC `--rel` LTO archiver / fat objects | [#262](https://github.com/ja11sop/cuppa/issues/262) / [#266](https://github.com/ja11sop/cuppa/pull/266) |
| `--cxx-disable-lto` + Boost `STATICLIBS` order (spurious re-links) | [#268](https://github.com/ja11sop/cuppa/pull/268); [#267](https://github.com/ja11sop/cuppa/issues/267) / [#269](https://github.com/ja11sop/cuppa/pull/269) |
| BuildWith dependency resolve + Quince | [`dependency-resolve.md`](design/archive/dependency-resolve.md); [#250](https://github.com/ja11sop/cuppa/issues/250) / [#270](https://github.com/ja11sop/cuppa/pull/270) |
| GitLab package `latest` + consume docs | [`gitlab-package-latest.md`](design/archive/gitlab-package-latest.md); [#271](https://github.com/ja11sop/cuppa/issues/271) / [#272](https://github.com/ja11sop/cuppa/pull/272) |

**Deferred to 1.11.0:** `default_dependencies` objects; [#209](https://github.com/ja11sop/cuppa/issues/209); [#135](https://github.com/ja11sop/cuppa/issues/135); console bundle; Boost package identity.

---

## 1.9.1 cycle focus (shipped 2026-09-04)

Patch follow-ons after **1.9.0**. **`1.9.1`** is on PyPI / GitHub Releases (`v1.9.1`).

| Area | Status in 1.9.1 |
|------|-----------------|
| Pages deploy from Actions **publish** | Shipped [#258](https://github.com/ja11sop/cuppa/pull/258) — `GITHUB_TOKEN` GitHub Releases do not start `docs.yml` |
| Profiles report links to published rule docs | Shipped — `/cuppa/latest/cxx-profiles/…` ([#261](https://github.com/ja11sop/cuppa/issues/261) / [#260](https://github.com/ja11sop/cuppa/pull/260)) |
| Coverage vs `--parallel` | Shipped [#263](https://github.com/ja11sop/cuppa/pull/263) / [#236](https://github.com/ja11sop/cuppa/issues/236); analysis [`coverage-parallel.md`](design/archive/coverage-parallel.md) |

---

## 1.9.0 cycle focus (shipped 2026-09-03)

Cycle opened with docs/site and Profiles follow-ons; identity slices A–C closed the `tc-identity-coarsen` umbrella ([#243](https://github.com/ja11sop/cuppa/issues/243)). **`1.9.0`** is on PyPI / GitHub Releases (`v1.9.0`).

| Area | Status in 1.9.0 |
|------|-----------------|
| Public docs `/latest/` + agent `llms.txt` corpus | Shipped [#238](https://github.com/ja11sop/cuppa/pull/238) |
| Methods hub/children + path/progress behaviour | Shipped [#234](https://github.com/ja11sop/cuppa/pull/234) |
| RecursiveGlob / GlobFiles parity | Shipped [#231](https://github.com/ja11sop/cuppa/pull/231) |
| Profiles `remote` links + inventory error-limit | Shipped [#219](https://github.com/ja11sop/cuppa/pull/219), [#225](https://github.com/ja11sop/cuppa/pull/225) |
| `--toolchain-identity` + GitLab consume/publish OS identity | Shipped [#242](https://github.com/ja11sop/cuppa/pull/242), [#244](https://github.com/ja11sop/cuppa/pull/244), [#245](https://github.com/ja11sop/cuppa/pull/245) |
| Profiles collate scope filter | Shipped [#246](https://github.com/ja11sop/cuppa/pull/246) / [#205](https://github.com/ja11sop/cuppa/issues/205) |
| Colourised Antora report samples | Shipped [#253](https://github.com/ja11sop/cuppa/pull/253) / [#252](https://github.com/ja11sop/cuppa/issues/252); [`colourised-doc-samples.md`](design/archive/colourised-doc-samples.md) |
| Boost.Test runners skip source Boost extract | Shipped [#249](https://github.com/ja11sop/cuppa/pull/249) / [#248](https://github.com/ja11sop/cuppa/issues/248) |
| Package staging for generated VariantDir lib dirs | Shipped [#256](https://github.com/ja11sop/cuppa/pull/256) / [#255](https://github.com/ja11sop/cuppa/issues/255) |

**Larger follow-ons are listed under the 1.11.0 cycle.**

---

## 1.8.1 cycle focus (shipped)

Cycle opened with [#212](https://github.com/ja11sop/cuppa/pull/212) / [#214](https://github.com/ja11sop/cuppa/pull/214); **`1.8.1`** closes after the prepare PR merges and Actions **publish** runs.

| Area | Shipped in 1.8.1 |
|------|------------------|
| Subprocess env exports + `--inherit-process-env` | [#211](https://github.com/ja11sop/cuppa/issues/211) / [#212](https://github.com/ja11sop/cuppa/pull/212) |
| Compile object paths under `working/` (nested basenames) | [#213](https://github.com/ja11sop/cuppa/issues/213) / [#214](https://github.com/ja11sop/cuppa/pull/214) |
| Profiles report fixes (inventory Progress ordering, link style, source links) | [#214](https://github.com/ja11sop/cuppa/pull/214); [#215](https://github.com/ja11sop/cuppa/issues/215) |

**Deferred to 1.8.2+:** console bundle (`--terse-output`, log hygiene, `cuppa --info` — see plans under Build console output); Boost package identity slices ([`boost-updates.md`](design/plans/boost-updates.md)); GitLab CMake staging ([#209](https://github.com/ja11sop/cuppa/issues/209)); optional `--native-output`; docs-only Antora UI / methods split; **sconscript export/sharing** ([`sconscript-exports.md`](design/archive/sconscript-exports.md)); CMake migration guide ([`cmake-to-cuppa-migration.md`](design/plans/cmake-to-cuppa-migration.md)).

---

## 1.8.0 cycle focus (shipped 2026-08-17)

| Area | Shipped in 1.8.0 |
|------|------------------|
| C++ Profiles violation report | Slices A–H, E, F-min ([#196](https://github.com/ja11sop/cuppa/pull/196), [#198](https://github.com/ja11sop/cuppa/pull/198)); inventory mode / Collate semantics ([#203](https://github.com/ja11sop/cuppa/pull/203) / [#199](https://github.com/ja11sop/cuppa/issues/199)) |
| `--artefacts-root`, `--list-available-reports`, `env.CollateCxxProfilesIndex()` | [#198](https://github.com/ja11sop/cuppa/pull/198) |
| Boost latest persistence + online scrape | [#201](https://github.com/ja11sop/cuppa/issues/201) / [#202](https://github.com/ja11sop/cuppa/pull/202) |
| `boost_package.use_libs` no source Boost pull | [#206](https://github.com/ja11sop/cuppa/issues/206) / [#207](https://github.com/ja11sop/cuppa/pull/207) |
| GitLab publish skip retar (``.packaged`` stamp) | [#204](https://github.com/ja11sop/cuppa/issues/204) / [#208](https://github.com/ja11sop/cuppa/pull/208) |

---

## How to use this document

| Section | Purpose |
|---------|---------|
| Feature sections below | One major product area each |
| **Today** | Shipped capability (matrix or summary) |
| **Planned / potential** | Follow-on work, vendor waits, deferred items |
| **Out of scope** | Explicit non-goals so agents do not re-open them without intent |

Add new top-level `##` sections when starting other large efforts (for example packages, coverage UX, or new toolchain families). Keep each section self-contained: matrix of today, then planned work with short IDs.

---

## C++20 modules

Opt-in via `--cxx-modules` / `env.CxxModules()` (`--modules` / `env.Modules()` deprecated until cuppa 2.0).
Whether activation should become automatic (with `--cxx-modules` / `--no-modules` as overrides) is
worked out in [`design/plans/modules-activation.md`](design/plans/modules-activation.md).
User guide and Limits: `docs/modules/ROOT/pages/cxx-modules.adoc`.
Integration scenarios: `docs/modules/ROOT/pages/integration/test-modules.adoc`.
Companion canvas (optional): Cursor canvas `cxx-modules-status`.

### Today

| Feature | GCC | LLVM Clang | MSVC | Apple Clang | Notes |
|---------|-----|------------|------|-------------|-------|
| Named modules | Yes (14+) | Yes (16+) | Yes (toolset 14.2+ / `vc142+`) | No | Apple Clang fails clearly under `--modules`; use Homebrew LLVM on macOS |
| Interface / implementation partitions | Yes | Yes | Yes | No | MSVC uses `-interface` / `-internalPartition` as appropriate |
| Implementation units (`module M;`) | Yes | Yes | Yes | No | Ordinary objects consuming the primary BMI |
| Header units (`HeaderUnit`, `import "…"`, `import <…>`) | Yes | Yes | Yes | No | Spelling must match the declared form |
| `import std` / `import std.compat` | Yes (15+) | Yes (18+ + libc++) | Yes (14.3+ + `std.ixx`) | No | Dialect floor raised to C++23; `std` before `std.compat` |
| Private module fragments (`module :private;`) | No | Yes | n/a | No | GCC still unimplemented |
| Shared libraries with module interfaces | Yes | Yes | Yes | No | MSVC still needs ordinary DLL export (`__declspec(dllexport)` / `.def`) |
| Package BMI install + `ImportModules` | Yes | Yes | Yes | No | Toolchain-family BMIs only (`.gcm` / `.pcm` / `.ifc`); no cross-toolchain reuse |
| `--cov --modules` | Yes | Yes | No | No | MSVC coverage instrumentation not supported |
| `.ixx` interface suffix | Yes | Yes | Yes | No | Smoke-tested via `MODULE_SOURCE_SUFFIXES` |
| `env.Module` convenience method | Yes | Yes | Yes | No | Delegates to `Compile` / modules compile path |
| C++20 dialect floor | Yes | Yes | Yes | n/a | Honours the toolchain default (never lowers a dialect) and applies at the compile that uses modules |
| Product label | Opt-in | Opt-in | Opt-in | Rejected | Graduated from “experimental” in CLI help |
| CLI / methods | `--cxx-modules` / `env.CxxModules()` canonical; `--modules` / `env.Modules()` deprecated (2.0) | Yes | Yes | Yes | n/a | [#180](https://github.com/ja11sop/cuppa/pull/180) |

**CI coverage**

- Linux: full modules suite × `gcc`, `clang`+libstdc++, `clang`+libc++
- Windows: full integration with `CUPPA_TEST_TOOLCHAIN=vc`
- macOS: Homebrew LLVM + libc++ — named modules, header units, `Module` method, partitions, implementation units, `.ixx`, packaging, `import std`

**Key implementation files**

- `cuppa/cpp/module_scanner.py`, `cuppa/cpp/cxx_modules.py`
- `cuppa/toolchains/{gcc,clang,cl,cxx_modules_support}.py`
- `cuppa/methods/{modules,module,header_unit,import_modules}.py`
- `tests/unit/test_module_scanner.py`, `tests/integration/methods/test_modules.py`

**Scanner today:** line-oriented import/export detection with unit tests. It does **not** call `clang-scan-deps`. Macros / `#if` that invent imports remain an explicit Limit.

### Planned / potential

| ID | Work | Priority | Notes |
|----|------|----------|-------|
| `mod-scan-preamble` | Stop scanning a source at the end of its preamble | High | `scan_file` reads whole files today; prerequisite for any always-on scanning |
| `mod-scan-cache` | Cache scan results per path / mtime / size | High | Same sources are scanned by every `Compile` call that lists them |
| `mod-activate-evidence` | Activate the modules path on module sources / `Module` / `HeaderUnit` / `ImportModules` rather than a global flag, with `--modules` / `--no-modules` as overrides | Medium | Gated on read-phase timing; see [`design/plans/modules-activation.md`](design/plans/modules-activation.md) |
| `mod-gcc-flag-scope` | Give GCC `-fmodules` / `-fmodule-mapper=` to the compiles that need them instead of every TU | Medium | The only always-on compiler flag change among the three toolchains |
| `scan-deps` | Optional `clang-scan-deps` (or P1689) dependency backend | Medium | Flag or auto-detect; keep line scanner as fallback. Substantial: driver discovery, JSON graph merge, fallback path |
| `gcc-private` | Private module fragments on GCC | Later | Re-enable / unskip tests when GCC implements the feature |
| `apple-clang` | Apple Clang modules support | Later | Revisit only if Apple ships a usable scanner and reliable BMI flags |

### Stabilize / leave alone unless regressing

- GCC module mapper and Clang `-fmodule-output` paths
- BMI install under `final/modules/` + `module-map.json`
- Fail-on-too-old-toolchain policy for Linux modules integration tests
- Absolute `CXX` / `CC` + PATH prepend for Homebrew LLVM on macOS
- MSVC `c++23` / `c++2b` → `-std:c++latest` mapping where toolsets ignore `-std:c++23`

### Out of scope (modules)

| ID | Item | Reason |
|----|------|--------|
| `cross-bmi` | Cross-toolchain BMI packages | BMI formats are vendor-specific |
| `modules-default` | Routing every project through the modules compile path | Superseded by `mod-activate-evidence`: activate where there is evidence of modules, rather than for all builds |
| `apple-emulation` | Emulating Apple Clang modules without vendor support | Prefer fail-clearly |

Boost / package-registry packaging work is tracked separately from modules — see
[Boost source and packages](#boost-source-and-packages).

---

## C++ Profiles

Opt-in WG21 / experimental-Clang **Profiles** via `--cxx-profiles` / `--cxx-profiles-enforce=`
and `env.CxxProfiles()` / `env.CxxProfilesEnforce()`. Requires a Profiles-capable Clang archive
(`--toolchain-archive=` / `--clang-root=`). User guide:
[`docs/modules/ROOT/pages/cxx-profiles.adoc`](docs/modules/ROOT/pages/cxx-profiles.adoc).
Design (shipped): [`design/archive/cxx-profiles.md`](design/archive/cxx-profiles.md).
Umbrella: [#127](https://github.com/ja11sop/cuppa/issues/127) ([#177](https://github.com/ja11sop/cuppa/pull/177), [#180](https://github.com/ja11sop/cuppa/pull/180)).

### Today

| Capability | Status |
|------------|--------|
| `--cxx-profiles` → `-fprofiles` (probed; StopError when unsupported) | Yes |
| `--cxx-profiles-enforce=` (native flags or `-include` inject; source composition) | Yes |
| `--cxx-disable-error-limit` / `--cxx-error-limit=N` / `--cxx-default-error-limit` (Clang/GCC; MSVC `cl` has no supported flag) | Yes (inventory implies unlimited on [#225](https://github.com/ja11sop/cuppa/pull/225)) |
| `--cxx-profiles-report` — HTML + JSON inventory, Overview context, variant roll-ups ([#196](https://github.com/ja11sop/cuppa/pull/196)) | Yes |
| `--reports-link-style=remote` + per-provider host lists ([#219](https://github.com/ja11sop/cuppa/pull/219)) | Yes |
| `env.CollateCxxProfilesIndex()`, `--list-available-reports`, British `--artefacts-root` ([#198](https://github.com/ja11sop/cuppa/pull/198)) | Yes |
| Smoke designator `std::init` on Alliance Clang | Yes |
| Integration smoke + unsupported-toolchain failure | Yes |

**Key implementation files**

- `cuppa/methods/cxx_profiles.py`, `cuppa/methods/cxx_error_limit.py`
- `cuppa/cpp/cxx_profiles.py`
- `cuppa/toolchains/{clang,gcc,cl}.py` — `profiles_*` and `error_limit_flags`
- `tests/unit/test_cxx_error_limit.py`, `tests/unit/test_cxx_profiles_method.py`
- `tests/integration/methods/test_cxx_profiles.py`

### Planned / potential

| ID | Work | Priority | Notes |
|----|------|----------|-------|
| `profiles-violation-report` | `prof-report-method-semantics` — implied `-i`, Progress decoupling, selective exit | High | **Shipped** [#203](https://github.com/ja11sop/cuppa/pull/203) / [#199](https://github.com/ja11sop/cuppa/issues/199) |
| `profiles-violation-report` | `prof-report-error-limit` — inventory implies unlimited per-TU diagnostic cap | High | **Shipped** [#225](https://github.com/ja11sop/cuppa/pull/225) / [#224](https://github.com/ja11sop/cuppa/issues/224); **1.9.0** |
| `profiles-violation-report` | `prof-report-remote-links` — per-repo `remote` HTML source links | High | **Shipped** [#219](https://github.com/ja11sop/cuppa/pull/219) / [#216](https://github.com/ja11sop/cuppa/issues/216); **1.9.0** |
| `profiles-violation-report` | `prof-report-scope-filter` — method-only index filter (union of declaring sconscripts) | High | **Shipped** [#246](https://github.com/ja11sop/cuppa/pull/246) / [#205](https://github.com/ja11sop/cuppa/issues/205); [`cxx-profiles-report.md`](design/plans/cxx-profiles-report.md) §Collate index scope filter |
| `profiles-violation-report` | `prof-report-artefacts` — full `--remove-artefacts` / declared artefact trees | Medium | Blocked on [#135](https://github.com/ja11sop/cuppa/issues/135); F-min discovery shipped in [#198](https://github.com/ja11sop/cuppa/pull/198) |
| `profiles-designators` | Additional profile names as Alliance Clang / WG21 stabilise | Medium | Cuppa passes opaque strings through |
| `profiles-native-enforce` | Wire `profiles_enforce_flags` when a compiler adds native enforce flags | Low | Hook exists; `-include` fallback remains |
| `profiles-carve-outs` | Build policy to skip session enforce on selected paths | Low | Separate from source attributes |
| `profiles-modules-require` | Import-site `profiles::require` with the modules graph | Later | No session-wide CLI |

### Out of scope (C++ Profiles)

| ID | Item | Reason |
|----|------|--------|
| `profiles-default` | Auto-enable Profiles on every Clang | Opt-in only |
| `profiles-require-cli` | Session `--cxx-profiles-require=` / `--cxx-profiles-suppress=` | Wrong locus for a cuppa CLI |
| `profiles-invent-flags` | Required native `-fprofile-enforce` before it exists | Map when real; inject until then |

---

## Boost source and packages

Goal: source `boost` and GitLab `boost_package` stay interchangeable at the sconscript
(`use_libs`) while patch status is an honest identity — especially for prebuilt packages, which
are patched by default.

Design: [`design/plans/boost-updates.md`](design/plans/boost-updates.md).

### Today

| Capability | Status |
|------------|--------|
| Source `--boost-patched` selects `patched/` vs `clean/` under one extract | Yes (alias `--boost-patch-boost-test`) |
| Source remove/purge is selection-scoped per home | Yes ([#144](https://github.com/ja11sop/cuppa/pull/144)) |
| `boost_package.define(..., patched=True)` default | Yes — compile define + `patched_test()` only |
| Package archive / extract / version distinguish patched vs clean | No — same `boost` + `1.91` + tool variant |
| Package `use_libs` passes `patched_test=` into library deps | No |
| `boost_package.use_libs` does not invoke built-in source `boost` for ≥ 1.89 `system` drop | Yes ([#206](https://github.com/ja11sop/cuppa/issues/206) / [#207](https://github.com/ja11sop/cuppa/pull/207)) |
| Boost.Test runners prefer `boost_package` and do not extract source Boost | Yes ([#249](https://github.com/ja11sop/cuppa/pull/249) / [#248](https://github.com/ja11sop/cuppa/issues/248)) |
| Persist Boost latest for offline reuse (`boost_latest_version`, downloads-root–scoped) | Yes — [#171](https://github.com/ja11sop/cuppa/issues/171) / [#170](https://github.com/ja11sop/cuppa/pull/170); unpinned online scrape fix [#201](https://github.com/ja11sop/cuppa/issues/201); design [`boost-latest-persistence.md`](design/archive/boost-latest-persistence.md) |

### Planned / potential

| ID | Work | Priority | Notes |
|----|------|----------|-------|
| `boost-latest-persist` | Persist higher downloaded latest; offline reads stored then compiled-in; unpinned online scrape ([#201](https://github.com/ja11sop/cuppa/issues/201)) | High | Done — [#171](https://github.com/ja11sop/cuppa/issues/171) / [#170](https://github.com/ja11sop/cuppa/pull/170) / [#201](https://github.com/ja11sop/cuppa/issues/201) |
| `gitlab-latest-unverified` | Consume `latest` when the registry check cannot run (expired token) but the remembered package is on disk | Medium | **Shipped in 1.14.0**. Warn once at the decision and reuse the pin. Not a new flag. No second line at the end. 404 and publish stay hard stops. [`unverified-latest.md`](design/archive/unverified-latest.md) |
| `package-public-defines` | A package carries its public compile defines; `BuildWith` applies them | Medium | **Shipped in 1.14.0**. `CMakeInstall` rewrites installed `.pc` files so `prefix=${pcfiledir}/...`, and `library_prefix` and `pkg_config_dir` travel. [#388](https://github.com/ja11sop/cuppa/pull/388). [`package-public-defines.md`](design/archive/package-public-defines.md) |
| `boost-pkg-version` | Canonical version `{base}-patched` / `{base}-clean`; publisher + resolve + `package_id` | High | Visible qualifier; avoids extract collision |
| `boost-pkg-compat` | Patched resolve falls back to unadorned `{base}`; clean does not | High | Existing registry tarballs are patched and unnamed |
| `boost-pkg-use-libs` | Package `use_libs` passes `patched_test=` | High | Parity with source Boost |
| `boost-test-runner-no-source` | Test runners prefer `boost_package`; no source extract on first test | High | **Shipped** [#249](https://github.com/ja11sop/cuppa/pull/249) / [#248](https://github.com/ja11sop/cuppa/issues/248) |
| `boost-quince-package` | Quince uses session `boost_package` when declared | High | [#250](https://github.com/ja11sop/cuppa/issues/250); [`boost-updates.md`](design/plans/boost-updates.md) §Quince |
| `boost-pkg-docs` | Document opposite defaults (source clean / package patched) and identity | Medium | `packages.adoc` / `dependencies.adoc` |
| `boost-pkg-flag` | Optional: `--boost-patched` selects among declared package flavours | Later | Not required if a project only consumes patched packages |

### Out of scope (Boost)

| ID | Item | Reason |
|----|------|--------|
| `boost-pkg-as-source-homes` | Two homes under one GitLab extract | Packages are whole prebuilt trees, not b2 stage layouts |
| `boost-src-two-downloads` | Separate tarballs for source clean vs patched | One upstream archive; patch is applied after extract |

---

## SCons Tool dependencies (#27)

Goal: make it trivial to wrap an existing **SCons Tool** so it appears as a normal Cuppa dependency (`env.BuildWith('…')`), with variants, toolchains, methods, and **pip-installable** discovery via `cuppa.dependency.plugins`.

In-tree references today: [`cuppa/dependencies/build_with_qt4.py`](cuppa/dependencies/build_with_qt4.py) and [`build_with_qt5.py`](cuppa/dependencies/build_with_qt5.py) — each detects an install, then calls `SCons.Script.Tool('qtN', toolpath=[…])(env)` inside `__call__`.

### Today

| Capability | Status |
|------------|--------|
| Hand-written Tool-backed deps (Qt4/Qt5) | Yes |
| `cuppa.dependency.plugins` entry points | Yes (construct loads them) |
| Generic Tool → dependency factory | No |
| Documented pip packaging for Tool wrappers | No |

### Planned / potential

| ID | Work | Priority | Notes |
|----|------|----------|-------|
| `scons-tool-dep` | Public `scons_tool_dependency(...)` (or equivalent) factory: name, Tool id, toolpath/location, prepare/after hooks; registers via `add_dependency` | High | Extract the Qt pattern without requiring Qt-specific detection in the core facility |
| `scons-tool-pip` | Docs + minimal example package: `setup.cfg` / `pyproject.toml` entry point under `cuppa.dependency.plugins`; install via `requirements.txt` | High | Same discovery path as other Cuppa plugins |
| `scons-tool-tests` | Unit test with a tiny fake Tool; optional integration smoke | High | No Qt install required in CI |
| `scons-tool-qt-migrate` | Optionally refactor in-tree Qt4/Qt5 onto the facility | Later | Keep Qt-specific pkg-config / `QTnDIR` detection as hooks, not in the generic core |

### Out of scope (SCons Tools)

| ID | Item | Reason |
|----|------|--------|
| `rewrite-tools` | Rewriting upstream SCons Tools as Cuppa-native code | Wrappers should consume Tools as-is |
| `auto-toolpath-scan` | Scanning the whole system for arbitrary Tools without declaration | Explicit name + toolpath/location keeps builds reproducible |

Tracked as GitHub issue [#27](https://github.com/ja11sop/cuppa/issues/27).

---

## Conan consumer integration (#29)

Goal: optional **Conan 2 consumer** support so projects can pull mainstream packages (fmt, OpenSSL, …) and apply them through `env.BuildWith`, without making Conan Cuppa’s orchestrator or replacing location/GitLab package deps.

Detailed exploration, trade-offs, and API sketches: [`design/archive/conan-consumer-plan.md`](design/archive/conan-consumer-plan.md) (consumer), [`design/archive/conan-publish-plan.md`](design/archive/conan-publish-plan.md) (producer).

### Today

| Capability | Status |
|------------|--------|
| `location_dependency` / git-style deps | Yes |
| GitLab `package_dependency` | Yes |
| Conan install → Cuppa env flags | Yes (optional; `conan_deps` / SConsDeps) |
| Conan export-pkg / upload of Cuppa-built libs | Yes (optional; `ConanPackagePublisher`) |
| Generated VariantDir `source_lib_dir` staging (GitLab + Conan) | Yes ([#256](https://github.com/ja11sop/cuppa/pull/256) / [#255](https://github.com/ja11sop/cuppa/issues/255)) |
| Conan modules/BMI (`modules/` + `module-map.json`) | Yes (optional; parity with GitLab generic) |

### Planned / potential

| ID | Work | Priority | Notes |
|----|------|----------|-------|
| `conan-spike` | Spike **SConsDeps** + `MergeFlags` + fmt hello (no pkg-config on happy path) | Done | Evidence locked generator for Phase 1 |
| `conan-consume` | `conan_deps` / `conan_dependency`; fingerprint cache + lock; runtime ENV; `BuildWith` | Done | Consumer only; Conan 2 + SConsDeps (`cuppa/build_with_conan.py`) |
| `conan-reuse` | Consume pre-run `conan install` output folder (`generators_folder`) | Done | Covered by MVP + `test_conan` integration |
| `conan-json` | Custom CuppaDeps/JSON only if SConsDeps proves insufficient | Later | Not on critical path |
| `conan-pkgconfig` | Document PkgConfigDeps as optional fallback | Later | Not MVP default |
| `conan-docs-pip` | Docs + example pip plugin (`examples/conan_fmt_plugin`) | Done | Entry point `cuppa.dependency.plugins`; covered by `test_conan` |
| `conan-integration` | Linux integration: install / generators_folder / shared `--test` / plugin / offline miss / publish | Done | `test_conan.py`; Linux CI installs Conan 2 |
| `conan-publish-spike` | Spike Cuppa-build → `export-pkg` → local-cache consumer round-trip | Done | Producer path evidence |
| `conan-publish` | `ConanPackagePublisher` + `PublishPackage`; settings; upload via `--publish-package` | Done | See [`design/archive/conan-publish-plan.md`](design/archive/conan-publish-plan.md) |
| `conan-publish-recipe` | Hand-written `conanfile=` override; `shared=`; generated `requires=` | Done | Components still deferred; see `conan-components` below |
| `conan-publish-modules` | Stage Cuppa `modules/` + BMI map in Conan packages; consumer `load_packaged_modules` | Done | Parity with GitLab generic `modules/` path |
| `conan-components` | First-class multi-target packages via `cpp_info.components` | Later | Flat `cpp_info.libs` covers single-target packages today; GitHub [#125](https://github.com/ja11sop/cuppa/issues/125) |
| `conan-windows-ci` | Install Conan 2 on the Windows job so `test_conan.py` runs under MSVC instead of skipping | Later | Needs a proven MSVC Conan profile; GitHub [#126](https://github.com/ja11sop/cuppa/issues/126) |

### Out of scope (Conan)

| ID | Item | Reason |
|----|------|--------|
| `conan-orchestrator` | Conan as primary build driver / required dependency manager | Cuppa stays the orchestrator |
| `conan1` | First-class Conan 1.x | Conan 2 only unless a thin shim appears later |
| `conancenter-vendor` | Hosting/mirroring ConanCenter inside Cuppa | Not a package host |
| `conan-cross-mvp` | Build vs host profiles / cross in Phase 1 | Host-only MVP |
| `conan-tool-requires` | `tool_requires` / codegen plugins in MVP | Document limitation; later |
| `conan-create-build` | `conan create` with `build()` invoking Cuppa/SCons | Fights orchestrator stance; use export-pkg |

Tracked as GitHub issue [#29](https://github.com/ja11sop/cuppa/issues/29).

---

## Coverage reporting and performance

Goal: keep the multi-toolchain coverage reports (per test, by sconscript, by source) while
making `--cov --test` cheap enough to run routinely on large codebases.

Measurements, analysis of the current implementation, and the ordered list of candidate changes:
[`design/plans/coverage-performance.md`](design/plans/coverage-performance.md).
Parallel `--cov --test` (what is feasible, `.gcda` sharing, 1.9.1 warning):
[`design/archive/coverage-parallel.md`](design/archive/coverage-parallel.md) / [#236](https://github.com/ja11sop/cuppa/issues/236).

### Today

| Capability | Status |
|------------|--------|
| Per-test gcovr HTML + JSON (GCC and Clang) | Yes |
| By-sconscript and master indexes, toolchains compared side by side | Yes |
| By-source union across tests (JSON preferred, HTML fallback) | Yes, always on |
| Per-phase timing of a coverage run | No |

**Measured, 2026-07-31** — a header-heavy consumer project (**project A**: 38 test sconscripts,
362 single-source test binaries, 545 headers), `--cov --test --offline` after a clean
`--cov --parallel` build: **8m32** without by-source, **7m43** with it. By-source is not the
bottleneck on that project; the earlier suspicion that it caused a 40 → 70 minute regression on
another project is unconfirmed.

### Planned / potential

| ID | Work | Priority | Notes |
|----|------|----------|-------|
| `cov-timing` | Opt-in per-phase timing (gcov, gcovr, union, page writing, collation) | High | Nothing else should be optimised before this exists |
| `cov-once-per-test` | Run gcovr once per test binary instead of once per source file | Done in the `GCOV_PREFIX` slice | gcovr runs after the per-source `gcov` loop. HTML goes to `gcov-data/{program}/gcovr` so a shorter name cannot take a longer one's pages |
| `cov-version-cache` | Cache the gcovr version instead of probing per report | Low | One subprocess per report today |
| `cov-union-once` | Share one union per toolchain between sconscript indexes and the master index | Medium | Same JSON is parsed at least twice per build |
| `cov-html-optional` | Make gcovr `--html-details` opt-in, with by-source as the browsing UI | Medium | Detail pages scale with tests × covered files and embed CSS each |
| `cov-union-incremental` | Cache the union on JSON mtime / size and skip unchanged work | Medium | Biggest win on repeat runs |
| `cov-branch-index` | Group branches by line once rather than scanning per line | Low | Removes an O(lines × branches) scan |
| `cov-second-project-ab` | Repeat the A/B measurement on the project the regression was reported from (**project B**) | High | Fewer, larger test binaries and much longer coverage runs than project A |
| `cov-gcov-prefix` | Per-test `GCOV_PREFIX` so parallel tests do not share `.gcda` | This slice | Test/benchmark spawn sets `gcov-data/{program}`; `gcov` runs in `gcov-run` with the `.gcno` linked beside that `.gcda`. The configure warning is removed — [`coverage-parallel.md`](design/archive/coverage-parallel.md) |

### Out of scope (coverage)

| ID | Item | Reason |
|----|------|--------|
| `cov-by-source-flag` | A permanent flag to disable by-source reporting | Measurement does not support it; make the report cheap instead. The temporary `--cov-by-source` used for the experiment has been reverted |
| `cov-parallel-gcovr` | Pass `gcovr -j` | Will not do. Cuppa runs `gcovr -g`, so `-j` is not running `gcov`, and under `--parallel` it only oversubscribes |
| `cov-msvc` | Coverage on MSVC | gcov-based; GCC and Clang only |

---

## Storage roots, listing, and removal

Goal: make the storage cuppa owns — the build tree, retrieved dependencies, cached downloads, and
local working copies used by `--develop` — something you can see and manage through cuppa, rather
than through `rm -rf` on paths you had to work out yourself.

The design, including the naming rationale, the safety model, and the sizing and inventory
mechanics: [`design/plans/removal-options.md`](design/plans/removal-options.md).

### Today

| Capability | Status |
|------------|--------|
| `--clean` removes the current variant's build outputs | Yes |
| `--list-develop` / `--update-develop` for the working copies `--develop` builds against | Yes — [#132](https://github.com/ja11sop/cuppa/issues/132); `--list-format=json` for develop — [#148](https://github.com/ja11sop/cuppa/issues/148) |
| `--clone-develop` / `--checkout-develop-branch` / `--reset-develop-branch` / `--location-base-branch` | Yes — [#154](https://github.com/ja11sop/cuppa/pull/154) (closes [#138](https://github.com/ja11sop/cuppa/issues/138) / [#153](https://github.com/ja11sop/cuppa/issues/153)) |
| Shared storage under `~/.cuppa`, named `--dependencies-root` / `--downloads-root`, with `--storage-root` to move both | Yes — [#133](https://github.com/ja11sop/cuppa/issues/133) / [#139](https://github.com/ja11sop/cuppa/pull/139) |
| Remove a whole build tree, a dependency, or a stale download | Builds: `--remove-builds` / `--remove-all-builds` ([#134](https://github.com/ja11sop/cuppa/issues/134) / [#140](https://github.com/ja11sop/cuppa/pull/140)); dependencies: `--remove-dependencies` / `--remove-all-dependencies` ([#142](https://github.com/ja11sop/cuppa/pull/142)), with selection-scoped archive product clean via `storage_clean` ([#143](https://github.com/ja11sop/cuppa/pull/143)); downloads: `--purge-dependencies` / `--purge-all-dependencies` ([#144](https://github.com/ja11sop/cuppa/pull/144)); clear-down: `--wipe-dependencies` / `--force-wipe-dependencies` / `--force-wipe-all-dependencies` / `--force-wipe-unreferenced-dependencies` ([#146](https://github.com/ja11sop/cuppa/issues/146) / [#150](https://github.com/ja11sop/cuppa/pull/150)) |
| See what is stored, where, and how large it is | Builds: `--list-builds` ([#140](https://github.com/ja11sop/cuppa/pull/140)); dependencies: `--list-dependencies` ([#141](https://github.com/ja11sop/cuppa/pull/141)), with lazy exact size upgrade ([#143](https://github.com/ja11sop/cuppa/pull/143)); downloads: `--list-downloads` ([#144](https://github.com/ja11sop/cuppa/pull/144)); `--list-scope` Option A (`all`/`resolve`/`referenced`/`unreferenced`/`compact`) on [#337](https://github.com/ja11sop/cuppa/pull/337) |

### Planned / potential

| ID | Work | Priority | Notes |
|----|------|----------|-------|
| `storage-listing-removal` | `--list-*`, `--remove-*`, `--purge-*`, `--wipe-*` for builds, dependencies, and downloads | Medium | Umbrella [#134](https://github.com/ja11sop/cuppa/issues/134) closed by [#144](https://github.com/ja11sop/cuppa/pull/144). Builds #140; list-deps #141; remove #142; archive clean #143; Phase 4 list-downloads + purge #144. Phase 3 polish [#145](https://github.com/ja11sop/cuppa/issues/145). Wipe [#146](https://github.com/ja11sop/cuppa/issues/146) closed by [#150](https://github.com/ja11sop/cuppa/pull/150). Remaining from this family: [#135](https://github.com/ja11sop/cuppa/issues/135) (artefacts). |
| `package-download-refresh` | Opt-in re-fetch of GitLab package archives (and re-extract) after same-version registry overwrite | Medium | **Shipped in 1.11.0** [#342](https://github.com/ja11sop/cuppa/pull/342). Design: [`package-download-refresh.md`](design/archive/package-download-refresh.md). [#296](https://github.com/ja11sop/cuppa/issues/296). Follow-on: `package-download-freshness`. |
| `package-download-freshness` | Online conditional freshness: `HEAD` the package archive before reuse; re-fetch when the registry file changed (floating tags / same-version overwrite) | Medium | **Shipped in 1.14.0**. All version keys (not `develop`-only). Sidecar identity; warn-and-reuse if HEAD fails; terse stays quiet on match. `--refresh-downloads` remains force. [#389](https://github.com/ja11sop/cuppa/pull/389). [`package-download-freshness.md`](design/archive/package-download-freshness.md). Deferred slice from [#296](https://github.com/ja11sop/cuppa/issues/296) / `pkg-dl-refresh-conditional`. |
| `package-build-publish-deps` | Opt-in cascade: tip publisher **or consume-only tip**; nest-publish or nest-build GitLab package DAG then tip upload / tip build only | Medium | **Shipped in 1.11.0** ([#302](https://github.com/ja11sop/cuppa/pull/302)–[#339](https://github.com/ja11sop/cuppa/pull/339)). Forest stem keying deferred. Design: [`package-build-publish-deps.md`](design/archive/package-build-publish-deps.md). [#297](https://github.com/ja11sop/cuppa/issues/297). |
| `cascade-enable-rename` | Master flag **`--cascade`**; deprecate `--build-and-publish-dependencies` (alias until 2.0) | Low | **Shipped in 1.12.0** [#361](https://github.com/ja11sop/cuppa/pull/361). [`cascade-enable-rename.md`](design/archive/cascade-enable-rename.md). Follow-on to shipped `package-build-publish-deps`. |
| `cascade-consume-ux` | Docs + small UX: tip consume vs cascade; list missing ≠ registry; early `-n` did-you-mean plan; nest default `--rel`; remedy split; clone-first finish | Medium | **Shipped in 1.12.0** (#366–#368). `skip-location-update` (soak `skip-resolve`) → [`skip-location-update.md`](design/archive/skip-location-update.md). Soak leftover `opt-compat-early` **superseded** by `check_options` ([#390](https://github.com/ja11sop/cuppa/pull/390)). [`cascade-consume-ux-soak.md`](design/archive/cascade-consume-ux-soak.md). |
| `package-develop-local` | `--develop` on a package dependency means its **source tree**: discover (or opt-in stage) a local package and consume it, with cascade and `--clone-develop` honouring the same path | Medium | **Shipped in 1.11.0** (A–D [#311](https://github.com/ja11sop/cuppa/pull/311); Slice F [#316](https://github.com/ja11sop/cuppa/pull/316); Slice E declined). Design: [`package-develop-local.md`](design/archive/package-develop-local.md) / [`cascade-defer-404.md`](design/archive/cascade-defer-404.md). [#297](https://github.com/ja11sop/cuppa/issues/297). |
| `publish-package-parallel` | Declare package archive as SCons `SideEffect` of `.packaged` so `--publish-package --parallel` cannot race `.published` | Medium | **Shipped in 1.11.0** [#319](https://github.com/ja11sop/cuppa/pull/319). Design: [`publish-package-parallel-side-effect.md`](design/archive/publish-package-parallel-side-effect.md). |
| `stage-develop-locations` | Extend `--stage-develop` to **location** develop trees that are Cuppa projects (nest build/clean); L3 tip consumes package-shaped stage when present | Medium | **Shipped in 1.11.0** — L1/L2 [#313](https://github.com/ja11sop/cuppa/pull/313); L3/L4 [#315](https://github.com/ja11sop/cuppa/pull/315). Design: [`stage-develop-locations.md`](design/archive/stage-develop-locations.md). |
| `package-use-libs-defaults` | Shared-aware `use_libs` + manifest `default_use_libs` so auto-enable can link small packages; explicit `use_libs` overrides (no link-the-world for fat packages) | Medium | **Shipped in 1.11.0** [#294](https://github.com/ja11sop/cuppa/pull/294). Design: [`package-use-libs-defaults.md`](design/archive/package-use-libs-defaults.md). |
| `package-metadata-amend` | Amend `cuppa-publish.json` (and retar/publish) without rebuilding package binaries | Medium | **Shipped in 1.11.0** [#300](https://github.com/ja11sop/cuppa/pull/300). Design: [`package-metadata-amend.md`](design/archive/package-metadata-amend.md). [#299](https://github.com/ja11sop/cuppa/issues/299). |
| `artefact-removal` | Decide how to remove artefacts written outside the build root | Low | Prefer implementing via `deep-clean` rather than a parallel story. v1 `--deep-clean` landed [#399](https://github.com/ja11sop/cuppa/pull/399); extract `b2` removed on `--deep-clean` only. Further out-of-tree cases under [#135](https://github.com/ja11sop/cuppa/issues/135) only if a publisher needs them. |
| `deep-clean` | `--deep-clean` modifier on `-c` / `--clean` (path Clean and/or native tool clean; Boost `b2 --clean`; CMake `--target clean`). Extract `b2` kept on ordinary `-c`, removed on `--deep-clean` | Medium | **Shipped in 1.14.0** — [#399](https://github.com/ja11sop/cuppa/pull/399). Option + refusal without `-c`; Boost `b2 --clean` + `bin.*` path Clean + extract `b2` Clean; CMake `cmake --build --target clean` then `-B` path Clean; cascade forwards the flag; terse `Removed` fold + `sconstruct → [clean]` summary. Design: [`deep-clean.md`](design/archive/deep-clean.md). Stage Clean on [#326](https://github.com/ja11sop/cuppa/pull/326). |
| `console-report-patterns` | Document and keep judgement-tree / severity-timing rules for contributors and agents | Low | Issue [#161](https://github.com/ja11sop/cuppa/issues/161) closed by B/D/E follow-on; Antora [`contributing/report-patterns.adoc`](docs/modules/ROOT/pages/contributing/report-patterns.adoc); design [`console-report-patterns.md`](design/archive/console-report-patterns.md) |
| `console-stop-error-reporting` | Normalise Options Error tree + short StopError for surprising refusals | Low | **Shipped in 1.14.0** — [#390](https://github.com/ja11sop/cuppa/pull/390). Shared `raise_options_error`; method/base `check_options`; cascade matrix, stage/publish, parallel+jobs, location/output. Soak leftover `opt-compat-early` **superseded** (no central registry). [`console-stop-error-reporting.md`](design/archive/console-stop-error-reporting.md) |
| `console-channels` | Map log / console report / build transcript / heartbeat, and the spawn-mode matrix | Low | [`console-channels.md`](design/plans/console-channels.md); `--scons-output` done [#352](https://github.com/ja11sop/cuppa/pull/352) |
| `console-mode-banners` | Mode banners (OFFLINE, CASCADE PLAN, …) as console reports so `-Q` / `-s` do not hide them | Low | **Shipped in 1.12.0** [#351](https://github.com/ja11sop/cuppa/pull/351). [`console-mode-banners.md`](design/archive/console-mode-banners.md) |
| `quiet-tty-heartbeat` | Quiet+TTY configure liveness via logger INFO diversion + throttle | Low | **Shipped in 1.12.0** [#356](https://github.com/ja11sop/cuppa/pull/356). [`quiet-tty-heartbeat.md`](design/archive/quiet-tty-heartbeat.md) |
| `filter-directory-warn` | Drop Filter’s false-positive “probably a directory” warn for missing extensionless products | Low | **Shipped in 1.12.0** [#358](https://github.com/ja11sop/cuppa/pull/358). [`filter-directory-warn.md`](design/archive/filter-directory-warn.md); `_node_exists_as_file` in `cuppa/utility/filter.py` |
| `gitlab-package-version-ranges` | Soft pins on transitive / package edges (`>=1.28.0`); diamond intersect policy | Medium | **Shipped in 1.12.0** — tip list ``bound → concrete``. [`gitlab-package-version-ranges.md`](design/archive/gitlab-package-version-ranges.md); [#279](https://github.com/ja11sop/cuppa/issues/279) |
| `gitlab-package-lib-groups` | Named `use_libs` groups + `show_libs_for` / `show_all_libs` ( `use_all_libs()` already shipped) | Medium | **Shipped in 1.13.0** [#373](https://github.com/ja11sop/cuppa/pull/373). [`gitlab-package-lib-groups.md`](design/archive/gitlab-package-lib-groups.md); [#279](https://github.com/ja11sop/cuppa/issues/279) |
| `transfer-and-archive-progress` | Shared alive + progress-bar capabilities for download/upload/compress/extract; mode-tuned presentation (normal / terse / quiet); TTY vs CI | Medium | **Shipped in 1.12.0** [#360](https://github.com/ja11sop/cuppa/pull/360) with [`console-write-ownership.md`](design/archive/console-write-ownership.md). Extends [`download-progress.md`](design/archive/download-progress.md); ensure phases deferred. [`transfer-and-archive-progress.md`](design/archive/transfer-and-archive-progress.md) |

### Out of scope (storage)

| ID | Item | Reason |
|----|------|--------|
| `storage-gc` | Automatic eviction of unused downloads | Deleting without being asked is the wrong default; listing plus explicit removal first |
| `storage-build-root` | Moving `build_root` under `--storage-root` | Build outputs stay project-relative and reviewable beside the sources |

---

## Toolchains as dependencies

Goal: fetched compilers behave like other cuppa dependencies — download once, extract under the
storage roots, register a stable non-colliding name for `--toolchains=` / `_build`, and list /
force-wipe with the same grammar as location and package trees.

Design (shipped): [`design/archive/toolchains-as-dependencies.md`](design/archive/toolchains-as-dependencies.md).
Umbrella: [#160](https://github.com/ja11sop/cuppa/issues/160) (Clang [#159](https://github.com/ja11sop/cuppa/pull/159), GCC [#164](https://github.com/ja11sop/cuppa/pull/164)).
C++ Profiles are a separate roadmap section — see [C++ Profiles](#c-profiles).

### Today

| Capability | Status |
|------------|--------|
| `--toolchain-archive=` / `--clang-root=` for Clang | Yes ([#160](https://github.com/ja11sop/cuppa/issues/160)) |
| `--gcc-root=` + `--toolchain-archive=` `.deb` for gcc-snapshot | Yes ([#160](https://github.com/ja11sop/cuppa/issues/160)) |
| Register `clang{major}_{tag}` / `gcc{major}_{stem}` (or `_local_{hash}`); auto-select when `--toolchains=` omitted | Yes |
| Discover cached installs under `dependencies_root/toolchains/{clang,gcc}/`; multi-select compare | Yes |
| External `--*-root=` persists registration (`cuppa-toolchain.json`) | Yes |
| List as type `toolchain`; force-wipe `[toolchain]…`; project remove/purge/wipe N/A | Yes |
| Shared transfer progress (HTTP download, extract, Conan stream, git `--progress`) | Yes ([#165](https://github.com/ja11sop/cuppa/pull/165); plan [`download-progress.md`](design/archive/download-progress.md)) |
| `--list-toolchains` (Discovered vs Registered, driver paths, JSON) | Yes — [#172](https://github.com/ja11sop/cuppa/issues/172) / [#170](https://github.com/ja11sop/cuppa/pull/170); design [`list-toolchains.md`](design/archive/list-toolchains.md) |
| `--list-toolchains --list-format=verbose` + `describe()` | Yes — [#172](https://github.com/ja11sop/cuppa/issues/172) / [#170](https://github.com/ja11sop/cuppa/pull/170); design [`list-toolchains-verbose.md`](design/plans/list-toolchains-verbose.md) |
| Toolchains hub + GCC / Clang / MSVC family pages | Yes — [#172](https://github.com/ja11sop/cuppa/issues/172) / [#170](https://github.com/ja11sop/cuppa/pull/170) |
| `--toolchain-identity=full\|major` for `_build` / package stems | Yes — [#242](https://github.com/ja11sop/cuppa/pull/242); new-install `major`, grandfather `full` |
| GitLab package OS/toolchain lookup overrides + 404 dual-try | Yes — [#244](https://github.com/ja11sop/cuppa/pull/244) |
| GitLab publish `--package-gitlab-os-identity=include\|omit` | Yes — [#245](https://github.com/ja11sop/cuppa/pull/245) |
| Package copy from generated VariantDir lib dirs (`srcnode` fallback only when the source path exists) | Yes — [#256](https://github.com/ja11sop/cuppa/pull/256) / [#255](https://github.com/ja11sop/cuppa/issues/255) |

### Planned / potential

| ID | Work | Priority | Notes |
|----|------|----------|-------|
| `list-toolchains` | `--list-toolchains` inventory; Discovered vs Registered; driver + storage paths; JSON; verbose `describe()` | High | Done — [#172](https://github.com/ja11sop/cuppa/issues/172) / [#170](https://github.com/ja11sop/cuppa/pull/170) |
| `list-tc-flag-tables` | Table-driven GCC/Clang/Cl init shared with `describe()` | Low | Deferred; see [`list-toolchains-verbose.md`](design/plans/list-toolchains-verbose.md) |
| `toolchain-version-currency` | Review / extend GCC·Clang·MSVC `supported_versions`, Antora ceilings, optional CI default | Low | **Shipped in 1.13.0** [#377](https://github.com/ja11sop/cuppa/pull/377) — `clang23`/`clang231` + Clang point-release parse; GCC through 16.2; MSVC via SCons `_VCVER` (`14.5`/`vc145`); CI gcc default deferred. [`toolchain-version-currency.md`](design/archive/toolchain-version-currency.md) |
| `tc-dep-url-sugar` | Optional URL token in `--toolchains=` | Low | Keep `--toolchain-archive=` as explicit supply |
| `tc-dep-actions` | Authenticated Actions artifact URLs | Low | After public HTTPS / file path is solid |
| `tc-dep-msvc` | MSVC archive / layout as toolchain dep | Low | Separate driver; not gcc-snapshot |
| `tc-identity-coarsen` | Major toolchain identity for `_build` / package stems (`gcc153`→`gcc15`); optional OS omit and consume overrides | High | **Done** — identity [#242](https://github.com/ja11sop/cuppa/pull/242), consume [#244](https://github.com/ja11sop/cuppa/pull/244), OS omit [#245](https://github.com/ja11sop/cuppa/pull/245); [`build-and-package-identity.md`](design/archive/build-and-package-identity.md), encoding [`ignore-toolchain-point-release.md`](design/archive/ignore-toolchain-point-release.md) |

### Out of scope (toolchains-as-deps)

| ID | Item | Reason |
|----|------|--------|
| `tc-dep-latest` | Auto “latest Profiles release” | Pinning and reviewability matter more than chasing HEAD |

---

## Future feature sections

Add new `##` headings here as larger efforts start, for example:

- Additional toolchains or platforms

Each new section should follow the same shape: **Today** → **Planned / potential** → **Out of scope**.

---

---

## Build console output

Cuppa wraps SCons spawn to colour and classify toolchain diagnostics (`ToolchainProcessor` in
`cuppa/output_processor.py`). Progress ordering uses `cuppa.progress.NotifyProgress`. Related docs: [`methods.adoc`](docs/modules/ROOT/pages/methods.adoc) (custom commands section).

Design: [`console-channels.md`](design/plans/console-channels.md) (channel map),
[`native-toolchain-output.md`](design/archive/native-toolchain-output.md),
[`terse-build-output.md`](design/archive/terse-build-output.md).

### Today

| Capability | Status |
|------------|--------|
| Default colourised spawn + per-toolchain `output_interpretors()` | Yes |
| `--raw-output` (no cuppa colour, no spawn processor) | Yes |
| `--scons-output` (no spawn processor; Cuppa colour stays) | Yes |
| `--standard-output` (processing without log colour) | Yes |
| `--minimal-output` (errors/warnings only after classification) | Yes |
| `--ignore-duplicates` | Yes |
| `NotifyProgress` begin/start/finish/end chain | Yes |
| `python -m scripts.local_gate` (venv re-exec, subprocess smoke, flake8 / pylint / unit / integration) | Yes — done on master [#343](https://github.com/ja11sop/cuppa/pull/343) ([`local-gate.md`](design/archive/local-gate.md); contributor tooling, `impact:none`) |
| Modest pytest-xdist for local integration (`-n` ≤4 `--dist=loadfile`) via `local_gate`; per-test HOME isolation | Yes — done on master [#344](https://github.com/ja11sop/cuppa/pull/344) ([`integration-parallel-local.md`](design/archive/integration-parallel-local.md); `impact:none`) |

### Planned / potential

| ID | Work | Priority | Notes |
|----|------|----------|-------|
| `console-terse-output` | `--terse-output`: coloured one-line success; commands on failure/warning | High | **Shipped in 1.12.0** [#353](https://github.com/ja11sop/cuppa/pull/353). [`terse-build-output.md`](design/archive/terse-build-output.md) |
| `console-terse-action-heartbeat` | Muted in-progress caption + pulse during long terse toolchain actions (compile/link); clear before durable `[ok]`; process `Run` terse shape | Medium | **Shipped in 1.13.0** [#375](https://github.com/ja11sop/cuppa/pull/375) / [#381](https://github.com/ja11sop/cuppa/pull/381) — process `Run` shape + `[....]` / progressive verbs + outstanding set; Ctrl-C `[stopped]` + atexit `→` teardown. Extra `[....]` beside CMake/`b2` `[launch]` stays deferred. [`terse-build-action-heartbeat.md`](design/archive/terse-build-action-heartbeat.md); builds on [`quiet-tty-heartbeat.md`](design/archive/quiet-tty-heartbeat.md) `operation_status` |
| `console-terse-heartbeat-chase` | Fast successive terse lines should chase the heartbeat. The full-cycle wait is off; the animation still restarts | Low | **Shipped in 1.14.0** — [#395](https://github.com/ja11sop/cuppa/pull/395). Sticky chase-back preserves ``_spin`` across clear→restore. Ordinary clears still reset to rest. [`terse-heartbeat-chase.md`](design/archive/terse-heartbeat-chase.md) |
| `console-quiet-heartbeat-exit` | Quiet heartbeat leaves the last INFO on the status row when the process exits | Low | **Shipped in 1.14.0** — [#393](https://github.com/ja11sop/cuppa/pull/393). `finish_at_exit` promotes the last event INFO to a durable line, clears the row, and restores wrap. Not the chase. [`quiet-heartbeat-exit.md`](design/archive/quiet-heartbeat-exit.md) |
| `console-terse-refresh-ledger` | Terse durable ``→ [refresh]`` for ``--refresh-downloads``; demote Stored / Downloading archive INFO under ``--terse-output`` | Low | **Shipped in 1.14.0** — [#397](https://github.com/ja11sop/cuppa/pull/397). Durable after re-download completes; force stays force. [`terse-refresh-ledger.md`](design/archive/terse-refresh-ledger.md) |
| `console-terse-action-tally` | Closing terse checkpoints can finish a few actions short of N/N (e.g. 2242/2245); nested parallel `[ok]` interleave is expected | Low | **Shipped in 1.14.0** — [#404](https://github.com/ja11sop/cuppa/pull/404). Remapped-executor orphans inflated `_total`; reuse register + reconcile; opt-in `CUPPA_TERSE_TALLY_DUMP`. Tip soak `2241/2241`. [`terse-action-tally-shortfall.md`](design/archive/terse-action-tally-shortfall.md) |
| `console-terse-test-keep-heartbeat` | Long terse `Test` / `BuildTest` / `env.Run` children blank the sticky `[....]` for the whole spawn | Low | **Shipped in 1.14.1** — [#405](https://github.com/ja11sop/cuppa/pull/405). `keep_heartbeat` on test / Run `Popen2` (same as SPAWN / gcov). [`terse-test-keep-heartbeat.md`](design/archive/terse-test-keep-heartbeat.md) |
| `console-ci-progress` | CI / non-interactive job logs see no durable Cuppa progress for long stretches (normal and terse); interactive TTY UX stays good | High | **Shipped in 1.15.0** — when `CUPPA_STDOUT_IS_TTY=0`: no `/dev/tty` sticky, no substitute ephemeral lines, durable transcript on the pipe; launcher flushes each echo; `PYTHONUNBUFFERED=1` on SCons child. [`ci-console-progress.md`](design/archive/ci-console-progress.md); follow-on to [`console-write-ownership.md`](design/archive/console-write-ownership.md) |
| `parallel-scons-large-graph` | `--terse-output` + `num_jobs ≥ 2` spuriously rebuilt heavy C++ TUs (terse `is_up_to_date` lookahead before parallel decide) | Low | **Shipped in 1.15.0** — skip lookahead when `num_jobs > 1`. [#415](https://github.com/ja11sop/cuppa/pull/415). [`parallel-scons-large-graph-rebuilds.md`](design/archive/parallel-scons-large-graph-rebuilds.md) |
| `methods-internal-side-actions` | Fixture/setup nodes that must not join `NotifyProgress` / `Finished` Depends (docker start/wait/env); not an opt-out on `Run`/`Command` | Medium | **Proposal** — new env method (name TBD) via unwrapped builder; tips use `Requires(test, side)` + content-only `test_depends_on`. [`internal-side-actions.md`](design/plans/internal-side-actions.md) |
| `cascade-tip-local-options` | Drop tip-only `cuppa.add_option` flags from nest argv (`--tip-local-flag`, …) | Medium | **Shipped in 1.13.0** [#373](https://github.com/ja11sop/cuppa/pull/373). [`cascade-tip-local-options.md`](design/archive/cascade-tip-local-options.md); optional `--cascade-local-options` allowlist is a follow-on |
| `cascade-amend-package-manifest` | Cascade nests metadata-amend via tip `--amend-cascade-manifests` (DAG retar, no CMake) | Medium | **Shipped in 1.13.0** [#373](https://github.com/ja11sop/cuppa/pull/373). [`cascade-amend-package-manifest.md`](design/archive/cascade-amend-package-manifest.md); tip-only amend remains [`package-metadata-amend.md`](design/archive/package-metadata-amend.md) |
| `cascade-build-deps-tip-consume` | Under `--build-cascade-dependencies`, tip consumes publisher-root stages (not extracts); pre-`BuildWith` nest like `--stage-develop` | Medium | **Shipped in 1.13.0** [#373](https://github.com/ja11sop/cuppa/pull/373). [`cascade-build-deps-tip-consume.md`](design/archive/cascade-build-deps-tip-consume.md); develop ranking unchanged; scoped `--develop` later |
| `cascade-consume-dependencies` | Tip binds publisher-root forest stages **without** nesting (`--consume-cascade-dependencies`) | Medium | **Shipped in 1.13.0** [#376](https://github.com/ja11sop/cuppa/pull/376) — tip bind, no nests, missing stage is a `StopError`. [`cascade-consume-dependencies.md`](design/archive/cascade-consume-dependencies.md) |
| `console-terse-delegated` | Terse file fields (`source → product`) and delegated builders (CMake/`b2`): `delegate … [launch]` + status fields, `[done]` close, muted nested children, `[location]` maps | High | **Shipped in 1.12.0** [#353](https://github.com/ja11sop/cuppa/pull/353). [`terse-delegated-output.md`](design/archive/terse-delegated-output.md). Boost `-c` / extract `b2` is [`deep-clean.md`](design/archive/deep-clean.md) |
| `console-log-hygiene` | Configure-time log demotion; fix variant/action default messages | High | **Shipped in 1.12.0**. [`build-log-hygiene.md`](design/archive/build-log-hygiene.md) |
| `cli-info` | `cuppa --info`: package version without sconstruct / build | Medium | **Shipped in 1.12.0** [#350](https://github.com/ja11sop/cuppa/pull/350). [`cuppa-info.md`](design/archive/cuppa-info.md) |
| `cli-show-global-conf` | `--show-global-conf`: conf-only inspect of `~/.cuppaconfig` (pair with `--show-conf` / other `*-global-conf` flags) | Low | **Shipped in 1.14.2** — [#407](https://github.com/ja11sop/cuppa/pull/407). Keep `--show-conf` as merged effective view; global-only equivalent CLI from the home file. [`show-global-conf.md`](design/archive/show-global-conf.md) |
| `cli-show-conf-latest-labels` | Name `gitlab_package_latest_*` pins on conf show (display tree; label sidecar at remember time) | Low | **Shipped in 1.14.2** — [#407](https://github.com/ja11sop/cuppa/pull/407). Pin keys and equivalent CLI unchanged. [`show-conf-latest-labels.md`](design/archive/show-conf-latest-labels.md) |
| `cli-help-topics` | Topic / group / single-option help; better chrome than a flat SCons `--help` dump | Medium | **Shipped in 1.15.0** — [#416](https://github.com/ja11sop/cuppa/pull/416). Additive `cuppa help` / `--help-topic=`; bare `--help` stays SCons dump + trailer. Optional follow-on: shared runtime ↔ `help_spec` constraint table. [`cli-help-topics.md`](design/archive/cli-help-topics.md) |
| `parallel-job-count` | Optional `--parallel=N` (affinity + explicit job count); today’s workaround `--parallel --jobs=N` | Medium | **Shipped in 1.13.0** [#378](https://github.com/ja11sop/cuppa/pull/378) / [#298](https://github.com/ja11sop/cuppa/issues/298) (CMake/Ninja job-count earlier [#319](https://github.com/ja11sop/cuppa/pull/319)). Design: [`parallel-job-count.md`](design/archive/parallel-job-count.md). |
| `console-native-output` | `--native-output`: enable toolchain native colour; passthrough spawn | Medium | **Shipped in 1.12.0** [#354](https://github.com/ja11sop/cuppa/pull/354). [`native-toolchain-output.md`](design/archive/native-toolchain-output.md) |
| `console-terse-dep-locations` | Terse nested location maps for dependency/package trees (`<dependencies>/<fmt>/…`, shared `<variant>`) | Medium | **Shipped in 1.12.0** [#355](https://github.com/ja11sop/cuppa/pull/355). [`terse-dependency-locations.md`](design/archive/terse-dependency-locations.md) |
| `console-stream-split` | Logging → stderr vs tool primary → stdout | Low | Validate current behaviour first (scratchpad note) |

### Out of scope (console output)

| ID | Item | Reason |
|----|------|--------|
| `console-cmake-clone` | Pixel-perfect Ninja/CMake transcript | Cuppa keeps SCons progress semantics |
| `console-list-terse` | Terse mode for `--list-*` / wipe judgement trees | Reports are the product |

---

## SCons project layout and CMake migration

Migrating multi-directory C++ libraries (root products plus nested test or app scripts,
nested same-basename sources into one static archive) surfaced platform gaps that a
published CMake→Cuppa tutorial should cite honestly.

Design: [#213](https://github.com/ja11sop/cuppa/issues/213) (compile object paths), [`sconscript-exports.md`](design/archive/sconscript-exports.md), [`cmake-to-cuppa-migration.md`](design/plans/cmake-to-cuppa-migration.md), [`recursive-glob-parity.md`](design/archive/recursive-glob-parity.md).

### Today

| Capability | Status |
|------------|--------|
| Single root `sconscript` + `env.Build*` / `RecursiveGlob` | Yes — nested same-basename sources ([#213](https://github.com/ja11sop/cuppa/issues/213)); path roots + Filter parity; RecursiveGlob merges declared Files + full Repository trees ([#231](https://github.com/ja11sop/cuppa/pull/231)) |
| Cuppa auto-discovers every `sconscript` under launch dir | Yes — each run gets standard `env` exports only |
| Nested `SConscript(..., exports=...)` + discovery | **Yes** — string-literal nested targets are not double-run ([#283](https://github.com/ja11sop/cuppa/pull/283)); prefer `ExportShared` / `ImportShared` ([#282](https://github.com/ja11sop/cuppa/pull/282)) |
| CMake-equivalent `GLOB_RECURSE` into one static lib | **Yes** — objects mirror under `working/` ([#213](https://github.com/ja11sop/cuppa/issues/213)); colliding archive basenames uniquified on `BuildStaticLib` ([#288](https://github.com/ja11sop/cuppa/pull/288)) |

### Planned / potential

| ID | Work | Priority | Notes |
|----|------|----------|-------|
| `compile-object-paths` | Mirror source tree under `working/` for `Compile` | — | **Shipped 1.8.1** — [#213](https://github.com/ja11sop/cuppa/issues/213) / [#214](https://github.com/ja11sop/cuppa/pull/214) |
| `sconscript-exports` | Discovery + Import/Export execution graph; `ExportShared` / `ImportShared`; nested `SConscript` dedupe | — | **Shipped** — [#282](https://github.com/ja11sop/cuppa/pull/282) / [#283](https://github.com/ja11sop/cuppa/pull/283); [`sconscript-exports.md`](design/archive/sconscript-exports.md) |
| `static-lib-archive-members` | Unique static-archive members for nested same-basename `.o` | — | **Shipped** [#287](https://github.com/ja11sop/cuppa/issues/287) / [#288](https://github.com/ja11sop/cuppa/pull/288) — collide-only; always-flatten deferred to 2.0 — [`static-lib-archive-members.md`](design/archive/static-lib-archive-members.md) |
| `cmake-to-cuppa-migration` | Antora matrix + phased tutorial + agent checklist | Medium | Compile-path + exports shipped — cite #282/#283 when writing tutorial — [`cmake-to-cuppa-migration.md`](design/plans/cmake-to-cuppa-migration.md) |
| `static-glob` | RecursiveGlob (disk + `Dir.entries` + full Repository); GlobFiles; Filter path parity | — | **Shipped** — [#232](https://github.com/ja11sop/cuppa/issues/232) / [#231](https://github.com/ja11sop/cuppa/pull/231), [`recursive-glob-parity.md`](design/archive/recursive-glob-parity.md); follow-on [`path-vocabulary-and-scons-nodes.md`](design/plans/path-vocabulary-and-scons-nodes.md) |

### Out of scope (layout / migration)

| ID | Item | Reason |
|----|------|--------|
| `migrate-autogen` | Automatic `CMakeLists.txt` → sconscript converter | Manual patterns first |
| `migrate-superproject` | Boost-style monolithic meta-build | Different problem from standalone migration |

---

## Documentation tooling

### Today

| Capability | Status |
|------------|--------|
| Antora site under `docs/` with Mermaid and Lunr | Yes |
| Plain-text examples of report output in AsciiDoc | Yes — e.g. build-layout listing/removal samples |
| Terminal colour via colorama meanings (`as_error`, `as_info`, …) | Yes |

### Planned / potential

| ID | Work | Priority | Notes |
|----|------|----------|-------|
| `method-behaviour-audit` | Fix output-path naming + document evaluation/returns taxonomy | High | **Shipped** — [#213](https://github.com/ja11sop/cuppa/issues/213) + glob parity + [#233](https://github.com/ja11sop/cuppa/issues/233) + cov nested-path sanity — [`method-behaviour-audit.md`](design/archive/method-behaviour-audit.md) |
| `doc-methods-split` | Hub + job-named method pages; engine APIs taught with Cuppa (not `scons-*` nav) | Medium | [`methods-pages-split.md`](design/plans/methods-pages-split.md); Methods baseline on [#234](https://github.com/ja11sop/cuppa/pull/234) |
| `doc-site-release-default` | Public docs default to **`/latest/`** (released Cuppa), not `master` tip | — | **Shipped** [#238](https://github.com/ja11sop/cuppa/pull/238) — verified 2026-09-10 (`/latest/` → **1.10.0**); [`docs-site-release-default.md`](design/archive/docs-site-release-default.md) |
| `doc-llms-txt` | Agent Markdown: `llms.txt` + per-page MD + `llms-full.txt` from Antora HTML (Pandoc) | — | **Shipped** [#238](https://github.com/ja11sop/cuppa/pull/238) — corpus on `/latest/`; [`docs-llms-txt.md`](design/archive/docs-llms-txt.md) |
| `doc-antora-ui` | Supplemental CSS polish (keep default Antora bundle) | Low | [`antora-ui-bundle.md`](design/plans/antora-ui-bundle.md); [#229](https://github.com/ja11sop/cuppa/issues/229); CSS pass in [#228](https://github.com/ja11sop/cuppa/pull/228); `ui-pin` still open; **1.9.0** docs-only |
| `doc-antora-supplemental-ui-repo` | Extract `docs/supplemental-ui/` into a shareable repo (core candy + theme packs; brand stays per site) | Low | Proposal — multi-repo reuse; Cuppa keeps palettes/brand. [`antora-supplemental-ui-repo.md`](design/plans/antora-supplemental-ui-repo.md); builds on `doc-antora-ui` |
| `doc-output-samples` | Capture report output as semantic HTML for Antora and local preview | Low | **Shipped** [#253](https://github.com/ja11sop/cuppa/pull/253) / [#252](https://github.com/ja11sop/cuppa/issues/252); [`colourised-doc-samples.md`](design/archive/colourised-doc-samples.md); not Shiki `ansi` |
| `doc-shiki` | Build-time Shiki for `[source,…]` listings; optional ANSI preview | Low | [`shiki-syntax-highlighting.md`](design/plans/shiki-syntax-highlighting.md); **deferred past 1.9.0** — Phase A spike after UI chrome stable |
| `doc-folder-layout` | Page folders mirroring nav (dependencies/, cxx-profiles/, toolchains/) | Low | **Shipped** — [`doc-folder-layout.md`](design/archive/doc-folder-layout.md) |
| `doc-deps-four-hubs` | Dependencies: Using / Managing / Publishing / Authoring; Using-first usability | Medium | **Shipped in 1.11.0** [#337](https://github.com/ja11sop/cuppa/pull/337); [`dependencies-docs-four-hubs.md`](design/archive/dependencies-docs-four-hubs.md) |
| `doc-mermaid-theme` | Custom Mermaid theme matching site CSS | Low | After or with UI bundle |

### Out of scope (docs tooling)

| ID | Item | Reason |
|----|------|--------|
| `doc-ansi-only` | Rely solely on ANSI→HTML for committed samples | Terminal palette and light/dark subdued handling make samples drift |
