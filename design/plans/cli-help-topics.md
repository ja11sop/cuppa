# Note: topic / group / single-option help instead of a flat `--help` dump

- **Status:** done
- **Related:** ROADMAP `cli-help-topics`; `cuppa/core/help_topics.py`,
  `cuppa/core/options.py`, `cuppa/__main__.py`, `cuppa/configure.py`; Antora CLI hub
  [`cli-reference.adoc`](../../docs/modules/ROOT/pages/cli-reference.adoc) and children;
  console report patterns
  [`archive/console-report-patterns.md`](../archive/console-report-patterns.md)
- **Updated:** 2026-11-29
- **Impact:** `patch` (additive); bare `--help` TOC remains a settled non-goal for
  this ship (reopen only if soak shows need)

Unreleased on `feature/cli-help-topics`: additive `cuppa help` / `--help-topic=`
(macros, tip nest, Antora map, opt-in pager, fuzzy). Bare `--help` stays the
SCons dump plus discoverability trailer.

## Problem

`cuppa --help` (SCons `AddOption` → optparse/argparse help) prints **every** registered
flag in one long, barely structured list. Operators already think in groups — configure /
storage / develop / cascade / output / Boost / GitLab package / toolchains / methods —
and Antora already documents those groups on separate CLI pages. The terminal does not:

- Group or section the dump.
- Offer a short “table of contents” of help topics.
- Let you ask for one family (`configure`, `develop`, `boost`, …).
- Let you ask for one flag (`--offline`, `--storage-root`, …) without scrolling.
- Use Cuppa console chrome (judgement-tree / report surface) — it is stock SCons help.

The list grows with every dependency plugin and tip `cuppa.add_option`, so the problem
only gets worse.

## Goals

1. **Discoverable structure** — a default help path that shows topics / groups first (or
   a short summary + how to dig in), not hundreds of flags at once.
2. **Group help** — show all options for a named family (configure, develop, storage,
   boost, …) with readable chrome.
3. **Single-option help** — show one flag’s spelling(s), dest, help text, and related
   flags (aliases, global twins like `--save-conf` / `--save-global-conf`).
4. **Better chrome** — section headers, consistent columns or wrapped prose, colour that
   survives `--raw-output` / `NO_COLOR` the same way other console reports do; optional
   pager when stdout is a TTY and the body is long.
5. **Stay honest with Antora** — terminal topic names should map to CLI hub children
   where they exist; do not invent a second taxonomy without updating docs.

## Non-goals (v1 exploration)

- Replacing Antora CLI pages with terminal-only docs.
- Interactive TUI menus (unless a later spike proves they fit).
- Changing flag spellings or dest keys.
- Teaching tip `cuppa.add_option` authors a full man-page DSL on day one (start with
  Cuppa-owned registrations; tip flags can join once the registry exists).

## Inventory (today)

| Layer | How options appear | Notes |
|-------|--------------------|-------|
| `cuppa.core.options.add_option` | Cuppa-owned flags | Configure, base, output, … |
| `add_storage_options` / location / develop / cascade | Family modules | Natural group boundaries |
| Toolchain / dependency / method / profile `add_options` | Plugin factories | Often prefixed (`--boost-*`, package-scoped) |
| Tip `cuppa.add_option` / `add_tip_option` | Project-only | Nest argv drops tip-local; help still shows them on the tip |
| SCons built-ins | `-c`, `-j`, `-Q`, … | Curated subset already on Antora; decide whether topic help includes them |

There is **no** Cuppa-owned help formatter today — construct registers options, then SCons
owns `--help`.

## Design space (explore before settling)

### A. Invocation shapes

| Id | Shape | Pros | Cons |
|----|-------|------|------|
| `A-help-default-toc` | Bare `--help` prints a **topic index** (+ maybe “common flags”); full dump behind `--help=all` or `--help-all` | Fixes the first-screen problem | Behaviour change; scripts that scrape full `--help` break unless `all` is the compatibility path |
| `A-help-topic` | Keep full dump; add `--help-topic=configure` / `--help-topic=boost` | Additive; low risk | Full dump still the default |
| `A-help-equals` | `--help=configure` or `--help=--offline` (SCons/optparse value on help) | Familiar “help=thing” | Parsing / conflict with store_true help; SCons may not allow it cleanly |
| `A-subcommand` | `cuppa help`, `cuppa help configure`, `cuppa help --offline` via `__main__` before SCons | Clean UX; pager-friendly | Two entry paths (`cuppa --help` vs `cuppa help`); document both |
| `A-filter-prefix` | `--help --boost` or `--help boost*` | Cheap | Ambiguous vs real flags; poor for cross-cutting groups |

**Settled for v1 ship:** additive **`--help-topic=`** as the Cuppa-native shape
(flag style like `--info`), with optional **`cuppa help ...`** as a short
convenience entry. Both use console **report** chrome (`write_report_lines`,
info `[help]:` chip, tree glyphs) — not SCons stock help. Bare `--help` / `-h`
stay SCons’ full dump after `-D`. TOC-as-default (`A-help-default-toc`) is a
follow-on product call.

**Why not only `cuppa help`?** In Cuppa/SCons, a bare word looks like a **target**.
`--help-topic=` matches how operators already discover Cuppa features. Keep the
`help` argv form only as a short convenience entry, not the primary story.

**Report chrome (settled):** info badge (same family as offline mode banners);
`--flag` emphasised info; required `=` emphasised info; green success ink for
`DESTINATION_PATH` / choice names (not `RELATIVE_PATH` — relative is not
enforced). When a flag has both short and long forms, the flag line shows
`-s/--silent` (short first); do not add examples whose only job is to show the
short form. Wrap via shared `storage.append_tree_prose` (same plain-branch +
`as_subdued(branch)` pattern as `_judgement_tree_lines` / Options Error).

**Description patterns (settled):**
- Put the effective value on the flag line as muted `(current …)` with an info
  value when it is a fixed default.
- Keep `If not specified then <derived>…` only when the value tracks another
  setting (e.g. `<storage-root>/dependencies`).
- Purpose-first prose; fold US-spelling / deprecated aliases under the
  canonical option (muted; omitted from topic counts).
- Enum options: register `choices=` and render `--flag={a|b|c}` with muted
  braces/pipes + green names, then a nested overview / choice / related tree
  (not a free-form `=STYLE` metavar).
- Constraint leaves: muted `requires:` before prose; muted `refused with:`
  after prose (flags in the body keep normal help colour).
- Optional muted `example:` leaf after prose (example command in info ink).
- Prefer honest metavars (`CONFIGURATION_PATH`, `FLAG_LIST`) over dest-derived
  names (`USE_CONF`, `REMOVE_SETTINGS`). `--remove-settings` accepts CLI names
  (`terse-output`, `--terse-output`) as the primary form — same mental model as
  `--save-conf` — and file keys (`terse_output`) as the advanced form.

### B. Group / topic model

| Id | Model | Pros | Cons |
|----|-------|------|------|
| `B-module-map` | Explicit registry: topic id → list of dests / callables that registered them | Precise; matches code modules | Must maintain the map as options move |
| `B-prefix` | Infer from `--boost-*`, `--cascade-*`, … | Automatic | Cross-cutting flags (`--offline`, `--terse-output`) need a home; ugly prefixes |
| `B-tag-at-register` | `add_option(..., topics=('configure','storage'))` | Accurate; tip-friendly later | Touches every registration; migration churn |
| `B-antora-align` | Topic ids = CLI child page stems (`building`, `storage-and-configuration`, …) | Docs ↔ terminal | Some pages mix concerns; not 1:1 with modules |

**Settled:** `B-tag-at-register` is the durable model. The bootstrap used a central
`_TOPIC_DESTS` / `_OPTION_STRUCTURE` map in `help_topics.py` so chrome could land
first; that central encyclopaedia must **not** keep growing. Rich help lives
**beside the flag**; `help_topics.py` is registration, cross-check, and display
machinery only.

### Settled: co-located `help_spec` (scale path)

**Problem with the bootstrap:** polished flags now have two sources of truth —
SCons `help=` in the declaring module and parallel `_OPTION_STRUCTURE` /
`_CHOICE_HELP` / `_OPTION_RELATED` / `_CURRENT_VALUE` tables in `help_topics.py`.
Constraints are also mirrored again in `process_*_options`. That will not scale
to cascade / boost / packages, and it makes incremental adds painful.

**Ownership split**

| Layer | Owns |
|-------|------|
| Declaring module (`location_options`, `output_options`, …) | Flag spelling, dest, `topics=`, `help_spec` (prose, requires, refused, examples, related, choice blurbs, current/derived defaults) |
| `cuppa.core.options.add_option` | Pop Cuppa-only kwargs before `AddOption`; catalog record; **synthesize** flat SCons `help=` from `help_spec` when present |
| `cuppa.core.help_topics` | Topic index / blurbs / order; resolve membership from catalog tags (fallback `_TOPIC_DESTS` while migrating); render chrome; argv / `--help-topic=` |
| Dependency factories (later) | Auto-topic from dependency / manager name; optional override |

**`add_option` shape (Cuppa-only kwargs — never forwarded to SCons)**

```python
add_option(
        "--stage-develop",
        dest="stage-develop",
        action="store_true",
        topics=("develop",),          # multi-topic OK, e.g. ("storage", "develop")
        topic_order=20,               # optional stable order within each topic
        help_spec={
                "prose": "...",
                "requires": ("--develop",),
                "refused_with": (),
                "examples": ("--develop --stage-develop",),
                "related": (),          # nested see-also entries (flag / choices / blurb)
                "current": None,        # fixed → muted (current …) on the flag line
                "derived_default": None,  # full "If not specified…" clause when value tracks another setting
                # choice options also: "overview", "choice_help": ((name, tag|None, blurb), ...)
        },
)
```

- When `help_spec` is present, flat `help=` for `-h` is **derived** from it
  (prose + Requires / Refused with one-liners + derived-default clause). Do not
  maintain a second free-form paragraph.
- `topics=` is membership. `related=` is nested "see also" under a flag — not a
  substitute for multi-topic membership (`--list-format` belongs in both
  `storage` and `develop`).
- Shared refusal tuples (e.g. develop mutators ↔ `--skip-location-update` /
  `--offline`) live next to the flags that define them. Runtime
  `process_*_options` may keep its own checks for now; a later pass can drive
  both help and validation from one edge table — do not block the move on that.
- Tip `add_tip_option` uses the same kwargs; default topic later is `project`
  (empty `help_spec` → today's flat `help=` only).

**Migration**

1. Extend catalog + renderer to prefer `record["help_spec"]` / `topics` over
   central maps; keep `_TOPIC_DESTS` / `_OPTION_STRUCTURE` as fallback for
   unmigrated dests.
2. Migrate one family end-to-end (**develop** / `location_options` first).
3. Migrate output → configure → storage (multi-home `--list-format` here);
   delete empty central slices as they clear.
4. Dependency auto-topic; tip `project` topic.
5. Optional: unify runtime Options Error matrices with the same constraint data.

**Display order:** `topic_order` ascending among tagged flags; fallback dests
keep their `_TOPIC_DESTS` list order until that family opts in.

### Settled: `build` vs `common`, and curated `scons`

**Prefer topic id `build`**, aligned with Antora `cli/building.adoc` — variants
(`--dbg` / `--rel` / `--cov`), post-build actions (`--test` / `--run` /
`--benchmark` + force-*), `--scripts` / `--projects`, `--parallel`, and the
SCons execution flags operators use with them (`-c` / `--clean`, `-n`, …).

**Do not ship a separate overlapping `common` membership set.** The old draft
`common` was a high-frequency soup (`--offline`, `--develop`, output modes,
`--parallel`) that duplicates `build` / `develop` / `output`. Multi-home the
cross-cutting Cuppa flags instead (`--offline` in `build` + `develop`,
`--develop` stays primary in `develop` and may also appear in `build`). If a
“getting started” view is needed later, make it an index/TOC curated list — not
a second dest list that drifts from `build`.

**SCons built-ins** are not registered through `AddOption`. Keep a parallel
module (e.g. `cuppa/core/scons_help.py`) that **catalog-only** registers the
curated subset Cuppa documents (same `help_spec` / `topics=` shape via
`register_help_option`). Canonical topic: `scons`. Multi-home into Cuppa topics
where operators expect them:

| SCons flag | Also in |
|------------|---------|
| `-Q`, `-s` / `--silent` | `output` |
| `-c` / `--clean` | `build` (related to `--deep-clean` in `storage`) |
| `-n` / `--no-exec`, `-j` / `--jobs` | `build` (jobs related to `--parallel`) |
| `-D` / `-u` / `-U`, … | `scons` only until a dedicated “invocation” need appears |

Note: quiet silent is **`-s` / `--silent`** (Antora); not a distinct `-S`.

Candidate topics (refined):

| Topic id | Rough contents |
|----------|----------------|
| `build` | Day-to-day: variants, test/run/benchmark, scripts, parallel; multi-home SCons `-c`/`-n`/… |
| `scons` | Curated SCons subset (catalog-only); source of truth for those flags’ prose |
| `configure` | `--show-conf`, `--save-conf`, global twins, `--use-conf`, … |
| `storage` | roots, list/remove/purge/wipe, `--deep-clean` |
| `develop` | clone / update / list develop, location branch flags |
| `output` | Cuppa transcript flags + multi-home `-Q` / `-s` |
| `dependencies` | Generic dependency inventory / remove / purge patterns (non-Boost) |
| `boost` | `--boost-*` — first proof of dependency-scoped topic |
| `packages` | Package consume / publish / latest (name TBD vs `gitlab`) |
| `cascade` | `--cascade*`, publishers, amend |
| `toolchains` | `--toolchains`, archive / identity / stdlib / LTO / error-limit; primary home for `--stdcpp` |
| `cxx-modules` | `--cxx-modules` (+ deprecated `--modules`); multi-home dialect / Clang flags |
| `cxx-profiles` | `--cxx-profiles*` enable / enforce / report; multi-home dialect / Clang / error-limit |
| `reports` | `--reports-*` link style and host lists; Profiles report flags multi-home here |
| `core` | Cuppa family allowlist dump; index nests families under it |
| `plugins` | Named plugin topics dump (`boost`, auto-tagged deps/profiles); index nest |
| `project` | Tip-side union: `project-local` ∪ `project-dependencies` (sibling of `all`) |
| `project-local` | Tip `cuppa.add_option` flags; index child of `project` when any |
| `project-dependencies` | Tip-constructed location/package flags; nests named tip deps |
| `all` | `core` ∪ `plugins` (excludes tip-side); index root nest |

### Settled: `cxx-modules` and `cxx-profiles` (not one umbrella `cxx`)

Keep **two topics**, matching Antora deep pages and the flag prefixes. Do **not** ship a
combined `cxx` that also vacuums up every dialect / LTO / limit flag by default — that
recreates the rejected overlapping-`common` problem beside `toolchains`. Primary homes stay
with the declaring family (`toolchains` for `--stdcpp` / `--clang-stdlib`, etc.).

**Multi-home when relevant (same rule for both topics):** flags whose primary home is
elsewhere still take `topics=` membership in `cxx-modules` and/or `cxx-profiles` when
operators set them *for* that feature. Prefer membership over a related-only leaf in those
cases — same pattern as `-Q`/`-s` in `output` or `--list-format` across list topics.

Examples (not exhaustive; apply the same test as we wire each family):

| Flag (primary home) | Also in | Why |
|---------------------|---------|-----|
| `--stdcpp` (`toolchains`, `build`) | `cxx-modules`, `cxx-profiles` | Dialect floor / Profiles-capable builds |
| `--clang-stdlib` (`toolchains`) | `cxx-modules`, `cxx-profiles` when Clang-specific | Stdlib choice matters for modules/Profiles on Clang |
| Other Clang-only toggles (e.g. `--clang-disable-debug-for-auto`) | Only if that feature story needs them | Skip if incidental |
| `--cxx-error-limit*` | `cxx-profiles` (report path) | Unlimited / capped diagnostics for Profiles HTML/JSON |

Do **not** multi-home a toolchain flag into both cxx topics just because it exists — only
where the feature docs / runtime interaction make it part of that story. Related leaves
remain for weaker adjacency.

### C. Single-option lookup

| Id | Shape | Notes |
|----|-------|-------|
| `C-flag` | `cuppa help --offline` or `--help-topic=--offline` | Exact long opt; also accept dest `offline`? |
| `C-fuzzy` | Substring match with Options Error tree if ambiguous | Nice; needs careful ranking |
| `C-related` | Show global/project twins, deprecated aliases, Antora xref path | High value for configure/storage |

**Lean:** exact long-opt and dest first; fuzzy as follow-on. Always mention related twins.
**Settled (pager/fuzzy):** Paging is **opt-in** (`--pager` /
`CUPPA_HELP_PAGER`; `--no-pager` forces off). Default is a plain dump.
Unique substring / high-ratio near-miss resolves; else ranked `Did you mean`
tree (exit 2).

### D. Chrome / formatting

| Idea | Notes |
|------|-------|
| Topic index as judgement-style count + muted stem list | Matches conf-show / Options Error familiarity |
| Per-topic: section header, then flag lines with wrapped help | Columns if width allows; wrap with `storage.wrapped` |
| Colour: flag names emphasised/info; help prose plain; aliases subdued | Honour `NO_COLOR` / `--raw-output` |
| Pager: `less -FRX` when opted in on a TTY | Opt-in `--pager` / `CUPPA_HELP_PAGER`; `--no-pager` forces off |
| Do not route help through `logger.info` | Console report channel so `-Q` is irrelevant for help-only runs |

### E. Implementation constraints

- SCons owns early argv for `--help`; a Cuppa pre-parse in `cuppa/__main__.py` (like
  `--info`) may be required for `cuppa help` or to intercept before the flat dump.
- Registration order ≠ display order — the topic registry must sort stably.
- Nested cascade / tip-local flags: document whether nest `--help` shows tip flags (today
  tip registers on tip only).
- Tests: unit for registry membership and single-option render; integration for
  `cuppa help configure` exit 0 and presence of expected flags; no full golden dump.

## Recommended exploration order

1. Spike + bootstrap topics + co-located `help_spec`. **Done**
2. **`scons` catalog-only registry** + topic `build` + multi-home `-Q`/`-s` → `output`,
   `-c` → `build`. **Done**
3. Topic `dependencies` (inventory / remove / purge family). **Done**
4. Topic `boost` — prove dependency-scoped topic tagging. **Done**
5. Topic `packages` + `cascade`. **Done**
6. Topic `toolchains`. **Done**
7. Topics `cxx-modules` + `cxx-profiles` + `reports`; fold env/verbosity into
   `output`; LTO / error-limit into `toolchains`. **Done**
8. Topic `project` (tip flags + Extending docs for `help_spec`). **Done**
9. Topic `all` (non-tip dump incl. registered dependency modules). **Done**
10. Topic `core` (Cuppa surface; excludes Boost / Quince / tip). **Done**
11. Dependency auto-topic (location / package factories → named topics). **Done**
    for location + GitLab package option factories; tip packages still need
    SConstruct load to appear (same as `project`).
12. Nested `cuppa help` index + topic `plugins`. **Done**
13. Discoverability hooks: `--info` tip + SCons flat `-h` trailer. **Done**
14. Align Antora CLI hub with the same topic ids (cross-links both ways). **Done**
    — hub map on `cli-reference.adoc#cli-help-topic-map`; each `cli/*.adoc`
    child TIP points at matching `cuppa help` topics.
15. ~~Bare `--help` TOC product call~~ **Settled:** keep SCons flat dump +
    discoverability trailer; reopen only if soak shows need.
16. Pager (opt-in) + fuzzy resolve / `Did you mean`. **Done**
17. Optional shared runtime constraint table (follow-on; not required to close).

## Open questions

1. ~~Should bare `--help` change once topics feel complete, or stay SCons dump?~~
   **Settled:** stay SCons dump + `cuppa help` trailer / `--info` tip.
2. Topic id for GitLab package flags: `packages` vs `gitlab` vs split consume/publish?
3. ~~Tip flags: automatic `project` topic vs `all` only?~~ **Settled:** tip
   flags always include `project-local` (may multi-home). Macros: `core`,
   `plugins`, `project`, `project-local`, `project-dependencies`, `all`.
   Index nests `all` → `core` / `plugins`, then `project` →
   `project-local` / `project-dependencies` → named tip deps.
4. ~~When to unify `process_*_options` refusals with `help_spec` edges?~~
   **Deferred (optional follow-on):** a shared table that drives both runtime
   Options Error refusals and help `refused_with` / `requires` so they cannot
   drift. Help polish still lists constraints on `help_spec` today; runtime
   checks stay in `check_options` / `process_*`. Not required to close this
   plan.
5. ~~Does `--toolchains` multi-home into `build`?~~ **Settled:** yes, with `--stdcpp`.
6. ~~Dialect / Clang / limit multi-home into cxx topics?~~ **Settled:** yes where
   relevant for **both** `cxx-modules` and `cxx-profiles` (see table above).

## Progress

| Slice | Status |
|-------|--------|
| Problem / design space | Done |
| Spike intercept + bootstrap topics | **Done** |
| Product call on bare `--help` default | **Settled** — keep SCons dump + trailer |
| Co-located `help_spec` / `topics=` | **Done** for configure / storage / develop / output |
| Settled: `build` (not overlapping `common`); curated `scons` | **Settled** |
| Topic `scons` + `build` + SCons multi-home into output/build | **Done** — `scons_help.py` catalog-only; variants tagged `build`; `-Q`/`-s` in `output` |
| Short/long flag line as `-s/--silent` | **Done** |
| Topic `dependencies` | **Done** — `dependency_actions` help_spec; `--list-format` multi-homes here |
| Topic `boost` (dependency-topic proof) | **Done** — `Boost.add_options` topics=`boost`; early catalog registers Boost directly |
| Topic `packages` + `cascade` | **Done** — publish/stage/amend + GitLab lookup; cascade companions + publishers |
| Topic `toolchains` | **Done** — select/list/archive/identity/stdlib/stdcpp; `--toolchains`/`--stdcpp` also in `build` |
| Settled: `cxx-modules` + `cxx-profiles`; multi-home `--stdcpp` / Clang / limits where relevant into **both** | **Settled** |
| Topics `cxx-modules` + `cxx-profiles` + `reports`; env → `output`; LTO/limits → `toolchains` | **Done** |
| Topic `project` (auto-tag tip flags; Extending + CLI hub docs) | **Done** |
| `cuppa help project` loads SConstruct (`-D`) then exits in `construct.run` | **Done** |
| Topic `all` (excludes tip `project`; early catalog) | **Done** |
| Topic `core` (excludes Boost / Quince / tip; early catalog) | **Done** |
| Dependency auto-topic (location / package name → topic; index discovers) | **Done** — `build_with_location` + GitLab package factory `topics=(name,)` |
| Nested index + topic `plugins` (`all` → `core` / `plugins`, `project`) | **Done** |
| Bare `cuppa help` index loads SConstruct; omit `project` if no tip context | **Done** |
| Dig-in footer on index (`cuppa help {TOPIC\|FLAG}`) | **Done** |
| Discoverability: `--info` + SCons `-h` trailer → `cuppa help` | **Done** |
| Tip location/package topics nest under `project` (name = dep id) | **Done** |
| `project` → `project-local` / `project-dependencies` nest + union dump | **Done** |
| Antora topic id alignment | **Done** — hub `#cli-help-topic-map` + TIP on every `cli/*.adoc` child |
| Bare `--help` stays SCons + trailer | **Settled** — reopen only if soak shows need |
| Pager / fuzzy match | **Done** — pager opt-in (`--pager` / `CUPPA_HELP_PAGER`); unique resolve + `Did you mean` |
| Help polish: choice blurbs + parallel/jobs constraint wording | **Done** |
| Optional-value flag chrome `{=META}`; drop redundant bare-flag examples | **Done** |
| Shared runtime ↔ help_spec constraint table | Deferred optional follow-on |
