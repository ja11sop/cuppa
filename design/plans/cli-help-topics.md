# Note: topic / group / single-option help instead of a flat `--help` dump

- **Status:** in progress
- **Related:** ROADMAP `cli-help-topics`; `cuppa/core/help_topics.py`,
  `cuppa/core/options.py`, `cuppa/__main__.py`, `cuppa/configure.py`; Antora CLI hub
  [`cli-reference.adoc`](../../docs/modules/ROOT/pages/cli-reference.adoc) and children;
  console report patterns
  [`archive/console-report-patterns.md`](../archive/console-report-patterns.md)
- **Updated:** 2026-11-28
- **Impact:** `patch` while additive (`cuppa help` / `--help-topic=`); `minor` if bare
  `--help` becomes a TOC later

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
enforced). Wrap via shared `storage.append_tree_prose` (same plain-branch +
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

Candidate topics (draft — refine when implementing):

| Topic id | Rough contents |
|----------|----------------|
| `common` | High-frequency: `--offline`, `--develop`, `--parallel`, output modes, `--info` |
| `configure` | `--show-conf`, `--save-conf`, global twins, `--use-conf`, … |
| `storage` | roots, list/remove/purge/wipe, `--deep-clean` |
| `develop` | clone / update / list develop, location branch flags |
| `cascade` | `--cascade*`, publishers, amend |
| `output` | `--terse-output`, `-Q`, native, scons-output, heartbeat |
| `toolchains` | `--toolchains`, archive / identity / stdlib |
| `boost` | `--boost-*` |
| `packages` / `gitlab` | package consume / publish / latest |
| `profiles` | `--cxx-profiles*` |
| `scons` | Curated SCons subset Cuppa documents |
| `all` | Everything (compatibility dump) |

### C. Single-option lookup

| Id | Shape | Notes |
|----|-------|-------|
| `C-flag` | `cuppa help --offline` or `--help-topic=--offline` | Exact long opt; also accept dest `offline`? |
| `C-fuzzy` | Substring match with Options Error tree if ambiguous | Nice; needs careful ranking |
| `C-related` | Show global/project twins, deprecated aliases, Antora xref path | High value for configure/storage |

**Lean:** exact long-opt and dest first; fuzzy as follow-on. Always mention related twins.

### D. Chrome / formatting

| Idea | Notes |
|------|-------|
| Topic index as judgement-style count + muted stem list | Matches conf-show / Options Error familiarity |
| Per-topic: section header, then flag lines with wrapped help | Columns if width allows; wrap with `storage.wrapped` |
| Colour: flag names emphasised/info; help prose plain; aliases subdued | Honour `NO_COLOR` / `--raw-output` |
| Pager: `less -R` when TTY and line count > threshold | Opt-out `CUPPA_HELP_PAGER=0` or `--no-pager` |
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

1. Spike `__main__` / construct: can we intercept help without breaking SCons? **Done**
2. Bootstrap topic registry + chrome (central maps OK). **Done**
3. Decide bare `--help` TOC vs full dump default (product call; CHANGELOG carefully). **Deferred**
4. **Co-locate `help_spec` / `topics=`** — machinery in `options` + `help_topics`; migrate
   develop, then output / configure / storage. **In progress**
5. More topics (cascade, boost, packages) on the new registration path only.
6. Align Antora CLI hub with the same topic ids (cross-links both ways).
7. Optional pager + fuzzy match; optional shared runtime constraint table.

## Open questions

1. Should bare `--help` change once topics feel complete, or stay SCons dump?
2. Topic id for GitLab package flags: `packages` vs `gitlab` vs split consume/publish?
3. Tip flags: automatic `project` topic vs `all` only?
4. When to unify `process_*_options` refusals with `help_spec` edges?

## Progress

| Slice | Status |
|-------|--------|
| Problem / design space | Done |
| Spike intercept + bootstrap topics | **Done** — `configure`, `storage`, `output`; central maps; report chrome |
| Product call on bare `--help` default | Deferred — keep SCons dump |
| Topic `develop` (content) | **Done** — location policy + working-copy maintenance |
| Co-located `help_spec` / `topics=` architecture | **Settled** in this plan |
| Migrate develop → `help_spec` | **Done** — `location_options` owns topics + help_spec; central maps are fallback only |
| Migrate output → `help_spec` | **Done** — includes choice_help for `--quiet-heartbeat`; fixed hyphenated dests in topic |
| Migrate configure → `help_spec` | **Done** |
| Migrate storage → `help_spec` | **Done** — multi-home `--list-format` in `storage` + `develop`; central maps empty |
| More topics (cascade, boost, …) | Todo — on tag-at-register only |
| Antora topic id alignment | Partial — `cli-reference.adoc` + `dependencies-and-develop.adoc` |
| Pager / fuzzy match | Todo |
