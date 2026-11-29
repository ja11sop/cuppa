# Note: internal / side actions outside the NotifyProgress default chain

- **Status:** proposal
- **Related:** ROADMAP `methods-internal-side-actions`;
  `cuppa/core/environment.py` `MethodWithProgress` / `env._Command`;
  `cuppa/progress.py` `NotifyProgress.add` (`Finished` **Depends** on registered
  targets); `cuppa/methods/run.py`; Antora
  [`methods/depends.adoc`](../../docs/modules/ROOT/pages/methods/depends.adoc)
  (`Depends` vs `Requires`); tip soak — database-container fixtures under
  `BuildTest` + `AlwaysBuild` `env.Run` (content `test_depends_on` + order-only
  `Requires` on the test runner)
- **Updated:** 2026-11-29
- **Impact:** `minor` (new env method + progress graph rule; tip fixture
  migration optional in the same or follow-on PR)

## Problem

Cuppa registers almost every builder result with `NotifyProgress`. Variant
`Finished` then **Depends** on those nodes so inventory / terse checkpoints
cannot finish before long `Run` / `Test` actions. That is correct for real
build and test work.

It is wrong for **fixture / setup** nodes that exist only so a later action
can run:

- container start / stop `Run`s,
- readiness waits (for example “wait until the DB accepts connections”),
- `AlwaysBuild` setup steps (for example inject connection env into
  `env['ENV']` or rewrite a properties file).

Under `--test`, those `env.Run` nodes join the progress DAG. Default /
`#SconstructEnd` → `Finished` therefore **always** builds them, even when
every test stamp is up to date. Tip symptom: container start/stop on every
`--test` invocation after a green tree.

A related but separate tip bug was `env.Depends(BuildTest_bundle, fixture)`
(or `test_depends_on=AlwaysBuild_fixture`), which **relinked** programs or
**always** re-ran tests. That is fixed in sconscripts by:

- `test_depends_on=` **content only** (SQL / scripts), and
- `Requires(test_runner, fixture)` for order-only start/wait/env.

That split is necessary and insufficient: while fixtures remain ordinary
`Run` / `Command` nodes, progress still pulls them in.

### Why not `progress=False` on `Run` / `Command`

`env.Run` is a first-class process action with terse `[ok] · run · …` shape,
heartbeat, and inventory visibility **on purpose**. Opting progress out of
`Run` (or `Command`) would mix two roles in one API and invite silent
fixtures that look like normal runs.

`Command` is already in the same bag: `EnvironmentMethods.add_progress_tracking`
wraps `Command` (and the other SCons builders) with `MethodWithProgress`,
which always calls `NotifyProgress.add`. The only escape hatch today is the
saved `env._Command` used **inside** `progress()` to avoid recursion — not a
product API for sconscripts or out-of-tree container helpers.

```text
  env.Run / env.Command / Program / …
        │
        ▼
  MethodWithProgress ──► NotifyProgress.add
                                │
                                ▼
                    Finished Depends(target)   # always visit under --test
                                │
                    Requires(test, fixture)    # order-only — never reached
                    if Finished already builds fixture
```

## Goals

1. A **deliberate** Cuppa method for nodes that are **only** pulled in by
   `Requires` / `Depends` / builder `depends_on` from a real action (test,
   run, package step) — not by the NotifyProgress default chain.
2. Keep `env.Run` / `env.Command` / wrapped SCons builders unchanged in
   progress semantics.
3. Enough inventory / failure visibility that a broken fixture is still
   diagnosable when a consumer actually executes it.
4. A clear tip migration path for docker / database fixtures (and any
   out-of-tree container helpers that today emit `env.Run` for start/stop).

## Non-goals

- Adding `progress=` / `notify=` kwargs to `Run` or `Command`.
- Teaching `Finished` to guess which `Run`s are fixtures (no heuristic
  “skip docker”).
- Changing `Depends` vs `Requires` semantics (already documented).
- Making `AlwaysBuild` itself “lazy” — AlwaysBuild remains “always dirty
  **when visited**”; visitation is what we change.
- Reworking process-exit emergency stop helpers (they stay a safety net when
  a start stamp exists without a stop).

## Settled direction (proposal)

| Id | Choice | Role |
|----|--------|------|
| **A** | New env method (name TBD — working names below) that builds via **unwrapped** `env._Command` (or an equivalent private builder) | Product API; no `MethodWithProgress` |
| **B** | **Do not** call `NotifyProgress.add` on those nodes | Not a `Finished` dependency; not a default-progress leaf |
| **C** | Consumers attach with **`Requires(real_action, side)`** for order-only, or `Depends` / `test_depends_on` only when content must invalidate the consumer | Same tip pattern already landing for SQL vs docker |
| **D** | Optional thin wrapper in out-of-tree container helpers later (start/stop emit side nodes) | Follow-on; Cuppa method first |

### Working names (pick in implementation)

| Name | Notes |
|------|-------|
| `env.SideCommand` / `env.SideAction` | Emphasises “beside” the main graph |
| `env.InternalCommand` | Emphasises not a product/default target |
| `env.Fixture` | Tip-oriented; may sound test-only |
| `env.Setup` | Vague vs Clean / stage |

Prefer a name that reads as **graph role**, not “hidden Run”. Document that
it is still a normal SCons command node — only the **Cuppa progress /
default-chain** membership differs.

### Behaviour sketch

```python
# Cuppa (illustrative)
side = env.SideCommand(
    target,           # stamp / outfile (may be AlwaysBuild)
    source,
    action,           # string, list, or callable — same family as Command
)
# No NotifyProgress.add
# Not registered as a terse default action leaf

# Tip
wait = env.SideCommand( ..., action=wait_until_ready, ... )
env.AlwaysBuild( update_env )   # still fine
test = env.BuildTest( ..., test_depends_on=dbscripts )
env.Requires( Flatten(test)[1], [container_start, wait, update_env] )
```

When all tests are up to date: SCons does not build the test runner → does
not visit `Requires` prerequisites → **no container**. When a test must run:
`Requires` pulls the side chain first; start/wait/env execute; stop can
`Depends`/`Requires` on start as today.

### Failure / visibility

| Concern | Proposal |
|---------|----------|
| Terse durable line when a side action runs | **Optional** later — first slice may stay quiet or use a single subdued log; do not pretend it is `env.Run` |
| Inventory / `--debug=explain` | Ordinary SCons nodes — explain still works |
| Progress bar action count | Side nodes **do not** inflate variant action tallies (not NotifyProgress-registered) |
| Failures | Propagate like any Command; consumer test fails if Requires prerequisite fails |

## Alternatives rejected (for this slice)

| Approach | Why not |
|----------|---------|
| `Run(..., progress=False)` | Mixes roles; `Run` exists for visible process actions |
| `Command(..., notify=False)` | Same; `Command` is already progress-wrapped by design |
| `Finished` uses `Requires` instead of `Depends` for all Runs | Regresses inventory ordering ([#215](https://github.com/ja11sop/cuppa/issues/215) class of bugs) |
| Heuristic skip of docker-shaped argv in progress | Fragile; wrong layer |
| Parse-time `Execute` for fixtures | Runs even when no test needs them; worse |

## Open questions

1. **Stop nodes** — should container **stop** also be a side action `Requires`’d from the test (or `Depends` on start only), so up-to-date tests never schedule stop? (Likely yes; process-exit helpers remain the crash path.)
2. **Naming** — `SideCommand` vs `InternalCommand` vs `Fixture`.
3. **Callable actions** — reuse `Run`’s callable + `command_args` helper surface, or stay closer to raw `Command` and let tips keep using `env.Run` for rich process UX when they *want* progress?
4. **First consumer** — Cuppa unit/integration only, then tip migration; or land method + one tip soak in the same PR.
5. **Terse** — zero durable lines in v1, or a distinct badge (not `run`) when a side action actually executes?

## Phases

| Slice | Work | Status |
|-------|------|--------|
| **P0** | This plan + ROADMAP / design index | **this commit** |
| **P1** | Implement method + unit tests (no NotifyProgress; Requires-only execution; AlwaysBuild + Requires does not dirty peers) | not started |
| **P2** | Antora: depends / test-run pages — side actions + tip fixture pattern | not started |
| **P3** | Optional: out-of-tree helpers / tip sconscripts migrate start/wait/env/stop onto the method | not started |
| **P4** | Optional: subdued terse/inventory when a side action fires | not started |

## References

- `cuppa/core/environment.py` — `MethodWithProgress`, `add_progress_tracking`, `env._Command`
- `cuppa/progress.py` — `NotifyProgress.add` (`Depends(finished, target)`)
- `docs/modules/ROOT/pages/methods/depends.adoc` — `Depends` vs `Requires`
- Tip pattern: content `test_depends_on` (SQL / scripts) + order-only
  `Requires(test_runner, fixture)` for container start/wait/env
