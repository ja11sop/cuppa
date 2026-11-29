#          Copyright Jamie Allsop 2026-2026
# Distributed under the Boost Software License, Version 1.0.
#    (See accompanying file LICENSE_1_0.txt or copy at
#          http://www.boost.org/LICENSE_1_0.txt)

#-------------------------------------------------------------------------------
#   Structured CLI help topics (--help-topic= / cuppa help)
#-------------------------------------------------------------------------------

"""Additive topic / single-option help beside SCons' flat ``--help`` dump.

Bare ``cuppa --help`` / ``-h`` still go through SCons after the project loads.
``--help-topic=`` (Cuppa flag style) and optional ``cuppa help ...`` as a
short convenience entry are handled in ``cuppa.__main__`` without needing
``-D``. See ``design/plans/cli-help-topics.md``.
"""

from __future__ import annotations

import difflib
import os
import re
import shlex
import subprocess
import sys

from cuppa.colourise import (
        as_badge,
        as_colour,
        as_emphasised,
        as_info,
        as_notice,
        as_subdued,
        colouriser,
)
from cuppa.core import options as cuppa_options
from cuppa.output_processor import strip_ansi
from cuppa.utility import storage
from cuppa.utility.console_report import write_report_lines

# Meta flags for structured help (not topics / options). Pager is opt-in.
_PAGER_FLAG = "--pager"
_NO_PAGER_FLAG = "--no-pager"
_HELP_META_FLAGS = frozenset( ( _PAGER_FLAG, _NO_PAGER_FLAG ) )
_PAGER_OFF_VALUES = frozenset( ( "", "0", "off", "false", "never", "no" ) )
_PAGER_DEFAULT_CMD = frozenset( ( "1", "on", "true", "yes", "less" ) )
_FUZZY_MIN_TOKEN = 3
_FUZZY_SUGGESTION_LIMIT = 5
# Edit-distance only when substring finds nothing; keep high enough that
# short needles like ``conf`` do not pull in ``scons``.
_FUZZY_CUTOFF = 0.72


# Bootstrap topic → dest list (B-module-map). Extend as topics grow; later
# registrations can carry ``topics=`` tags without breaking this table.
# Alias dests may appear here for catalog completeness; display folds them
# under their canonical option and omits them from the topic count.
# Bootstrap dest lists — empty once families use ``topics=`` on add_option.
_TOPIC_DESTS = {}

_TOPIC_BLURBS = {
        "build": "Day-to-day variants, actions, scripts, parallel, and clean",
        "scons": "Curated SCons built-ins Cuppa documents (catalog-only)",
        "configure": "Project and global configure.conf / ~/.cuppaconfig flags",
        "storage": "Build / dependency roots and local storage maintenance",
        "develop": "Local develop working copies and location branch policy",
        "output": (
                "Transcript, colour, verbosity, env propagation, and runners"
        ),
        "dependencies": (
                "List, reclaim, and refresh dependency extracts and downloads"
        ),
        "boost": "Built-in Boost source / Boost.Build dependency flags",
        "packages": "Publish / stage packages and GitLab consume lookup",
        "cascade": "Cascade nest, publisher forest, and amend companions",
        "toolchains": "Toolchain selection, archives, identity, and dialects",
        "cxx-modules": "C++ modules enablement and related dialect flags",
        "cxx-profiles": "C++ Profiles enable, enforce, and report flags",
        "reports": "HTML report link style and remote provider hosts",
        "core": (
                "Cuppa methods, toolchains, packages, and actions "
                "(excludes plugins and tip project options)"
        ),
        "plugins": (
                "Named dependency / profile / method plugin topics "
                "(excludes tip project options)"
        ),
        "project": (
                "Tip-side flags: project-local cuppa.add_option and "
                "tip-constructed location / package dependencies"
        ),
        "project-local": (
                "Tip cuppa.add_option flags registered in this project"
        ),
        "project-dependencies": (
                "Tip-constructed location / package dependency flags"
        ),
        "all": (
                "Every non-tip catalog flag (core and plugins; excludes tip "
                "project options)"
        ),
}

# Cuppa family topics under macro ``core`` (index nest + ``core`` dump allowlist).
_CORE_FAMILY_ORDER = (
        "build",
        "scons",
        "configure",
        "storage",
        "develop",
        "output",
        "dependencies",
        "packages",
        "cascade",
        "toolchains",
        "cxx-modules",
        "cxx-profiles",
        "reports",
)
_CORE_FAMILY_TOPICS = frozenset( _CORE_FAMILY_ORDER )

# In-tree plugin examples that always appear under macro ``plugins``.
_PLUGIN_STATIC_TOPICS = ( "boost", )

# Addressable macros (flat known-topic list; index nests them).
_MACRO_TOPICS = (
        "core",
        "plugins",
        "project",
        "project-local",
        "project-dependencies",
        "all",
)
_PROJECT_LOAD_TOPICS = frozenset( (
        "project",
        "project-local",
        "project-dependencies",
) )

# Flat static membership for discovery (families + static plugins + macros).
_TOPIC_ORDER = _CORE_FAMILY_ORDER + _PLUGIN_STATIC_TOPICS + _MACRO_TOPICS

# Effective / usual value shown as ``(current …)`` on the flag line. Prefer this
# over an "If not specified" leaf when the value is a fixed default (not derived
# from another setting). Early-exit help has no project env, so these are the
# package defaults — the same numbers operators see before configure.conf.
# Fixed ``(current …)`` values — migrated flags use ``help_spec["current"]``.
_CURRENT_VALUE = {}

# Flat-help ``If not specified…`` extraction — migrated flags use
# ``help_spec["derived_default"]`` instead.
_DERIVED_DEFAULT_DESTS = frozenset()

# Related nested trees — migrated flags use ``help_spec["related"]``.
_OPTION_RELATED = {}

# Structured non-choice leaves: requires → prose → example(s) → refused with.
# Fallback only — migrated families use co-located ``help_spec``.
_OPTION_STRUCTURE = {}

# Structured choice help — migrated enums use ``help_spec`` ``choice_help``.
_CHOICE_HELP = {}

_ALIAS_HELP_RE = re.compile(
        r"^(?P<kind>Deprecated alias|US spelling alias|Alias) for (?P<flag>--[\w-]+)\.?$",
        re.IGNORECASE,
)

_DEFAULT_CLAUSE_RE = re.compile(
        r"If not specified\b.*?(?:is used|are used)\.?",
        re.IGNORECASE,
)

# Quoted external commands stay muted; Cuppa flags / placeholders take info ink.
_HELP_TOKEN_RE = re.compile(
        r"(?P<quoted>'[^']+'|\"[^\"]+\")"
        r"|\[(?P<bracket>[^\[\]]+)\]"
        r"|(?P<token>"
            r"<[^<>]+>(?:/[\w.-]+)*"
            r"|--[\w-]+\*"
            r"|--[\w-]+(?:=[\w.-]+)?"
            r"|(?<![\w-])-[a-zA-Z]\b"
            r"|~(?:/[\w.-]+)+"
            r"|\b_(?:build|artefacts|artifacts|cuppa)\b"
        r")"
)


def topic_ids() -> tuple[str, ...]:
    return effective_topic_order()


_catalog_loaded = False
# Set when structured help ran through the tip SConstruct (construct.run exit).
_tip_help_context = False


def ensure_cuppa_option_catalog() -> None:
    """Register Cuppa-owned options into the help catalog once per process.

    Uses real ``AddOption`` when SCons allows it (works outside a project).
    Configure flags register at import; base/storage/output via
    ``add_base_options``; variants / dependencies / methods / toolchains via
    module registration; curated SCons flags via catalog-only ``scons_help``.
    """
    global _catalog_loaded
    if _catalog_loaded and cuppa_options.option_catalog():
        return
    import cuppa.configure
    from cuppa.core import base_options
    from cuppa.core import scons_help
    import cuppa.modules.registration
    cuppa.configure.add_configure_options()
    base_options.add_base_options()
    # Same ``topics=`` path construct uses (``__all__`` walk; nested packages
    # under a family are not treated as option modules).
    cuppa.modules.registration.add_options( "variants" )
    cuppa.modules.registration.add_options( "dependencies" )
    cuppa.modules.registration.add_options( "methods" )
    cuppa.modules.registration.add_options( "toolchains" )
    # Construct registers the live callback; catalog-only here for early help.
    cuppa_options.register_help_option(
            "--toolchains",
            dest="toolchains",
            topics=( "toolchains", "build" ),
            topic_order=10,
            metavar="LIST",
            takes_value=True,
            help_spec={
                    "prose": (
                            "Toolchains to build against. A comma-separated "
                            "list with wildcards may be provided (for example "
                            "gcc*,clang37)."
                    ),
                    "examples": ( "--toolchains=gcc*,clang", ),
            },
            origin="construct",
    )
    scons_help.register_scons_help_options()
    _catalog_loaded = True


def reset_help_catalog_state() -> None:
    """Tests: clear catalog load latch, tip context, and option catalog."""
    global _catalog_loaded, _tip_help_context
    _catalog_loaded = False
    _tip_help_context = False
    cuppa_options.reset_option_catalog()
    # Method modules that latch add_options idempotency must reset too, or a
    # later ensure_cuppa_option_catalog() silently omits their flags.
    try:
        from cuppa.methods.cxx_error_limit import reset_error_limit_state_for_tests
        reset_error_limit_state_for_tests()
    except Exception:
        pass


def note_tip_help_context() -> None:
    """Record that tip ``cuppa.add_option`` registrations may be present.

    Called from ``construct.run`` before rendering help that fell through
    with ``-D``. The topic index only shows ``project`` in this context.
    """
    global _tip_help_context
    _tip_help_context = True


def tip_help_context_available() -> bool:
    return _tip_help_context


def sconstruct_reachable( start: str | None = None ) -> bool:
    """True when an SConstruct exists at or above ``start`` (default cwd)."""
    import os
    here = os.path.abspath( start or os.getcwd() )
    while True:
        for name in ( "SConstruct", "sconstruct", "Sconstruct" ):
            if os.path.isfile( os.path.join( here, name ) ):
                return True
        parent = os.path.dirname( here )
        if parent == here:
            return False
        here = parent


def _primary_flag( record: dict ) -> str:
    """Single canonical spelling (prefer long opt) for sorting / lookups."""
    flags = [ flag for flag in record.get( "flags" ) or () if flag.startswith( "--" ) ]
    if not flags:
        flags = list( record.get( "flags" ) or () )
    if flags:
        return flags[0]
    return "--" + str( record.get( "dest" ) )


def _display_flag_spellings( record: dict ) -> str:
    """Flag line spelling: ``-s/--silent`` when both exist, else one form."""
    flags = [ flag for flag in ( record.get( "flags" ) or () ) if isinstance( flag, str ) ]
    shorts = [
            flag for flag in flags
            if flag.startswith( "-" ) and not flag.startswith( "--" )
    ]
    longs = [ flag for flag in flags if flag.startswith( "--" ) ]
    if shorts and longs:
        return "{}/{}".format( shorts[0], longs[0] )
    if longs:
        return longs[0]
    if shorts:
        return shorts[0]
    return "--" + str( record.get( "dest" ) )


def _display_metavar( record: dict ) -> str | None:
    """Metavar for required values. Choice options use a union form instead."""
    if not record.get( "takes_value" ):
        return None
    if record.get( "choices" ):
        return None
    meta = record.get( "metavar" )
    if meta:
        return str( meta )
    dest = str( record.get( "dest" ) or "" )
    # Roots accept absolute or relative paths; we do not enforce relative-only,
    # so keep one metavar rather than inventing RELATIVE_PATH.
    if dest.endswith( "_root" ) or dest.endswith( "-root" ):
        return "DESTINATION_PATH"
    return dest.replace( "-", "_" ).upper()


def _as_success( text: str ) -> str:
    """Green success ink for metavars / choice names (same family as pass chips)."""
    return as_colour( "success", text )


def _styled_choice_union( choices ) -> str:
    """``{text|verbose|json}`` — muted braces/pipes, green choice names."""
    parts = [ as_subdued( "{" ) ]
    for index, choice in enumerate( choices ):
        if index:
            parts.append( as_subdued( "|" ) )
        parts.append( _as_success( str( choice ) ) )
    parts.append( as_subdued( "}" ) )
    return "".join( parts )


def _styled_current_suffix( value: str ) -> str:
    """`` (current _build)`` — muted chrome, info value."""
    return (
            as_subdued( " (current " )
            + as_info( value )
            + as_subdued( ")" )
    )


def _styled_flag( record: dict, *, muted: bool = False ) -> str:
    """``-s/--silent`` or ``--flag`` info/bold; ``=META`` or optional ``{=META}``.

    Required values use emphasised ``=`` + green metavar / choice union.
    Optional values (``nargs='?'``) wrap ``=META`` in muted braces:
    ``--parallel{=N}``.
    """
    flag = _display_flag_spellings( record )
    choices = record.get( "choices" )
    meta = _display_metavar( record )
    optional = bool( record.get( "value_optional" ) )
    if muted:
        if choices:
            return as_subdued(
                    "{}={{{}}}".format( flag, "|".join( str( c ) for c in choices ) )
            )
        if meta and optional:
            return as_subdued( "{}{{={}}}".format( flag, meta ) )
        if meta:
            return as_subdued( "{}={}".format( flag, meta ) )
        return as_subdued( flag )

    flag_part = as_emphasised( as_info( flag ) )
    if choices:
        # Required value: emphasise the equals like the flag.
        return flag_part + as_emphasised( as_info( "=" ) ) + _styled_choice_union( choices )
    if not meta:
        return flag_part
    equals_meta = as_emphasised( as_info( "=" ) ) + _as_success( meta )
    if optional:
        return flag_part + as_subdued( "{" ) + equals_meta + as_subdued( "}" )
    return flag_part + equals_meta


def _example_repeats_flag_only( example: str, record: dict ) -> bool:
    """True when an example is only a bare spelling of this option (no value/args)."""
    text = " ".join( str( example or "" ).split() )
    if not text:
        return True
    flags = {
            flag for flag in ( record.get( "flags" ) or () )
            if isinstance( flag, str )
    }
    flags.update(
            flag for flag in ( record.get( "alt_flags" ) or () )
            if isinstance( flag, str )
    )
    flags.update(
            flag for flag in ( record.get( "deprecated_flags" ) or () )
            if isinstance( flag, str )
    )
    return text in flags


def _alias_kind_and_target( record: dict ):
    """Return ``(kind, target_dest)`` when help declares an alias, else ``None``."""
    help_text = " ".join( str( record.get( "help" ) or "" ).split() )
    match = _ALIAS_HELP_RE.match( help_text )
    if not match:
        return None
    kind_word = match.group( "kind" ).lower()
    flag = match.group( "flag" )
    target = find_option_record( flag )
    if target is None:
        return None
    kind = "deprecated" if kind_word.startswith( "deprecated" ) else "alt"
    return ( kind, target[ "dest" ] )


def _records_for_topic( topic: str ) -> list[dict]:
    """Tagged ``topics=`` first (by ``topic_order``), then bootstrap dest list."""
    catalog = cuppa_options.option_catalog()

    def sort_key( record ):
        order = record.get( "topic_order" )
        return (
                order is None,
                order if order is not None else 0,
                _primary_flag( record ),
        )

    # Macro dumps (deduped by dest). Tip-side flags stay under ``project`` /
    # ``project-local`` / ``project-dependencies`` (excluded from ``all``).
    if topic == "all":
        records = [
                record for record in catalog.values()
                if not record.get( "tip_local" )
                and not record.get( "tip_dependency" )
        ]
        records.sort( key=sort_key )
        return records
    if topic == "core":
        records = [
                record for record in catalog.values()
                if _is_core_record( record )
        ]
        records.sort( key=sort_key )
        return records
    if topic == "plugins":
        records = [
                record for record in catalog.values()
                if _is_plugins_record( record )
        ]
        records.sort( key=sort_key )
        return records
    if topic == "project":
        records = [
                record for record in catalog.values()
                if record.get( "tip_local" ) or record.get( "tip_dependency" )
        ]
        records.sort( key=sort_key )
        return records
    if topic == "project-local":
        records = [
                record for record in catalog.values()
                if record.get( "tip_local" )
        ]
        records.sort( key=sort_key )
        return records
    if topic == "project-dependencies":
        records = [
                record for record in catalog.values()
                if record.get( "tip_dependency" )
        ]
        records.sort( key=sort_key )
        return records

    tagged = [
            record for record in catalog.values()
            if topic in ( record.get( "topics" ) or () )
    ]
    tagged.sort( key=sort_key )
    tagged_dests = { record[ "dest" ] for record in tagged }
    fallback = []
    for dest in _TOPIC_DESTS.get( topic ) or ():
        if dest in tagged_dests:
            continue
        record = catalog.get( dest )
        if record is not None:
            fallback.append( record )
    return tagged + fallback


def _is_core_record( record: dict ) -> bool:
    """Cuppa-owned surface for pseudo-topic ``core``.

    Includes tagged Cuppa families (methods, toolchains, packages, …) and
    curated SCons catalog entries. Excludes tip/project flags and plugin
    topics (``boost``, auto-tagged location/package names, …).
    """
    if record.get( "tip_local" ):
        return False
    topics = tuple( record.get( "topics" ) or () )
    return any( name in _CORE_FAMILY_TOPICS for name in topics )


def _discovered_named_topics( *, tip_dependency: bool ) -> tuple[str, ...]:
    """Dependency-named topics from the catalog (plugins or tip-constructed)."""
    catalog = cuppa_options.option_catalog()
    static = set( _TOPIC_ORDER )
    found = set()
    for record in catalog.values():
        if record.get( "tip_local" ):
            continue
        if bool( record.get( "tip_dependency" ) ) != tip_dependency:
            continue
        for name in record.get( "topics" ) or ():
            if name and name not in static:
                found.add( name )
    return tuple( sorted( found ) )


def _discovered_plugin_topics() -> tuple[str, ...]:
    """Bundled / early location-package topics (not tip-constructed)."""
    return _discovered_named_topics( tip_dependency=False )


def tip_dependency_topic_ids() -> tuple[str, ...]:
    """Tip-constructed location/package topic ids under ``project-dependencies``."""
    ensure_cuppa_option_catalog()
    return _discovered_named_topics( tip_dependency=True )


def plugin_topic_ids() -> tuple[str, ...]:
    """Ordered plugin topic ids: static in-tree examples, then discovered."""
    ensure_cuppa_option_catalog()
    return _PLUGIN_STATIC_TOPICS + _discovered_plugin_topics()


def _is_plugins_record( record: dict ) -> bool:
    """Flags owned by named plugin topics (union dump for ``plugins``)."""
    if record.get( "tip_local" ):
        return False
    if record.get( "tip_dependency" ):
        return False
    if _is_core_record( record ):
        return False
    plugin_names = set( plugin_topic_ids() )
    topics = tuple( record.get( "topics" ) or () )
    return any( name in plugin_names for name in topics )


def effective_topic_order() -> tuple[str, ...]:
    """Flat addressable topics: core families, plugins, tip deps, macros."""
    ensure_cuppa_option_catalog()
    return (
            _CORE_FAMILY_ORDER
            + plugin_topic_ids()
            + tip_dependency_topic_ids()
            + _MACRO_TOPICS
    )


def _dependency_kind_for_topic( topic: str ) -> str | None:
    catalog = cuppa_options.option_catalog()
    for record in catalog.values():
        if topic not in ( record.get( "topics" ) or () ):
            continue
        kind = record.get( "dependency_kind" )
        if kind:
            return str( kind )
    return None


def _topic_blurb( topic: str ) -> str:
    if topic in _TOPIC_BLURBS:
        return _TOPIC_BLURBS[ topic ]
    kind = _dependency_kind_for_topic( topic )
    if kind == "location":
        return "Location dependency flags"
    if kind == "gitlab-package":
        return "GitLab package dependency flags"
    if kind == "package":
        return "Package dependency flags"
    if topic in tip_dependency_topic_ids():
        return "Tip dependency flags"
    return "{} plugin flags".format( topic )


def _is_known_topic( topic: str ) -> bool:
    return topic in effective_topic_order()


def _primary_records_for_topic( topic: str ) -> list[dict]:
    return [
            record for record in _records_for_topic( topic )
            if _alias_kind_and_target( record ) is None
    ]


def _aliases_for( dest: str ) -> list[tuple[dict, str]]:
    catalog = cuppa_options.option_catalog()
    found = []
    for record in catalog.values():
        alias = _alias_kind_and_target( record )
        if alias and alias[1] == dest:
            found.append( ( record, alias[0] ) )
    kind_order = { "alt": 0, "deprecated": 1 }
    found.sort(
            key=lambda item: (
                    kind_order.get( item[1], 9 ),
                    _primary_flag( item[0] ),
            )
    )
    return found


def _related_dests( dest: str ) -> list[str]:
    if dest.endswith( "_global_conf" ):
        twin = dest[ : -len( "_global_conf" ) ] + "_conf"
    elif dest.endswith( "_conf" ) and not dest.endswith( "_global_conf" ):
        twin = dest[ : -len( "_conf" ) ] + "_global_conf"
    elif dest.endswith( "_global_settings" ):
        twin = dest[ : -len( "_global_settings" ) ] + "_settings"
    elif dest.endswith( "_settings" ) and not dest.endswith( "_global_settings" ):
        twin = dest[ : -len( "_settings" ) ] + "_global_settings"
    else:
        return []
    catalog = cuppa_options.option_catalog()
    return [ twin ] if twin in catalog and twin != dest else []


def find_option_record( token: str ) -> dict | None:
    """Resolve ``--offline``, ``-Q``, ``offline``, or a unique flag substring."""
    ensure_cuppa_option_catalog()
    catalog = cuppa_options.option_catalog()
    key = token.strip()
    if not key:
        return None
    if key.startswith( "-" ):
        for record in catalog.values():
            if key in ( record.get( "flags" ) or () ):
                return record
            if key in ( record.get( "deprecated_flags" ) or () ):
                return record
            if key in ( record.get( "alt_flags" ) or () ):
                return record
        if key.startswith( "--" ) and "=" in key:
            return find_option_record( key.split( "=", 1 )[0] )
        return None
    if key in catalog:
        return catalog[ key ]
    hyphen = key.replace( "_", "-" )
    if hyphen in catalog:
        return catalog[ hyphen ]
    underscore = key.replace( "-", "_" )
    if underscore in catalog:
        return catalog[ underscore ]
    # Dest-style lookup for SCons catalog keys (``scons_Q``) is uncommon; try
    # matching a unique long-opt bare name as before via flag scan.
    flag = "--" + key
    matches = [
            record for record in catalog.values()
            if flag in ( record.get( "flags" ) or () )
            or flag in ( record.get( "deprecated_flags" ) or () )
            or flag in ( record.get( "alt_flags" ) or () )
    ]
    if len( matches ) == 1:
        return matches[0]
    return None


def _help_title( headline: str ) -> str:
    """Info chip (same family as offline mode banners) + emphasised headline."""
    return "{}: {}".format( as_badge( "info", "help" ), as_emphasised( headline ) )


def _colour_help_prose( text: str ) -> str:
    """Colour Cuppa flags / placeholders; mute quoted external commands."""
    plain = strip_ansi( text if text is not None else "" )

    def replace( match ):
        quoted = match.group( "quoted" )
        if quoted is not None:
            return as_subdued( quoted )
        bracket = match.group( "bracket" )
        if bracket is not None:
            return "[" + as_info( bracket ) + "]"
        return as_info( match.group( "token" ) )

    return _HELP_TOKEN_RE.sub( replace, plain )


def _join_flag_list( flags ) -> str:
    return " or ".join( flags )


def _leaves_from_structure(
        spec: dict,
        record: dict | None = None,
) -> list[tuple[str, str]]:
    """``requires`` → ``prose`` → derived → ``example`` → ``refused with``.

    Example leaves that only repeat a bare spelling of this option are omitted
    (``example: --parallel`` under ``--parallel{=N}`` adds nothing; keep
    ``example: --parallel=4``).
    """
    leaves = []
    requires = spec.get( "requires" ) or ()
    if requires:
        leaves.append(
                ( "requires", "requires: " + _join_flag_list( requires ) )
        )
    prose = spec.get( "prose" )
    if prose:
        leaves.append( ( "prose", prose ) )
    derived = spec.get( "derived_default" )
    if derived:
        text = " ".join( str( derived ).split() ).strip()
        if text and not text.endswith( ( ".", "!", "?" ) ):
            text = text + "."
        if text:
            leaves.append( ( "default", text ) )
    for example in spec.get( "examples" ) or ():
        if record is not None and _example_repeats_flag_only( example, record ):
            continue
        leaves.append( ( "example", "example: " + example ) )
    refused = spec.get( "refused_with" ) or ()
    if refused:
        leaves.append(
                ( "refused", "refused with: " + _join_flag_list( refused ) )
        )
    return leaves


def _structure_for( record: dict ) -> dict | None:
    """Prefer co-located ``help_spec``; fall back to central bootstrap maps."""
    spec = record.get( "help_spec" )
    if spec:
        return spec
    return _OPTION_STRUCTURE.get( record.get( "dest" ) )


def _related_for( record: dict ):
    spec = record.get( "help_spec" ) or {}
    related = spec.get( "related" )
    if related:
        return related
    return _OPTION_RELATED.get( record.get( "dest" ) )


def _current_for( record: dict ) -> str | None:
    spec = record.get( "help_spec" ) or {}
    if "current" in spec and spec.get( "current" ) is not None:
        return str( spec[ "current" ] )
    value = _CURRENT_VALUE.get( record.get( "dest" ) )
    return str( value ) if value is not None else None


def _split_help_leaves( record: dict ) -> list[tuple[str, str]]:
    """Build ``(kind, text)`` leaves for a non-choice option."""
    dest = record.get( "dest" )
    structured = _structure_for( record )
    if structured:
        return _leaves_from_structure( structured, record=record )

    help_text = " ".join( str( record.get( "help" ) or "" ).split() )
    if not help_text:
        return []

    keep_derived = dest in _DERIVED_DEFAULT_DESTS
    defaults = []

    def pull( match ):
        defaults.append( match.group( 0 ).strip() )
        return " "

    if keep_derived:
        remainder = _DEFAULT_CLAUSE_RE.sub( pull, help_text )
    else:
        # Fixed defaults live on the flag line as ``(current …)``; drop the clause.
        remainder = _DEFAULT_CLAUSE_RE.sub( " ", help_text )
        defaults = []

    remainder = " ".join( remainder.split() ).strip()
    if remainder and not remainder.endswith( ( ".", "!", "?" ) ):
        remainder = remainder + "."

    leaves = []
    if remainder:
        leaves.append( ( "prose", remainder ) )
    for clause in defaults:
        leaves.append( ( "default", clause ) )
    return leaves


def _paint_labeled_constraint( text: str, label: str ) -> str:
    """Muted ``label:`` prefix; flags in the body use normal help colour."""
    plain = strip_ansi( text )
    prefix = label + ": "
    if plain.lower().startswith( label.lower() + ":" ):
        rest = plain.split( ":", 1 )[1].lstrip()
        return as_subdued( prefix ) + _colour_help_prose( rest )
    return _colour_help_prose( plain )


def _paint_requires_leaf( text: str ) -> str:
    return _paint_labeled_constraint( text, "requires" )


def _paint_refused_leaf( text: str ) -> str:
    return _paint_labeled_constraint( text, "refused with" )


def _paint_example_leaf( text: str ) -> str:
    """Muted ``example:`` label; example command in info ink for copy-paste."""
    plain = strip_ansi( text )
    if plain.lower().startswith( "example:" ):
        rest = plain.split( ":", 1 )[1].lstrip()
        return as_subdued( "example: " ) + as_info( rest )
    return as_info( plain )

def _as_muted_bold( text: str ) -> str:
    """Muted ink with bold — related headings and related flag names."""
    return as_emphasised( as_subdued( text ) )


def _paint_muted_with_bold_flags( text: str ) -> str:
    """Mute prose; Cuppa flags / placeholders inside stay muted/bold."""
    plain = strip_ansi( text if text is not None else "" )
    parts = []
    pos = 0
    for match in _HELP_TOKEN_RE.finditer( plain ):
        if match.start() > pos:
            parts.append( as_subdued( plain[ pos : match.start() ] ) )
        quoted = match.group( "quoted" )
        if quoted is not None:
            parts.append( as_subdued( quoted ) )
        elif match.group( "bracket" ) is not None:
            parts.append(
                    as_subdued( "[" )
                    + _as_muted_bold( match.group( "bracket" ) )
                    + as_subdued( "]" )
            )
        else:
            parts.append( _as_muted_bold( match.group( "token" ) ) )
        pos = match.end()
    if pos < len( plain ):
        parts.append( as_subdued( plain[ pos: ] ) )
    return "".join( parts ) if parts else as_subdued( plain )


def _styled_related_flag( flag: str, choices=None ) -> str:
    """Related flag head: muted/bold name; muted ``=`` and choice union."""
    head = _as_muted_bold( flag )
    if not choices:
        return head
    parts = [ as_subdued( "{" ) ]
    for index, choice in enumerate( choices ):
        if index:
            parts.append( as_subdued( "|" ) )
        parts.append( as_subdued( str( choice ) ) )
    parts.append( as_subdued( "}" ) )
    return head + as_subdued( "=" ) + "".join( parts )


def _append_related_tree(
        lines: list[str],
        related,
        first: str,
        carried: str,
        width: int,
) -> None:
    """``related:`` heading with nested related-flag children."""
    tee, elbow, pipe, gap = storage.glyphs()
    stub = pipe.rstrip()
    # Heading stays muted-only; related flag names keep muted/bold.
    lines.append( as_subdued( first ) + as_subdued( "related:" ) )

    # Accept a legacy prose string or a sequence of related-flag dicts.
    if isinstance( related, str ):
        storage.append_tree_prose(
                lines,
                related,
                carried + "  ",
                carried + "  ",
                _paint_muted_with_bold_flags,
                width=width,
        )
        return

    items = list( related or () )
    if not items:
        return

    lines.append( as_subdued( carried + stub ) )
    total = len( items )
    for index, item in enumerate( items ):
        last = index == total - 1
        child_first = carried + ( elbow if last else tee )
        child_carried = carried + ( gap if last else pipe )
        flag = item.get( "flag" ) or ""
        lines.append(
                as_subdued( child_first )
                + _styled_related_flag( flag, item.get( "choices" ) )
        )
        blurb = item.get( "blurb" )
        if blurb:
            storage.append_tree_prose(
                    lines,
                    blurb,
                    child_carried + "  ",
                    child_carried + "  ",
                    _paint_muted_with_bold_flags,
                    width=width,
            )
        if not last:
            lines.append( as_subdued( carried + stub ) )


def _paint_overview_leaf( text: str ) -> str:
    """``overview`` label stays plain; body gets normal help token colour."""
    plain = strip_ansi( text )
    if plain.lower().startswith( "overview:" ):
        rest = plain.split( ":", 1 )[1].lstrip()
        return "overview: " + _colour_help_prose( rest )
    return _colour_help_prose( plain )


def _choice_spec_for( record: dict ) -> dict:
    """Prefer co-located ``help_spec``; fall back to central ``_CHOICE_HELP``."""
    help_spec = record.get( "help_spec" ) or {}
    if (
            help_spec.get( "overview" )
            or help_spec.get( "choice_help" )
            or help_spec.get( "related" )
    ):
        return {
                "overview": help_spec.get( "overview" ),
                "choices": help_spec.get( "choice_help" ),
                "related": help_spec.get( "related" ),
        }
    return _CHOICE_HELP.get( record.get( "dest" ) ) or {}


def _format_choice_block( record: dict, first: str, carried: str, width: int ) -> list[str]:
    """Nested overview / choices / related tree for enum options."""
    tee, elbow, pipe, gap = storage.glyphs()
    stub = pipe.rstrip()
    spec = _choice_spec_for( record )
    choices = record.get( "choices" ) or ()
    default = record.get( "default" )
    if isinstance( default, ( list, tuple ) ):
        default = default[0] if default else None

    lines = [ as_subdued( first ) + _styled_flag( record ) ]
    nest = carried + "  "
    lines.append( as_subdued( nest + stub ) )

    entries = []
    overview = spec.get( "overview" )
    if overview:
        entries.append( ( "overview", overview ) )
    choice_rows = spec.get( "choices" )
    if choice_rows:
        for name, mark, blurb in choice_rows:
            entries.append( ( "choice", name, mark, blurb ) )
    else:
        for name in choices:
            mark = "default" if name == default else None
            entries.append( ( "choice", name, mark, None ) )
    for alias_rec, kind in _aliases_for( record[ "dest" ] ):
        if kind == "deprecated":
            entries.append(
                    (
                            "deprecated",
                            "Deprecated alias {}".format(
                                    _primary_flag( alias_rec )
                            ),
                    )
            )
    for flag in record.get( "deprecated_flags" ) or ():
        entries.append(
                ( "deprecated", "Deprecated alias {}".format( flag ) )
        )
    related = spec.get( "related" )
    if related:
        entries.append( ( "related", related ) )

    total = len( entries )
    for index, entry in enumerate( entries ):
        last = index == total - 1
        child_first = nest + ( elbow if last else tee )
        child_carried = nest + ( gap if last else pipe )
        kind = entry[0]
        if kind == "overview":
            storage.append_tree_prose(
                    lines,
                    "overview: " + entry[1],
                    child_first,
                    child_carried,
                    _paint_overview_leaf,
                    width=width,
            )
        elif kind == "choice":
            _kind, name, mark, blurb = entry
            name_part = _as_success( name )
            if mark:
                name_part = name_part + as_subdued( " ({})".format( mark ) )
            lines.append( as_subdued( child_first ) + name_part )
            if blurb:
                storage.append_tree_prose(
                        lines,
                        blurb,
                        child_carried + "  ",
                        child_carried + "  ",
                        _colour_help_prose,
                        width=width,
                )
        elif kind == "deprecated":
            storage.append_tree_prose(
                    lines,
                    entry[1],
                    child_first,
                    child_carried,
                    as_subdued,
                    width=width,
            )
        else:
            _append_related_tree(
                    lines, entry[1], child_first, child_carried, width
            )
        if not last:
            lines.append( as_subdued( nest + stub ) )
    return lines


def _format_option_block( record: dict, first: str, carried: str, width: int ) -> list[str]:
    """One option: flag head, alt spellings, nested description (or choice tree)."""
    tee, elbow, pipe, gap = storage.glyphs()
    stub = pipe.rstrip()

    help_spec = record.get( "help_spec" ) or {}
    if (
            record.get( "choices" )
            or record[ "dest" ] in _CHOICE_HELP
            or help_spec.get( "choice_help" )
            or help_spec.get( "overview" )
    ):
        return _format_choice_block( record, first, carried, width )

    head = as_subdued( first ) + _styled_flag( record )
    current = _current_for( record )
    if current:
        head = head + _styled_current_suffix( current )
    lines = [ head ]

    aliases = _aliases_for( record[ "dest" ] )
    alt_aliases = [ ( rec, kind ) for rec, kind in aliases if kind == "alt" ]
    deprecated_aliases = [ ( rec, kind ) for rec, kind in aliases if kind == "deprecated" ]

    for alias_rec, _kind in alt_aliases:
        remark = as_subdued( " (alt spelling)" )
        lines.append(
                as_subdued( carried ) + _styled_flag( alias_rec, muted=True ) + remark
        )
    for flag in record.get( "alt_flags" ) or ():
        lines.append(
                as_subdued( carried )
                + as_subdued( flag )
                + as_subdued( " (alt spelling)" )
        )

    leaves = _split_help_leaves( record )
    for alias_rec, _kind in deprecated_aliases:
        leaves.append(
                (
                        "deprecated",
                        "Deprecated alias {}".format( _primary_flag( alias_rec ) ),
                )
        )
    for flag in record.get( "deprecated_flags" ) or ():
        leaves.append(
                ( "deprecated", "Deprecated alias {}".format( flag ) )
        )
    related = _related_for( record )

    if not leaves and not related:
        return lines

    nest = carried + "  "
    lines.append( as_subdued( nest + stub ) )

    parts = [ ( "leaf", kind, text ) for kind, text in leaves ]
    if related:
        parts.append( ( "related", None, related ) )

    total = len( parts )
    for index, ( part_kind, leaf_kind, payload ) in enumerate( parts ):
        last = index == total - 1
        child_first = nest + ( elbow if last else tee )
        child_carried = nest + ( gap if last else pipe )
        if part_kind == "related":
            _append_related_tree(
                    lines, payload, child_first, child_carried, width
            )
        else:
            if leaf_kind == "deprecated":
                paint = as_subdued
            elif leaf_kind == "requires":
                paint = _paint_requires_leaf
            elif leaf_kind == "refused":
                paint = _paint_refused_leaf
            elif leaf_kind == "example":
                paint = _paint_example_leaf
            else:
                paint = _colour_help_prose
            storage.append_tree_prose(
                    lines, payload, child_first, child_carried, paint, width=width
            )
        if not last:
            lines.append( as_subdued( nest + stub ) )
    return lines


def _index_topic_head( topic: str, count: int ) -> str:
    return "{} {}{}".format(
            as_emphasised( as_info( topic ) ),
            as_subdued( "(" ),
            as_emphasised( str( count ) ),
    ) + as_subdued( ")" )


def _append_index_topic(
        lines: list[str],
        topic: str,
        first: str,
        carried: str,
        width: int,
        children: list | None = None,
) -> None:
    """One index entry: head + muted blurb, optional nested children.

    Blurbs stay prose under the head (not a sibling tree node). Every index
    count is primary flag count (macros and leaves alike).
    """
    tee, elbow, pipe, gap = storage.glyphs()
    stub = pipe.rstrip()
    count = len( _primary_records_for_topic( topic ) )
    lines.append( as_subdued( first ) + _index_topic_head( topic, count ) )
    blurb = _topic_blurb( topic )
    if blurb:
        storage.append_tree_prose(
                lines,
                blurb,
                carried + "  ",
                carried + "  ",
                as_subdued,
                width=width,
        )
    if not children:
        return
    lines.append( as_subdued( carried + stub ) )
    total = len( children )
    for index, child in enumerate( children ):
        last = index == total - 1
        child_first = carried + ( elbow if last else tee )
        child_carried = carried + ( gap if last else pipe )
        if isinstance( child, tuple ):
            child_topic, grandchildren = child
            _append_index_topic(
                    lines,
                    child_topic,
                    child_first,
                    child_carried,
                    width,
                    children=grandchildren,
            )
        else:
            _append_index_topic(
                    lines, child, child_first, child_carried, width
            )
        if not last:
            # Sibling separator at this nest level (parent carried), not the
            # child's deeper column.
            lines.append( as_subdued( carried + stub ) )


def _index_displayed_topic_count(
        include_project: bool,
        include_project_local: bool,
        tip_dep_topics: tuple[str, ...],
) -> int:
    """Macros + core families + plugin topics (+ project nest nodes)."""
    count = (
            len( _CORE_FAMILY_ORDER )
            + len( plugin_topic_ids() )
            + 3  # all, core, plugins
    )
    if include_project:
        count += 1  # project
        if include_project_local:
            count += 1  # project-local
        if tip_dep_topics:
            count += 1 + len( tip_dep_topics )  # project-dependencies + leaves
    return count


def format_topic_index_lines( width: int = 78 ) -> list[str]:
    """Nested topic index: ``all`` → ``core`` / ``plugins``, then ``project``.

    ``project`` appears only after tip SConstruct load. Under it:
    ``project-local`` (tip ``cuppa.add_option``) when any tip-local flags
    exist, and ``project-dependencies`` nesting tip-constructed location /
    package topics when any tip deps exist. Early catalog / outside a
    project omits the ``project`` node.
    """
    ensure_cuppa_option_catalog()
    tee, elbow, pipe, gap = storage.glyphs()
    stub = pipe.rstrip()
    plugin_ids = plugin_topic_ids()
    tip_dep_ids = tip_dependency_topic_ids()
    core_children = list( _CORE_FAMILY_ORDER )
    plugin_children = list( plugin_ids )
    all_children = [
            ( "core", core_children ),
            ( "plugins", plugin_children ),
    ]
    include_project = tip_help_context_available()
    include_project_local = False
    root_children = [ ( "all", all_children ) ]
    if include_project:
        project_children = []
        include_project_local = bool(
                _primary_records_for_topic( "project-local" )
        )
        if include_project_local:
            project_children.append( "project-local" )
        if tip_dep_ids:
            project_children.append(
                    ( "project-dependencies", list( tip_dep_ids ) )
            )
        root_children.append( ( "project", project_children ) )
    lines = [
            "",
            _help_title(
                    "{} topics".format(
                            as_emphasised(
                                    str(
                                            _index_displayed_topic_count(
                                                    include_project,
                                                    include_project_local,
                                                    tip_dep_ids,
                                            )
                                    )
                            )
                    )
            ),
            as_subdued( stub ),
    ]
    total = len( root_children )
    for index, child in enumerate( root_children ):
        last = index == total - 1
        first = elbow if last else tee
        carried = gap if last else pipe
        if isinstance( child, tuple ):
            topic, grandchildren = child
            _append_index_topic(
                    lines,
                    topic,
                    first,
                    carried,
                    width,
                    children=grandchildren,
            )
        else:
            _append_index_topic( lines, child, first, carried, width )
        if not last:
            lines.append( as_subdued( stub ) )
    lines.extend( _index_usage_footer_lines() )
    return lines


def _styled_help_invocation( form: str ) -> str:
    """Colour a dig-in invocation: plain ``cuppa``, info-bold verb/flag, green union."""
    union = _styled_choice_union( ( "TOPIC", "FLAG" ) )
    if form == "help":
        return (
                "cuppa "
                + as_emphasised( as_info( "help" ) )
                + " "
                + union
        )
    return (
            "cuppa "
            + as_emphasised( as_info( "--help-topic" ) )
            + as_emphasised( as_info( "=" ) )
            + union
    )


def _index_usage_footer_lines() -> list[str]:
    """How to dig into a topic or flag after the index tree."""
    tee, elbow, pipe, gap = storage.glyphs()
    stub = pipe.rstrip()
    entries = [
            ( "invoke", _styled_help_invocation( "help" ) ),
            ( "invoke", _styled_help_invocation( "flag" ) ),
            ( "example", "example: cuppa help output" ),
            ( "example", "example: cuppa help --terse-output" ),
            ( "example", "example: cuppa --help-topic=--terse-output" ),
    ]
    lines = [
            "",
            as_subdued(
                    "To view flag help for a given topic or specific flag use:"
            ),
            as_subdued( stub ),
    ]
    total = len( entries )
    for index, ( kind, payload ) in enumerate( entries ):
        last = index == total - 1
        first = elbow if last else tee
        if kind == "example":
            lines.append( as_subdued( first ) + _paint_example_leaf( payload ) )
        else:
            lines.append( as_subdued( first ) + payload )
        if not last:
            lines.append( as_subdued( stub ) )
    lines.extend( [
            "",
            as_subdued(
                    "Bare --help / -h after -D is still SCons' flat dump."
            ),
            "",
    ] )
    return lines


def help_pager_enabled( argv=None ) -> bool:
    """True when paging is opted in via ``--pager`` or ``CUPPA_HELP_PAGER``.

    Default is off (print straight to the console). ``--no-pager`` forces off
    even when the env var would enable paging.
    """
    for arg in argv or ():
        if arg == _NO_PAGER_FLAG:
            return False
    argv_wants = any( arg == _PAGER_FLAG for arg in ( argv or () ) )
    env = str( os.environ.get( "CUPPA_HELP_PAGER", "" ) ).strip().lower()
    env_wants = env not in _PAGER_OFF_VALUES
    return bool( argv_wants or env_wants )


def _pager_command() -> list[str]:
    """Default ``less -FRX`` (quit if one screen; keep ANSI). Honour custom env."""
    raw = str( os.environ.get( "CUPPA_HELP_PAGER", "" ) ).strip()
    if raw.lower() in _PAGER_OFF_VALUES or raw.lower() in _PAGER_DEFAULT_CMD:
        # ``--pager`` with empty/off env, or env set to ``1`` / ``less``.
        return [ "less", "-FRX" ]
    return shlex.split( raw )


def _stdout_is_tty( out=None ) -> bool:
    stream = sys.stdout if out is None else out
    try:
        return bool( stream.isatty() )
    except Exception:
        return False


def write_help_report_lines( lines, out=None, argv=None ) -> None:
    """Write help lines; page only when explicitly opted in on a TTY.

    Opt in with ``--pager`` or ``CUPPA_HELP_PAGER`` (``1`` / ``less`` / a
    custom command). Default is a plain console dump. Skip when ``out`` is a
    capture stream, stdout is not a TTY, or the pager binary is unavailable.
    """
    if out is not None and out is not sys.stdout:
        write_report_lines( lines, out=out )
        return
    if not help_pager_enabled( argv ) or not _stdout_is_tty( out ):
        write_report_lines( lines, out=out )
        return
    text = "".join( line + "\n" for line in lines )
    command = _pager_command()
    try:
        process = subprocess.Popen( command, stdin=subprocess.PIPE )
    except OSError:
        write_report_lines( lines, out=out )
        return
    try:
        process.communicate( text.encode( "utf-8", errors="replace" ) )
    except Exception:
        write_report_lines( lines, out=out )
        return
    if process.returncode not in ( 0, None ):
        # Pager quit with an error — fall back only when nothing useful ran.
        if process.returncode < 0:
            write_report_lines( lines, out=out )


def _help_flag_spellings() -> tuple[str, ...]:
    """Primary + deprecated + alt long/short spellings for fuzzy match."""
    ensure_cuppa_option_catalog()
    seen = []
    for record in cuppa_options.option_catalog().values():
        for bucket in ( "flags", "deprecated_flags", "alt_flags" ):
            for flag in record.get( bucket ) or ():
                if flag and flag not in seen:
                    seen.append( flag )
    return tuple( seen )


def _normalise_fuzzy_token( token: str ) -> str:
    text = str( token or "" ).strip()
    if text.startswith( "--" ):
        text = text[2:]
    elif text.startswith( "-" ) and not text.startswith( "--" ):
        # Keep short opts as-is for close-match against ``-Q`` etc.
        return text
    if "=" in text:
        text = text.split( "=", 1 )[0]
    return text.lower()


def _ranked_help_suggestion_groups(
        token: str,
        limit: int = _FUZZY_SUGGESTION_LIMIT,
) -> tuple[list[str], list[str]]:
    """Ranked ``(topics, flags)`` suggestions for an unknown help token."""
    ensure_cuppa_option_catalog()
    needle = _normalise_fuzzy_token( token )
    if not needle:
        return ( [], [] )
    topics = list( effective_topic_order() )
    flags = list( _help_flag_spellings() )
    topic_ranked: list[tuple[float, str]] = []
    flag_ranked: list[tuple[float, str]] = []
    topic_seen = set()
    flag_seen = set()

    def add_topic( score: float, label: str ) -> None:
        if not label or label in topic_seen:
            return
        topic_seen.add( label )
        topic_ranked.append( ( score, label ) )

    def add_flag( score: float, label: str ) -> None:
        if not label or label in flag_seen:
            return
        flag_seen.add( label )
        flag_ranked.append( ( score, label ) )

    raw = str( token or "" ).strip()
    for topic in topics:
        lower = topic.lower()
        if needle == lower:
            add_topic( 1.0, topic )
        elif len( needle ) >= _FUZZY_MIN_TOKEN and needle in lower:
            add_topic( 0.9, topic )
    for flag in flags:
        lower = flag.lower()
        bare = lower[2:] if lower.startswith( "--" ) else lower.lstrip( "-" )
        if raw == flag or needle == bare:
            add_flag( 1.0, flag )
        elif len( needle ) >= _FUZZY_MIN_TOKEN and (
                needle in lower or needle in bare
        ):
            add_flag( 0.85, flag )

    # Edit-distance is a typo fallback only — substring hits already cover
    # intentional prefixes such as ``conf`` → ``configure``.
    if not topic_ranked:
        topic_close = difflib.get_close_matches(
                needle,
                [ topic.lower() for topic in topics ],
                n=limit,
                cutoff=_FUZZY_CUTOFF,
        )
        topic_by_lower = { topic.lower(): topic for topic in topics }
        for match in topic_close:
            add_topic( 0.7, topic_by_lower[ match ] )

    if not flag_ranked:
        close_needle = raw if raw.startswith( "-" ) else "--" + needle
        flag_close = difflib.get_close_matches(
                close_needle,
                flags,
                n=limit,
                cutoff=_FUZZY_CUTOFF,
        )
        for match in flag_close:
            add_flag( 0.65, match )
        bare_close = difflib.get_close_matches(
                needle,
                [
                        flag[2:] if flag.startswith( "--" ) else flag.lstrip( "-" )
                        for flag in flags
                ],
                n=limit,
                cutoff=_FUZZY_CUTOFF,
        )
        bare_to_flag = {}
        for flag in flags:
            bare = flag[2:] if flag.startswith( "--" ) else flag.lstrip( "-" )
            bare_to_flag.setdefault( bare, flag )
        for match in bare_close:
            add_flag( 0.6, bare_to_flag.get( match, "--" + match ) )

    def flag_bare( flag: str ) -> str:
        if flag.startswith( "--" ):
            return flag[2:]
        return flag.lstrip( "-" )

    # Prefer tighter flag matches when scores tie: bare prefix of the needle
    # (``--develop`` for ``devel``) before long ``--*-develop`` tip flags, then
    # shorter spellings. Not an exclusion of the matching topic's flags — only
    # ranking under the suggestion cap.
    topic_ranked.sort( key=lambda item: ( -item[0], item[1] ) )
    flag_ranked.sort(
            key=lambda item: (
                    -item[0],
                    0 if flag_bare( item[1] ).startswith( needle ) else 1,
                    len( item[1] ),
                    item[1],
            )
    )
    return (
            [ label for _, label in topic_ranked[ : limit ] ],
            [ label for _, label in flag_ranked[ : limit ] ],
    )


def _ranked_help_suggestions(
        token: str,
        limit: int = _FUZZY_SUGGESTION_LIMIT,
) -> list[str]:
    """Flat topic-then-flag suggestions (tests / callers that want one list)."""
    topics, flags = _ranked_help_suggestion_groups( token, limit=limit )
    return list( topics ) + list( flags )


def resolve_help_token( token: str ):
    """Resolve a help token to ``('topic'|'option', payload)`` or ``None``.

    Exact topic / option first. Then a **unique** substring or close match
    auto-resolves (typo forgiveness). Ambiguous sets return ``None`` so the
    caller can print suggestions.
    """
    ensure_cuppa_option_catalog()
    text = str( token or "" ).strip()
    if not text:
        return None
    if _is_known_topic( text ):
        return ( "topic", text )
    if find_option_record( text ) is not None:
        return ( "option", text )

    needle = _normalise_fuzzy_token( text )
    if len( needle ) < _FUZZY_MIN_TOKEN and not text.startswith( "-" ):
        return None

    topic_hits = []
    for topic in effective_topic_order():
        lower = topic.lower()
        if needle == lower or (
                len( needle ) >= _FUZZY_MIN_TOKEN and needle in lower
        ):
            topic_hits.append( topic )
        elif difflib.SequenceMatcher( None, needle, lower ).ratio() >= 0.85:
            topic_hits.append( topic )
    topic_hits = list( dict.fromkeys( topic_hits ) )

    flag_hits = []
    for flag in _help_flag_spellings():
        lower = flag.lower()
        bare = lower[2:] if lower.startswith( "--" ) else lower.lstrip( "-" )
        if text == flag or needle == bare:
            flag_hits.append( flag )
        elif len( needle ) >= _FUZZY_MIN_TOKEN and (
                needle in lower or needle in bare
        ):
            flag_hits.append( flag )
        else:
            ratio = difflib.SequenceMatcher(
                    None, needle, bare
            ).ratio()
            if ratio >= 0.85:
                flag_hits.append( flag )
    flag_hits = list( dict.fromkeys( flag_hits ) )

    if len( topic_hits ) == 1:
        topic = topic_hits[0]
        # Prefix intent (``devel`` → ``develop``, ``conf`` → ``configure``)
        # wins even when many ``--*-develop`` / ``*conf*`` flags also hit.
        if topic.lower().startswith( needle ) or not flag_hits:
            return ( "topic", topic )
        if len( flag_hits ) == 1:
            return ( "topic", topic )
    if len( flag_hits ) == 1 and not topic_hits:
        return ( "option", flag_hits[0] )
    return None


def _append_unknown_suggestion_group(
        lines: list[str],
        label: str,
        items: list[str],
        first: str,
        carried: str,
) -> None:
    """One ``topics`` / ``flags`` nest under ``Did you mean``."""
    tee, elbow, pipe, gap = storage.glyphs()
    stub = pipe.rstrip()
    lines.append( as_subdued( first ) + as_notice( label ) )
    lines.append( as_subdued( carried + stub ) )
    total = len( items )
    for index, item in enumerate( items ):
        last = index == total - 1
        leaf_first = carried + ( elbow if last else tee )
        lines.append(
                as_subdued( leaf_first )
                + as_emphasised( as_info( item ) )
        )
        if not last:
            lines.append( as_subdued( carried + stub ) )


def _format_unknown_help_lines( token: str, width: int = 78 ) -> list[str]:
    """Unknown chrome with ``Did you mean`` → ``topics`` / ``flags`` nests."""
    del width  # signature kept parallel with other format_*_lines helpers
    tee, elbow, pipe, gap = storage.glyphs()
    stub = pipe.rstrip()
    topic_hits, flag_hits = _ranked_help_suggestion_groups( token )
    lines = [
            "",
            _help_title( "unknown topic or flag [{}]".format( token ) ),
            as_subdued( stub ),
    ]
    groups = []
    if topic_hits:
        groups.append( ( "topics", topic_hits ) )
    if flag_hits:
        groups.append( ( "flags", flag_hits ) )
    if groups:
        # Root: Did you mean, then index footer.
        mean_first = tee
        mean_carried = pipe
        lines.append( as_subdued( mean_first ) + as_notice( "Did you mean" ) )
        lines.append( as_subdued( mean_carried + stub ) )
        total = len( groups )
        for index, ( label, items ) in enumerate( groups ):
            last = index == total - 1
            group_first = mean_carried + ( elbow if last else tee )
            group_carried = mean_carried + ( gap if last else pipe )
            _append_unknown_suggestion_group(
                    lines, label, items, group_first, group_carried
            )
            if not last:
                lines.append( as_subdued( mean_carried + stub ) )
        lines.append( as_subdued( stub ) )
        lines.append(
                as_subdued( elbow )
                + as_subdued(
                        "Or cuppa help / --help-topic= for the topic index."
                )
        )
    else:
        lines.append(
                as_subdued( elbow )
                + as_subdued(
                        "Try cuppa help / --help-topic= for the topic index."
                )
        )
    lines.append( "" )
    return lines


def format_topic_help_lines( topic: str, width: int = 78 ) -> list[str]:
    ensure_cuppa_option_catalog()
    if not _is_known_topic( topic ):
        return _format_unknown_help_lines( topic, width=width )
    records = _primary_records_for_topic( topic )
    blurb = _topic_blurb( topic )
    tee, elbow, pipe, gap = storage.glyphs()
    stub = pipe.rstrip()
    headline = topic
    if blurb:
        headline = "{} — {}".format( topic, blurb )
    lines = [ "", _help_title( headline ), as_subdued( stub ) ]
    if not records:
        if topic in _PROJECT_LOAD_TOPICS:
            guidance = (
                    "No tip options registered in this project. "
                    "cuppa help project / --help-topic=project loads the "
                    "SConstruct (with -D) so cuppa.add_option flags appear "
                    "under project-local and tip-constructed location / "
                    "package dependencies under project-dependencies. Pass "
                    "help_spec= / topics= on cuppa.add_option to enrich "
                    "project-local — see Extending cuppa → Structured CLI "
                    "help."
            )
            storage.append_tree_prose(
                    lines,
                    guidance,
                    elbow,
                    gap,
                    as_subdued,
                    width=width,
            )
        else:
            lines.append(
                    as_subdued( elbow ) + as_subdued( "(no matching options yet)" )
            )
        lines.append( "" )
        return lines
    total = len( records )
    for index, record in enumerate( records ):
        last = index == total - 1
        first = elbow if last else tee
        carried = gap if last else pipe
        lines.extend( _format_option_block( record, first, carried, width ) )
        if not last:
            lines.append( as_subdued( stub ) )
    lines.append( "" )
    return lines


def format_option_help_lines( token: str, width: int = 78 ) -> list[str]:
    record = find_option_record( token )
    if record is None:
        return _format_unknown_help_lines( token, width=width )
    alias = _alias_kind_and_target( record )
    if alias:
        canonical = cuppa_options.option_catalog().get( alias[1] )
        if canonical is not None:
            record = canonical

    tee, elbow, pipe, gap = storage.glyphs()
    stub = pipe.rstrip()
    flag = _display_flag_spellings( record )
    lines = [ "", _help_title( flag ), as_subdued( stub ) ]
    lines.extend( _format_option_block( record, elbow, gap, width ) )
    related = _related_dests( record[ "dest" ] )
    if related:
        lines.append( as_subdued( stub ) )
        lines.append( as_subdued( elbow ) + as_notice( "Related" ) )
        for dest in related:
            twin = cuppa_options.option_catalog().get( dest )
            if twin:
                lines.append( as_subdued( gap ) + _styled_flag( twin ) )
    lines.append( "" )
    return lines


def format_topic_index( width: int = 78 ) -> str:
    return "\n".join( format_topic_index_lines( width=width ) ) + "\n"


def format_topic_help( topic: str, width: int = 78 ) -> str:
    return "\n".join( format_topic_help_lines( topic, width=width ) ) + "\n"


def format_option_help( token: str, width: int = 78 ) -> str:
    return "\n".join( format_option_help_lines( token, width=width ) ) + "\n"


def _help_argv_without_meta( argv ) -> list:
    """Drop structured-help meta flags (``--pager`` / ``--no-pager``)."""
    return [ arg for arg in ( argv or () ) if arg not in _HELP_META_FLAGS ]


def parse_help_argv( argv ):
    """Return ``('index'|'topic'|'option'|'error', payload)`` or ``None``.

    Prefer Cuppa flag style ``--help-topic=`` / ``--help-topic``. Also accepts
    ``help ...`` as argv[0] convenience. Does not claim bare ``--help`` / ``-h``.
    ``--pager`` / ``--no-pager`` are ignored when choosing the topic/flag token.
    """
    if not argv:
        return None
    if argv[0] == "help":
        rest = _help_argv_without_meta( argv[1:] )
        if not rest:
            return ( "index", None )
        token = rest[0]
        resolved = resolve_help_token( token )
        if resolved is not None:
            return resolved
        if _is_known_topic( token ):
            return ( "topic", token )
        return ( "option", token )

    topic = None
    for index, arg in enumerate( argv ):
        if arg in _HELP_META_FLAGS:
            continue
        if arg.startswith( "--help-topic=" ):
            topic = arg.split( "=", 1 )[1]
            break
        if arg == "--help-topic" and index + 1 < len( argv ):
            # Skip meta flags after ``--help-topic`` if present.
            next_arg = argv[ index + 1 ]
            if next_arg in _HELP_META_FLAGS:
                topic = ""
            else:
                topic = next_arg
            break
        if arg == "--help-topic" and index + 1 >= len( argv ):
            topic = ""
            break
    if topic is None:
        return None
    topic = topic.strip()
    if not topic:
        return ( "index", None )
    resolved = resolve_help_token( topic )
    if resolved is not None:
        return resolved
    if _is_known_topic( topic ):
        return ( "topic", topic )
    return ( "option", topic )


def help_needs_sconstruct( kind, payload ) -> bool:
    """True when tip registrations must run before rendering.

    The bare topic **index** and ``project`` / ``project-local`` /
    ``project-dependencies`` need the SConstruct so tip ``cuppa.add_option``
    (and tip-constructed package topics) are visible. A bare word that was
    not an early-known topic (parsed as ``option``, e.g.
    ``cuppa help fmtlib_fmt``) may be a tip dependency topic — load the
    SConstruct, register tip deps, then re-resolve. ``core`` / ``plugins`` /
    ``all`` dumps stay on the early Cuppa catalog.
    """
    if kind == "index":
        return sconstruct_reachable()
    if kind == "topic" and payload in _PROJECT_LOAD_TOPICS:
        return True
    if (
            kind == "option"
            and payload
            and not str( payload ).startswith( "-" )
            and sconstruct_reachable()
    ):
        return True
    return False


def argv_for_sconstruct_help( argv, request ) -> list:
    """Rewrite help argv for SCons: ensure ``-D``, keep ``--help-topic=``.

    Drops the ``help`` subcommand and its topic token so SCons does not treat
    them as build targets. Inserts ``-D`` when missing so nested directories
    still find the tip SConstruct.
    """
    kind, payload = request
    filtered = []
    index = 0
    while index < len( argv ):
        arg = argv[ index ]
        if index == 0 and arg == "help":
            index += 1
            if (
                    index < len( argv )
                    and kind in ( "topic", "option" )
                    and argv[ index ] == payload
            ):
                index += 1
            continue
        if arg.startswith( "--help-topic=" ):
            index += 1
            continue
        if arg == "--help-topic":
            index += 1
            if index < len( argv ):
                index += 1
            continue
        filtered.append( arg )
        index += 1
    if "-D" not in filtered:
        filtered.insert( 0, "-D" )
    if kind == "topic":
        filtered.append( "--help-topic={}".format( payload ) )
    elif kind == "option":
        filtered.append( "--help-topic={}".format( payload ) )
    elif kind == "index":
        filtered.append( "--help-topic=" )
    return filtered


def render_help_request(
        kind,
        payload,
        out=None,
        width: int = 78,
        argv=None,
) -> int:
    """Write a console report. Exit 0 on success, 2 on unknown topic/option.

    Enables colour for the report, then restores the previous ``use_colour``
    latch so unit tests that call this path do not leak colour into later cases.
    Paging is opt-in (``--pager`` / ``CUPPA_HELP_PAGER``) on a TTY. Unique
    fuzzy matches are resolved before render.
    """
    was_colour = colouriser.use_colour
    colouriser.enable()
    argv = list( argv ) if argv is not None else list( sys.argv[1:] )
    try:
        if kind in ( "topic", "option" ) and payload:
            resolved = resolve_help_token( str( payload ) )
            if resolved is not None:
                kind, payload = resolved
        if kind == "index":
            write_help_report_lines(
                    format_topic_index_lines( width=width ),
                    out=out,
                    argv=argv,
            )
            return 0
        if kind == "topic":
            lines = format_topic_help_lines( payload, width=width )
            write_help_report_lines( lines, out=out, argv=argv )
            return 0 if _is_known_topic( payload ) else 2
        if kind == "option":
            lines = format_option_help_lines( payload, width=width )
            write_help_report_lines( lines, out=out, argv=argv )
            unknown = any(
                    "unknown topic or flag [" in strip_ansi( line ).lower()
                    for line in lines
            )
            return 2 if unknown else 0
        if kind == "error":
            write_help_report_lines(
                    [ "", _help_title( str( payload ) ), "" ],
                    out=out,
                    argv=argv,
            )
            return 2
        return 2
    finally:
        colouriser.use_colour = was_colour


def argv_requests_structured_help( argv ) -> bool:
    return parse_help_argv( argv ) is not None


def argv_wants_scons_flat_help( argv ) -> bool:
    """True for bare SCons ``-h`` / ``--help`` (not ``--help-topic``)."""
    for arg in argv or ():
        if arg in ( "-h", "--help" ):
            return True
    return False


def format_scons_help_discoverability_trailer() -> str:
    """Short coloured pointer after SCons' flat ``-h`` / ``--help`` dump."""
    union = _styled_choice_union( ( "TOPIC", "FLAG" ) )
    return (
            "\n"
            + _help_title(
                    as_subdued( "For grouped Cuppa topics and flags, try " )
                    + as_emphasised( as_info( "cuppa help" ) )
                    + as_subdued( " or " )
                    + as_emphasised( as_info( "cuppa help" ) )
                    + " "
                    + union
                    + as_subdued( "." )
            )
            + "\n"
    )


def write_scons_help_discoverability_trailer( out=None ) -> None:
    """Append the flat-help trailer; restore colour latch afterwards."""
    if out is None:
        import sys
        out = sys.stdout
    was_colour = colouriser.use_colour
    colouriser.enable()
    try:
        out.write( format_scons_help_discoverability_trailer() )
        try:
            out.flush()
        except Exception:
            pass
    finally:
        colouriser.use_colour = was_colour
