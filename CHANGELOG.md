# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.17.0] - unreleased

### Added

### Changed

### Deprecated

### Removed

### Fixed

### Security

## [1.16.0] - 2026-11-30

### Fixed

- ``env.Build`` / ``env.BuildTest`` with default package-library staging no
  longer raises SCons ``Two environments with different actions`` when the same
  program target is registered twice (for example a duplicated name in a tip
  ``BuildTest`` list). Relocatable ``$ORIGIN`` / ``$ORIGIN/lib`` RPATH is now
  passed on the ``Program()`` call instead of mutating the first node's env
  afterwards, so both registrations keep an identical link action. Regression
  from 1.15.0 package-runtime stage/collect ([#413](https://github.com/ja11sop/cuppa/pull/413)).

## [1.15.0] - 2026-11-29

### Added

- Additive structured CLI help without ``-D``: prefer ``--help-topic=`` /
  ``--help-topic=<topic>`` / ``--help-topic=--flag`` (Cuppa flag style, same
  early-exit family as ``--info``). Optional ``cuppa help ...`` short form.
  Report chrome matches judgement trees (shared ``append_tree_prose``): info
  ``[help]:`` chip, emphasised flags, required ``=``, green metavars / choice
  unions, ``(current …)`` defaults on the flag line, derived
  ``If not specified`` leaves only when a value tracks another setting, and
  folded deprecated / alt-spelling aliases. Structured topics: ``build``,
  ``scons``, ``configure``, ``storage``, ``develop``, ``output``,
  ``dependencies``, ``boost``, ``packages``, ``cascade``, ``toolchains``,
  ``cxx-modules``, ``cxx-profiles``, ``reports``. Cuppa flags use co-located
  ``topics=`` / ``help_spec`` on ``add_option`` (flat SCons ``help=`` derived
  from the same dict). Curated SCons built-ins are catalog-only
  (``scons_help``) under ``scons``, with ``-Q`` / ``-s`` also in ``output`` and
  ``-c`` / ``-n`` / ``-j`` also in ``build``. Flag lines with both forms show
  ``-s/--silent`` (short first). ``--list-format`` appears in ``storage``,
  ``develop``, ``dependencies``, and ``cascade``. ``--toolchains`` /
  ``--stdcpp`` also appear in ``build``; ``--stdcpp`` / ``--clang-stdlib``
  also in ``cxx-modules`` and ``cxx-profiles``. Verbosity / env propagation /
  runners live under ``output``. Macro topics: ``core`` (Cuppa families),
  ``plugins`` (named dependency / profile / method plugin topics such as
  ``boost`` and ``quince``), ``project`` (tip-side union; loads the
  SConstruct with ``-D`` then exits), ``project-local`` (tip
  ``cuppa.add_option``), ``project-dependencies`` (tip-constructed location /
  package flags), and ``all`` (core and plugins; excludes tip-side). The bare
  ``cuppa help`` index nests ``all`` → ``core`` / ``plugins``, then
  ``project`` → ``project-local`` / ``project-dependencies`` → named tip deps
  (flag counts throughout). Bare index and project topics load the
  SConstruct with ``-D`` when findable so tip counts are honest; outside a
  project the early catalog omits the ``project`` node. Location and GitLab
  package factories auto-tag ``topics=(<name>,)``. ``cuppa --info`` (text)
  and the end of SCons' flat ``-h`` / ``--help`` dump point at
  ``cuppa help`` / ``cuppa help {TOPIC|FLAG}`` for discoverability.
  Tip/package ``add_options`` routes through Cuppa's wrapper so ``topics=``
  never reaches SCons ``AddOption``. Tip-constructed location / package
  dependencies nest under ``project-dependencies`` as named topics
  (``cuppa help baa``, ``cuppa help fmtlib_fmt``); bundled modules such as
  Quince stay under ``plugins``. Location / GitLab package flags use
  semantic metavars (``VERSION``, ``REGISTRY_URL``, ``DEVELOP_PATH``, …)
  instead of dest-derived names. ``topics=`` / ``help_spec=`` are documented
  under Extending cuppa.   Antora CLI hub maps each child page to the matching
  terminal topic ids (``cli-reference.adoc#cli-help-topic-map``); every
  ``cli/*.adoc`` child TIP points at ``cuppa help <topic>``.   Help paging is opt-in on a TTY (``--pager`` or ``CUPPA_HELP_PAGER``;
  ``--no-pager`` forces a plain dump). Unique near-miss topic/flag tokens
  auto-resolve; ambiguous or unknown tokens show ranked ``Did you mean``
  suggestions.   Choice enums (``--verbosity``, ``--decider``, ``--stdcpp``,
  report link styles, …) carry per-choice blurbs; ``--jobs`` documents the
  ``--parallel=N`` refuse as a ``refused with`` leaf. Optional-value flags
  render as ``--parallel{=N}``; example leaves that only repeat the bare
  flag are omitted. Bare ``cuppa --help`` / ``-h`` still use SCons' flat
  dump after ``-D`` (discoverability trailer only — not a TOC takeover).
  Plan: ``design/archive/cli-help-topics.md``.

- ``StagePackageLibraries`` / ``CollectPackageLibraries`` copy Cuppa package
  shared libraries next to tip programs (sibling ``lib/``; Windows: beside the
  exe) or into an explicit folder for Docker / assembly. ``env.Build`` stages
  by default when the env has shared package link contributions, and embeds
  relocatable ``$ORIGIN`` / ``$ORIGIN/lib`` RPATH (Darwin ``@loader_path``)
  on the program node only (so a later ``Build(...,
  stage_package_libraries=False)`` in the same sconscript does not inherit
  those flags). Disable with ``stage_package_libraries=False`` (or
  ``env['stage_package_libraries'] = False``). Absolute dependency-cache RPATH
  stays out of policy; construction ``ENV`` injection for ``--test`` /
  ``--run`` is unchanged. Plan: ``design/archive/package-runtime-deploy.md``.

### Changed

- ``--remove-settings`` / ``--remove-global-settings`` accept CLI names
  (``terse-output``, ``--terse-output``) as well as file keys
  (``terse_output``), matching the ``--save-conf`` mental model. Metavar is
  ``FLAG_LIST``; file keys remain the advanced form.

- ``--parallel`` help and Antora ``cli/building.adoc`` note the (now fixed)
  terse + multi-job spurious-rebuild class and point at SCons
  ``--implicit-cache`` / ``--implicit-deps-changed`` as optional tools
  (forwarded; not default-on). Plan:
  ``design/archive/parallel-scons-large-graph-rebuilds.md``.

### Fixed

- Spurious recompiles under ``--terse-output`` with ``num_jobs ≥ 2`` on large
  C++ include graphs: skip the terse up-to-date ``is_up_to_date()`` lookahead
  when SCons ``num_jobs > 1`` (serial ``-j1`` keeps it for the first progress
  percent). Tip soak: repeated ``--parallel=2`` / bare ``--parallel`` stay
  clean. Plan: ``design/archive/parallel-scons-large-graph-rebuilds.md``.


- Consume pkg-config for a GitLab package now searches the traveling
  dependency closure as well as the package's own ``pkg_config_dir``.
  Repeated ``--with-path`` entries prefer Cuppa extracts over system
  ``.pc`` files, so a parent ``Requires:`` (for example a client library
  requiring ``grpc++``) resolves to the Cuppa dependency instead of a
  distro package that can mix Abseil or OpenSSL. Dependency extracts that
  install ``*.pc`` files but omit ``pkg_config_dir`` still contribute
  ``lib/pkgconfig`` or ``share/pkgconfig`` when those directories contain
  modules. Antora Using GitLab packages documents when to set
  ``pkg_config_dir`` versus stem ``use_libs`` / empty ``default_use_libs``.
- Coverage no longer fails with ``[Errno 36] File name too long`` when
  ``gcov -l -p`` names a header under a long dependency path. The moved
  ``.gcov`` file name is bounded to 240 bytes (less on Windows when the
  build directory path is long) by replacing the middle of the name with a
  short stable digest. The leading ``source##`` and the trailing
  ``##program.gcov`` are kept, so cleanup and the gcovr filter still match.
- ``--terse-output`` no longer dumps the whole output of a tool that exited
  cleanly when the Python action around it fails. Only the tool's command and
  its warning or error lines are printed before the ``[error]`` line, so the
  real error is not buried.
- Durable console progress for CI / redirected logs
  (``CUPPA_STDOUT_IS_TTY=0``): do not open ``/dev/tty`` for quiet/terse
  sticky status, and do not emit substitute ephemeral “alive” lines.
  Classic quiet applies; ``operation_status`` / ``[....]`` are no-ops.
  Durable transcript (``[prepare]``, ``→ [location]``, ``[update]``,
  ``[progress]``, ``[ok]``, …) still writes to the captured stdout pipe as
  each line is produced. The ``cuppa`` launcher flushes each echoed child
  line so piped consumers (``| cat``, CI logs) are not block-buffered until
  process exit. Interactive owned-TTY UX is unchanged when the outer
  console is a TTY. The launcher also sets ``PYTHONUNBUFFERED=1`` on the
  SCons child (same as cascade nests). Plan:
  ``design/archive/ci-console-progress.md``.

## [1.14.2] - 2026-11-14

### Added

- ``--show-global-conf``: conf-only inspect of ``~/.cuppaconfig`` (pair with
  ``--show-conf`` and the other ``*-global-conf`` flags). Prints an equivalent
  ``cuppa -D`` line from the global file alone. ``--show-conf`` stays the merged
  effective view; Antora clarifies both. Plan:
  ``design/archive/show-global-conf.md``.

- Conf show names remembered GitLab ``latest`` pins: ``remember_registry_latest``
  writes a ``gitlab_package_latest_label_*`` sidecar, and ``--show-conf`` /
  ``--show-global-conf`` print a ``remembered registry latest`` mapping tree
  under the equivalent ``cuppa -D`` line (unknown labels until the next online
  remember). Pin keys and resolve behaviour are unchanged. Plan:
  ``design/archive/show-conf-latest-labels.md``.

### Changed

- Legacy storage-root advisories name the new default path (for example
  ``_artefacts``, ``<storage-root>/dependencies``) so the move is obvious.
  An explicit ``--storage-root`` (including one saved in ``~/.cuppaconfig``)
  skips grandfathering older ``_cuppa`` / ``~/_cuppa/_download`` trees and
  derives dependencies/downloads under that storage root. Conf-only exits
  (``--show-conf`` / ``--show-global-conf`` / …) flush quiet+TTY diverted INFO
  before the banners so advisories do not trail after ``Exiting`` under ``-Q``,
  and announce ``Running in CONFIGURE mode, no building will be attempted`` via
  the same mode-banner surface as DUMP / OFFLINE.

## [1.14.1] - 2026-11-13

### Changed

- Document that SCons ``num_jobs ≥ 2`` (Cuppa ``--parallel`` / ``-j``) can
  spuriously rebuild heavy C++ translation units on very large include graphs
  even when sources are unchanged; Antora NOTE + TIP on
  ``cli/building.adoc``. Plan:
  ``design/archive/parallel-scons-large-graph-rebuilds.md``.

### Fixed

- Under ``--terse-output``, long ``Test`` / ``BuildTest`` and ``env.Run``
  children keep the sticky ``[....]`` caption (``running-test``, ``running``,
  …) for the whole process lifetime. ``IncrementalSubProcess`` no longer
  suppresses the heartbeat for those terse spawns (same ``keep_heartbeat``
  pattern as toolchain ``SPAWN`` and coverage ``gcov``). Plan:
  ``design/archive/terse-test-keep-heartbeat.md``.

- On POSIX, Cuppa no longer ``open("CONOUT$", "w")`` when resolving a progress
  TTY (leaked ``CUPPA_PROGRESS_TTY`` or win32-monkeypatched unit tests). That
  Windows console name is an ordinary filename on Linux and was leaving an
  empty ``CONOUT$`` in the working tree. ``CONOUT$`` is also gitignored.

## [1.14.0] - 2026-11-13

### Added

- ``--deep-clean`` modifier on ``-c`` / ``--clean``: expands clean to out-of-tree
  products for the current selection. Boost runs cooperative ``b2 --clean`` with
  the same argv shape as the library build, path-Cleans matching ``bin.*``
  products, and removes the extract ``b2`` engine (ordinary ``-c`` keeps it);
  CMake methods run ``cmake --build … --target clean`` before the existing
  ``-B`` path Clean. Headers and downloads stay. Alone without ``-c`` it is
  refused. Nested cascade sessions forward the flag. Plan:
  ``design/archive/deep-clean.md``.

- Online GitLab package consume checks whether a cached archive is still the
  file on the registry (``HEAD``, preferring ``X-Checksum-Sha256``) before
  reusing it. A same-version retag (for example ``develop``) re-fetches
  without ``--refresh-downloads``. When the check cannot run, consume warns
  once and keeps the cached extract. ``--offline`` skips the check;
  ``--refresh-downloads`` still force-refetches. Plan:
  ``design/archive/package-download-freshness.md``.

- ``CMakeInstall`` rewrites installed ``*.pc`` files so ``prefix`` is
  ``${pcfiledir}`` relative to the package root. Paths under that prefix
  (``libdir``, ``includedir``, and raw ``-I`` / ``-L`` paths) follow it.
  A file that already uses ``${pcfiledir}`` is left alone, as is a prefix
  outside the package tree. ``env.RelocatePkgConfig`` does the same rewrite
  for a tree that was not installed by CMake.
  Plan: ``design/archive/package-public-defines.md``.

- GitLab packages can carry ``pkg_config_dir`` in ``cuppa-publish.json``
  (``lib/pkgconfig``, ``share/pkgconfig``, and so on). The directory is
  written whenever the package uses pkg-config. A missing key does not mean
  ``lib/pkgconfig``. Consume uses it for ``use_libs``. A consumer
  ``pkg_config_dir`` replaces it, and ``""`` turns pkg-config off.

- GitLab packages can carry ``library_prefix`` in ``cuppa-publish.json``.
  Consume uses it when resolving ``use_libs`` stems and ``.pc`` names.
  ``package_dependency(..., library_prefix=...)`` replaces it, including
  ``""`` to clear a published prefix.

- GitLab packages can carry public compile defines
  (``public_defines`` in ``cuppa-publish.json``). ``BuildWith`` applies the
  list as ``CPPDEFINES`` with the headers. ``use_libs`` does not add or
  remove them. A publisher sets the list directly, or passes
  ``cmake_public_defines()`` so publish asks CMake for the installed
  targets' ``INTERFACE_COMPILE_DEFINITIONS`` instead of writing the tokens
  again. Plan: ``design/archive/package-public-defines.md``.

- ``--cov`` test and benchmark runs set ``GCOV_PREFIX`` per binary
  (``gcov-data/{program}``) so parallel tests that link the same objects do not
  share one ``.gcda``. ``gcov`` does not read that variable: the ``.gcno`` is
  linked beside the ``.gcda``, and ``gcov`` is started in ``gcov-run`` so its
  ``*.gcov`` files stay per binary. Plan: ``design/archive/coverage-parallel.md``.

### Changed

- ``-c --deep-clean`` for Boost also path-Cleans the extract ``b2`` binary
  (Cuppa's bootstrap engine). Ordinary ``-c`` still keeps it (``NoClean``) so
  the next library build stays warm. Cooperative ``b2 --clean`` runs first while
  the binary is present.   Under ``--terse-output`` / ``-Q``, a sticky heartbeat
  caption (``cleaning-b2 · …``) covers the quiet Popen span (``keep_heartbeat``
  so the spawn does not blank the status row); config dump stays filtered
  unless ``--boost-verbose-config`` / ``--boost-verbose-build``.
  Plan: ``design/archive/deep-clean.md``.

- ``--terse-output`` + ``-c`` / ``--clean``: SCons path-Clean ``Removed …`` lines
  (via ``display()``, including after ``--deep-clean`` native cleans) fold onto
  the shared status-row heartbeat instead of flooding the transcript, then one
  tip-wide durable ``sconstruct → [clean] removed N paths`` summary on
  completion. ``-Q -c`` without terse still forces classic quiet (no heartbeat)
  so the flood cannot shear onto a pulse. Plan: ``design/archive/deep-clean.md``.

- Online consume of registry ``latest`` continues when the registry check
  cannot run (DNS, connection, HTTP 401/403/5xx) and the remembered version's
  extract is on disk. Normal output warns once, naming the dependency, the
  error, and the remembered version, and does not update the pin.
  ``--terse-output`` keeps that on the ``[version]`` row as
  ``unverified · using remembered <version>`` (``unverified`` is the warning
  background with normal foreground; ``using remembered <version>`` is
  warning-coloured text; the mid-dot is muted) and does not print
  the warning again. HTTP 404, a missing extract, and publish stay hard stops. A
  ``>=`` refresh that cannot run uses the same warn when a local version
  already satisfies the bound; a 404 on that path is now a hard stop.
  Plan: ``design/archive/unverified-latest.md``.

- Terse action lines no longer wait out a full heartbeat cycle before they
  replace a visible caption. A run of short actions (coverage, collate, copy)
  was paying that cycle on every line. The parallel outstanding-action
  carousel is unchanged.

### Removed

- Cuppa no longer warns when ``--cov`` is combined with ``--test`` or
  ``--benchmark`` under ``--parallel``. Per-test ``.gcda`` files and
  per-program reports make that a normal run. A test that shares a port, a
  database, or another fixture is still not safe under ``--parallel``; the
  coverage docs say so.

### Fixed

- Under ``--terse-output`` with ``-Q`` (and compact terse without quiet),
  durable ``[ok]`` / ``[pass]`` lines no longer glue onto a live ``[....]``
  heartbeat caption during ``--parallel``. On POSIX, durable lines prefer the
  owned progress TTY whenever that stream ``isatty()`` (even if
  ``CUPPA_STDOUT_IS_TTY=0``). On Windows, ``CONOUT$`` can ``isatty()`` while
  CI only captures the pipe, so owned durable still needs
  ``CUPPA_STDOUT_IS_TTY=1``. Each write carries its own ``\\r``+erase prefix
  so a desynced ``WRAP_OFF`` status row cannot append onto ``N/M · [ok]``, and
  the ``cuppa`` launcher erases the current row in the **same** ``write`` as
  each child pipe echo on a TTY (a separate erase write raced with sticky
  ``[....]`` repaints on ``/dev/tty``, so ``\\n`` could commit a truncated
  caption into scrollback after ``[location]`` maps). When the true pipe-only
  path owns durable output, sticky chase-back waits on the transcript idle
  gate and pipe payloads that still share a console with a progress TTY carry
  the same erase prefix for the parent echo. Finish hooks repaint outstanding
  jobs before the durable line so chase-back keeps the next in-flight caption.

- Terse action tallies no longer close a few slots short of ``N/N`` when the
  same File node is re-registered under a new executor (builder replace /
  duplicate ``BuildTest`` name). The ledger reuses the existing entry instead
  of inflating ``_total``, prunes orphaned executors when narrowing, and
  reconciles before end checkpoints. ``CUPPA_TERSE_TALLY_DUMP=1`` prints
  integrity (done/total, orphans, cell shortfalls) so a ``0 uncredited`` dump
  cannot hide phantom slots. Plan:
  ``design/archive/terse-action-tally-shortfall.md``.

- Under ``--terse-output``, ``--refresh-downloads`` prints a durable resolve
  child ``→ [refresh]  <token> · <version> · cache re-fetched`` only after the
  re-download finishes (download heartbeat first; then ``[refresh]``, then
  ``[collect]`` / ``[extract]``), including with ``-Q``. ``Stored … in
  [.cuppaconfig]`` and ``Downloading package archive […]…`` are demoted to
  debug so they do not punch the ledger. Force refresh still always re-fetches
  (no HEAD). Plan: ``design/archive/terse-refresh-ledger.md``.

- Under ``--terse-output``, sticky heartbeat captions that chase back after a
  durable ``[ok]`` line keep the ECG / spinner phase. Consecutive heartbeat
  lines continue the animation instead of restarting at rest every time.
  Ordinary clears (warn/report, leave-the-row) still reset to rest. Plan:
  ``design/archive/terse-heartbeat-chase.md``.

- Under ``-Q`` / ``-s`` on a TTY, process exit finishes the quiet heartbeat
  status row. The last event INFO caption (for example coverage ``No lines of
  coverage…``) is written as a durable line with a trailing newline, then the
  row is cleared and terminal autowrap restored. Sticky in-progress captions
  are cleared without promoting. Previously ``atexit`` only restored wrap, so
  the shell prompt shared the heartbeat bar with that caption. Plan:
  ``design/archive/quiet-heartbeat-exit.md``.

- Surprising option refusals for ``--stage-package`` with ``--publish-package``,
  and for ``--parallel=N`` with ``--jobs`` / ``-j``, print an **Options Error**
  tree (why / remedy) on stdout before a short ``StopError``, matching the
  cascade ``-n`` pattern. The shared helper is
  ``cuppa.utility.console_errors.raise_options_error``. Methods may expose
  optional ``check_options(env)`` (discovered like ``add_options``);
  construct asks before SConscript so a bad pair does not touch location
  trees.   ``PublishPackage`` owns stage/publish and the cascade flag matrix
  that way (``package_cascade.check_cascade_options``).   Construct asks
  before cascade mode banners, and those banners require ``--cascade``.
  Cascade companions, mutual exclusions, and ``--cascade`` without a
  companion also print Options Error trees (same helper). Location and
  output flag conflicts use the same trees. ``--parallel=N`` with
  ``--jobs`` / ``-j`` is refused from ``base_options.check_options``
  (construct asks beside method ``check_options``). Plan:
  ``design/archive/console-stop-error-reporting.md``.

- Under ``--terse-output``, GitLab package build / amend / publish staging
  chatter (refreshed include/lib, wrote manifest, seeded publisher-tree,
  creating/created package, and the amend/publish parallels) is demoted to
  debug. The counted ``copy`` / ``compress`` / ``publish`` lines already name
  the work. ``write_terse_transfer_action(..., closes_parent=True)`` ends the
  parent ``[....] packaging`` caption before it writes (and notes status
  emitted), so a following logger line cannot glue into the sticky progressive
  text. ``count`` remains the ``N/M`` tally only; ``closes_parent`` defaults to
  ``count`` when omitted. Empty gcov coverage with no tests is demoted the
  same way (noise after ``[completed]``).

- Under ``--terse-output``, staging ``cp`` / ``mv`` of a ``.a`` (for example
  after CMake) is spelled ``copy`` / ``move`` with a ``source → dest``
  transfer field. ``cuppa.utility.command.run`` now exposes the shell string
  to SCons, and the transfer ends are recovered from the argv when SCons
  ``source`` is a stamp rather than the file being copied. Previously the
  Python-action dump left only the ``.a`` suffix, which was misspelled
  ``archive``.

- Under ``--terse-output``, ``cuppa: command: [info] Executing […]`` is no
  longer printed on the success path. Delegated ``[launch]`` bookends and
  counted status lines already name the job; the full argv stays available in
  normal output and on failure.

- Under ``--terse-output``, ``Applying default_use_libs …`` is demoted to
  debug. The package already appears on the resolve location map.

- Parallel coverage reports no longer share one gcovr output directory.
  Each program's HTML and JSON are written under ``gcov-data/{program}/gcovr``
  and moved with a detail pattern that does not treat a shorter program name
  as a prefix of a longer one (``lim`` versus ``lim_table``). gcovr runs once
  per program. A failed move fails the coverage action. The per-program gcovr
  index (``coverage--{program}.html``) and its detail pages are written into
  one directory per program (``{program}/`` under the collated coverage tree).
  That directory is a side effect of the collation target and ``-c`` removes
  it. The by-sconscript link points into the directory. Collation does not
  call ``Install`` while it runs, so those pages are not extra progress
  actions. A project header ``gcov`` cannot open from ``gcov-run`` is copied
  there and ``gcov`` is run again, so the report contains that header's
  lines. ``llvm-cov gcov`` reports a missing source as
  ``path: No such file or directory`` rather than GCC's
  ``Cannot open source file`` line; those paths are staged the same way, so
  a clang report contains the header's lines. Under
  ``--terse-output`` the gcov and gcovr command lines and the
  ``lines:`` / ``functions:`` / ``branches:`` summary stay off the transcript
  unless that step fails.

## [1.13.0] - 2026-10-29

### Fixed

- StopError / SCons refusal lines no longer show a trailing ``0m`` after
  coloured package paths (e.g. missing pkg-config / ``lib_groups`` hints).
  ``highlight_values`` strips ANSI before matching ``[placeholders]``, and
  the GitLab missing-``.pc`` refusal keeps plain prose for that pipeline.

- Under ``--terse-output`` ± ``-Q`` / ``--parallel``, Ctrl-C no longer lets
  late Progress begin checkpoints and their ``→ [location]`` maps dump
  *after* ``[interrupted]``. Announce already dropped sticky ``[....]``;
  progress / location transcript now refuses the same way once interrupt
  is announced (including maps mid-flight after a begin line).

### Changed

- Under ``--terse-output``, actions stopped by Ctrl-C (SIGINT) paint a durable
  notice ``[stopped]`` line during the interrupt drain — progressive in-flight
  chrome (``compiling``, muted-bold pending product), not the done-form
  ``compile`` on ``[ok]``. No argv reprint. Progress / location maps after
  announce are skipped (noise beside ``[stopped]``). The
  ``stopped in-flight actions`` / ``[interrupted]`` close waits for
  ``Jobs.run`` (no longer fires on mid-drain SCons ``Build interrupted.``).
  ``run`` status lines without a node summary fall back to the stashed
  command (no more bare ``· run`` ghosts). Post-interrupt tip teardown
  with no finish nodes (``atexit`` / ``env.Execute``, e.g. postgres
  ``docker stop``) no longer reuses a stale cell ``N/M`` — nested ``→``
  instead; ``RunProcessAction`` keeps ``target`` on the terse stash across
  ``_run_command``. Plan:
  ``design/archive/terse-build-action-heartbeat.md``.

### Added

- ``--skip-location-update`` — freeze location dependency working copies for
  this run (no fetch, clone, or VCS update; missing trees still fail). Package
  downloads and other network stay allowed. Distinct from ``--offline``.
  Refuses with ``--update-develop`` / ``--clone-develop`` /
  ``--checkout-develop-branch`` / ``--reset-develop-branch``. Nest sessions
  inherit the flag. Mode banner when not offline. Plan:
  ``design/archive/skip-location-update.md`` (replaces the soak
  ``skip-resolve`` sketch).

- ``--parallel=N`` — Cuppa CPU affinity plus an explicit SCons / CMake job
  count (short form of ``--parallel --jobs=N``). ``N`` is the **job count
  only**; the affinity mask is the same leave-cores-for-OS set as bare
  ``--parallel`` (not “pin to N cores”). ``N`` may be below or above that
  size (e.g. ``--parallel=20`` on a 16-core host oversubscribes and warns).
  Bare ``--parallel`` still auto-chooses the affinity-aware CPU count;
  combining ``--parallel=N`` with ``--jobs`` / ``-j`` is a ``StopError``.
  Plan: ``design/archive/parallel-job-count.md``;
  [#298](https://github.com/ja11sop/cuppa/issues/298).

- Recognised Clang toolchain aliases include ``clang23`` / ``clang231`` (LLVM 23.x).
  Point-release name parsing for modern Clang majors now matches GCC (e.g.
  ``clang231`` → ``clang++-23.1``). Antora Clang family page ceiling updated.
  Plan: ``design/archive/toolchain-version-currency.md``.

- ``--consume-cascade-dependencies`` (with ``--cascade``) binds each tip
  GitLab dependency to an existing publisher-root
  ``final/<package>/<version>/`` stage and continues with the tip build.
  It does not nest and does not fall back to a registry extract. A missing
  or wrong-toolchain stage stops with a hint to run
  ``--build-cascade-dependencies`` (or ``--amend-cascade-manifests``) first.
  ``--develop`` still wins. Cannot be combined with ``--publish-package``,
  ``--publish-cascade-dependencies``, ``--build-cascade-dependencies``, or
  ``--amend-cascade-manifests``. Under ``--terse-output``, resolve maps show
  ``<publishers>`` when forest tip consume is in force; bound pins use
  location kind ``staged_package`` (develop-winning pins use
  ``develop_package``; registry extracts stay ``package``), and cascade
  prints a single durable ``[cascade] tip · mode · dependencies consume
  (no nest) · N staged packages`` line (tip name info-not-bold; summary
  muted with a plain count like prepare/ready; synthetic ``[==consume]``
  omitted). Matching ``cuppa: ... [info]`` bind notes and the storage-roots
  announcement stay for non-terse output only. Ctrl-C under ``--terse-output``
  drops the outstanding ``[....]`` set and blanks the status row so a later
  cleanup ``[ok]`` cannot chase the caption onto the shell prompt. Plan:
  ``design/archive/cascade-consume-dependencies.md``.

- Under ``--terse-output``, ``env.Run`` / process actions label the durable
  status line as action **``run``** (even under ``--test``; fixtures are not
  tests), with wall **duration** and a **command summary** (or callable name)
  instead of a ``.success`` stamp basename. The summary stays full-length by
  default (terminal wrap); ellipsis fit is opt-in only. Plan:
  ``design/archive/terse-build-action-heartbeat.md``.
- Under ``--terse-output`` on a TTY, in-flight toolchain / process actions show
  a sticky muted ``[....]`` caption on the shared heartbeat status row (six
  columns so fields line up under ``[ok]``), with progressive action words
  (``compiling``, ``copying``, ``running-test``, …). Script / variant / sources use
  durable colours; the in-flight verb and the not-yet-written product leaf are
  muted+bold (no success/info green). Hyphenated progressives follow the verb
  (``test-indexing``, not ``testing-index``). A single in-flight job keeps
  ``→ [....]``; under
  ``-j`` / ``--parallel`` the arrow becomes a muted right-aligned job count and
  the badge embeds the 1-based display index (``5 [...3]``), rotating across
  the outstanding set on a short dwell. Terse spawns keep the heartbeat alive
  for the tool duration. Delegated ``[launch]`` bookends replace the in-flight
  caption.   Nested ``env.Execute(Copy/…)`` no longer leaks finished actions into
  that set (they armed ``[....]`` via ``PRINT_CMD_LINE`` but had no SPAWN finish
  hook). ``[....]`` arms only after a short idle-style delay so fast Copy/Move/…
  emit the durable line alone. Sticky in-progress captions bypass the transcript
  idle gate and chase back onto the status row after each durable write, so a
  stream of quick ``[ok]`` lines cannot starve the display of long armed jobs.
  Stderr/stdout through the terse interrupt filter clears the status row first
  so ``scons: ***`` cannot glue onto a live caption. Plan:
  ``design/archive/terse-build-action-heartbeat.md``.

- GitLab package **named library groups**: publishers may declare ``lib_groups``
  on ``GitlabPackagePublisher`` (travels in ``cuppa-publish.json``). Consumer
  ``use_libs`` and traveling-edge ``use_libs`` accept group names and/or leaf
  stems; groups expand (nested groups recurse, cycles rejected). Group names
  win over same-named leaf stems; a group may still list its same-named primary
  stem as a member (e.g. ``kms`` → ``[kms, kms_protos, …]``).
  ``show_libs_for`` / ``show_all_libs`` report expansions at configure time.
  Plan: ``design/archive/gitlab-package-lib-groups.md``.
- Toolchain **opt-in link append policy**: ``cuppa.toolchains.link_append``
  helpers (``append_static_libs`` / ``append_shared_libs`` / ``append_libpath``)
  call through a toolchain method when present, otherwise keep today's
  ``AppendUnique``. gcc and clang implement ``append_static_libs`` with
  ``Append`` so static-archive order and repeats survive across packages
  (GNU ld). Package link apply, Boost, Quince, and related call sites use the
  helpers. Plan: ``design/archive/gitlab-package-lib-groups.md``.
- Cascade **metadata-only amend nests**: tip ``--amend-cascade-manifests`` with
  ``--cascade`` and a nest companion drives nest argv (nests receive
  ``--amend-package-manifest``). ``--build-cascade-dependencies`` nests become
  ``--stage-package`` + amend (retar, no upload); publish companions keep
  ``--publish-package`` + amend. Tip-only ``--amend-package-manifest`` stays
  single-publisher and no longer enables nest amend. Location
  ``--stage-develop`` project nests still drop amend. Plan:
  ``design/archive/cascade-amend-package-manifest.md``.
- Cascade nest argv **drops tip-local ``cuppa.add_option`` flags** (and their
  values) so nests are not failed by tip-only helpers such as
  ``--tip-local-flag``. Dependency-scoped tip flags were already dropped.
  Plan: ``design/archive/cascade-tip-local-options.md``.
- ``--amend-package-manifest`` always rebuilds the package stamp
  (``AlwaysBuild``): empty-source amend no longer no-ops when a prior
  ``.packaged`` stamp exists (cascade soak: nests finished ``up to date``
  without retarring). Inside ``amend_package``, retar is still skipped when
  the archive already matches the amended stage (unchanged traveling
  metadata / payload) — nests run, compress does not.
- Amend also **seeds** ``cuppa-publish.json`` next to the publisher
  ``sconstruct`` (same as a full ``build_package``). Cascade walks that root
  seed for DAG children; stage-only amend left the walk stuck at tip roots
  when the seed was missing or stale.
- Cascade ``--build-cascade-dependencies`` tip **consumes publisher-root
  stages** (same ``final/<package>/<version>/`` layout as ``--develop``), not
  registry extracts. Nesting runs before tip ``BuildWith`` (stage-develop
  timing); develop still wins when ``--develop`` is active. Missing stage
  after nest → ``StopError`` (no extract fall-back / no download-store mutate).
  Plan: ``design/archive/cascade-build-deps-tip-consume.md``.
- Missing pkg-config leaf names after ``use_libs`` expansion raise
  ``StopError`` with a ``lib_groups`` / forest-stage hint instead of a bare
  pkg-config ``OSError``.

### Changed

- Terse action for the C++ Profiles enforce view is ``cxx-profiles`` (was
  ``profiles``). The in-flight caption is ``enabling-cxx-profiles``.
- Interactive console helpers (visible width, column fit, controlling TTY /
  progress stream, ``CUPPA_STDOUT_IS_TTY`` / ``CUPPA_PROGRESS_*`` nest forward)
  live in ``cuppa.utility.terminal``. Heartbeat, transfer progress, develop /
  git status, storage tables, and terse ``Run`` paint import from that module
  instead of duplicating probes.

### Fixed

- ``env.Run`` / process ``Monitor`` no longer writes ``Running Process`` /
  ``= done =`` straight to ``sys.stdout`` (which glued quiet/terse heartbeat
  captions onto the banner). Writes go through ``write_transcript``. Under
  ``--terse-output`` the verbose banner, timing block, live child echo, and
  ``Popen2`` argv echo are suppressed (logs stay on disk); the durable terse
  ``[ok]`` / ``[error]`` line remains. Plan:
  ``design/archive/terse-build-action-heartbeat.md``.
- Cascade ``--build-cascade-dependencies`` early nest no longer **drops
  tip package factories whose version is still ``None`` / ``latest``**
  (e.g. ``boost_package`` remembered ``1.92``). Edge seeding now runs the
  same ``default_version`` resolve tip ``BuildWith`` uses, so the early
  graph matches the post-resolve tip (regression vs the pre-early-pass
  9-package amend plan).
- Stage resolve under tip consume **must match the tip toolchain**. A
  ``gcc15`` tip no longer silently binds a ``gcc16/…`` forest stage
  (ABI/link mismatch). Nest-default ``rel`` for a ``dbg`` tip of the
  **same** toolchain remains expected and preferred. Plan:
  ``design/archive/cascade-build-deps-tip-consume.md``.
- Tip ``--dbg`` forest-stage bind now **prefers nest-default ``rel``** over
  a same-toolchain stale ``dbg`` stage when both exist (soak bound Oct-old
  abseil ``dbg`` while nest amended ``rel``).
- Cascade nested compress/upload progress: tip keeps an open progress tty
  and forwards it with ``CUPPA_PROGRESS_FD`` + ``pass_fds`` on POSIX
  (path-only ``CUPPA_PROGRESS_TTY`` reopen fails after nest
  ``start_new_session`` loses the controlling terminal). Windows omits
  ``pass_fds`` (unsupported), never advertises or consumes
  ``CUPPA_PROGRESS_FD`` across processes (stale fds caused EBADF on
  GitHub Actions), probes ``CONOUT$`` writability before treating it as
  a tty, and reopens ``CONOUT$`` / ``CUPPA_PROGRESS_TTY`` in nests.
  ProgressReporter swallows write failures so a dead console cannot fail
  download or package create. Nests keep interactive TTY progress —
  normal ``\\r`` rewrite and terse muted alive+bar — instead of non-TTY
  newline spam (normal) or silence (terse).
- Terse transfer alive widget advances on its **animation cadence** (pulse /
  spinner timer). Byte-progress updates **ensure** (do not cancel/restart)
  that timer — rapid per-file compress callbacks were resetting it and
  freezing the ECG on the rest frame ``|---------|``. Overwrite dwell finishes
  a cycle already started after the idle gate (quick bars stay readable);
  long transfers that already showed a full cycle clear without an extra
  post-complete animation.
- Normal ``-Q``/``-s`` transfer progress now shows the **same alive widget**
  as the quiet heartbeat row (muted bar was previously alive-less, so some
  quiet transient lines pulsed and compress/download did not).

## [1.12.0] - 2026-10-13

### Changed

- Cascade nested package publish / stage / build-deps sessions default to
  ``--rel`` so tip ``--dbg`` / ``--cov`` no longer change nest package stems.
  Pass ``--cascade-variants`` to forward tip build variants into those nests.
  Location ``--stage-develop`` project nests keep tip variants. Plan:
  ``design/archive/cascade-consume-ux-soak.md`` (``cascade-nest-rel``).
- ``--cascade-plan`` finish when publisher trees are still **to clone first**:
  suggests ``--collect-cascade`` with ``--clone-publishers`` **to clone only**,
  or drop ``--cascade-plan`` and pass ``--clone-publishers`` with a nest companion
  **to clone on the way** (closing **to fetch the publisher trees this plan still
  needs**). Plan mode never clones, so the old “pass ``--clone-publishers`` …
  to make this plan executable” pitch is wrong when clones are already planned.
- Cascade / tip-consume UX (soak): ``--list-dependencies`` gap remarks prefer
  ``not extracted`` (same info paint as ``in use``; SIZE ``?``) when a registry
  URL or cached download can retrieve the tip extract; bare ``missing`` stays
  for gaps with no retrieve story.
  Cascade finish-line remedies no longer pitch ``--clone-publishers`` when
  failing nodes lack a URL ``package_source`` (including under an explicit
  ``--publisher-root``). Plan finish copy uses ``project`` / ``package`` and
  ``N nested dependencies``. ``--cascade`` + SCons ``-n`` nest companions refuse
  earlier with “Did you mean ``--cascade-plan``?”.
  Antora: two-questions framing on cascade + list gap table. Plan:
  ``design/archive/cascade-consume-ux-soak.md``.

### Added

- GitLab package **version ranges** on consumer ``package_dependency`` and
  traveling-manifest edges: exact (``1.28.0`` / ``==1.28.0``), minimum
  (``>=1.28.0``), and existing ``latest``. Diamonds **intersect** bounds;
  incompatible pins ``StopError`` with both parents named. Soft bounds prefer a
  satisfying cache / remembered pin; ``--refresh-downloads`` may select a higher
  registry version. Pip-style spellings (``~=``, ``^``, comma lists) are refused.
  ``--list-dependencies`` shows ``bound → concrete`` for soft edges. Plan:
  ``design/archive/gitlab-package-version-ranges.md``.
- ``--cascade`` as the master flag to enable package-dependency cascade (nest
  sessions / publisher trees). ``--build-and-publish-dependencies`` is a
  **deprecated** alias (removed in 2.0); companions still choose nest-build vs
  nest-publish (``--build-cascade-dependencies`` is the no-upload “as-if
  published” path). Plan: ``design/archive/cascade-enable-rename.md``.
- Transfer and archive progress: shared engine for download, extract, and package
  ``compress``. **Normal TTY** shows the progress bar only (no alive widget);
  under ``-Q``/``-s`` that bar is muted, idle-gate delayed, and overwritten on
  completion. **``--terse-output`` TTY** shows alive (unless
  ``--quiet-heartbeat=off``) + ``→`` + bar, muted, idle-gate reveal, animation
  dwell then overwrite, then a durable identity line
  (``→ [download] src → dest`` / variant ``[ok] · download · …``). Non-TTY
  periodic lines are **normal mode only**. Package archive create no longer runs
  a silent multi-minute ``tar``.   Location git update/clone under terse now arms
  ``operation_status`` so the idle-gate alive wait is not starved (retrieve skips
  multi-line INFO and pip's ``git fetch`` is quiet). Captions are mode-aware:
  terse correlates the location-map ``<token>`` with the resolved ``url@branch``
  form, padded to the ``[location]`` column (``Updating   <base64> ·
  git+https://…@master``); normal (including ``-Q`` without terse) keeps a full
  ``Updating […] in [~/…] on <branch>`` line so short names are not shown
  unanchored. In-progress captions are sticky (do
  not age out to the pulse-only anchor); ordinary event INFO still ages out.
  Terse-without-quiet ``operation_status`` uses the same wrap-off / erase-EOL
  protocol as the quiet heartbeat, fits the caption to the TTY width, and is
  cleared before each terse transcript line (so pulse frames no longer shear
  into ``→ [update]``). GitLab package **publish** uploads via shared
  ``upload_file`` (HTTP PUT + ``ProgressReporter``) instead of silent
  ``curl --upload-file``, so large registry puts get the same mode-tuned bar
  as download/compress; durable ``[publish]`` identity lines unchanged. Plan:
  ``design/archive/transfer-and-archive-progress.md``.
- Terse resolve honesty and package retrieve identity: ``[ready]`` closes after
  every toolchain × variant × sconscript has been read (no longer on the first
  tip ``BuildWith``), so multi-toolchain package collects stay under
  prepare→ready. Resolve maps ``<downloads>`` and ``[registry] <host_project>``;
  package ``[location]`` RHS is ``name/version`` (no tool-variant stem);
  ``[collect]`` / ``[extract]`` use
  ``<registry> → <downloads>/packages/<token>/archive`` and
  ``… → <dependencies>/<stem>/<token>`` (token already carries version).
  The package token inside ``<downloads>/packages/<token>/…`` stays subdued
  (the line already leads with ``<token>``); only the archive leaf is
  emphasised. Terse/quiet transfer progress subdues the progress body while
  the alive ECG stays hospital-green. Publish/transfer identity lines keep
  ``https://`` intact (no ``normpath`` collapse to ``https:/``) and shorten
  GitLab generic package destinations to ``<registry>/name/ver/file`` after
  the ``[registry]`` map. Terse cmake delegate stdout turns
  ``-- Up-to-date:`` into a quiet-heartbeat ephemeral pulse and, when every
  line was up-to-date, prints one muted ``-- All targets Up-to-date``
  confirmation; ``-- Installing:`` / ninja build lines still stream.
  Transcript writes clear a live ``ProgressReporter`` bar so compress/upload
  cannot shear onto cmake ``→`` children. Identical mode banners
  (e.g. ``Running in OFFLINE mode``) emit once per process. Quiet+TTY durable
  lines (terse transcript and console reports) share ``heartbeat.write_line``:
  clear status and write on the heartbeat stream under one lock when the
  ultimate console is interactive — never dual-write TTY+pipe (fixes ECG
  shear and nested OFFLINE ×2). Nested ``cuppa`` preserves outermost
  ``CUPPA_STDOUT_IS_TTY``. CMake install preamble no longer blocks
  ``-- All targets Up-to-date``. Plan:
  ``design/archive/console-write-ownership.md``. Cascade nested ``cuppa`` sessions
  are remembered like build children and torn down as a **process tree** on
  tip Ctrl-C (first interrupt stops a long nest; no orphaned ninja/cmake
  writing to ``/dev/tty`` after the shell returns). Between nests the tip
  announces ``parent session`` plus terse ``[cascade] … exiting|entering``
  around consume refresh/extract (``entering`` also before the first nest;
  one rule between nests — no double-rule gap). Tip-scoped
  ``[cascade] tip [==ver] · begin|end · N packages|uploads`` bookends the
  nest run (blank after plan; blank then ``end`` after the
  ``cascade sessions complete`` banner). Publisher tips defer cascade until
  after resolve ``[ready]`` (same post-read hook as consume-only), so the
  order is prepare → children → ``[ready]`` → plan → begin → nests → end
  rather than plan inside the prepare span. Nest labels use plan pin spelling
  (``name [==version] (package)``); nest end says
  ``uploaded [archive.tar.gz]`` (brackets plain, leaf notice) when the
  marker carries a path. Property-based resolve ensure phases remain
  deferred — see ``design/archive/transfer-and-archive-progress.md``.
- Quiet+TTY / terse heartbeat: one shared status-row writer for retrieve
  ``operation_status`` (quiet diverting *and* compact ``--terse-output``
  without ``-Q``). Dropped the second paint loop that truncated captions at
  the launcher pipe's 80-column fallback and froze a single ECG frame while
  full-cycle dwelling. Uncounted resolve children (``[location]`` /
  ``[update]`` / …) clear the row without that dwell so prepare→ready stays
  network-bound instead of ~1.5s×N sleeps. ``diverting()`` means quiet+armed
  only; compact terse may arm the row via ``ensure_status_row`` without
  folding INFO onto it.
- Quiet+TTY heartbeat: console report bodies (purge/list/wipe tables, not only
  mode banners) route through ``write_report`` while diverting, so stdout-pipe
  chunks cannot glue onto the status caption (``…downloadsRemoving…`` /
  rule-line shear). ``ensure_report_stream`` wraps default ``sys.stdout`` for
  dependency, storage, toolchain, and publisher actions; report writes also
  mark the transcript idle gate so INFO cannot repaint between table lines.
- Quiet+TTY heartbeat: under ``-Q`` / ``-s`` on an interactive terminal, Cuppa
  keeps generating info records but folds them onto one subdued status line
  (width from the controlling TTY; VT100 wrap-off + erase-to-end-of-line).
  ``-c`` / ``--clean`` without ``--terse-output`` forces classic quiet (no
  status row): SCons prints ``Removed …`` via ``display()``, which used to
  shear onto the heartbeat (``|•--------|Removed …`` / ``downloadsRemoved``).
  With ``--terse-output``, those lines fold onto the status row with a durable
  count (see Changed above). While diverting, other SCons ``display()`` lines
  are routed through ``write_line`` as a safety net.
  Heartbeat ``?7l`` (disable autowrap) is always paired with ``?7h`` on
  clear/reset/atexit, and construct start force-heals wrap if a prior cuppa
  exited mid-pulse — otherwise later builds look "unwrapped" (long ``g++``
  lines truncate at the terminal margin).
  Default ``--quiet-heartbeat=pulse`` is a bordered ECG widget (hospital-green
  QRS); ``spinner`` selects classic ASCII; ``off`` disables the status line.
  Pulse form is ``|<widget>|  <message>`` (no ``working`` word — the ECG is
  enough); spinner keeps ``working <spinner>  <message>``. With ``--terse-output``
  the ``→`` lines up with location-map arrows.
  Captions and transcript reveal wait one full animation cycle so the line does
  not flash unreadably (warnings clear immediately).   After a transcript write,
  INFO captions stay pending until a short idle gate (latest wins) so a fast
  ``terse–info–terse`` stream cannot seize the row and stall the next line.
  Same-row caption updates keep the current ECG/spinner frame and do not
  restart the pulse timer (only the pulse tick advances the widget and
  re-arms). Leaving the status row (clear / transcript) resets the cycle
  so a mid-beat does not resume on the next line. Quiet retrieve
  ``operation_status`` hands off with an in-row sticky release (no
  full-cycle dwell+clear between Updating captions). Console mode banners
  clear the status on the
  progress TTY so the ``cuppa`` launcher cannot append them to ``working …``;
  when the launcher itself is piped (CI, redirects) the banner is also
  written on the stdout pipe so capture still sees it. Terse and command
  transcript writes are serialised under ``-j`` / ``--parallel``. Pipelines
  and CI stay silent (no heartbeat without a TTY). Transfer/archive progress
  under quiet uses the same muted alive+metrics line (not the old multi-line
  download bar). ``--verbosity=`` still wins. Plan:
  ``design/archive/quiet-tty-heartbeat.md``.
- ``cuppa --native-output``: pass spawned toolchain diagnostic lines through with
  the tool's own colour (GCC ``-fdiagnostics-color=always``, Clang
  ``-fcolor-diagnostics``, MSVC ``/diagnostics:caret``). A modifier on the normal
  or terse transcript, not a third mode. Cuppa still classifies lines (stripping
  ANSI for matching), prints ``= Error N =`` / ``= Warning N =`` banners, and
  the ``=== Errors N ===`` summary. ``--minimal-output`` is ignored with a
  warning. Refused with ``--raw-output`` or ``--scons-output``.
- ``cuppa --terse-output``: one status line per tool run,
  ``[ok|warn|error] sconscript · variant · action file``. A compile names the
  source in the project tree, or ``~/...`` when the file lives under the home
  directory. ``gcc-ranlib-16`` and ``llvm-ranlib`` are ``index``, not a second
  ``archive``. An unrecognised command is ``run``. A known SCons builder is
  named from its command instead: ``tar``, ``zip``, ``text`` (``Textfile`` and
  ``Substfile``), ``copy`` (``CopyAs`` and ``CopyTo``), ``jar``, ``javac``,
  ``m4``, ``lex``, ``yacc``, ``swig``, ``rpcgen``, ``rpm``, and the TeX tools.
  A warning or failure prints
  the command and its output, then that line as the summary. Python actions
  (copy, SCSS, CMake, run, and the other labelled methods) get the same line.
  A clean ``Install file:`` is ``copy``, shown as ``source → dest`` with
  ``<working>``, ``<final>``, or ``<artefacts>`` (that variant's flat folder, or
  a report path that contains the variant and sconscript). ``Execute(Copy(...))`` inside another action is that same line, and
  the caller's own description stays hidden. A nested ``Touch`` stays hidden. A clean tool such as ``asciidoctor``
  stays hidden; a warning or error from that tool is printed before the
  summary. A passing test is one ``[pass]`` badge, in the quieter green with
  plain black text, or the paper colour on a light console. A failing
  roll-up is a ``[fail]`` badge in the same quiet
  style. The test name is that kind of badge too. A ``test-case`` uses the
  same text without the badge. Counts are ``11/12 cases, 40/52 assertions``,
  and a run with no assertion total says ``no assertions``: a notice-yellow
  badge on a roll-up, with paper-coloured text on a light console, and a
  bold notice on a ``test-case`` in that same dull yellow. Status tokens share a six-column field, so
  ``[ok]`` lines up with ``[pass]`` and ``[warn]``. ``[error]`` runs one
  column past that. A failure prints each failing ``test-case``, then the
  binary's ``[fail]`` roll-up.
  ``--show-test-cases`` also prints the cases that passed. Without
  ``--terse-output`` they are left alone. Ctrl-C prints
  ``interrupted — stopping in-flight actions...`` instead of a per-target
  ``Error -2`` list.   The first Ctrl-C also ``SIGINT``s remembered build
  children (including ``cmake --build`` / ninja delegates) so a long
  delegated graph stops and drains, rather than continuing until a second
  interrupt; a SIGINT exit is not logged as ``cuppa: command: [error]`` /
  ``[error]`` terse status — the interrupt banner owns the close
  (``stopped in-flight actions``, then
  ``[interrupted] reached 57%: 1280/2245 · 80 ran · 1200 up to date``).
  Under ``-j`` / ``--parallel``, the first terse ``[error]`` is followed once
  by ``failed — draining in-flight jobs...`` so later ``[ok]`` lines from
  already-running jobs are not mistaken for keep-going. Serial builds and
  interrupt banners skip that note. The fraction is the whole build,
  completed against what was going to run.
  A second Ctrl-C prints ``aborted`` and ``SIGTERM``s stubborn children,
  with no closing line. An action line leads with
  this sconscript and variant's tally and the whole-build percent
  (`` 19/182 · 10%``). The fraction is that sconscript and variant; the
  percent is the whole build. Counts reserve three digits and the percent
  three (so ``100%`` does not shift the status column), and grow past
  that. A ``→`` line is indented so ``[status]`` stays in that column.
  Work SCons finds up to date counts as already done.
  A status line that is not part of that tally leads with ``→``. A nested
  ``Execute`` is one of those lines: ``copy``, ``move``, ``delete``,
  ``mkdir``, ``chmod``, or ``run``. ``Touch`` stays hidden. A
  ``[progress]`` checkpoint marks the begin and end of the sconstruct, each
  sconscript, and each variant. ``[ok]`` starts in the same column as
  ``[progress]``. The sconstruct path is ``~/...`` even inside the project.
  The leaf and the directory before it are info. A variant cell stays
  subdued, with ``dbg``, ``rel``, and ``cov`` plain. ``begin``, ``end``, and
  an action are bold in the plain ink. On a dark console that is bold
  white, not the info blue that bold alone becomes. A middot separates them from the counts
  (``40 sconscripts · 1 variant · 1800/2244 actions``,
  ``1 variant · 24/58 actions``, or ``24/58 actions``). HTML test reports are ``test-report``, the index is ``test-index``,
  and a Bitten report is ``bitten-report``. Profiles merge is ``profiles``,
  a module map is ``module-map``, a package amend is ``amend``, Boost's
  ``build-b2`` bootstrap, its ``b2`` library build, and its toolset file is
  ``boost-toolset``.
  ``--terse-output-show-actions`` prints the raw action after the status
  line. On Windows the SCons child still speaks UTF-8, and a glyph the
  console cannot encode is replaced instead of ending the transcript.
  Before the first
  begin line, actions SCons already considers up to date are counted, so
  the percent includes them. The opening totals are the sconstruct
  ``begin`` line, not a line of their own. ``-Q`` still
  hides SCons ``Progress(...)`` lines. The checkpoint stays.
  ``[completed]`` then reports how many ran, how many were up to date, the
  test cases, and how many nested calls ran. A successful build ends with
  ``[completed] build succeeded``, or ``[completed] build up to date`` when
  no terse action ran. ``[completed]`` has no tally. Does not imply
  ``--minimal-output``. Refused with ``--raw-output`` or ``--scons-output``.
  ``--normal-output`` selects the normal transcript again. It overrides
  ``--terse-output``, including a choice saved in ``configure.conf`` or
  ``~/.cuppaconfig``. Passing both transcript flags is an options error.
  The saved key is ``terse_output``: true is terse and false is normal.
- ``cuppa --scons-output``: leave SCons' own spawn in place so child output is not
  run through Cuppa's processor. Cuppa colour on logs and reports stays.
  ``--raw-output`` remains that plus no colour. Refused with ``--minimal-output``.
- ``cuppa --info``: print the installed package version and exit without loading
  a project ``sconstruct`` (works without ``-D``). Supports ``--offline`` and
  ``--list-format=json``.

### Changed

- ``--terse-output`` file cells and delegated builders: ``compile`` /
  ``compile-*`` / ``markdown`` / ``asciidoc`` show ``source → product``;
  ``cp`` / ``copy`` / ``install`` onto a ``.a`` spell as ``copy``, not
  ``archive``; CMake and Boost ``b2`` print
  ``delegate … [launch] <variant> · <action> · …`` then muted ``→`` child
  lines, with a counted ``[done]`` close that names ``-B …`` (or the ``b2``
  stage) instead of a stamp file.   Summary tokens inside the file cell are
  space-separated (argv-like); middots stay between Cuppa fields. Ordinary
  unit success stays ``[ok]``. The whole-build close is ``[completed]``
  (was ``[done]``). ``cuppa.utility.command.run`` opts into that handoff
  only when ``terse_action`` / ``terse_summary`` is set. Build-wide tools
  may set ``label_terse_action(..., shared=True)`` so the variant slot
  shows ``shared_across_variants`` instead of the triggering cell (Boost
  bootstrap ``build-b2`` and ``boost-toolset``); this is an author override,
  not graph inference. Bootstrap ``build-b2`` names the extract product
  (``<boost>/b2``) and prints an uncounted nested ``copy`` from the engine
  tree. Begin checkpoints print location maps
  (``→ [location] <sconscript> · <variant> · <working> = …``) so ``-j`` can
  split them from the ``[progress]`` begin; authors register extras such as
  ``<boost>`` with ``label_terse_location``. Location libraries and the
  dependencies root register sconstruct-scoped tokens during
  ``[prepare]`` / ``[ready]`` (action ``resolve``, ``0%``) with live maps
  and retrieve children (``[update]`` / ``[clone]`` / ``[collect]`` /
  ``[download]``). ``[ready]`` prints resolved totals. ``[progress]`` stays
  for sconstruct/sconscript/variant begin/end. Read maps carry a kind
  (``root`` / ``repository`` / ``archive`` / ``package``); the close summary
  counts those kinds from registered maps after default ``BuildWith``
  (so traveling-manifest packages are included). When the resolved set is
  larger than ``default_dependencies``, the line is
  ``N dependencies (D declared, T transitive)``. Transitive maps append
  ``· transitive`` (info colour); declared maps stay unmarked.
  ``<packages>`` prints on variant
  begin as ``<dependencies>/<package-tool-variant>``. Root and package map
  values paint every path segment and the slashes between them info+bold;
  a nested parent token on the value stays subdued. ``link``, ``archive``, and ``index``
  name the located product (``<final>/…`` or ``_build/<fmt>/<variant>/final/…``),
  not a bare leaf; ``run`` / ``test`` / ``benchmark`` use that same located
  program cell (``<final>/…``) so a test lines up with the ``link`` that built
  it; ``test-case`` mutes ``<final>/`` (and the slash before the case) but
  leaves the binary name plain. GitLab package extracts nest as
  ``<packages>/<boost_package>/…``. The artefacts-root token is
  British ``<artefacts>`` (env still accepts the US ``abs_artifacts_root``
  alias).
- Mode banners (`Running in … mode`, including OFFLINE and cascade plan/collect/update)
  print on stdout as console reports, so `-Q` and `-s` / `--quiet` no longer hide
  them. Info logs are unchanged. Channel map: ``design/plans/console-channels.md``.
- Quieter configure logs: demote managed-toolchain registration and the full
  available-toolchain name dump to `--verbosity=debug`; use `--list-toolchains`
  for inventory. Default variant/action messages now list sorted names instead
  of stringified objects.

### Fixed

- Filter no longer warns that a missing extensionless path is "probably a
  directory". Not-yet-built Program targets under ``final/`` (and similar)
  hit that heuristic during configure and ``--cascade-plan``, with no
  operator mitigation. Match behaviour is unchanged (still excluded until
  on disk as a file); the breadcrumb is ``debug``. Existing directories stay
  excluded, also at ``debug`` instead of ``warn``. Plan:
  ``design/archive/filter-directory-warn.md``.
- GitLab ``version="latest"`` consume: if the Packages API is unreachable
  (DNS or connection) and a remembered ``gitlab_package_latest_*`` pin
  exists, warn and reuse it instead of ``StopError``. ``--offline`` still
  skips the probe. Publish ``version="latest"`` still requires a live list.
  Under ``--terse-output`` this is a ``[version]`` child (``retrieved as``,
  ``retrieve failed, using remembered``, or hard ``no version available``).
  SCM update that cannot fetch but has a local tree prints
  ``update failed, using available extract`` on ``[update]`` and does not
  repeat ``cuppa: location: [warn]``. A failed ``git ls-remote`` default-branch
  probe no longer ``StopError``s when ``location_default_branch`` can still
  name the on-disk tree.
- Windows MAX_PATH location hashes stay URL-derived. Terse ``name_hint``
  must not change on-disk folder names (list/remove identity).

## [1.11.0] - 2026-09-28

### Changed

- Design housekeeping for the 1.11.0 cut: promote completed package-workflow,
  list-deps, docs-hub, stage-develop, run-list, and local-gate plans to
  ``shipped`` under ``design/archive/``; refresh ROADMAP cycle focus for what
  ships vs defers to the next cycle.

### Added

- ``python -m scripts.local_gate`` — contributor pre-push orchestrator (venv re-exec,
  subprocess ``cuppa`` smoke, then flake8 / pylint / unit / integration). Exit ``2``
  means environment broken; ``1`` means a gate step failed. Modes: ``--unit``,
  ``--integration``, ``--preflight-only``, ``--skip-integration``. Design:
  [`local-gate`](design/archive/local-gate.md).

- Local integration gate parallelism — per-test ``HOME`` / ``USERPROFILE``
  isolation under ``tmp_path``, ``pytest-xdist`` in ``requirements.txt``, and
  ``local_gate`` defaulting integration to modest ``-n`` (at most 4)
  ``--dist=loadfile``. ``--serial-integration`` keeps the serial spelling for
  bisect. Design:
  [`integration-parallel-local`](design/archive/integration-parallel-local.md).

- ``--refresh-downloads`` / ``--refresh-downloads=NAMES`` — opt-in configure-time
  re-fetch of GitLab package archives (and re-extract) so same-version registry
  overwrites are not sticky. Bare flag refreshes all project-used GitLab package
  dependencies; ``=NAMES`` selects by Cuppa dependency or registry package name.
  Refuses ``--offline``; skips ``--develop`` / local stage; skips drop under
  ``-n`` / ``--no-exec``. Complements purge/wipe. Design:
  [`package-download-refresh`](design/archive/package-download-refresh.md)
  ([#296](https://github.com/ja11sop/cuppa/issues/296)).

- ``--build-cascade-dependencies`` with ``--build-and-publish-dependencies`` —
  leaf-first nested **build** of the GitLab package DAG without registry upload,
  then tip build only. Nested sessions use project-only argv (no
  ``--publish-package``). Cannot combine with ``--publish-package`` or
  ``--publish-cascade-dependencies``. Registry HEAD skip-if-current does not
  apply on this path. Design:
  [`package-build-publish-deps`](design/archive/package-build-publish-deps.md)
  question 3 ([#297](https://github.com/ja11sop/cuppa/issues/297)).

- ``--list-location=storage|publishers|develop|active`` on ``--list-dependencies`` —
  overlays working-copy paths marked ``[dev]`` / ``[pub]`` (publisher forest under
  ``--publisher-root``, configured ``develop=``, or ``active`` with ``--develop``
  gating develop-over-publisher precedence). Orthogonal to ``--list-format`` and
  ``--list-scope``: compact text puts a plain mark and subdued path on the identity
  DEPENDENCY label (including nest ``requires`` identities; replacing bracket detail
  or appending when none); verbose keeps a LOCATION column with info marks. Design:
  [`package-build-publish-deps`](design/archive/package-build-publish-deps.md)
  question 1b ([#297](https://github.com/ja11sop/cuppa/issues/297)).

- Verbose LOCATION download mark renamed from ``[D]`` to ``[dl]`` (download /
  archive), aligned with ``[dev]`` / ``[pub]``. Marks are info-coloured; paths
  follow the row. Legend footer names ``--purge-dependencies`` and real publisher /
  downloads roots.

- ``--list-dependencies`` reclaim footer lists remove / purge / wipe and named
  ``--force-wipe-dependencies`` before the orphan sweep, with used/unused vs
  referenced/unreferenced wording matched to ``--list-scope``. Command lines use
  a shared ``<filter>`` placeholder (comma-separated ``[selector]name/qualifier``;
  not ``[]`` alone, which is list-tree selector syntax); reclaim flags are
  emphasised info; detail lines are subdued. Wording distinguishes build-product
  clean (remove), same plus download with extract staying (purge), and whole
  extract plus download (wipe). The footer Note lists the four filter forms and
  a short fnmatch / examples tree; type group rows show muted selector aliases
  (compact ``[gl]``; verbose ``select as [gl], [gitlab] or [gitlab_package]``).
  Verbose ``[pub]`` LOCATION paths follow ``[dl]`` colour (info when used,
  subdued when unused); ``[dev]`` paths stay plain when used and subdued when
  unused. The reclaim footer Note wraps like judgement-tree prose.

- ``--list-dependencies`` nests the traveling-manifest **package closure** of tip-selected
  GitLab extracts under each tip version’s ``requires`` group as sized package trees
  (versions → toolchains). Closure-only packages leave the top-level unreferenced list and
  stay protected from ``--force-wipe-unreferenced-dependencies``. Nested ``requires`` under
  those packages remain label edges. Design:
  [`list-deps-requires-closure`](design/archive/list-deps-requires-closure.md) (pass A).

- ``--list-publishers`` / ``--remove-publishers`` / ``--remove-all-publishers`` —
  inspect and reclaim the cascade publisher forest under the in-force root
  (``--publisher-root``, else ``<storage-root>/publishers``). List report matches
  ``--list-develop`` chrome (STATUS / SIZE / judgement tree / update hint).
  Remove reuses that ruled table with a leading REMARK column (``would rm`` /
  ``removed`` / ``skip``) and ``as_remove_notice`` row paint, plus a size summary —
  same vocabulary family as ``--remove-dependencies``. Sibling storage actions to
  ``--list-downloads``; never delete a develop-linked path. Design:
  [`package-build-publish-deps`](design/archive/package-build-publish-deps.md)
  question 1a ([#297](https://github.com/ja11sop/cuppa/issues/297)).

- Pure-consume cascade (**Phase 4**): a tip with no ``GitlabPackagePublisher`` can
  seed ``--build-and-publish-dependencies`` from tip ``package_dependency`` /
  ``boost_package.define`` edges that carry ``package_source``, expand the DAG from
  each tree’s ``cuppa-publish.json``, and nest-publish then tip-build. Real
  nest-publish uses ``--publish-cascade-dependencies`` (tip build only; both
  consume-only and publisher tips) or ``--publish-package`` (nested publish + tip
  upload). Bare cascade alone is refused; the two publish actions cannot be
  combined. Stop modes still work without a tip publisher. Design:
  [`package-build-publish-deps`](design/archive/package-build-publish-deps.md)
  Phase 4 ([#297](https://github.com/ja11sop/cuppa/issues/297)).

- ``boost_package.define(..., package_source=…)`` forwards the same consume-site
  publisher URL metadata as ``package_dependency`` (for ``--clone-develop`` /
  cascade). Design:
  [`package-build-publish-deps`](design/archive/package-build-publish-deps.md)
  Phase 3 ([#297](https://github.com/ja11sop/cuppa/issues/297)).

- ``GitlabPackagePublisher`` accepts ``version="latest"`` (or ``"current"`` /
  ``None``): the publisher-tree ``cuppa-publish.json`` seed may keep that
  floating token while the staged archive and registry upload always record
  the resolved concrete pin (from ``BuildWith``, Boost latest for package
  ``boost``, or registry latest). General facility for any GitLab package
  publisher; Boost is the common workflow that needs the floating seed today
  (see Publishing packages — Publisher ``version="latest"``). Design:
  [`package-build-publish-deps`](design/archive/package-build-publish-deps.md)
  question 10 ([#297](https://github.com/ja11sop/cuppa/issues/297)).

- Cascade Phase **2c**: ``--force`` with ``--build-and-publish-dependencies``
  rebuilds and uploads every resolved dependency even when the tip's consume
  archive already matches the registry. Nested sessions that are current are
  skipped with a ``skipped (current)`` banner; end banners report
  ``uploaded [archive.tar.gz]`` (basename when known) or ``no registry upload``.
  Design:
  [`package-build-publish-deps`](design/archive/package-build-publish-deps.md)
  ([#297](https://github.com/ja11sop/cuppa/issues/297)).

- Under ``--build-and-publish-dependencies``, tip package deps that cascade can
  publish no longer die on an initial registry ``404`` during pre-sconscript
  ``BuildWith``: the fetch is deferred until nested publish refreshes the tip
  consume cache (package-develop-local Slice F). Ineligible registry-only deps
  still fail immediately. Design:
  [`cascade-defer-404`](design/archive/cascade-defer-404.md)
  ([`package-develop-local`](design/archive/package-develop-local.md) §6).

- ``--stage-develop-plan`` (requires ``--develop``) prints the leaf-first order of
  location ``develop=`` trees that ``--stage-develop`` would nest-build, then
  exits without nesting. Location ``--stage-develop`` itself now nests in that
  order when edges among candidates are known (``develop=`` in each tree's
  sconstruct / ``cuppa-publish.json``). Design:
  [`stage-develop-locations`](design/archive/stage-develop-locations.md) L4.

- ``--stage-develop`` also nest-builds (and nest-cleans) **location** ``develop=``
  trees that have an ``sconstruct`` — a normal nested project session, then the tip
  still uses the develop path. Location ``--develop`` alone stays a path swap with
  no nest. Design: [`stage-develop-locations`](design/archive/stage-develop-locations.md).

- ``--develop`` on a **publisher-shaped** package ``develop=`` path (tree with an
  ``sconstruct``) **discovers** a local stage under
  ``_build/.../final/<package>/<version>/`` and links it — no registry round trip
  ([`package-develop-local`](design/archive/package-develop-local.md) slice D).
  Pass ``--stage-develop`` (requires ``--develop``) to nest-build that stage
  (``--stage-package``, no upload) and to nest ``-c`` into those trees. A missing
  stage without ``--stage-develop`` stops with a hint. Prefix-shaped ``develop=``
  (``include/`` + ``lib/``, no ``sconstruct``) still swaps in with a log note.
  ``--stage-package`` cannot be combined with ``--publish-package``.

### Changed

- ``--list-publishers`` matches ``--list-develop`` chrome: ruled STATUS table with
  SIZE, UPSTREAM, severity paint, judgement tree, last-fetch note, and an
  ``--update-publishers`` fast-forward hint. Question 1a on the cascade plan;
  a publishers section on ``--list-dependencies`` remains open as question 1b.
  Design: [`package-build-publish-deps`](design/archive/package-build-publish-deps.md)
  ([#297](https://github.com/ja11sop/cuppa/issues/297)).

- ``--collect-cascade`` finish lines name **newly cloned** vs **reused** publisher
  trees when a collect run mixes forest reuse and clones (for example
  ``2 publisher trees collected, 1 newly cloned, 1 reused``). Design:
  [`package-build-publish-deps`](design/archive/package-build-publish-deps.md)
  question 7 ([#297](https://github.com/ja11sop/cuppa/issues/297)).

- ``--cascade-plan`` node judgements keep remedies local (``pass --develop to use
  this existing tree``, ``pass --clone-publishers to fetch it`` / ``to clone into
  […]``). The finish-line remedy tree always names how to proceed: when every
  dependency already has a publisher tree, it lists the companion publish action
  (``--publish-cascade-dependencies``, and ``--publish-package`` on a publisher tip)
  and ends with **to run this plan**; unused develop paths that the forest already
  covers may add an optional ``--develop`` preference (worded **where set** when
  only some dependencies have develop configured; others keep the listed publisher
  paths) without reframing the plan as blocked. When ``--develop`` and/or
  ``--clone-publishers`` are still required to
  place a tree, the same shape ends with **to make this plan executable**.

- Consume-only cascade tips label the tip as **(this project)** (and an intro that
  names tip build only) rather than **(this package)**, which remains for publisher
  tips.

- Doc samples: ``list-dependencies-requires`` fixture includes an unused nest
  toolchain; paired ``list-dependencies-requires-resolve`` shows
  ``--list-scope=resolve`` keeping that variant under tip ``requires``.

- Doc samples: ``cascade-plan`` / ``cascade-plan-consume`` / ``cascade-plan-clone``
  and ``list-publishers`` now generate semantic HTML (and text/JSON siblings)
  via ``python -m scripts.generate_doc_samples``, and Antora includes those
  fragments on Publishing Packages and Listing publisher trees. Managing-deps
  comparison tables use cell-per-line layout so underscore paths do not break
  AsciiDoc cell counts; the versioning ``done`` vs ``shipped`` anchor sits above
  its heading to avoid a duplicate-id warning.

- ``--list-dependencies`` / ``--list-downloads`` **Option A scopes**: default
  ``--list-scope=all`` uses **usage** grouping (``used`` then ``unused`` —
  unused siblings of tip identities park under ``unused``). Nested GitLab
  ``requires`` forests follow the same split: only tip-matching / closure-in-use
  nest toolchains hang under used → requires; leftover nest variants surface as
  top-level ``unused`` identities. ``resolve`` keeps Pass A **resolve-identity**
  grouping (``referenced`` / ``unreferenced``, siblings and nest leftovers stay
  under referenced identities). ``referenced`` /
  ``unreferenced`` filter those identity sections; ``compact`` is **used-only**
  (resolve-bound leaves). Leaf bind (``referenced`` / wipe) is unchanged.
  Design:
  [`list-deps-requires-closure`](design/archive/list-deps-requires-closure.md).

### Fixed

- ``--remove-dependencies`` unknown-name hint tree keeps the default ``used``
  section (and ``referenced`` under identity grouping). Filtering only for
  ``referenced`` left a header-only empty table after ``build_tree`` switched to
  usage grouping.

- ``storage.wrapped`` protects bracketed spans with same-length placeholders so
  wrap width matches the restored text. Longer fixed placeholders made follow-on
  Note lines (for example the reclaim footer ``e.g. …`` branch) wrap earlier than
  sibling prose of similar length.

- ``--list-dependencies`` mutes label-only ``requires`` edges under the **unused**
  / **unreferenced** sections the same way as under used / referenced (structural
  ``requires`` headings stay normal).

- ``--list-dependencies`` no longer paints every child under a missing package
  identity as an error. When one toolchain leaf is missing (for example the
  selected ``gcc16`` extract) while siblings exist on disk, only the identity,
  the version that contains the gap, and the missing leaf are error-coloured;
  other toolchains, older versions, and ``requires`` edges keep normal paint.
  Registry URL LOCATION / identity bracket detail is muted so the missing leaf
  stays the focus.

- Cascade tip consume refresh no longer dirties tip rebuilds when a nested upload
  only changed traveling metadata. Staged ``cuppa-publish.json`` carries
  ``payload_sha256``; matching tip extracts get a JSON overlay (and nested
  archive copy) instead of wipe+re-extract. Nested upload markers store
  **absolute** stage/archive paths so ``--offline`` tip refresh can install from
  the nested tarball after invalidate (relative ``_build/…`` paths were invisible
  from the tip cwd). Antora cascade docs add companion-action tables, mermaid
  diagrams, and build-system-agnostic wording for tip refresh / amend. Design:
  [`package-build-publish-deps`](design/archive/package-build-publish-deps.md)
  question 11.

- GCC ``_resolve_driver`` no longer maps missing ``gcc-ar`` / ``gcc-ranlib`` onto
  bare ``gcc`` (introduced with 1.10 LTO archiver selection). StaticLibrary then
  ran ``gcc rc lib.a …`` and the linker failed looking for ``rc``. Versioned
  compiler names (``gcc-16`` / ``g++-16``) still fall back to unversioned
  drivers in a snapshot ``bin`` dir. Install matching ``gcc-ar`` for LTO archives,
  or Cuppa leaves SCons ``ar``.

- Cascade ``looks_like_url`` recognises Location-style ``git+ssh://`` /
  ``git+https://`` ``package_source`` values. Those were treated as relative
  paths, so ``abspath`` collapsed them under the tip tree as
  ``…/git+ssh:/host/…`` and refused with “is not a directory” even when
  ``--clone-publishers`` was set.

- ``boost_package.define`` forwards unknown keywords to ``package_dependency``
  (notably ``develop=``), instead of raising ``TypeError`` on each new common
  factory argument. ``patched`` stays Boost-specific (default ``True``);
  ``package`` remains ``boost``.

- Cascade publisher resolve now uses the same ``package_source`` precedence as
  ``--clone-develop`` (CLI override → declaration → tip ``cuppa-publish.json``)
  and stamps the effective source onto plan nodes so ``--cascade-plan`` labels
  stay honest. Design:
  [`package-build-publish-deps`](design/archive/package-build-publish-deps.md)
  Phase 3 ([#297](https://github.com/ja11sop/cuppa/issues/297)).

### Changed

- Dependencies Antora map uses four job hubs (**Using** / **Managing** / **Publishing** /
  **Authoring**), with a Using-first usability page and Publishing split out of the old
  top-level packages megapage. Managing reclaim docs use a
  xref-style hub (**Reclaiming storage**) plus remove / purge / wipe /
  force-wipe children; the hub separates **context-scoped** remove→purge→wipe from
  **list-tree** force-wipe (often the everyday reclaim outside a matching project build);
  glance table intents carry Matches; worked examples drop global numbering and embed the
  inventory; listing docs open with how to read the tree before GitLab ``requires``. Docs
  placeholders prefer ``<name>`` / ``<…>`` over Unicode ellipsis
  (``scripts.check_docs_placeholders``). Design:
  [`dependencies-docs-four-hubs`](design/archive/dependencies-docs-four-hubs.md),
  [`selection-filter-examples-docs`](design/archive/selection-filter-examples-docs.md).

- Cascade Phase **2d**: the single traveling package manifest is
  ``cuppa-publish.json`` (identity, deps including ``package_source``,
  ``default_use_libs`` / ``link``). Publishers and ``--amend-package-manifest``
  stop writing ``cuppa-dependency.json`` and remove any leftover twin on retar.
  Consume apply and ``--list-dependencies`` ``requires`` prefer publish and fall
  back to legacy ``cuppa-dependency.json`` for older extracts. Design:
  [`package-build-publish-deps`](design/archive/package-build-publish-deps.md)
  Phase 2d; [`package-metadata-amend`](design/archive/package-metadata-amend.md)
  ([#297](https://github.com/ja11sop/cuppa/issues/297),
  [#299](https://github.com/ja11sop/cuppa/issues/299)).

- ``--cascade-plan`` and ``--stage-develop-plan`` trees insert subdued breathing
  stubs under each numbered node and between siblings. ``--stage-develop-plan``
  lists location develops in leaf-first **stage** order (`K of M`), then unstaged
  rows with cascade-style nested judgements. Missing paths are errors; no-sconstruct
  and off-branch checkouts are warnings; a non-git stageable path is a note.
  **Staging** means a nested project build under ``--stage-develop``. ``depends on``
  lists the full considered set and colours unstaged names by severity. The footer
  summarises will-stage vs unstaged and suggests ``--clone-develop`` once when paths
  are missing. The command banner emphasises ``--stage-develop-plan``. The tip node's
  ``@branch`` is emphasised info; off-branch warnings list tip, then the tip repo
  default from local ``origin/HEAD`` (else configured / ``master``) as emphasised
  info, then the other of ``main``/``master`` as plain info. Design:
  [`stage-develop-locations`](design/archive/stage-develop-locations.md) L4b.

- Location ``--develop`` tip consume (L3 baseline): when a package-shaped stage
  exists under the develop tree (``final/<name>/<version>/{include,lib}``), tip
  uses that prefix (and optional ``modules/`` BMIs) instead of path-swap.
  ``env.StageLocationDevelop`` installs into that layout. Missing stage keeps
  path-swap. Integration covers include/lib consume and a ``--modules`` BMI
  round-trip via nest + tip ``BuildWith``. Design:
  [`stage-develop-locations`](design/archive/stage-develop-locations.md) L3.

- Nested session banners use an info-label chip for the jump
  (``cascade session N of M``, ``develop stage N of M``, and
  ``cascade sessions complete``) so crossing into another sconstruct reads loud.
  Develop-local staging no longer reuses the cascade session wording. A finished
  session also closes with the same subdued rule line as the opening banner.

### Fixed

- Transitive package registration from a traveling ``cuppa-publish.json``
  (``Registered transitive package dependency […]``) logs at **debug** instead of
  info — the cascade plan already presents the graph without repeating each pin
  once per tip library that applies the stack.

- Cascade plan grades an unused develop path (and an existing publishers-forest
  fallback when ``--develop`` was not passed) as **notes** rather than warnings,
  with softer copy (``may not be what you intended``). Missing ``--clone-publishers``
  for a URL source remains a warning. ([#297](https://github.com/ja11sop/cuppa/issues/297)).

- Cascade re-fetch after a nested upload no longer raises ``KeyError: toolchain``
  on the tip baseline ``cuppa_env``. ``tool_variant`` uses
  ``tip_package_toolchain`` (recorded by construct alongside arch/abi) or the
  first ``active_toolchains`` entry when Construction ``toolchain`` is absent —
  the same hole that blocked ``boost_package`` refresh on a consume tip.
  ([#297](https://github.com/ja11sop/cuppa/issues/297)).

- Cascade skip-if-current treats a tip with a usable extract (``include/``) and
  no local consume archive as current when registry HEAD returns 200, so
  extract-only pins (common for long-lived ``boost`` trees) are not rebuilt and
  re-uploaded without ``--force``. A present archive that fails the size check
  still forces a nested session. ([#297](https://github.com/ja11sop/cuppa/issues/297)).

- Location download updates no longer leave a stale checkout when pip's
  ``git fetch --tags`` fails because a remote tag was moved (``would clobber
  existing tag``, often reported quietly as ``git fetch --tags -q exited with
  1``). Cuppa quietly force-fetches tags once (via ``Git.fetch_tags_force``)
  and retries the update, then logs a single info line on success so the cache
  tracks the remote instead of soft-warning and building against old code.

- Cascade plan nodes surface publisher work-tree state on the
  ``package_source`` label (``dirty``, ``N ahead``, ``no upstream``) in **error**
  colour when the run would refuse (or **notice** when ``--publish-modified``
  allows), with matching error/note sub-nodes for develop trees,
  ``--publisher-root`` forests, and ``--clone-publishers`` clones alike. Real
  cascade runs record those objections before printing the plan (not only
  ``--cascade-plan``), so a spuriously dirty ``~/.cuppa/publishers/…`` seed is
  visible in the tree rather than only as a post-plan log line.
  ([#297](https://github.com/ja11sop/cuppa/issues/297)).

- ``StopError`` / ``UserError`` critical lines colour the exception name and
  ``[bracketed]`` values / bare ``--flags`` with error colour, leaving the
  surrounding prose plain — the same highlight convention as Options Error /
  plan judgements. Other exception types stay info-coloured.

- ``tool_variant`` on tip cascade no longer raises ``KeyError: target_arch``
  (or ``abi``). Baseline ``cuppa_env`` is not a Construction Environment and
  does not invent host/dialect guesses; ``construct.create_build_envs`` records
  ``tip_package_arch`` / ``tip_package_abi`` from the real tip build envs, and
  ``tool_variant`` uses those facts when Construction keys are absent — the same
  identity tip ``BuildWith`` used. ([#297](https://github.com/ja11sop/cuppa/issues/297)).

- Consume-tip cascade re-fetch after a nested upload no longer stops with
  ``tip has no BuildWith factory and registry is unresolved`` for transitive
  packages whose traveling edges say ``registry: "same"``. SCons ``Clone``
  keeps tip-declared factories on ``cuppa_env`` only; cascade now resolves
  ``same`` from the parent edge or any tip GitLab package registry, stamps
  concrete registries into the DAG, and re-fetches via
  ``GitlabPackageDependency``. Skip-if-current uses the same resolution.
  ([#297](https://github.com/ja11sop/cuppa/issues/297)).

- Boost library builds under ``--parallel`` with multiple toolchains no longer
  race on a shared ``project-config.jam`` (``No such file or directory`` while
  writing per-toolchain jam stamps). Each Linux toolchain writes only
  ``<toolchain>._jam`` and b2 is invoked with ``--user-config`` pointing at that
  file; leftover cuppa-authored ``project-config.jam`` files are removed.

- ``cuppa -c`` now also removes the cuppa-scoped Boost **stage** directory under
  the shared extract (``build.<abi>/<toolchain>/…``) when cleaning installed
  Boost libraries under ``_build/``. Boost.Build ``bin.<abi>`` object trees, the
  extract, and ``b2`` stay; use ``--remove-dependencies=boost`` for a fuller
  product wipe.

- Cascade tip consume refresh after a nested publish wipes only the tip's
  current toolchain stem (and its extract), not the whole
  ``downloads/packages/<pkg>/<ver>/`` directory — sibling toolchain archives
  survive a multi-toolchain tip run. Refresh runs only when the nested session
  actually uploaded (or ``--force``). Nested publish graph runs **once** per tip
  command under multiple ``--toolchains=``.
  ([#297](https://github.com/ja11sop/cuppa/issues/297)).

- Seeding ``cuppa-publish.json`` into a publisher tree no longer rewrites the
  file when the parsed document already matches (key-order-only
  ``sort_keys`` churn). New writes keep insertion order from
  ``build_publish_document`` instead of sorting keys.
  ([#297](https://github.com/ja11sop/cuppa/issues/297)).

- ``PublishPackage`` under ``--parallel`` / SCons ``-j`` no longer fails with
  ``Source '….tar.gz' not found`` for ``.published`` after a successful package
  create: the archive is declared as an SCons ``SideEffect`` of the
  ``.packaged`` stamp ([#317](https://github.com/ja11sop/cuppa/issues/317)).
- ``CMakeBuild`` without Cuppa ``--parallel`` now passes
  ``cmake --build --parallel 1`` so the default Ninja generator cannot invent an
  all-CPU job count; with Cuppa ``--parallel`` it passes the same affinity-sized
  ``env['job_count']`` as an explicit ``--parallel N`` (never bare
  ``--parallel``). ``jobs=False`` still omits ``--parallel``
  ([#318](https://github.com/ja11sop/cuppa/issues/318)).

- ``--update-develop`` reports the same **ACTION** table as ``--update-publishers``
  (**updated** / **no change** / **left alone**; dry-run **would update** /
  **leave alone**). On a tty, remote checks rewrite one subdued status line
  (``Fetching [name] (i/n) ·`` plus git ``--progress``), then clear it before the
  table. Online ``-n`` still contacts remotes; offline ``-n`` is allowed and
  judged from the last fetch; a live update still refuses ``--offline``. After a
  live run that moved copies, the ``--list-develop`` **STATUS** table is reprinted
  as “the state is now”.
- ``--update-develop`` / ``--update-publishers`` leave a clean-but-behind tree
  alone (warn) when an untracked path would be overwritten by the fast-forward,
  instead of attempting the merge and reporting **failed** after a false
  ``clean``. Unrelated untracked files still allow the update. The publisher
  ACTION table shows the leave-alone reason in STATE for that case.
- Cascade refusals of ``--build-and-publish-dependencies`` with ``-n`` /
  ``--no-exec`` print an **Options Error** judgement tree (why / what to do)
  before a short ``StopError``, instead of one long exception string. Nested
  sessions still configure, and SCons will not create ``.sconf_temp`` under
  dry-run — use ``--cascade-plan`` or ``--collect-cascade``, then re-run without
  ``-n`` to publish.
- Nested cascade publishes no longer forward tip dependency-scoped options
  (``--<name>-gitlab-develop``, ``--<name>-gitlab-package-source``, location
  overrides, and so on). Those flags are registered by the tip's sconstruct and
  are unknown — and path-wrong — in the nested tree. Global flags such as
  ``--develop``, ``--rel``, and ``--toolchains`` still forward; settings meant
  for every project continue to travel through ``~/.cuppaconfig``.
- ``--cascade-plan`` no longer reports a usable unused develop tree as
  "no local working tree". That case is a **warning** (develop path without
  ``--develop``) plus a **note** describing what a real run would do.
- ``--<name>-<manager>-package-source=`` is honoured when resolving a package
  develop clone (including an ``@branch`` pin), matching how develop path
  overrides already work.
- Cascade plan and session banners display publisher paths through
  ``display_path``, so ``…/corosio/../capy`` reads as the real tree.
- Console copy for the invoking package says **this package** rather than
  ``tip`` in plan lines, session resume, and ``--cascade-plan`` finish text.
- Subdued console chrome (tree stems, muted rows, zero severity brackets) no
  longer uses SGR 2 (DIM). With 256 colours it uses mid grey on light glass and a
  slightly lighter grey on dark glass (matching docs ``cuppa-subdued``); without
  256 colours it falls back to a dark ink on light glass and a light ink on dark
  glass. DIM was a no-op on many light themes and when Konsole left
  ``COLORFGBG`` at ``15;0`` after a profile switch, so stems looked like ordinary
  text while the samples stayed correct.
- ``--cascade-plan`` package pins read as ``name [==version]`` with both the name
  and version emphasised info. The finish line's definitive summary
  (``--cascade-plan: N package planned…`` through the semicolon) is an info-label
  chip; the trailing detail stays plain.
- ``--cascade-plan`` treats a cloneable URL ``package_source`` with no local
  tree and without ``--clone-publishers`` as a **warning** (pass
  ``--clone-publishers`` to make the plan executable) plus **notes** for
  alternatives (``--publisher-root``, develop path + ``--develop``), not a hard
  resolve error and not advice to rewrite ``package_source``. A real cascade
  without the flag still stops. Unused develop without ``--develop`` follows the
  same warn-primary / note-alternatives shape; when a tree already exists under
  the publishers forest, a second warning says the plan would use that copy
  (path only — forest root and package directory share the severity colour with a
  plain ``/`` between them).
  The finish line exits 0 for warning-only plans and names ``--clone-publishers``
  / ``--develop`` when those remedies apply. The plan header shows the invoking
  command line with cascade-relevant flags emphasised.
- A package dependency's ``develop`` path is now anchored to the sconstruct
  directory, like a location dependency's, instead of being left relative to
  whatever directory cuppa was invoked from. ``develop='../../widget'`` therefore
  names the same tree from anywhere in the project, and ``--list-develop`` reports
  the path the build actually substitutes — both the declared path and a
  ``--<name>-<manager>-develop=`` override
  ([`package-develop-local`](design/archive/package-develop-local.md)).
- The log line announcing a develop package now reports the path the way the
  develop reports do, without the ``..`` segments anchoring left behind.

### Changed

- Cascade ``-c`` / ``--clean`` sessions no longer invalidate and re-fetch the tip's
  consume cache after each nested clean (nothing was published). Closing banners
  say **nested clean(s)** and **resuming clean of this package** rather than
  publish wording. The plan intro reads **cleaning package**, and a short note
  explains that out-of-tree CMake ``-B`` trees under location downloads are only
  removed when the publisher registers ``env.Clean`` on them
  (``CMakeConfigure`` / ``CMakeBuild`` do; raw ``Command`` wrappers often do not)
  — so a following rebuild can look like an incremental Ninja build while Cuppa
  still re-packages and re-uploads.
- Cascade looks for existing publisher trees under ``<storage-root>/publishers``
  by default (the same place ``--clone-publishers`` writes), with
  ``--publisher-root`` as the override forest — matching how ``downloads_root``
  and ``dependencies_root`` fall back to ``storage_root``. A tree cloned on an
  earlier run is therefore found again without re-passing ``--clone-publishers``.
- ``--cascade-plan`` announces ``PACKAGE BUILD: CASCADE PLAN`` mode (no building
  attempted). A command-line develop override without ``--develop`` warns with
  the path and ``--develop`` emphasised in warning colour. The plan report hangs
  errors, warnings, and notes under each package node (judgement-tree shape),
  colouring severity headings, ``[bracketed]`` values, and bare ``--flags`` —
  not the surrounding prose. A resolved publisher path hangs the same way as
  ``using publisher at […]`` (elbow when alone, tee when judgements follow).
- ``--clone-develop`` reports a missing but cloneable develop path as
  **pending** (a note) rather than an error that claims the build cannot
  succeed — the mode exists to create that path. An error remains when the
  clone itself cannot succeed. ``--list-develop`` is unchanged: a missing path
  there is still an error.
- A command-line develop path override without ``--develop`` warns early that
  the path will not be used. Declared ``develop=`` alone still does not imply
  the mode; that remains standing configuration.

### Added

- ``--update-publishers`` — with ``--build-and-publish-dependencies``, fetch and
  fast-forward publisher working trees the cascade would use (same clean /
  behind gates as ``--update-develop``). Skips ``--develop`` trees. Alone or with
  ``--collect-cascade`` it stops before build/upload; with ``--publish-package``
  it updates then runs the nested publish. Refuses ``--cascade-plan``; live
  update refuses ``--offline``. ``-n`` still checks remotes when online (quiet
  fetch; only the fast-forward is skipped). Reports an **ACTION** table:
  **updated** / **no change** / **left alone** (dry-run: **would update** /
  **leave alone**), not the ``STATUS`` severity column from ``--list-develop``.
- ``--collect-cascade`` — with ``--build-and-publish-dependencies``, resolve the
  cascade graph and clone missing publisher trees (when ``--clone-publishers``
  is set), reusing trees that already exist, then stop without nested builds or
  uploads. Does not require ``--publish-package``; mutually exclusive with
  ``--cascade-plan``; not the same as ``--publish-package -n``. Collect-mode
  report copy and finish counts name publisher trees actually gathered (0 when
  blocked); the mode banner is a short ``Running in … mode`` info-label chip
  with plain qualifying text so a highlight background does not wrap.
- ``--clone-develop`` now creates the develop working copy of a **package**
  dependency, which it previously had to leave alone for want of a URL. The URL
  comes from ``package_source``: declared on the dependency itself, else read
  from the ``cuppa-publish.json`` a publisher build stages beside the sconstruct,
  and overridable for one run with ``--<name>-<manager>-package-source=``. An
  optional ``@branch`` pin is honoured, a tag or revision pin is refused as it is
  for a location dependency — a develop copy is a branch you work on, not a
  detached head — and a filesystem ``package_source`` is left alone because it
  names a tree you already have. Cascade reads the same declaration when a
  publisher edge does not carry one, so a consumer need not say it twice
  ([`package-develop-local`](design/archive/package-develop-local.md)).
- ``package_source`` is now a declarable setting on
  ``cuppa.package_dependency(...)``, naming the repository a package is published
  from. It is metadata — nothing about consuming the package reads it — used by
  ``--clone-develop`` and by cascade to find the project that publishes a
  package.
- Cascade publishes a dependency from its ``develop`` tree when you pass
  ``--develop``, ranked above ``package_source`` and ``--publisher-root``,
  because a develop path is you naming the copy you mean for this run where a
  root convention is a guess. The tree has to be the publisher project — a
  develop path naming a built package prefix is refused with both meanings
  named, and cascade never clones into a develop path, which is
  ``--clone-develop``'s job. Since that tree is the *source* of the package
  rather than the package, ``--develop`` no longer swaps it in as the prefix the
  build links against during a cascade: the dependency is consumed from the
  registry the nested publish has just written to. A configured develop tree
  that ``--develop`` leaves unused is reported in ``--cascade-plan`` rather than
  passed over in silence
  ([#297](https://github.com/ja11sop/cuppa/issues/297);
  [`package-develop-local`](design/archive/package-develop-local.md)).
- ``--publish-modified`` — publish from a publisher tree holding work only this
  machine has. Cascade refuses such a tree by default, because a registry version
  built from uncommitted changes, unpushed commits, or a branch with no upstream
  cannot be rebuilt from history. The same rule covers ``--develop`` copies,
  ``--publisher-root`` forest entries, and ``--clone-publishers`` clones. The
  refusal names every offending tree at once and happens before the first upload;
  ``--cascade-plan`` reports the same judgement as an error row, or as a note when
  this flag allows it. A detached head is not refused — publishing version X from
  tag ``vX`` is the normal case — and a develop tree cuppa cannot read as a
  working copy warns rather than stops
  ([`package-develop-local`](design/archive/package-develop-local.md)).
- ``--clone-publishers`` — let cascade clone a publisher working tree it cannot
  find locally from that dependency's ``package_source`` URL, which may be pinned
  as ``url@branch``, ``url@tag``, or ``url@revision`` (slashy branch names
  included). Clones land in ``PATH/<name>`` under ``--publisher-root`` when it is
  set, otherwise in ``<storage-root>/publishers/<name>``, so a bare cascade never
  writes into the project tree. Opt-in because cascade runs a build in the tree it
  fetches, and edges deeper in a stack come from manifests inside downloaded
  archives; ``--cascade-plan`` reports every URL and destination first, as a note
  rather than an error. An existing tree is always preferred and used as it stands
  — never switched, reset, or overwritten — a foreign or unpublishable tree in the
  destination is refused, a failed clone removes its own directory, and cloning is
  unavailable with ``--offline``
  ([#297](https://github.com/ja11sop/cuppa/issues/297);
  [`package-build-publish-deps`](design/archive/package-build-publish-deps.md)).
- ``--cascade-plan`` — report the resolved cascade publish order and each
  dependency's publisher working tree, then stop without building, publishing, or
  uploading. Requires ``--build-and-publish-dependencies``; does not require
  ``--publish-package``, since nothing is published. Unlike a real run, which
  stops at the first tree it cannot place, the plan reports every unresolved tree
  and exits non-zero while any remain
  ([#297](https://github.com/ja11sop/cuppa/issues/297);
  [`package-build-publish-deps`](design/archive/package-build-publish-deps.md)).
- ``--build-and-publish-dependencies`` / ``--publisher-root`` — cascade
  publish of GitLab package dependencies before the tip (Phase 1): traveling
  ``cuppa-publish.json`` carries ``package_source``; consume still uses
  ``cuppa-dependency.json`` from the same ``dependencies=`` authoring.
  Nested publishes run without re-entering cascade; consume caches for each
  published node are invalidated so the tip sees fresh extracts
  ([#297](https://github.com/ja11sop/cuppa/issues/297);
  [`package-build-publish-deps`](design/archive/package-build-publish-deps.md)).
- ``--amend-package-manifest`` — rewrite ``cuppa-dependency.json`` from
  ``GitlabPackagePublisher`` kwargs and retar/publish without rebuilding package
  binaries. Skips ``DownloadExtract`` / ``RemoveEmptyDirs`` / CMake graph actions;
  uses an existing ``final/<pkg>/<ver>/`` stage, a local archive, or a registry
  download. Pair with ``--publish-package`` to upload
  ([#299](https://github.com/ja11sop/cuppa/issues/299);
  [`package-metadata-amend`](design/archive/package-metadata-amend.md)).
- GitLab packages: shared-aware ``use_libs`` / ``use_all_libs`` (static ``.a`` or shared
  ``.so`` / versioned sonames → ``STATICLIBS`` or ``LIBPATH``+``SHAREDLIBS``), manifest
  ``default_use_libs`` / ``link`` via ``GitlabPackagePublisher``, applied on primary
  BuildWith / auto-enable with explicit ``use_libs`` replacing the contribution
  (``use_libs([])`` clears). Narrow heuristic when metadata is omitted (single stem or
  name match; otherwise link nothing). Non-relocatable upstream ``.pc`` prefixes are
  not rewritten — prefer ``use_libs`` /
  [`package-use-libs-defaults`](design/archive/package-use-libs-defaults.md).
- ``env.PackageDir`` / ``PackageBin`` / ``PackageLib`` / ``PackageVersion`` and
  ``env.CMakePrefixPathFor`` — BuildWith package layout helpers (name string or
  dependency object). Free functions remain under
  ``cuppa.package_managers.package_paths`` /
  ``cmake_prefix_path_for``. Publisher ``dependencies=`` accepts bare BuildWith
  names, derives GitLab slugs via ``_``→``-`` (and the reverse when only
  ``package`` is given), coerces empty ``registry`` to ``same``, and still fills
  omitted ``version`` from BuildWith. ``CMakeConfigure`` /
  ``cmake_configure_args`` default ``generator=None`` to ``Ninja`` when
  ``ninja`` is on ``PATH`` (pass ``generator=False`` to omit ``-G``)
  ([`cmake-package-prefix`](design/archive/cmake-package-prefix.md)).
- ``cuppa.package_managers.package_paths`` — ``package_dir`` / ``package_bin`` /
  ``package_lib`` / ``package_version`` resolve layout from ``env.BuildWith``
  (safe to call again after auto-enable). ``cmake_prefix_path_for(env, *names)``
  builds ``CMAKE_PREFIX_PATH`` from those roots. ``GitlabPackagePublisher`` /
  ``write_manifest(..., env=)`` fill omitted dependency ``version`` pins from
  the active BuildWith package
  ([`cmake-package-prefix`](design/archive/cmake-package-prefix.md)).
- ``env.DownloadExtract`` — download a URL archive with Cuppa progress, extract
  into a working directory (default ``strip_components=1`` for GitHub release
  tarballs), and stamp a marker file. Lives with ``env.RemoveEmptyDirs`` under
  ``cuppa.methods.acquire`` / ``cuppa.buildsys.acquire`` (build-system agnostic
  acquire/staging; not CMake-specific). ``remove_empty_dirs`` moves to
  ``buildsys.acquire`` and is re-exported from ``buildsys.cmake`` for one cycle
  ([`download-extract`](design/archive/download-extract.md)).
- GitLab ``BuildWith`` prepends package ``lib/`` (and ``bin/`` when present) to
  the construction ``ENV`` via ``apply_package_runtime_paths`` (Conan parity:
  ``LD_LIBRARY_PATH`` / ``DYLD_LIBRARY_PATH`` / ``PATH``). Shared helper lives in
  ``cuppa.package_managers.runtime_paths``; Conan ``merge_conan_flags`` uses it
  too
  ([`package-runtime-paths`](design/archive/package-runtime-paths.md)).
- ``cuppa.buildsys.cmake.cmake_prefix_path`` and ``cmake_install_rpath_defines``
  — publisher helpers for ``CMAKE_PREFIX_PATH`` and install vs build-tree
  ``$ORIGIN`` RPATH (default ``CMAKE_BUILD_WITH_INSTALL_RPATH=False`` so in-tree
  plugins beside their ``.so`` resolve during ``CMakeBuild``). Documented on
  Packages / GitLab consume pages
  ([`package-runtime-paths`](design/archive/package-runtime-paths.md)).
- ``cuppa.utility.command.run`` reprints a short **failure detail** block after a
  non-zero exit (``FAILED:``, ``CMake Error``, shared-library loader errors,
  ``ninja: build stopped``, compiler ``error:`` lines). Parallel CMake/Ninja
  builds often bury the real fault under continuing warning floods; the summary
  keeps those lines visible next to the exit-code message.
- ``cuppa.buildsys.cmake`` — public CMake argv helpers
  (``cmake_configure_args`` / ``cmake_configure_command`` /
  ``cmake_build_command`` / …) for publisher sconscripts; room for later
  siblings such as ``cuppa.buildsys.b2``. Antora CMake publisher patterns use
  this module
  ([`cmake-drive-and-package-staging`](design/plans/cmake-drive-and-package-staging.md)).
- ``env.CMakeConfigure`` / ``CMakeBuild`` / ``CMakeInstall`` — graph nodes for
  external CMake publisher trees (configure stamps, ``cmake --build``, install
  target). ``CMakeBuild`` passes ``--parallel N`` when Cuppa ``--parallel`` is set
  (override with ``jobs=``). Methods register ``env.Clean`` on the CMake ``-B``
  tree so ``cuppa -c`` removes out-of-tree builds under location dependencies.
  Antora publisher patterns prefer the methods
  ([`cmake-drive-and-package-staging`](design/plans/cmake-drive-and-package-staging.md)).
- ``cuppa.buildsys.cmake.remove_empty_dirs`` and ``env.RemoveEmptyDirs`` — remove
  empty submodule placeholder directories after a GitHub-style source archive
  extract so upstream ``NOT EXISTS`` download gates (for example gRPC
  ``gRPC_DOWNLOAD_ARCHIVES``) can populate them. Prefer ``gitmodules=True`` to
  limit candidates to paths from the extract's ``.gitmodules``; omit filters to
  clear every empty child of ``parent``; pass ``names=`` as a definitive list.
  Stamp the step and feed it into ``CMakeConfigure`` sources
  ([`cmake-drive-and-package-staging`](design/plans/cmake-drive-and-package-staging.md)).
- Zero-arg ``env.Toolchain()`` / ``env.Variant()`` return the active handles for the current
  toolchain×variant invoke; ``env.HasToolchain(name)`` and ``env.HasDependency(name)`` provide
  registry membership checks (``HasToolchain`` accepts registry key or ``toolchain.name()``).
  Antora and the CMake publisher examples teach the accessors
  ([`cmake-drive-and-package-staging`](design/plans/cmake-drive-and-package-staging.md)).
- ``cuppa.run`` preferred kwargs ``import_dependencies`` /
  ``auto_enable_dependencies`` (and ``import_profiles`` /
  ``auto_enable_profiles``), with legacy ``dependencies`` /
  ``default_dependencies`` (and profile twins) as aliases. Lists accept factories or
  strings via ``name()``; clear ``StopError`` when a non-string entry has no usable
  name. Docs teach import vs auto-enable; built-ins and pip plugins need only
  ``auto_enable_dependencies``. Examples prefer ``BuildWith(...).use_libs(...)``
  ([#276](https://github.com/ja11sop/cuppa/issues/276)).
  Integration fixtures exercise both preferred and legacy ``cuppa.run`` kwargs.
- ``scripts.check_docs_urls`` — refuse versionless ``/cuppa/….html`` links in the top navbar
  partial, README/AGENTS absolute URLs, and (with ``--built-site``) generated Antora HTML.
  Included from ``scripts.check_release`` and the documentation workflow.
- Transitive GitLab package dependencies via ``cuppa-dependency.json``: publishers pass
  ``GitlabPackagePublisher(..., dependencies=[...])``; consumers that ``BuildWith`` / link
  package A also apply B (includes on ``BuildWith``, edge ``use_libs`` on ``A.use_libs`` /
  ``A.use_all_libs()``). Cycles and conflicting concrete versions raise ``StopError``.
  ``use_all_libs()`` links every static library under the package ``lib/`` directory
  ([#279](https://github.com/ja11sop/cuppa/issues/279)).
- ``--list-dependencies`` shows declared GitLab package ``requires`` edges from on-disk
  ``cuppa-dependency.json`` (text tree + JSON); offline A→B→C fixtures cover list and develop
  consume without a live registry. Doc samples
  ``list-dependencies-requires.{txt,html,json}`` show the expected tree shape
  ([#279](https://github.com/ja11sop/cuppa/issues/279)).
- Sconscript ``ExportShared`` / ``ImportShared`` and ordered discovery: scan string-literal
  ``Export`` / ``Import`` (and Cuppa shared methods), widen for missing exporters (including
  under ``--scripts=``; multi-hop), run exporters before importers; duplicate product exports
  are an error. ``--strict-sconscript-exports`` refuses widen. Widened paths stay
  project-relative so ``--clean`` matches the same ``_build`` layout as a full discovery
  build. Shared exports are **variant-aware** (keyed by ``tool_variant_dir``) so the same
  name under ``--dbg`` / ``--rel`` resolves correctly — a concrete reason to prefer the
  Cuppa API over native SCons ``Export`` / ``Import``. Concepts and Building CLI docs
  cover discovery vs sharing ([`sconscript-exports`](design/archive/sconscript-exports.md)).
- Sconscript discovery **dedupe**: when a discovered script nests another via string-literal
  ``SConscript(...)``, Cuppa omits that child from the outer discovery invoke list (and skips
  a path already evaluated by a live nested call for the same toolchain/variant). Stops the
  classic double-run that broke parent ``exports=`` under folder-and-below discovery
  ([`sconscript-exports`](design/archive/sconscript-exports.md) ``scons-export-dedupe``).
  Method index and Methods hub list ``ExportShared()`` / ``ImportShared()`` and native
  ``Export()`` / ``Import()`` / ``SConscript()`` with Concepts cross-links.

### Changed

- Cascade console output: a real ``--build-and-publish-dependencies`` run prints
  the resolved plan before its first nested publish, and brackets each nested
  session with a banner naming the session number, publisher tree, command, and
  elapsed time, so it is obvious that more than one ``scons`` ran. Nested output
  is still streamed as-is rather than captured and re-indented, which would cost
  colour and progress rewriting. A banner reports that a session finished and
  claims nothing about whether it uploaded.
- Staging / Depends docs: package ``Install`` examples use
  ``Requires(installed_include, installed_lib)`` only (order-only under
  ``--parallel``); explain why ``Depends`` would needlessly re-copy headers when
  only the library changes.
- Managing dependencies docs: short hub plus
  ``list-dependencies`` / ``list-downloads`` / ``removing`` / ``develop`` children; coloured
  ``requires`` sample uses HTML passthrough (not a collapsible text listing); removing page
  adds a list→token→remove worked path.
- Concepts and Methods docs: from a nested discovered sconscript, use ``#/…`` for
  project-rooted sources; ``ExportShared`` / ``ImportShared`` are configure-time only (no
  ``NotifyProgress``). Plans for sconscript exports and static-lib archive members marked
  shipped after [#282](https://github.com/ja11sop/cuppa/pull/282) /
  [#283](https://github.com/ja11sop/cuppa/pull/283) /
  [#288](https://github.com/ja11sop/cuppa/pull/288).
- Docs plans for ``/latest/`` site default and agent ``llms.txt`` corpus marked shipped
  after live verify (homepage / ``/latest/`` shows **1.10.0**; ``next`` separate) —
  [#238](https://github.com/ja11sop/cuppa/pull/238).
- Publishing packages docs: Cuppa→CMake flag mapping and two publisher patterns (small
  library vs install prefix), with an honest note on GitLab staging copy behaviour
  ([#209](https://github.com/ja11sop/cuppa/issues/209);
  [`cmake-drive-and-package-staging`](design/plans/cmake-drive-and-package-staging.md)).

### Deprecated

- ``env.Using(name)`` — prefer ``env.HasDependency(name)`` for registry existence checks
  (removed in cuppa 2.0).
- Keyed ``env.Toolchain(name)`` — prefer ``env.Toolchain()`` for the active toolchain or
  ``env.HasToolchain(name)`` for registry checks (removed in cuppa 2.0).

### Fixed

- Cascade nested ``--publish-package`` now forwards the tip's live argv
  (variant, ``--toolchains``, ``--offline``, …) instead of dumping
  ``configured_options`` from ``~/.cuppaconfig``. Conf keys such as
  ``boost_latest_version`` are not CLI flags and produced
  ``SCons Error: no such option``; the tip's ``--rel`` / toolchains were also
  omitted. Cascade-only flags (``--build-and-publish-dependencies``,
  ``--publisher-root``) are still stripped so children do not re-enter.
- Cascade re-fetch after nested publish calls the tip
  ``env['dependencies'][name]`` factory the same way ``BuildWith`` does
  (``factory(env)``). Those entries are ``cls.create``, not the class, so
  ``factory.create`` raised ``tip dependency has no create()``.
- Cascade after nested publish invalidates **and re-fetches** the tip's
  consume archive/extract for that package. Invalidate-only left the tip's
  already-resolved ``package_dir`` empty (CMake saw missing
  ``libboost_capy.a`` after a successful capy publish).
- ``--publisher-root`` relative paths (for example ``../../``) are resolved
  against the tip ``sconstruct_dir``, not the process cwd, so cascade still
  finds ``{root}/*/name`` after SCons has changed directory.
- Location dependency folders flatten ``/`` (and the other
  ``folder_name_from_path`` characters) in branch suffixes when
  ``_select_repository_directory`` appends ``@branch``. Relative versioning /
  ``--location-match-current-branch`` with names like
  ``feature/cascade-package-source`` no longer nests under
  ``…@feature/…`` on disk; explicit ``url@branch`` pins already went through
  ``folder_name_from_path`` and stay aligned.
- Transitive GitLab package ``add_options`` is idempotent per dependency name.
  Multi-toolchain builds (for example ``--toolchains=gcc15,gcc``) clone
  ``env['dependencies']`` per variant; the second variant re-synthesized the
  same transitive (e.g. ``c_ares`` via gRPC) and hit
  ``OptionConflictError: --c_ares-package-manager``. Option registration is
  skipped when that name was already registered in the process.
- ``--publish-package`` now depends on the GitLab ``package_archive()`` (the
  ``.tar.gz`` / ``.zip``) as well as the empty ``.packaged`` stamp. With SCons
  ``MD5-timestamp``, retouching the stamp alone did not invalidate upload after
  a retar (manifest-only package rebuilds looked “done” without publishing).
- ``GitlabPackagePublisher`` archive freshness treated a newly written
  ``cuppa-dependency.json`` as invisible: ``newest_mtime_under`` used ``os.walk``,
  which skips bare files, so adding ``default_use_libs`` (or other manifest-only
  changes) left the ``.tar.gz`` as “up to date” and omitted the manifest from the
  published archive. File roots are now timed correctly.
- Synthesized transitive GitLab packages (from ``cuppa-dependency.json``) now
  call ``add_options`` when registered, and ``get_option`` treats a missing
  SCons option dest as unset. Without that, ``BuildWith`` on a package that
  pulls an undeclared transitive (for example ``c_ares`` via gRPC) crashed with
  ``AttributeError: 'Values' object has no attribute '<name>-package-manager'``.
- Automatic ``--parallel`` job count uses the process CPU affinity set
  (``os.sched_getaffinity`` / ``effective_cpu_count``) instead of raw
  ``multiprocessing.cpu_count()``, so SCons ``-j`` and ``CMakeBuild``
  ``--parallel N`` match the wrapper's "leave cores free for the OS" policy
  (e.g. 14 on a 16-core host) rather than advertising all logical CPUs.
- ``GitlabPackagePublisher.build_package`` refreshes staged include/lib/modules when
  the source tree is newer than the package stage (not only when the stage is missing),
  and ``sources()`` lists include and lib outside ``abs_final_dir`` so package stamps
  invalidate correctly for external install prefixes
  ([#209](https://github.com/ja11sop/cuppa/issues/209)).
- Integration ``run_cuppa`` default subprocess timeout is 360s on Windows (180s elsewhere) so
  MSVC modules, coverage, and nested ``-D`` builds on ``windows-latest`` are less likely to flake
  at the former 180s ceiling.
- Top navbar and README absolute docs links used versionless ``/cuppa/….html`` paths after
  ``latest_version_segment``; they now target ``/cuppa/latest/…``. ``scripts.check_docs_urls``
  guards sources and the built site (also wired into ``check_release`` and the documentation
  workflow).
- ``boost_package.use_libs`` and source ``Boost.use_libs`` ``Append`` expanded static archives
  to ``STATICLIBS`` instead of ``AppendUnique``. Unique dropped intentional repeats of
  dependents (e.g. ``filesystem`` / ``thread`` after ``log``) when an earlier call such as
  Quince had already linked those archives, leaving undefined TSS symbols from Boost.Log
  ([#285](https://github.com/ja11sop/cuppa/issues/285)). Stable ``add_dependent_libraries``
  order from [#267](https://github.com/ja11sop/cuppa/issues/267) /
  [#269](https://github.com/ja11sop/cuppa/pull/269) is unchanged.
- ``BuildStaticLib`` / static ``BuildLib`` stage uniquely named object copies under
  ``working/.archive_members/<lib>/`` when compile outputs share a basename, so ``ar`` /
  the MSVC librarian no longer silently drop nested same-basename objects after the #213
  ``working/`` mirror ([#287](https://github.com/ja11sop/cuppa/issues/287)).

## [1.10.0] - 2026-09-05

### Added

- GitLab ``package_dependency`` ``version="latest"`` / ``None`` resolves to the newest
  version published in that registry (Packages API), with remembered offline reuse under
  ``gitlab_package_latest_*`` keys — not boost.org scrape
  ([#271](https://github.com/ja11sop/cuppa/issues/271)).
- ``cuppa.packages.boost_package.latest_release()`` opt-in helper for upstream Boost release
  then registry fetch ([#271](https://github.com/ja11sop/cuppa/issues/271)).
- ``--cxx-disable-lto``: omit release LTO flags (``-flto`` / ``-flto=auto`` /
  ``-ffat-lto-objects``) from compile and link and skip LTO-specific archivers
  (``gcc-ar`` / ``llvm-ar``). ``--rel`` still applies ``-O3`` / ``-DNDEBUG``.
  Intended for diagnosing spurious ``--rel`` re-links
  ([#267](https://github.com/ja11sop/cuppa/issues/267)).
- Integration guard ``test_rel_lto_incremental``: a second ``--rel --test`` after
  ``--rel --parallel`` must not re-archive or re-link a minimal static-lib +
  ``BuildTest`` tree under GCC/Clang LTO
  ([#262](https://github.com/ja11sop/cuppa/issues/262)).

### Changed

- ``boost_package`` unpinned ``version`` uses registry latest (same as generic GitLab
  packages), no longer ``determine_latest_boost_version`` / boost.org
  ([#271](https://github.com/ja11sop/cuppa/issues/271)).
- GCC ``--rel`` LTO matches Clang's archive story: emit ``-ffat-lto-objects`` and
  prefer version-matched ``gcc-ar`` / ``gcc-ranlib`` when available
  ([#262](https://github.com/ja11sop/cuppa/issues/262)).
  This does **not** claim a fix for consumer-tree spurious re-links; that still
  needs ``--debug=explain`` on the affected project.

### Fixed

- ``BuildWith`` resolves untyped short names by general precedence (project-available
  GitLab ``[gitlab]N`` / legacy ``{N}_package`` before archive/short ``N``), accepts
  type selectors, and refuses ``[conan]…`` for now. Quince links only via
  ``BuildWith('boost').use_libs(...)``. Boost.Test runners use the same resolver
  through ``session_boost``
  ([#250](https://github.com/ja11sop/cuppa/issues/250)).
- ``add_dependent_libraries`` emits a stable subset of an expanded
  ``boost_dependency_order()`` master list (including ``unit_test_framework``
  at the old ``test`` slot, plus leaf libs such as ``program_options``).
  Unknown names still append sorted. Previously, names outside the short
  ordered list were appended by iterating a ``set``, so ``PYTHONHASHSEED``
  flipped ``STATICLIBS`` / Program dependency order across Cuppa processes and
  forced every test program to re-link on a later ``--rel --test`` even when
  objects and archives were unchanged
  ([#267](https://github.com/ja11sop/cuppa/issues/267)).

## [1.9.1] - 2026-09-04

### Fixed

- Profiles report documentation links use the versioned Pages tree
  (``/cuppa/latest/…``) instead of unversioned ``/cuppa/cuppa/cxx-profiles/…``
  paths that 404 after the multi-version docs site
  ([#261](https://github.com/ja11sop/cuppa/issues/261)).
- ``BuildTest`` / ``BuildBenchmark`` order Coverage after the Test or Benchmark
  node so gcov waits for that run instead of racing an independent default
  target ([#236](https://github.com/ja11sop/cuppa/issues/236)).
- Combining ``--cov`` with ``--test`` / ``--force-test`` / ``--benchmark`` /
  ``--force-benchmark`` and SCons ``-j`` greater than 1 (including
  ``--parallel``) warns that coverage collection is not reliable; the
  supported recipe remains a parallel instrumented compile then a serial
  collect ([#236](https://github.com/ja11sop/cuppa/issues/236)).

## [1.9.0] - 2026-09-03

### Added

- Semantic HTML colouriser for documentation report samples
  (``HtmlColouriser`` behind ``using_colouriser()``) and colourised
  ``--list-builds`` / ``--remove-builds`` / ``--list-develop`` /
  ``--list-toolchains`` / ``--list-downloads`` / ``--list-dependencies``
  fragments, including dependency remove / product-clean / purge examples.
  Report samples use ``--cuppa-console-*``
  hues and surface (Colorama meanings), not admonition chrome, with dark
  schemes taking the KDE Plasma Breeze Konsole palette and a slight inset
  recess so a sample reads as a view into a terminal. Shell command listings
  share that console chrome while retaining normal command-list line spacing;
  all wide listing panels snap flush when scrolling settles near an edge, and
  a panel only slightly wider than its viewport commits to the nearer edge
  rather than oscillating between the two. Code and console type prefer a
  locally installed Hack, then the usual system mono stack — no webfont CDN
  ([#252](https://github.com/ja11sop/cuppa/issues/252),
  [#253](https://github.com/ja11sop/cuppa/pull/253)).
- Public docs site serves the latest release under ``/cuppa/latest/…`` (Antora
  ``latest_version_segment``) with master tip as prerelease ``next``; agent-oriented
  ``llms.txt`` / per-page Markdown / ``llms-full.txt`` are generated from the stable
  HTML (Pandoc) and published beside the site
  ([`docs-site-release-default.md`](design/archive/docs-site-release-default.md),
  [`docs-llms-txt.md`](design/archive/docs-llms-txt.md)).
- Docs index § Cuppa and CMake spells out the small intent API and why CMake's
  multi-era, order-sensitive surface is harder to edit safely (for people and tools).
- ``--cxx-error-limit=N`` and ``--cxx-default-error-limit`` control the C++ compiler diagnostic
  cap; Profiles inventory (``--cxx-profiles-report`` or ``CollateCxxProfilesIndex()``) implies
  unlimited per-TU diagnostics unless overridden ([#224](https://github.com/ja11sop/cuppa/issues/224)).
  Sconscript methods ``env.CxxErrorLimit(N)``, ``env.CxxDefaultErrorLimit()``, and
  ``env.CxxDisableErrorLimit()`` mirror the same vocabulary.
- ``--reports-link-style=remote`` and matching Profiles override resolve HTML source links
  per file: project paths use the sconstruct VCS; dependency paths use each tree's
  ``source_url`` and ref ([#216](https://github.com/ja11sop/cuppa/issues/216)).
- Recognised hosting providers for ``remote`` links: GitHub, GitLab, Bitbucket,
  Gitea/Forgejo/Codeberg, and Azure DevOps, with configurable host suffix lists
  (``--reports-github-hosts=``, ``--reports-gitlab-hosts=``, … and matching
  ``configure.conf`` keys).
- Unmapped hosts show a linked repository URL plus a plain repo-relative path suffix;
  optional ``GH`` / ``GL`` / ``BB`` / ``GT`` / ``AD`` hint links try common provider
  URL shapes (``--no-reports-remote-provider-hints`` to disable).
- Recognised GCC toolchain aliases include ``gcc162``, ``gcc144``, ``gcc134``, and
  ``gcc125`` (and the missing 12.3/12.4 and 13.3 point releases) so PATH installs of
  current GNU releases can be selected by name
  ([#230](https://github.com/ja11sop/cuppa/issues/230)).
- Shared ``#/`` / sconscript-relative path vocabulary for source discovery
  (``cuppa.utility.glob_roots``). ``env.RecursiveGlob`` is the recursive
  configure-time disk walk plus matching ``File`` nodes from each directory's
  SCons ``Dir.entries`` (declared Files not on disk yet, including nested
  declared paths) and full Repository parity (``Dir.glob`` over the union of
  local and Repository subdirectory trees).
  ``env.GlobFiles`` resolves Cuppa ``start=`` / ``#/`` then uses SCons ``Glob``,
  so it sees declared ``File`` nodes (and Repository entries) like ``Glob``.
  SCons ``env.Glob`` remains non-recursive (``**`` is one path segment)
  ([#232](https://github.com/ja11sop/cuppa/issues/232)).
- ``env.Filter`` matches and excludes against both project-relative ``node.path``
  and absolute ``str`` / ``abspath`` forms, so the same patterns work for nodes
  from Cuppa snapshot discovery and from SCons ``Glob``.
- ``scripts.github_helpers create-issue`` (and ``show-issue`` / ``fetch-issue``)
  file and read GitHub issues the same way ``create-pr`` / ``show-pr`` do for
  pull requests: sealed token for writes, public API for reads.
- ``--toolchain-identity=full|major`` (``toolchain_identity`` in ``cuppa.run`` /
  ``configure.conf`` / ``~/.cuppaconfig``) selects whether ``toolchain.name()``
  and ``package_name()`` keep the point-release token (``gcc153``) or the major
  line (``gcc15``). Stdlib tags and registered archive qualifiers are unchanged.
  Missing ``~/.cuppaconfig`` creates the file with ``major``; an existing global
  file without the key is grandfathered to ``full``. ``--list-toolchains`` still
  reports the real compiler version. Cuppa 2.0 may make ``major`` the silent
  built-in default; 1.x does not flip existing globals.
- GitLab package **lookup** can force the OS segment
  (``--package-gitlab-os-override[-<name>]=``) and the toolchain token
  (``--package-gitlab-toolchain-override-<name>=``). If the preferred archive is missing
  (``404``), Cuppa tries the other toolchain identity (full vs major) with the
  same OS unless ``--package-gitlab-identity-fallback=off``. Dual-try is consume-only;
  publish still emits one stem. A successful fallback is an ABI bet the project
  owns ([#243](https://github.com/ja11sop/cuppa/issues/243)).
- ``env.CollateCxxProfilesIndex()`` without ``--cxx-profiles-report`` writes a session
  index limited to scopes whose sconscript declared the method (union of declarers).
  Capture stays session-wide; omitted scopes are warned. The CLI flag still lists the
  full tree ([#205](https://github.com/ja11sop/cuppa/issues/205)).
- ``--package-gitlab-os-identity=include|omit`` (default ``include``) selects
  whether GitLab generic archive stems include the OS id. ``omit`` publishes
  ``{package}_{tool_variant}``. Consume prefers that shape when the flag is set,
  and with identity fallback also tries the other encoding after a ``404``.
  Explicit OS overrides still look up the include shape. Omit is not the 1.x
  product default ([#243](https://github.com/ja11sop/cuppa/issues/243)).

### Changed

- Methods documentation uses a hub plus job-named child pages under ``methods/`` (Build, Test,
  Coverage, dialect/modules, dependencies, flags, files, staging files, depends, docs assets,
  packages, custom commands). The hub keeps progress overview, topic summaries, and a short group
  index; per-method descriptions live on ``methods/method-index.adoc`` (Cuppa pages when
  documented, otherwise unversioned SCons man links; *Not recommended* notes for vanilla
  ``Program()`` / ``Object()`` / ``Library()`` and kin).
  Prose refers to methods as ``Name()`` without a Cuppa/SCons/engine qualifier unless contrasting.
  Warnings use **vanilla SCons** for ``Program()`` / ``Object()`` / ``Library()`` and kin (variant
  layout — progress wrapping is separate). Taught APIs such as ``Depends()`` / ``Install()`` stay
  unqualified.
  ``CopyFiles()`` / ``CopyFilesAs()`` / ``Install()`` / ``InstallAs()`` share one
  "Staging files in the build" Methods page. Source discovery and ``CreateVersion()`` each have
  their own Methods page; templates sit with Docs and assets (including how Cuppa builders work).
  Artefact examples prefer ``env['abs_artefacts_root']``. Custom commands document when to use
  ``Command()`` versus ``Run()``.
  ``AppendUnique`` / ``MergeFlags`` sit with Cuppa flag helpers.
  ``MarkdownToHtml()`` / ``AsciidocToHtml()`` / ``CompileScss()`` / ``RunAndRedirectToFile()``
  mirror nested sources under ``final/`` via ``artifact_target_for``
  ([#233](https://github.com/ja11sop/cuppa/issues/233)).
  The Methods hub documents Returns / Evaluation / Output naming / Progress axes; child pages
  open with a Behaviour summary. Test-report plugins have ``methods/test-reporting.adoc``.
  Coverage docs note mirrored ``working/`` objects under ``--cov`` and the two-step
  ``--cov --parallel`` then ``--cov --test`` workflow ([#236](https://github.com/ja11sop/cuppa/issues/236)).
  Methods pages expand Depends vs Requires (SCons rebuild vs order-only), ``BuildWith()`` /
  ``BuildProfile()`` returns, docs-assets converters (SCSS target vs source), and staging
  ``CopyFiles()`` single-file usage.
- ``MethodWithProgress`` recognises SCons ``NodeList`` returns (not only plain ``list``), so wrapped
  builders such as ``Program()`` / ``Object()`` / ``Command()`` attach progress. Progress sentinels
  use the unwrapped ``_Command`` builder to avoid re-entering the wrap.
  ``CopyFiles()`` / ``CopyFilesAs()`` no longer call ``NotifyProgress.add`` themselves; they rely on
  the wrapped ``Install*`` path (parity with calling ``Install*`` directly).
  The progress wrap list covers public SCons ``BUILDERS`` plus ``Command`` / ``Install*`` /
  ``Jar`` / ``Java`` and Docbook / gettext method aliases (guarded by unit tests against SCons
  tool drift).
- Profiles inventory no longer requires ``--cxx-disable-error-limit``; report mode implies
  unlimited per-TU diagnostics (Clang ``-ferror-limit=0``, GCC ``-fmax-errors=0``) unless
  ``--cxx-default-error-limit`` or ``--cxx-error-limit=`` is set. Cuppa strips any existing
  ``-ferror-limit`` / ``-fmax-errors`` flags from ``CXXFLAGS`` / ``CCFLAGS`` before applying the
  resolved cap; ``--cxx-default-error-limit`` strips them to restore the toolchain default.
- Dialect and LTO tables on the GCC and Clang toolchain pages list versions newest-first,
  with the unmatched fallback dialect last.
- Document persisting ``reports_link_style`` and ``reports_*_hosts`` via ``configure.conf`` or
  ``cuppa.run(default_options=…)`` so CI pipelines need not repeat link-style flags.
- ``regenerate_profiles_report`` accepts ``remote`` for ``--reports-link-style`` and related flags.
- The documentation site keeps Antora's default UI bundle but overlays a Cuppa stylesheet
  for navigation and heading scale, tables that drop vertical rules for a tinted heading band
  closed by a semantic rule, boxed semantic admonitions, animated expandable
  examples, a smaller monospace scale, and prev/next buttons. Component rules consume a separate
  semantic palette contract. Admonition headings use compact, locally embedded Material SVG
  marks; expandable examples share that callout chrome (border width, radius,
  glow, heading-strip height and padding) and pair a flask mark with a
  plus/minus control that names the state; and inline code is tinted with a translucent ink wash
  (``--cuppa-code-tint``) so it darkens the surface behind it and keeps that surface's hue on a
  tinted heading instead of reading as a grey patch. Four named palettes ship linked in
  ``head-styles.hbs`` (cup-of-tea cold-start default, harbour, forest,
  aubergine); a toolbar control cycles them at runtime with ``localStorage``
  persistence. Each file defines the same token names for both light and
  ``prefers-color-scheme: dark``. The cup-of-tea palette uses deeper ``--cuppa-link`` /
  ``--cuppa-link-hover`` greens than the soft matcha accent so prose hyperlinks read clearly.
  The navbar GitHub and
  PyPI links now carry inline SVG marks. The navbar clips its background to the padding box
  so Chromium does not paint a band of navbar colour below the accent border.
- Documentation subtree parents now have distinct landing and overview targets for Dependencies,
  Toolchains, and Contributing. Visible C++ notation uses the shared AsciiDoc attribute,
  tables are more compact, and the generated toolbar no longer offers an edit-page link —
  width (default / wide / full, desktop) and palette cycle controls sit there instead
  (``localStorage``, restored before paint; palette remains available on mobile). Wide
  listings get inset edge fades and click-drag pan. Dark-mode chrome (navbar end links,
  TOC ``Contents``, breadcrumbs/toolbar, burger, dropdowns) uses palette tokens instead of
  the bundle's light-theme hardcodes.
- Every documentation table now declares a ``cols`` ratio sized from its own content, rather
  than relying on Antora's equal split, which the bundle's ``table-layout: fixed`` applies
  literally. Columns of identifiers are given the width to stay on one line where that does not
  starve the prose beside them. Repeated families are held to one ratio for consistency across
  sibling pages: flag / purpose / documentation tables on the GCC, Clang, and MSVC pages, and the
  method, parameter, and alias tables on the Methods page.
- The CLI reference is now an introductory hub plus task pages for building, output/environment,
  storage/configuration, inspection/maintenance, dependencies/develop, toolchains/features, and
  reports. The hub explains command anatomy, output layers, option discovery, common commands, and
  Cuppa's composable/inspect-before-remove CLI design. Child pages use summary tables and dedicated
  value/modifier tables for non-obvious choices such as list formats/scopes, removal tokens,
  develop branch targets, dialects, diagnostic caps, and report context/link styles.
  Everyday use is framed as SCons/Cuppa options plus sconscript intent; ``VARIABLES`` / bare
  ``TARGETS`` stay available but are not the encouraged path (see Concepts).
- Docs search field shows a magnifying-glass icon inside the input.
- Docs navbar brand uses the Cuppa mark and wordmark SVGs with the title text ``Documentation``
  (site title remains ``Cuppa Documentation`` for page chrome / accessibility).
- The CLI reference also documents the stable SCons options Cuppa users need (project traversal,
  parallel/dry-run/clean/failure modes, quiet output, help, and graph diagnostics) and names every
  Cuppa option registered by the minimal project, checked against ``cuppa -D -h``. This includes
  configuration ``-global-`` forms, Code::Blocks flags, ``--runner``, ``--cuppa-mode``, and complete
  dynamic per-location and per-package option patterns. ``--cuppa-mode`` is documented as a session
  marker appended by the ``cuppa`` wrapper: secret masking of SCons stdout/stderr, Profiles
  ``-i`` injection, and ``--parallel`` affinity live in that wrapper, not in a SCons option
  handler. Prefer ``cuppa`` over bare ``scons`` in CI.

### Fixed

- GitLab and Conan package publishing stage a generated relative library
  directory from its variant build path instead of unconditionally resolving
  it through the nonexistent source-tree counterpart (``srcnode()``). This
  restores clean parallel package builds whose libraries are assembled under
  ``working/<package>/<version>/lib`` or a custom ``final_dir``. Both
  publishers share ``cuppa.utility.scons_nodes.resolve_existing_node_path``
  ([#255](https://github.com/ja11sop/cuppa/issues/255)).
- Boost.Test runners prefer declared ``boost_package`` for version and patched-test
  flags and no longer instantiate built-in source Boost first. That extract raced
  under ``--parallel`` on a clean tree (``version.hpp`` missing mid-extract)
  ([#248](https://github.com/ja11sop/cuppa/issues/248)). Source Boost location
  lookup is serialised when the source factory *is* used.
- Method-only ``CollateCxxProfilesIndex()`` rebinds the sconscript ``SPAWN``
  processor (and registers the env-ready hook even without
  ``--cxx-profiles-report``) so captured diagnostics keep the declaring
  sconscript path. Unscoped captures were dropped by the #205 index filter and
  the session HTML was not written.
- Profiles inventory keep-going (``-i``) is implied when
  ``CollateCxxProfilesIndex()`` appears in a nested sconscript, not only a
  top-level ``sconscript`` or ``--scripts=`` path ([#205](https://github.com/ja11sop/cuppa/issues/205)).
- Inventory mode forces a non-zero exit for ordinary compile errors at
  ``sconstruct_end`` (after the session index is written), using ``os._exit``
  because SCons ``-i`` swallows ``Script.Exit`` / ``SystemExit``. Linker
  ``no such file`` lines from keep-going after a failed compile are not
  counted as ordinary errors. Exit from ``cuppa.run()`` ran during SConstruct
  parse, before any compile.
- ``GitlabPackagePublisher`` skips the package staging directory (and stamps /
  archives) when copying ``source_lib_dir`` from ``abs_final_dir``, so staging
  cannot nest into itself.
- ``CollateTestReportIndex()`` creates the destination directory before writing
  ``test-report-index.json`` / ``.html`` at ``#SconstructEnd`` (and before
  ``Copy`` of per-test reports). A missing ``_artefacts/test`` (or
  ``_artifacts/test``) no longer fails the build under ``--parallel``.
  ``CollateCoverageIndex()`` creates its destination the same way for
  ``coverage-index.html``
  ([#240](https://github.com/ja11sop/cuppa/issues/240)).
- ``MarkdownToHtml()``, ``AsciidocToHtml()`` (default targets), ``CompileScss()`` (default
  targets), and ``RunAndRedirectToFile()`` mirror nested source paths under ``final/`` so
  same-basename inputs no longer collide ([#233](https://github.com/ja11sop/cuppa/issues/233)).
  Shared helper: ``cuppa.utility.object_target.artifact_target_for``.
- The CLI reference table for HTML report source links renders again: the ``|`` separating the
  accepted values of ``--reports-link-style`` and ``--cxx-profiles-report-link-style`` was read
  by AsciiDoc as a cell separator and split those rows across the table.
- The ``cuppa`` wrapper no longer treats an empty ``*TOKEN*`` environment value as a secret.
  Replacing the empty string would have rewritten every captured output line.
- ``--use-conf`` and ``--generate-cbs-place-with-sconscript`` describe themselves in ``-h`` output.
  Both carried another option's help text, so they read as "Clear the configuration file" and
  "Exclude branches outside of the working directory".
- ``--cxx-error-limit`` CLI options register once when the module exposes a backward-compatible
  class alias (fixes ``OptionConflictError`` on configure).
- ``--verbosity=exception`` applies to the cuppa logger and is honoured before method option
  registration so configure-time failures print a stack trace (base options and
  ``configured_options`` are initialised before early verbosity setup).
- Unmapped remote hosts log once per Profiles report (deduplicated host origins, not full
  repository URLs); per-file detail stays at debug level. The summary uses info/blue hosts and
  bold CLI flag examples.
- ``--reports-*-hosts=`` flags register without a trailing ``=`` in the SCons option name so
  ``--reports-gitlab-hosts=HOST`` parses correctly.
- Host suffix lists accept bare hostnames or ``https://`` URLs; unmapped-host log lines list
  hostnames only (no scheme).
- Test HTML source links skip test cases with no ``file`` path instead of raising when building
  ``local`` links.
- Coverage runners remain compatible with mirrored object trees under ``working/`` after
  [#213](https://github.com/ja11sop/cuppa/issues/213) (integration:
  ``test_coverage_with_mirrored_nested_source``).

## [1.8.2] - 2026-08-18

### Fixed

- PyPI wheels omitted ``cuppa.cpp.profiles_report.profiles`` and ``cuppa.reports``, which
  broke ``import cuppa`` after ``pip install cuppa`` (``ModuleNotFoundError`` on
  ``profiles_report.profiles``).

## [1.8.1] - 2026-08-17

### Added

- `export_for_subprocess( env, **variables )` and Run-callable dict returns merge targeted
  variables into `env['ENV']` for later `--test` / `--run` children
  ([#211](https://github.com/ja11sop/cuppa/issues/211)).
- `--inherit-process-env` and per-call `inherit_process_env=` on `env.Run`, `env.Test`,
  `env.BuildTest`, and benchmark helpers: at spawn time only, merge the current process
  environment into Run/Test subprocesses (`env['ENV']` wins on clashes). Logs a warning; prefer
  targeted exports ([#211](https://github.com/ja11sop/cuppa/issues/211)).

### Fixed

- `Compile()` mirrors nested source paths under `working/` so same-basename objects no longer
  collide ([#213](https://github.com/ja11sop/cuppa/issues/213)).
- `--cxx-profiles-report` inventory Progress ordering: `Finished variant` now `Depends` on build
  targets (not `Requires` alone), so process test suites finish before the suite summary runs
  ([#215](https://github.com/ja11sop/cuppa/issues/215)).
- Profiles scope parsing labels root-``sconscript`` variant dirs correctly (`dbg`, not `_unknown`).
- Profiles source pages honour ``--reports-link-style`` / ``--cxx-profiles-report-link-style`` when
  writing the session index at ``sconstruct_end`` (use the cuppa env from activate, not Progress
  ``empty_env``).
- Profiles per-file violation summary table uses a **Violations** column (line count) instead of
  **Distinct/Unique**.
- Profiles GitHub/GitLab source links normalise ``git@`` remotes to ``https://`` blob URLs, strip
  ``…/working/`` compile paths when building repository hrefs, and show the blob URL as the
  visible link text (local paths remain for ``local`` link style).

## [1.8.0] - 2026-08-17

### Changed

- `--cxx-profiles-report` and `env.CollateCxxProfilesIndex()` enable inventory mode: the cuppa CLI
  prepends SCons keep-going (`-i`) when needed, Progress ordering still runs `#SconstructEnd` after
  failed compiles, the session index flushes from a fallback hook when capture is non-empty,
  non-profile compile failures are tallied for a non-zero exit after the index write, and
  profile-shaped diagnostics keep an Error label with warning colours ([#199](https://github.com/ja11sop/cuppa/issues/199)).

### Fixed

- GitLab `GitlabPackagePublisher` writes a ``.packaged`` stamp and skips recreating the tarball
  when staged headers/libs are not newer than the existing archive, so ``--publish-package`` after
  a release build does not re-tar large packages ([#204](https://github.com/ja11sop/cuppa/issues/204)).
- `boost_package.use_libs()` no longer resolves the built-in source Boost dependency just to
  drop `system` on Boost ≥ 1.89; it uses the package version instead ([#206](https://github.com/ja11sop/cuppa/issues/206)).

### Added

- `--artefacts-root` (default `_artefacts`; legacy `_artifacts/` kept when present): project-relative root for generated reports and
  other artefacts outside `_build/`; exposed on the construction `env` as `artefacts_root` /
  `abs_artefacts_root` (US aliases `artifacts_root` / `abs_artifacts_root`). C++ Profiles
  reports honour it (`<artefacts-root>/cxx-profiles/`).
  Coverage and test HTML still use the conventional tree until a follow-on wires them through.
- `--list-available-reports` lists built-in HTML report kinds in a judgement tree (Methods, CLI,
  toolchains by family) and which toolchains on this system can produce each; supports
  `--list-format=json`.
- `env.CollateCxxProfilesIndex()` declares Profiles session index capture from a sconscript (same
  output as `--cxx-profiles-report`; optional `destination=` and `link_style=` kwargs).
- `.cuppa-reports` manifest for C++ Profiles reports (slice D, `prof-report-manifest`): append
  JSONL entries at `sconstruct_end`; matched removal when `--clean` or `--remove-builds` runs with
  the same `--cxx-profiles-report` destination and link options.
- Profiles violation report HTML + JSON (slice C, `prof-report-html`): emit
  `cxx-profiles-index.html`, per-scope detail pages, and `cxx-profiles-index.json`
  under `_artefacts/cxx-profiles/` at `sconstruct_end` when `--cxx-profiles-report`
  is set; `--cxx-profiles-report-link-style=` (Profiles override) and `--reports-link-style=`.
- Profiles report Overview context (slice H, `prof-report-context-summary`): master-index
  **Overview** tab and top-level `context` JSON with rule concentration, zero-filled profile
  rule matrix, tier-1/tier-2 codebase metrics, `-H` parsed-file capture on report builds, and
  `--cxx-profiles-report-context=full|rules-only|off`
- Profiles report index roll-up tables expose structured `variant_display` (`common`, per-build
  `deltas[]`, `build_order`, `totals`) on by-rule and by-file rows for multi-build sessions;
  separate **Union Refs** and **Peak Refs** columns with bold total = common + deltas.
  Overview Violation totals card uses *distinct violations*, *distinct rules*, and *union references*
  with column labels `(Violations)`, `(Rules)`, `(Union Refs)`; matrices use **Union Refs**.
  Build inventory load uses **Build Refs**.
  Antora pages xref:cxx-profiles/report-introduction.adoc#reference-metrics[Report — reference metrics] and
  xref:cxx-profiles/report-by-rule.adoc[Violations By-Rule] document each aggregate.
- Profiles report index **Violations By-Build** tab: build inventory load table, sub-tabs per build id,
  and unified **By-Rule** / **By-File** tables ( **Profile** column) aggregated across all
  sconscripts for that compile inventory row. Antora:
  xref:cxx-profiles/report-by-build.adoc[Violations By-Build].
- Per-scope detail pages: one **Violations By-Rule** / **By-File** tab pair with **Profile** column
  (all profiles in the same tables); build heading `variant/tail — toolchain` matches By-Build.
  Antora: xref:cxx-profiles/report-by-sconscript.adoc[Violations By-Sconscript].
- Profiles report JSON anonymisation (slice G, `prof-report-anonymize`):
  ``python -m scripts.anonymise_profiles_report`` transforms saved
  ``cxx-profiles-index.json`` into a shareable artefact (``metadata.anonymised``,
  path rewrites, recomputed ``location_key``); ``regenerate_profiles_report --anonymised``
  skips ``by-source/`` pages and suppresses file/repo hrefs.
- Profiles violation report parser groundwork ([#184](https://github.com/ja11sop/cuppa/issues/184)):
  `cuppa/cpp/cxx_profiles_report.py` parses Clang Profiles diagnostics, classifies rule
  ids, and dedupes violations per scope (slice A).
  `python -m scripts.replay_profiles_capture` replays saved build captures using
  ``Progress( … )`` scope markers.
  `python -m scripts.regenerate_profiles_report` replays a capture and rewrites HTML/JSON
  without recompiling (for template iteration). Prefer ``--from-json`` on saved
  ``cxx-profiles-index.json`` (``summary``, ``locations[]``, extended ``metadata``,
  ``schema_version: 1``).
  Capture replay strips ANSI colour sequences from ``tee`` output; the live collector hot path
  does not.
- Profiles violation capture during builds (slice B, `prof-report-collector`):
  ``--cxx-profiles-report`` activates an in-process collector wired through
  ``ToolchainProcessor`` with per-sconscript spawn scope; session summary and HTML/JSON
  at ``sconstruct_end``.
- Profiles parser layering (B½, `prof-report-parser-layers`): split inventory,
  Clang line parsing, and profile-keyed classifiers under ``cuppa/cpp/profiles_report/``;
  ``examples/profiles/std-init-violations/`` and ``std_init_golden.json`` fixtures for
  spec-driven rule capture.
- Antora: xref:cxx-profiles/std-init.adoc[std::init profile] rule-family pages with Clang
  examples; navigation under xref:cxx-profiles.adoc[C++ Profiles]. Fix ``C++ Modules`` title
  capitalisation across the site.

### Changed

- Storage and report catalogue spelling: British `artefacts_root` / `--artefacts-root` are
  canonical; US `artifacts_root` / `--artifacts-root` remain accepted aliases on the same paths.
- Boost latest resolve ([#201](https://github.com/ja11sop/cuppa/issues/201)): unpinned source Boost
  checks boost.org when online (after any stored ``boost_latest_version``); ``--boost-latest`` is
  an override for a pinned ``--boost-version=`` or a forced refresh. GitLab docs add Boost
  publish/consume examples.
- Profiles report anonymisation uses British spelling in module names, metadata fields
  (``metadata.anonymised``, ``anonymisation_version``), and CLI flags (``--anonymised``).
  US variants (``anonymize`` module alias, ``--anonymized``, legacy metadata keys) are still
  accepted without appearing in help text.
- Anonymised Profiles HTML regen reads index and scope headers from saved JSON ``metadata``
  (``report_project``, cleared VCS fields) instead of live git or the regen working directory.
- Violation report documentation: xref:cxx-profiles/report-introduction.adoc#sharing-anonymised[Sharing an inventory (anonymised JSON)] on Introduction; regen tables document ``--anonymised``.
- Violation report documentation: xref:cxx-profiles/report-introduction.adoc[Introduction] replaces
  shared concepts as the feature entry point (build command, ``regenerate_profiles_report``,
  JSON for CI/agents); tab guides aligned to a common structure; Overview page scoped to the
  Overview tab only.
- Profiles report index by-rule / by-file roll-ups key per-build buckets by
  `(variant_label, variant_display_tail, toolchain)` instead of variant label alone; multi-build
  rows render bold union totals with `= common` plus `+N dbg1`-style deltas when builds diverge,
  or a single total when all builds agree. By-Rule adds **Peak Refs** alongside **Union Refs**; inventory serialises per-key `row_peak` for correct union ref roll-ups.
  By-Rule file subtable adds **Build Refs** aligned with **Violating Files** lists;
  Antora pages xref:cxx-profiles/report-introduction.adoc#reference-metrics[Report — reference metrics] and
  xref:cxx-profiles/report-by-rule.adoc[Violations By-Rule] document Union Refs, Peak Refs, and Build Refs.
- Per-scope Profiles report pages omit the **Peak Refs** column (single-build view): parent and
  subtables show **Build Refs** only alongside **Union Refs**; scope inventory uses the same
  variant buckets as session roll-ups. Antora:
  xref:cxx-profiles/report-introduction.adoc#scope-metrics[scope metrics],
  xref:cxx-profiles/report-by-sconscript.adoc[By-Sconscript], and report hub
  xref:cxx-profiles/report.adoc[Violation report reading guide].
- Overview **Rule concentration** and **Profile matrices** add **Peak Refs** (with %) alongside **Union Refs**
  for correlation with index By-Rule rows. **Build inventory load** uses the **Build Refs** column label; variant
  rows sum per-scope compile inventory (`build_references`).
- Index **Violations By-Sconscript** table: separate **Rules** and **Violations** columns (replacing
  Distinct/Unique), plus **Build Refs** alongside **Union Refs**.
- Violation report Antora split: xref:cxx-profiles/report-introduction.adoc[Introduction] (generate,
  regen, JSON, Profiles/rules/violations/reference types), xref:cxx-profiles/report-by-file.adoc[By-File],
  xref:cxx-profiles/report-by-sconscript.adoc[By-Sconscript], xref:cxx-profiles/report.adoc[reading guide hub];
  Overview reference-metrics section moved to Introduction.
- `--reports-link-style=` session flag for HTML report source links (test + Profiles); shared
  helpers in ``cuppa/reports/link_style.py`` (GitHub ``/blob/``, GitLab ``/-/blob/``). Profiles
  ``--cxx-profiles-report-link-style=`` overrides the session flag.
- C++ Profiles report JSON envelope (`schema_version: 1`): top-level ``summary`` (counts +
  ``by_rule`` map), flat ``locations[]`` with stable ``location_key``, extended ``metadata``
  (``profiles_enforce``, ``variant_labels``, ``incomplete_scopes``, ``partial``), and ``doc_href``
  on rule entries (scope, rollup, and file views). Legacy bare ``scopes``/``rollup`` objects still
  load for tests and early captures.
- Antora: move dependency, toolchain, C++ Profiles, and Contributing child pages into folders
  mirroring navigation (`dependencies/`, `toolchains/`, `cxx-profiles/std-init/`, `contributing/`);
  hub URLs unchanged.
- Readable style: document PascalCase variables in `AGENTS.md`; align std::init example sources,
  Antora listings, and golden diagnostics with snake_case types/functions and property-like
  public struct members.
- Antora: apply Readable C++ style to all `[source,cpp]` listings (including
  xref:cxx-modules.adoc[C++ Modules] tutorials).
- Integration fixtures: Readable C++ naming in `tests/fixtures/modules_project/` and
  generated test sources that mirror example style.

### Fixed

- Boost default version resolution: unpinned Boost (no ``--boost-version=``) checks boost.org when
  online after any stored ``boost_latest_version`` before falling back to the compiled-in default;
  persist after download when higher. ``--boost-latest`` overrides a pinned version or forces a
  fresh scrape ([#201](https://github.com/ja11sop/cuppa/issues/201)). GitLab docs add publish/consume
  Boost package examples.
- Anonymised Profiles report regen no longer treats placeholder `metadata.sconstruct_dir`
  (`/home/user/project/widget`) as a writable path; output defaults to the input JSON directory
  unless `--report-dir=` is set.
- C++ Profiles report compile hook: TU capture wrapper accepts the SCons environment as its
  first argument (fixes `TypeError` when `--cxx-profiles-report` wraps `Compile` methods).
- C++ Profiles report builds: ``-H`` include-stack lines are captured for Overview metrics but
  no longer echoed to the console.
- C++ Profiles `.cuppa-reports` clean matching: `invocation_key` now ignores `--clean` and
  `--remove-builds` in `sys.argv` so a clean run can match the report invocation. A
  `--clean --cxx-profiles-report` configure pass removes matching manifest entries without
  activating the Profiles collector when Profiles flags are omitted (report options on the clean
  command must still match those used when the report was generated).

## [1.7.0] - 2026-08-10

### Added

- Opt-in C++ Profiles ([#127](https://github.com/ja11sop/cuppa/issues/127)): `--cxx-profiles`
  enables `-fprofiles` on Profiles-capable Clang (probed; StopError otherwise).
  `--cxx-profiles-enforce=<designators>` implies `--cxx-profiles` and either uses toolchain
  native enforce flags when present or injects `[[profiles::enforce(…)]];` via
  `-include`. `--cxx-disable-error-limit` removes the compiler diagnostic cap
  (Clang/GCC; MSVC `cl` has no supported equivalent) for full error inventories —
  useful with enforce. When a TU already has `[[profiles::enforce(…)]];`, cuppa
  merges CLI designators into that attribute in a build-tree compiler view (slice H). First smoke
  target: `std::init`. Design:
  [`design/archive/cxx-profiles.md`](design/archive/cxx-profiles.md). Antora guide:
  [`cxx-profiles.adoc`](docs/modules/ROOT/pages/cxx-profiles.adoc).

### Changed

- C++ modules CLI and methods use the `cxx-` vocabulary: `--cxx-modules` and
  `env.CxxModules()` are canonical in documentation.

### Deprecated

- `--modules` and `env.Modules()` — use `--cxx-modules` / `env.CxxModules()`; removed in
  cuppa 2.0.

### Fixed

- Force-wipe unqualified-stem hints emit matching ``name/@`` tokens instead of
  host/path forms that reported ``no leaf matches`` ([#178](https://github.com/ja11sop/cuppa/issues/178)).
  Dry-run report parents use a neutral ``related dependencies`` label (not the
  raw selector or a dumped identity list). Location stem-duplicate notices run
  only for list / remove / purge / wipe (debug log, not warn); ordinary builds
  stay quiet. ``--list-scope=compact`` omits those notices and wipe candidates
  so the tree does not advertise hidden leaves.

## [1.6.0] - 2026-08-10

### Added

- `design/ideas/scratchpad.md` holds pre-plan product ideas (living). Notes graduate into
  `design/plans/` and `ROADMAP.md`, then leave the scratchpad. `*.local.md` remains for private
  project maps only.
- Design plans: [`boost-latest-persistence.md`](design/archive/boost-latest-persistence.md) and
  [`list-toolchains.md`](design/archive/list-toolchains.md) (1.6.0 cycle; tracked as
  [#171](https://github.com/ja11sop/cuppa/issues/171) /
  [#172](https://github.com/ja11sop/cuppa/issues/172)).
- Boost latest persistence ([#171](https://github.com/ja11sop/cuppa/issues/171)): remember
  `boost_latest_version` in project `configure.conf` or `~/.cuppaconfig` according to whether
  `--downloads-root` sits under the project. Default Boost resolve prefers that stored value,
  then the compiled-in default, and does not scrape boost.org unless `--boost-latest` is passed.
  The key updates only when a higher version’s archive is present under downloads-root.
- `--list-toolchains` ([#172](https://github.com/ja11sop/cuppa/issues/172)): ruled
  **discovered** / **registered** tree (family → version → driver → name(s)), with shared-driver
  grouping, per-family and platform-default marking (platform family `(default)` only when the
  bare default name is present), inventory-backed registered SIZE/LAST USED, summary line, and
  dry-run wipe hint. Nested `--list-format=json`. `--list-dependencies` toolchain leaves show the
  Cuppa session name (`gcc17_gcc_snapshot_…`) aligned with `--toolchains=`.

### Changed

- GCC default dialect flags no longer pass `-fconcepts` / `-fcoroutines` once the chosen
  `-std=` already enables those features (GCC 11+). Extras remain only where still required:
  `-fconcepts` on GCC 8–9, `-fcoroutines` on GCC 10. Clang and MSVC were already dialect-only.
- `--list-dependencies` toolchain leaf labels use the Cuppa `--toolchains=` session name when the
  install is registered in the current session (on-disk `toolchains/<family>/<qualifier>/` layout
  unchanged).
- `--list-toolchains --list-format=verbose` hangs an info subtree under each driver: notice/yellow
  keys (`available dialects:`, `usable features:`, `stdlib choices:`, `default invocations:`,
  `c++`/`c`/`link`), normal variant names (`dbg`/`cov`/`rel`) and flag values, subdued commas
  and `<…>` placeholders. Dialects list every `-std=` name for that compiler generation
  (working-draft token before ISO alias, e.g. `c++2c` then `c++26`; Cuppa default marked).
  Usable features use dialect-inclusive shorthand (`all c++2c`, `all c++2a, coroutines`) or a
  bare gated name on older tools (`concepts`), and append `modules (experimental)` when Cuppa
  can enable modules. Qualifiers `(default)` / `(experimental)` are subdued. Invocation
  templates include `<sources>` / `<objects>` / `<static_libs>` / `<dynamic_libs>`; Cuppa
  default libraries (e.g. `-lpthread -lrt`) are listed normally before the matching
  placeholder. JSON includes the same `describe` payload on driver nodes. Horizontal rules
  span the full width of the widest content line (including verbose dialect / invocation
  rows). Toolchain classes expose `describe()` / `default_dialect()` / `usable_features()`.
- Toolchains documentation is a hub plus family pages (`toolchains/gcc.adoc`,
  `toolchains/clang.adoc`, `toolchains/msvc.adoc`) with short introductions, upstream homepage
  links, and per-flag default-invocation explanations. Hub pages include `--list-toolchains`
  text / verbose / JSON samples, a `--stdcpp` choice table (default behaviour is effectively
  `c++latest` on GCC/Clang), and JSON samples for the other `--list-format=json` list actions.
  AsciiDoc `++` / `C++` escapes so Antora no longer eats `libstdc++`, `clang++`, or dialect
  tokens.
- Listing / remove / purge doc samples (dependencies, downloads, develop, toolchains, builds —
  text and shortened `--list-format=json`) are rendered through the real CLI formatters
  (`python -m scripts.generate_doc_samples` → `docs/modules/ROOT/partials/samples/`), so tree
  stems and JSON shape stay aligned with live output. JSON examples use collapsible blocks in
  the Antora pages.
- Verbose `--list-toolchains` quotes each default-invocation template
  (`c++: "-Wall … <sources>"`); the surrounding quotes are subdued like placeholders.
- `--list-format=json` pretty-prints with 4-space indent and Allman braces (opening `[` / `{`
  on the next line for multi-line values), matching the doc samples.

### Fixed

- `--list-dependencies` unreferenced wipe hint now includes `-n` (dry-run) in the suggested
  command, matching other destructive review hints.
- Commands that warn about unused unqualified VCS stems (`stem` beside `stem@<branch>`) now also
  print the shared dry-run `--force-wipe-dependencies=name/@` recommendation (visible under
  `-Q`). `--list-dependencies` still owns that hint in its footer and merges Location-warned
  tokens with inventory-derived ones.

## [1.5.0] - 2026-08-09

### Added

- `scripts.github_helpers show-pr` (alias `fetch-pr`) prints an open pull request's title, labels,
  head/base, and body via the public GitHub API (`--json` for a stable summary). Prefer this over
  hand-rolled `GET /pulls/{n}` when agents need PR metadata. `watch-pr` pins the resolved PR
  number at start so a later checkout of another branch cannot retarget an in-flight watch.
- `--toolchain-archive=` and `--clang-root=` / `--gcc-root=` fetch or point at Clang and GCC
  installs, cache them under the downloads / dependencies roots as toolchain dependencies, and
  register non-colliding names (`clang{major}_{tag}`, `gcc{major}_{stem}`, or
  `{family}{major}_local_{hash}`) so experimental builds do not collide with distro `clang24` /
  `gcc15`. `--toolchain-archive=` accepts Clang tarballs/zips and Debian **gcc-snapshot** `.deb`
  URLs/paths (extracted with `ar` + `data.tar.*`). Archive family is taken from `clang`/`gcc` in
  the basename when present; otherwise cuppa probes archive members (staging the download under
  `toolchains/_staging/` if needed), then falls back to `.deb`→gcc / other→clang. Omitting
  `--toolchains=` selects toolchains prepared in that session. Later runs discover installs under
  `dependencies_root/toolchains/{clang,gcc}/` so you can select several at once
  (`--toolchains=gcc16_…,clang24_profiles_…`) without re-passing supply flags. External
  `--*-root=` prefixes persist a `cuppa-toolchain.json` registration (force-wipe removes the
  registration, not the external tree). After a successful archive/root session, cuppa logs the
  reuse `--toolchains=` flag at sconstruct end. List/downloads classify these as type
  `toolchain`; force-wipe accepts `[toolchain]clang/…`, `[toolchain]gcc/…`, or the session name.
  Project-scoped `--remove-` / `--purge-` / `--wipe-dependencies` do not apply. See
  `design/archive/toolchains-as-dependencies.md` and [#160](https://github.com/ja11sop/cuppa/issues/160).
  ([#127](https://github.com/ja11sop/cuppa/issues/127) `--profiles` remains a follow-on.)
- `--list-scope=compact` is a refinement of `referenced`: resolve-selected leaves only (no
  unused siblings, no unreferenced section).
- `--list-dependencies` colours unused `@<default> (unqualified)` stem duplicates (the same
  cases the location “both folders” warning calls out) with the remove accent, and prints a
  dry-run `--force-wipe-dependencies=` hint listing every such candidate. Force-wipe accepts
  `name/@` as shorthand for that unqualified stem (not `@master`). Under `--offline`, hint
  tokens whose inventory `used_by` names another project are omitted. Force-wipe `used_by`
  warnings colour only paths, nest every using project under `by N project(s):`, and explain
  when wiping an unused unqualified stem beside the canonical folder is safe. On dry-run those
  used-by notices stay warnings; after a real wipe they become past-tense notes (`wiped…`,
  `removing the copy was safe`). Paths that were already gone on a real remove/wipe become
  past-tense **notes** (`was already gone`) rather than warnings. Dependency remove/purge/wipe
  failures use the same judgement tree as builds and force-wipe (`Removed`/`Wiped N trees:` with
  severity brackets). Wipe/build judgement trees hang from a generic intro with an emphasised
  subject count and muted-or-coloured `[N errors][N warnings][N notes]` brackets (notes use info
  colour); `--list-develop` uses the same bracket shape. Repository branch rows in wipe reports
  use a single-slot mark (`✔` / `-`) rather than a triple rollup. See
  `design/archive/console-report-patterns.md` and [#161](https://github.com/ja11sop/cuppa/issues/161).
- Antora **Contributing → Report patterns** documents judgement-tree shape, warn-before /
  note-after, and shared helpers (`docs/modules/ROOT/pages/contributing/report-patterns.adoc`).

### Changed

- HTTP archive downloads (location/Boost and toolchain archives) share one transfer-progress
  reporter (`cuppa.utility.download`): bytes, total when known, percent, rate, and ETA.
  Progress prefers the controlling terminal so a rewriting line still works when the `cuppa`
  launcher pipes scons stdio for secret masking; CI without a tty keeps periodic newlines.
  Layout is `percent [=====>              ] done/total rate ETA` with fixed-width columns; with
  colour output, percent and bar glyphs are emphasised info, target size is emphasised (normal
  foreground), transferred size is info (emphasised at 100%), brackets are plain, and rate is
  subdued. Tar and zip extracts (location/Boost, GitLab package archives, toolchain archives)
  reuse the same reporter via `extract_tar_archive` / `extract_zip_archive`. GitLab generic
  package downloads use `download_file` with registry auth headers (no `wget` on PATH for the
  fetch). Conan consumer `conan install` streams stdout/stderr live instead of capturing until
  exit. Git `clone` / `fetch` (develop workflows) pass `--progress` and stream subdued progress
  to the controlling terminal when available, gated like HTTP progress to INFO or finer
  (`--verbosity=warn` and quieter stay silent). Replaces the old location-only `|=` bar. See
  `design/archive/download-progress.md`.
- Rename `_removal_error_lines` to `_judgement_tree_lines` and route `--list-develop` judgement
  bodies through it (same stem glyphs, severity headings, wrap, and value highlighting as wipe /
  remove). No intentional user-visible change; completes Phase C of the console report-patterns
  work.
- `--wipe-dependencies` emits inventory `used_by` judgement notices like force-wipe (warning on
  dry-run, past-tense note after a real wipe). Force-wipe “no inventory record” lines move into
  the judgement tree as notes (`no inventory record…` / `had no inventory record…`) instead of
  subdued pre-table text. Unmatched force-wipe tokens (and matched paths already gone) no longer
  hard-stop the whole list: other tokens still wipe, and each miss is a judgement warning on
  dry-run / note after a real wipe. Completes [#161](https://github.com/ja11sop/cuppa/issues/161)
  phases B / D / E.
- Release workflow Actions buttons: **prepare** opens the `finish_release` PR; **publish**
  builds from master tip, creates the GitHub Release and tag, then waits for `pypi` approval.
  Manual `v*` tag push remains as an escape hatch. Antora **Contributing** documents the flow
  with Mermaid diagrams (`contributing.adoc` and children). See `release.txt`.
- Tracked maintainer process narrative under `design/process/` (agent workflow journey), with
  `AGENTS.md` update rules and `.github/CODEOWNERS` review on that tree.

### Fixed

- Clang `_resolve_versioned_tool` joins the tool name onto `where_is()`'s directory again, so
  archive Clang (no in-tree `llvm-ar`) sets `AR` to `/usr/bin/llvm-ar` rather than `/usr/bin`
  and static library archives no longer fail with `Permission denied: '/usr/bin'`.
- `--list-scope=referenced` keeps unused sibling leaves under resolved identities (other Boost
  versions, other branches next to `in use`), matching the documented referenced section.
  GitLab extracts group by on-disk package folder so a registry alias such as `boost_package`
  still keeps unused `boost/<version>` siblings. `--list-scope=compact` is the short
  refinement of that view (resolve-selected leaves only). Groundwork for
  [#161](https://github.com/ja11sop/cuppa/issues/161).
- Unqualified-stem duplicate wipe tokens are recommended when a branch-qualified sibling folder
  exists even if resolve has not marked either leaf referenced. Listing also labels Windows
  MAX_PATH-hashed location stems (no `git_` prefix) as `@<default> (unqualified)` when
  `stem@<default>` sits beside them, and the integration fixture plants those hashed pairs
  with a `.git` dir so classify stays `repository`.

## [1.4.0] - 2026-08-07

### Added

- `--clone-develop` creates configured develop working copies that are missing or empty,
  cloning from the dependency's **unexpanded** git URL (no embedded tokens), checking out a
  branch that `--list-develop` will call ok, and recursing submodules. Refuses non-empty
  destinations and tag/revision pins. Compose with update:
  `cuppa -D --clone-develop --update-develop`. A `--develop` build that hits a missing path
  names this option (#138).
- `--checkout-develop-branch=NAME` switches every develop git working copy to `NAME` (use
  `current` for the consumer project's branch), creating the branch via the develop base + pull when
  needed. `--reset-develop-branch[=NAME|current|default|base]` returns copies to the develop base
  (bare / `base`), the published default (`default`), `current`, or a named branch, then
  fast-forwards where safe. `--location-base-branch` sets the develop home used by create and bare
  reset (defaults to `--location-default-branch`). Dirty or unpushed copies are left alone;
  `--list-develop` remains the check for outstanding work (#153).
- `--wipe-dependencies=name` clear-down of project-used extracts and matching downloads for the
  current selection (bypasses `storage_clean` product-only behaviour). Power tools:
  `--force-wipe-dependencies` with `[selector]name/qualifier` tokens (e.g. `[source]boost/1.8*`,
  `fmt/@11.1.1`; untyped tokens match all storage buckets) plus `--force-wipe-all-dependencies`
  and `--force-wipe-unreferenced-dependencies`. The same token grammar applies to
  `--remove-dependencies`, `--purge-dependencies`, and `--wipe-dependencies`. Removal reports nest
  **summary → type → identity → version → leaves** with removing/wiped vs remaining rollups.
  List/storage type `location` renamed to `repository` (Python `location_dependency()` unchanged).
  Partial force-wipe reports keep unmatched same-identity siblings visible. Do not combine wipe
  modes with remove or purge (#146).
- `--list-develop --list-format=json` emits structured develop-copy state for agents and scripts
  (`entries`, `would_update`, `worst_severity`, and the same context as the text banner). Text
  output is unchanged; exit status still fails when a develop path is missing (#148).
- `--list-downloads` lists cached archives under the downloads root as a hierarchical table
  (`referenced from downloads` / `unreferenced downloads`): each download file nests an `[E]`
  extract/package child. Type group is `source archives` (shared with `--list-dependencies`).
  Parent sizes and the footer count archive bytes only. `--list-format=verbose` adds LOCATION;
  `--list-format=json` includes `tree` and `entries` with `kind` `archive` or `product` (#134).
- `--purge-dependencies` / `--purge-all-dependencies` remove the same selection-scoped trees as
  `--remove-*`, then delete matching archives under the downloads root (project-used names only).
  The report nests download → `[E]` → source assets / products (`-✔-` when the extract stays).
  Leftover other-selection downloads stay. Missing archives are not a failure. Combining
  `--purge-*` with `--remove-*` is refused. Source Boost `storage_clean` still leaves the extract;
  the download file is deleted. Verify with `--list-downloads` (#134).
- `--boost-patched` selects the `patched/` Boost home (build / remove / purge).
  `--boost-patch-boost-test` remains as a deprecated alias.
- `--list-scope=all|referenced|unreferenced` filters which sections `--list-dependencies` and
  `--list-downloads` show (default `all`). Orthogonal to `--list-format`; JSON includes a
  `scope` field. Persist as `list_scope` in `~/.cuppaconfig` or `configure.conf`. Ignored by
  `--list-builds` and `--list-develop`. `--list-dependencies-scope` / `list_dependencies_scope`
  remain as a deprecated alias.
- Built-in source `boost` exposes `use_libs(libs, depends_on=[])` on the dependency instance
  returned by `env.BuildWith('boost')`, matching `boost_package` / `package_dependency` so a
  project can switch supply chains without changing sconscript call shape. It builds or reuses
  static libraries via `BoostStaticLibs` and appends them to `STATICLIBS`.
- `--list-develop` reports the state of every configured develop working copy — branch, upstream,
  ahead / behind as of your last fetch, and whether the tree is modified — and exits without
  building. It warns when a copy is on the wrong branch, behind, diverged, or carrying local work
  on the default branch that no other build will see, and exits non-zero when a develop path does
  not exist. The report is written to standard output rather than logged, so `--verbosity` and
  `-Q` cannot take pieces out of it and `cuppa -Q -D --list-develop` prints the report on its own.
  Severity appears in a `STATUS` column as well as in colour, so it survives `--raw-output`.
  Below the table the reasons hang from the summary line as one tree, grouped by severity with the
  worst first and counted in each heading, so reading down it is reading a work list. Long reasons
  are wrapped to the table's right edge with the stem carried down the wrapped lines. The report
  closes by naming the copies `--update-develop` would fast-forward, when there are any (#132).
- `CUPPA_CONSOLE_BACKGROUND=light` (or `dark`) tells cuppa which way to make text recede: reduced
  intensity on a dark console, grey on a light one, where dimming black text can look untouched.
  `COLORFGBG` is used where a terminal sets it, and this setting overrides it.
- `--update-develop` fetches each git develop working copy and fast-forwards only those that are
  clean and strictly behind their upstream. Modified, ahead, diverged, and detached copies are
  left alone and reported. It refuses under `--offline`, and `-n` shows the plan without changing
  anything (#132).
- `--storage-root` names the parent of the dependencies and downloads roots, so one flag moves
  cuppa's storage as a whole. `--dependencies-root` and `--downloads-root` set either root on its
  own and leave the other derived from the storage root. `--storage-root=_cuppa` keeps everything
  a build retrieves inside the project (#133).
- The dependencies and downloads roots are named at info level the first time a run retrieves
  anything, so where a build is reading from and writing to is visible in its output (#133).
- `--list-builds` reports the build root in three views and exits without building: an info-coloured
  folder total with the selected subset hung beneath it (`all N entries selected` when every entry
  matches), a toolchain → `variant/arch/abi` tree with `✓✓✓` / `-✓-` / `---` selection marks
  (ASCII `*`), and a sconscript tree with rolled-up sizes. Fully selected sconscript and toolchain
  name rows emphasise size, mark, and name in the info colour; partial and unselected rows are
  dimmed. A closing summary emphasises the selected size (info-coloured when less than the total)
  and prints an explicit `cuppa -D …` command for the selected builds present on disk (for use
  with `--remove-builds`). `--list-format=json` makes the same structures scriptable (#134).
- `--remove-builds` removes the variant subtrees that match the current toolchain and variant
  selection (the same composition the build uses), then prunes empty parents. It announces the
  removal, acts, then prints the same three views as `--list-builds` with a `REMOVED` column
  (error colour and checks for success; warning/error colour and ballots for failures, with a
  reason tree using short paths), and finishes with `Removed N entries freeing up SIZE` plus an
  explicit `cuppa -D … --list-builds` verification command. Mixed success/failure rollups use
  `✓-✗`. Dry-run (`-n`) shows the plan without deleting.
  `--remove-all-builds` removes the entire build root, with the same short-path announce styling,
  the same three REMOVED tables afterwards, and the same failure reason tree when the root cannot
  be deleted.
  Both refuse suspicious roots and symlink
  traversal and honour SCons `-n`. Neither touches artefact trees outside the build root.
  Annotated example output for `--list-builds`, `--remove-builds`, and `--remove-all-builds` is in
  the build-layout documentation (#134).
- `--list-dependencies` reports trees under the dependencies root as a ruled stdout table (size,
  type, dependency, version/branch, toolchain variant, last used, referenced / unreferenced) and
  exits without building. `type` is `gitlab`, `conan`, `location`, or `archive` (path-shape
  classification, recorded in the inventory for a future namespaced layout migration). Sizes come
  from a per-entry inventory under `<dependencies_root>/.cuppa-inventory/` (sampled during
  resolve/build with a leading `~` until listing upgrades, or exact after
  `--list-dependencies` upgrades missing/estimated entries or `--exact-sizes` forces a
  remeasure). Dependencies declare ownership through optional
  `storage_paths()`; resolve-only path discovery does not retrieve. `--list-format=json` is
  supported (#134).
- `--remove-dependencies=name1,name2` and `--remove-all-dependencies` remove selected trees under
  the dependencies root for dependencies **this project uses** (`default_dependencies` ∪ names
  from `dependencies=[…]`), using the current toolchain / variant / location-match selection.
  Auto-scanned built-ins such as `boost` are rejected unless the project names them. They announce,
  support SCons `-n`, never delete develop working copies or downloads, and finish with a
  `--list-dependencies` verification hint. Unknown or unused names print an error plus a ruled
  in-use dependency tree (same presentation as `--list-dependencies`, referenced only) so the
  removable keys are obvious. The report is a ruled tree: muted rolled-up size on the identity
  (name and package version emphasised), `LAST USED` and remove/leave status on each leaf, checks
  for successful or planned removals and ballots for failures (same marks as `--remove-builds`),
  muted leftover leaves for other selections, a short "Leaving … as shown" line, and an
  info-coloured freed-space summary. For archive deps with `storage_clean`, the identity SIZE is
  the full extract (aligned with `--list-dependencies`); products and a muted `source assets`
  leaf hang under `[E]`, and the freed-space line states the remaining archive size after product
  removal. After a live archive product clean, cuppa rewrites that extract's inventory size with
  `--exact-sizes` semantics, and the verify hint is
  `cuppa -Q -D --list-dependencies` (listing upgrades missing or estimated inventory sizes to
  exact on encounter so list and remove sizes correlate).
  Passing multiple toolchains removes each matching package
  variant. Dependencies may implement optional `storage_clean(env, selection)` to remove
  selection-scoped products while leaving the archive extract in place; source Boost cleans the
  current selection's b2 stage and matching Boost.Build toolset **variant** folders under
  `bin.<abi>`   (not the whole `bin.<abi>` tree, and not a bare toolset directory that may hold
  another variant). Bin leaves use honest Boost.Build family tags such as
  `clean/bin.c++2c [gcc-15*/debug]` (major family ± patch; cuppa minors like `gcc153` are
  not implied); stage leaves use the cuppa-precise scope
  `clean/build.c++2c [gcc153/debug/x86_64]`. Other stage/toolset products are leftovers.
  Dependencies without `storage_clean`
  still remove the whole owned tree under the dependencies root (#134).
- Optional dependency protocol `storage_clean(env, selection)` returns `None` (unsupported) or
  a result with `targets` (`{paths, label, tool_variant}`) plus `extract` (flat `paths` still
  accepted). Cuppa measures sizes per target at removal time (#134).
- Removal reports use dedicated `remove_notice` (warn / purple family) and `remove_error`
  semantics so planned or successful removals are distinct from ordinary info, while failed
  attempts stay in the error family. `--remove-builds` outcome trees use the same accents
  (checks for success, ballots for failure); failure reason trees keep ordinary error / warning
  colours (#134).
- Table padding for coloured listing cells uses visible width (ANSI ignored), so
  `--list-dependencies` columns stay aligned between referenced and unreferenced rows and the
  ruled header is not stretched by escape sequences (#134).
- `--list-dependencies` under `--develop` binds location trees under the dependencies root to the
  registry name and shows REMARK `develop` on the dependency name (branch leaves unmarked), with a
  footer pointing at `--list-develop` (#134).
- `--list-dependencies` shows expected-but-absent default dependencies as error-coloured
  `STATE` `missing` rows (size `-`) instead of only logging a resolve failure; Location soft-returns
  the expected path under resolve-only so listing can see it (aligned with GitLab packages). The
  footer reports a missing count; JSON includes `missing_count` and `state: missing`. Fixed a
  post-table crash when rendering skips (`glyphs` tuple unpack) (#134).
- `--list-dependencies` presents a hierarchical tree (referenced then unreferenced; type →
  short-name / registry identity → branch or version / toolchain children) with rolled-up sizes,
  REMARK (`in use` / `N used` when N>1 / `missing`), and short names derived from git remotes, package
  paths, and Boost archive heuristics. Missing identity rows show the configured
  `remote_location()` (URL or registry/package/version) instead of the short name; missing SIZE and
  LAST USED are `-`, and missing GitLab versions repeat the `missing` remark. Referenced section
  leads with used / potentially-stale size rollups (`N total` / `N used` / `N unused`), emphasises
  referenced dependency names (muted brackets; muted identity SIZE/LAST USED), keeps section rows
  and unreferenced group/identity names in normal colour, partitions referenced from unreferenced
  with a rule, and places `missing` only on the absent leaf. Under `--develop`, shadowed stems use
  REMARK `develop` on the identity (info-coloured like `in use`) rather than `cached` on each
  branch, with a footer pointing at `--list-develop`. Verbose LOCATION for location trees uses
  `URL@branch` on leaves; GitLab puts the registry URL on the version row and the archive
  basename on the toolchain leaf. Unspecified
  location folders show as `@`. On-disk LOCATION is available via `--list-format=verbose`;
  `--list-format=json` includes a `tree` object plus enriched flat `entries` (#134).
- Documented which listing answers which question (`--list-dependencies` vs `--list-develop` vs
  combining `--develop`), with motivating examples on the Dependencies page, and added an
  integration scenario that plants realistic git develop copies for `--list-develop` (#134).

### Changed

- Archive the shipped toolchains-as-dependencies design plan under `design/archive/` (umbrella
  [#160](https://github.com/ja11sop/cuppa/issues/160)); update ROADMAP, toolchains docs, and code
  citations to the new path.
- The `release` workflow builds sdist and wheel, creates the GitHub Release from the CHANGELOG
  section, and publishes to PyPI via Trusted Publishing after approval on the `pypi` environment.
  Tag push and `workflow_dispatch` (existing tag) both drive it; see `release.txt`.
- Real `BuildWith` / default-dependency resolves stamp inventory `last_used` and `used_by`
  (sconstruct directory). `--list-dependencies` and remove / purge still do not (#145).
- Conan installs write `.cuppa_conan_meta.json` (fingerprint, name, `tool_variant`, settings)
  and backfill it on reuse so `--list-dependencies` can label Conan rows (#145).
- Location VCS trees use canonical `stem@<branch>` folders going forward (including the default
  branch). Existing unqualified stems are kept when they are the only copy; when both exist,
  resolve prefers the canonical folder and warns. `--list-dependencies` labels the unqualified
  row `@<default> (unqualified)` (#145).
- Dependencies documentation is split into a short hub plus location, packages, GitLab, Conan,
  built-ins / Boost / Qt / Quince, managing, and extending pages. `packages.adoc` is retitled
  toward publishing; consume material lives under Dependencies (#145).
- `--list-dependencies` upgrades missing or sampled inventory sizes to exact on encounter
  (with a subdued notice that the pass may take a while). `--exact-sizes` still forces a full
  remeasure of every tree. Archive-product remove verify hints drop the mandatory
  `--exact-sizes` flag (#134).
- Archive `--remove-dependencies` / `--purge-dependencies` reports nest products and
  `source assets` under an `[E]` extract row (`---` / `-✔-` / `✔✔✔`). Empty `bin.<abi>` husks
  with no toolset children stay on disk but are omitted from leftover rows.
- ROADMAP and the removal plan mark archive clean-by-variant done (#143) and Phase 4
  downloads/purge as next; Dependencies docs add a Boost `storage_clean` remove sample and
  document optional `storage_paths` / `storage_clean` on the Extending page (#134).
- `watch-pr` polls CI on a sparse schedule (2 minutes, then 8, then every 2 minutes) instead of
  every 30 seconds, and falls back to the sealed credential if the public API rate-limits. Pass
  `--interval` for a fixed delay, or `--auth` to start authenticated.
- `update-pr` patches an open pull request's title and/or body (and can add labels) through the
  sealed credential, so agents do not hand-roll `PATCH /pulls/{n}` response handling.
- Agent notes (`AGENTS.md`) spell out settling plan vocabulary before coding, updating plan
  progress with behaviour commits, encoding repeated chat corrections, and what to do when
  Actions shows no check runs during a forge outage.
- `cuppa/VERSION` carries a `.dev` suffix while a release is being assembled, so a build from a
  checkout between releases reports, for example, `cuppa: version 1.4.0.dev` rather than claiming
  to be the last release. Released versions are unchanged.
- Retrieved dependency trees and downloaded archives now default to `~/.cuppa/dependencies` and
  `~/.cuppa/downloads`, shared between projects. Previously dependencies went into a `_cuppa`
  folder inside each project, so the same library was retrieved again for every project that used
  it. Where a `_cuppa` folder beside your sconstruct, or a `~/_cuppa/_download` or `~/_cuppa/_cache`
  from an earlier cuppa, already exists and you have not named a root yourself, cuppa keeps using
  it and says so once, so upgrading does not trigger a re-fetch. Pass `--storage-root=_cuppa` to
  keep the previous project-local arrangement (#133).
- The environment keys are `storage_root`, `dependencies_root`, and `downloads_root`.
  `download_root` and `cache_root` remain as aliases of the resolved values, so a dependency
  plugin reading them keeps working (#133).

### Deprecated

- `--list-dependencies-scope` is deprecated in favour of `--list-scope` (same values; also
  applies to `--list-downloads`). Existing `list_dependencies_scope` conf entries still work.
- `--boost-patch-boost-test` is deprecated in favour of `--boost-patched`.
- `--download-root` and `--cache-root` are deprecated in favour of `--dependencies-root` and
  `--downloads-root`. They still choose the same roots, and cuppa names the replacement when one
  is used (#133).

### Fixed

- `git+file://` locations with a Windows drive letter and `@branch` (urlparse puts the path in
  `netloc`) now split versioning correctly, so `--clone-develop` can `ls-remote` a local origin
  on Windows (#138).
- Removal-report spacer rows use encoding-safe tree glyphs (ASCII `|` on legacy Windows
  consoles) instead of a hardcoded box-drawing pipe that raised `UnicodeEncodeError` under
  `cp1252` (#146).
- Boost archive-clean integration planting follows `Clang.name()` when
  `--clang-stdlib=libc++` is active (stage path `clangNNN-libc++`), so the
  `clang-libc++` CI cell matches remove selection (#134).
- Integration `run_cuppa` keeps the repository root on `PYTHONPATH` when tests pass
  `extra_env={"PYTHONPATH": …}` (e.g. pip-installed dependency plugins), so
  `python -m cuppa` does not fail with `No module named cuppa`.
- `--list-dependencies --list-scope=referenced` footer reports
  `N entries, X total, X referenced` instead of a useless `0B unreferenced`.
- `--list-dependencies` prints the `[D]` downloads-archive footer only under
  `--list-format=verbose`, matching where the mark appears in LOCATION.
- Conan consumer install cache fingerprints ``CONAN_HOME`` (or ``~/.conan2``) alongside
  the recipe and settings, and reinstalls when cached SConsDeps ``CPPPATH`` / ``LIBPATH``
  entries no longer exist (``BINPATH`` is ignored — Conan often lists a non-existent
  ``bin`` folder). Isolated ``CONAN_HOME`` (integration tests, CI) no longer reuses
  generator output that still points at a deleted Conan package folder.
- `--remove-dependencies` location integration tests plant OS-correct cache folder names
  (Windows MD5-shortened URL folders) so dry-run / remove resolve the same trees cuppa
  expects (#134).

- Referenced dependency-tree summaries no longer count ``missing`` leaves as
  "potentially stale" / unused. Absent expected trees get a ``missing dependencies`` /
  ``N missing`` summary row (error-coloured like other missing rows) (#134).
- `--list-dependencies` and the unknown-name remove hint print
  `Collating dependency tree...` before the walk so long inventories show progress on
  stdout (skipped for `--list-format=json`) (#134).
- `--remove-dependencies` accepts only names this project uses (`default_dependencies` ∪
  `declared_dependencies` from `dependencies=[…]`). Auto-scanned built-ins such as `boost` are no
  longer removable on a package-only sconstruct, which previously could plan deletion of a shared
  Boost extract under the dependencies root. Rejected names print a ruled in-use dependency tree
  for the current selection instead of a flat key list (#134).
- GitLab package cache keys now include the package `tool_variant` (toolchain / package variant /
  arch / ABI). A single `--toolchains=gcc,clang` run no longer reuses the first toolchain's package
  instance for the second, so `--list-dependencies` and `--remove-dependencies` resolve each
  matching extract (#134).
- Verbose `--list-dependencies` `[D]` footer no longer uses a Unicode em dash in the
  "corrupt archive" sentence. On Windows that character could not be encoded to the console
  code page after the first footer line, so the advice was missing from captured output while
  the listing still exited 0 (#134).
- Dependency listing examples in the Dependencies documentation match real table layout: full-width
  partition rules, right-aligned `SIZE`, stem-only connector rows, and current
  `--list-develop` columns. The “which listing” comparison table is AsciiDoc (`|===`), not
  Markdown (#134).
- GitLab package archive naming no longer calls Linux-only `platform.freedesktop_os_release()`
  unconditionally. On Windows and macOS it falls back to a stable OS label (`windows` / `macos`)
  so package construction — and therefore `--list-dependencies` registry LOCATION for GitLab
  packages — works outside Linux (#134).
- GitLab packages publish and prefer `.zip` on Windows (`.tar.gz` elsewhere). Download resolve
  also accepts the alternate extension so an existing `*_windows_*.tar.gz` still works until
  republished. Boost LOCATION reconstruction preserves the on-disk archive extension (`.zip` on
  Windows downloads) instead of always emitting `.tar.gz` (#134).
- `--list-dependencies` verbose LOCATION for unreferenced GitLab packages now shows the registry
  `registry/package/version` URL on each version row (matching referenced). The inventory stores
  `remote_location` when resolve knows it; sibling versions of the same package inherit that base
  with the version segment substituted when only one version was resolved. When every known GitLab
  URL shares one registry prefix, other packages on disk (e.g. never resolved by the current
  project) get `{registry}/{package}/{version}` as well (#134).
- `--list-dependencies` groups GitHub release archives under `github.com/<owner>/<repo>` with the
  tag as the version (like Boost under `boost`), and stores/shows the reconstructed download URL
  as LOCATION instead of only the encoded on-disk folder name (#134).
- Verbose `--list-dependencies` prefixes LOCATION with `[D]` when a regenerating archive exists
  under the downloads root (HTTP/Boost extracts and GitLab package tarballs). On GitLab trees the
  mark appears on toolchain archive leaves only, not on the registry URL version row. A footer
  explains the mark and that a corrupt download must be removed there - deleting only the
  dependency tree is not enough. Documented with examples on the Dependencies page and covered by
  the list-dependencies integration scenario (#134).

## [1.3.2] - 2026-07-31

### Changed

- Location retrieval failures name the option that disabled retrieval (`--offline` or `--clean`) instead of always reporting `OFFLINE` mode, so a missing download during `--clean` is no longer reported as an offline build.
- `--clean` no longer fails when a location dependency is missing from the download root. Cuppa reports it at info level and lets the clean finish, warning only when `_build/<location folder>/` holds artefacts built from that location's sources, which can no longer be described and so cannot be cleaned. `--offline` still fails as before.
- `--clean` skips `pkg-config` parsing for GitLab registry packages that are not present in the download root, reporting at info level instead of aborting the clean.

## [1.3.1] - 2026-07-31

### Fixed

- `--modules` no longer lowers the C++ dialect. The C++20 floor now consults the dialect the build would actually use — `--stdcpp` if given, otherwise the toolchain default via `abi` / `abi_flag` — so a compiler defaulting to `c++2c` keeps `c++2c`. Previously `--modules` without `--stdcpp` forced `-std=c++20` while the variant path still said `cxx2c`, which broke sources using post-C++20 library features.

- The modules dialect floor is applied by the compile that builds, declares, or imports a module instead of when each variant env is created. It no longer repeats its message once per sconscript, and no longer changes the dialect for sources that use no modules.

- Dialect ranks are ordinal: `c++98` / `c++03` no longer outrank `c++26`, so `--stdcpp=c++98 --modules` is raised to C++20 rather than silently passing the floor check.

- GCC modules builds no longer repeat `-fmodules -fmodule-mapper=…` on translation-unit compile lines. `interface_module_flags` / `consume_module_flags` now omit those flags when `modules_enable_flags` has already put them on the env, so MSVC's paired `-reference name=path` argv tokens are left alone.

## [1.3.0] - 2026-07-30

### Added

- Optional Conan 2 consumer via `cuppa.conan_deps` / `cuppa.conan_dependency`, using Conan's **SConsDeps** generator, settings fingerprint cache, runtime library path injection, and `env.BuildWith` integration (#29).
- Optional Conan 2 publisher via `cuppa.package_managers.conan.ConanPackagePublisher` with `env.PublishPackage` (`conan export-pkg` of Cuppa-built artefacts; upload with `--publish-package`) (#29).
- Conan publisher hardening: hand-written `conanfile=` override, `shared=` option (`-o shared=`), and generated-recipe `requires=` (#29).
- Conan publisher modules/BMI parity: stage `final/modules/` into Conan packages; `conan_deps` loads `module-map.json` via `load_packaged_modules` (#29).
- Conan integration tests (`test_conan`): generators_folder reuse, full install + build, shared-library `--test` runtime paths, pip plugin discovery, offline cache-miss failure, publish export-pkg → consumer round-trip, `conanfile=` override with transitive requires, and modules/BMI publish round-trip (skipped when Conan 2 / modules-capable toolchain unavailable).
- Example pip dependency plugin `examples/conan_fmt_plugin` registering Conan-backed `fmt` via `cuppa.dependency.plugins`.
- Example pip dependency plugin `examples/cuppa_fmt_plugin` registering `fmt` via subclassed `location_dependency` (build static lib from source).
- MSVC Conan settings mapping (`compiler.runtime` / `compiler.runtime_type`, toolset → Conan `compiler.version`).

### Changed

- Document Cuppa `cxx2c` → Conan `compiler.cppstd=26` dialect mapping and prefer `generators_folder` for CI pre-installs.
- Clarify `--propagate-env` / `--propagate-path` / `--merge-path` (shell environment for subprocesses) versus dependency-injected runtime library paths for `--test` / `--run`.
- Clang `toolchain.name()` (build tree segment) includes a non-default `--clang-stdlib=` tag (e.g. `clang21-libc++`); `package_name()` equals `name()`. Linux default `libstdc++` paths stay untagged. **Breaking for libc++ users:** clean `_build` or expect artefacts under `*-libc++` instead of the bare Clang name; compile still uses `binary()`/`clang++`, and `--toolchains=clang` is unchanged.

### Fixed

- Propagate SCons `env['ENV']` into `IncrementalSubProcess` children when `scons_env=` is passed so `--test` / `--run` honour Conan (and other) runtime library paths.
- Pin `examples/cuppa_fmt_plugin` to fmt 12.2.0 so Clang + libc++ builds (undeclared `malloc`/`free` in fmt 11.1.4; fmtlib/fmt#4477).
- `env.Toolchain(name)` resolves Clang ABI-tagged `name()` values (e.g. `clang-libc++`) as well as registry keys (`clang`), so looking up `env['toolchain'].name()` works under `--clang-stdlib=libc++`.
- Conan integration / `examples/conan_fmt_plugin`: pin fmt **12.1.0** (latest ConanCenter 12.x with Clang 21+ / libc++ fix; fmtlib/fmt#4477). Approach C warm-install passes host settings matching `CUPPA_TEST_*`.
- Conan consumer: pass `tools.build:compiler_executables` from the Cuppa toolchain so `--build=missing` uses `clang++`/`g++` matching host settings (avoids CMake picking the wrong driver from `PATH`).
- Conan publish integration: generated-recipe `requires=`, `shared=True` round-trip, and explicit `source_modules_dir=` modules staging.

## [1.2.4] - 2026-07-29

### Changed

- Document parallel-safe alternatives to multi-part shell Actions (`working_dir`, `cuppa.utility.command.run` with `cwd=`) and clarify `--use-shell` as an escape hatch (#14).
- Integration tests for the custom-command / `working_dir` documentation examples (`test_custom_commands`).
- `cuppa.utility.command.run` resolves relative executables against `working_dir` and returns subprocess status to SCons.
- Docs site Mermaid diagrams use `@sntke/antora-mermaid-extension` (client-side Mermaid.js) instead of `asciidoctor-kroki`, avoiding intermittent Kroki fetch failures at site-build time.

## [1.2.3] - 2026-07-29

### Changed

- Dual-barreled methods use explicit Depends names: `build_depends_on` and `test_depends_on` on `BuildTest`; `build_depends_on` and `benchmark_depends_on` on `BuildBenchmark`. Legacy `depends_on` / `data` remain as aliases and merge when both are set (#34).
- Single-barreled `Test` / `Benchmark` / `Run` prefer `depends_on` for run-side Depends; `data` remains a legacy alias (#34).
- Methods docs document `BuildTest`, `Test`, `BuildBenchmark`, `Benchmark`, and `Run` separately, with preferred parameters listed before deprecated aliases.

## [1.2.2] - 2026-07-29

### Fixed

- Avoid unused local typedef warnings in generated `version.cpp` when `CreateVersion` has no dependency entries (#25).

## [1.2.1] - 2026-07-29

### Fixed

- Fail configure with `StopError` when `--toolchains` matches no available toolchain instead of falling back to the platform default (#69).
- Honour project `default_variants` when only an action such as `--test` is active (#47).

## [1.2.0] - 2026-07-29

### Added

- Opt-in C++20 modules via `--modules` / `env.Modules()`, with `env.Module()`, `env.HeaderUnit()`, and `env.ImportModules()`.
- Modules compile path for named modules, interface and implementation partitions, implementation units, header units (including angle-bracket forms), and `import std` / `import std.compat` where the toolchain supports them.
- Toolchain modules support for GCC 14+, LLVM Clang 16+ (Apple Clang rejected), and MSVC toolset 14.2+ (`import std` on 14.3+ with STL `std.ixx`).
- BMI packaging under `final/modules/` with `module-map.json`, consumer `ImportModules`, and GitLab package `modules/` install support (toolchain-family BMIs only).
- Line-oriented module scanner with unit tests; capability matrix and Limits in Antora docs (`cxx-modules.adoc`).
- `ROADMAP.md` for large-feature status (modules today vs planned work).
- Antora diagram support via `asciidoctor-kroki` (Mermaid diagrams in methods, build layout, testing/coverage, and modules docs).
- NotifyProgress unit tests and documentation of when methods should (and should not) attach progress.
- Unit coverage for module scanner, toolchain gates, MSVC modules helpers, libc++ `std.cppm` discovery, Boost `b2` command construction, and release-only LTO flags.
- CI modules coverage on Linux (`gcc`, `clang`+libstdc++, `clang`+libc++), Windows (`vc`), and macOS (Homebrew LLVM + libc++ slice).

### Changed

- Version bump from 1.1.3 to 1.2.0.
- LTO is release-only (`--rel`) for both GCC and Clang; debug and coverage variants no longer enable LTO.
- Clang release builds gain LTO for parity with GCC (`-flto` / `-flto=auto` by version).
- `Filter` no longer calls `NotifyProgress` (selection-only helper; progress belongs to methods that emit actions).
- `GenerateBittenReport` runs only when the test variant action is active (aligned with HTML test reports).
- Documentation and comments prefer precise wording (for example “convenience method” instead of colloquial “sugar”).
- Expanded Antora docs for toolchains, methods, modules, build layout, and testing/coverage.

### Fixed

- Boost `b2` command construction builds argv as a list (avoids `shlex` quoting failures) and passes architecture / address-model where needed.
- MSVC modules: header units, `import std`, `-Fo` object path quoting, dialect mapping (`c++23` / `c++2b` → `-std:c++latest`), toolset version aliases, and Windows path handling for module references.
- `RemoveFlags` / `ReplaceFlags` treat MSVC `-std:` flags as a dialect family so `StdCpp` replacements work.
- macOS modules builds prefer Homebrew LLVM over Apple Clang (absolute drivers / PATH handling); `import std` discovers libc++ `std.cppm` on typical Linux and Homebrew layouts.
- Object naming disambiguates `.cpp` vs `.cppm` (and related suffixes); `--clean` removes module artefacts as expected.
- Clang release LTO: emit `-ffat-lto-objects`, prefer matching `llvm-ar` / `llvm-ranlib`, and use `-fuse-ld=lld` when available so static libraries (for example `libfmt.a`) do not lose symbols to a mismatched binutils `LLVMgold` plugin.

## [1.1.3] - 2026-07-28

Baseline release on `master` before the modules work landed.
Detailed notes for 1.1.x and earlier were not maintained in this file; start recording notable changes here from 1.2.0 onward.

[1.17.0]: https://github.com/ja11sop/cuppa/compare/v1.16.0...HEAD
[1.16.0]: https://github.com/ja11sop/cuppa/compare/v1.15.0...v1.16.0
[1.15.0]: https://github.com/ja11sop/cuppa/compare/v1.14.2...v1.15.0
[1.14.2]: https://github.com/ja11sop/cuppa/compare/v1.14.1...v1.14.2
[1.14.1]: https://github.com/ja11sop/cuppa/compare/v1.14.0...v1.14.1
[1.14.0]: https://github.com/ja11sop/cuppa/compare/v1.13.0...v1.14.0
[1.13.0]: https://github.com/ja11sop/cuppa/compare/v1.12.0...v1.13.0
[1.12.0]: https://github.com/ja11sop/cuppa/compare/v1.11.0...v1.12.0
[1.11.0]: https://github.com/ja11sop/cuppa/compare/v1.10.0...v1.11.0
[1.10.0]: https://github.com/ja11sop/cuppa/compare/v1.9.1...v1.10.0
[1.9.1]: https://github.com/ja11sop/cuppa/compare/v1.9.0...v1.9.1
[1.9.0]: https://github.com/ja11sop/cuppa/compare/v1.8.2...v1.9.0
[1.8.2]: https://github.com/ja11sop/cuppa/compare/v1.8.1...v1.8.2
[1.8.1]: https://github.com/ja11sop/cuppa/compare/v1.8.0...v1.8.1
[1.8.0]: https://github.com/ja11sop/cuppa/compare/v1.7.0...v1.8.0
[1.7.0]: https://github.com/ja11sop/cuppa/compare/v1.6.0...v1.7.0
[1.6.0]: https://github.com/ja11sop/cuppa/compare/v1.5.0...v1.6.0
[1.5.0]: https://github.com/ja11sop/cuppa/compare/v1.4.0...v1.5.0
[1.4.0]: https://github.com/ja11sop/cuppa/compare/v1.3.2...v1.4.0
[1.2.0]: https://github.com/ja11sop/cuppa/compare/v1.1.3...v1.2.0
[1.1.3]: https://github.com/ja11sop/cuppa/releases/tag/v1.1.3
