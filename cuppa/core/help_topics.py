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

import re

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


# Bootstrap topic → dest list (B-module-map). Extend as topics grow; later
# registrations can carry ``topics=`` tags without breaking this table.
# Alias dests may appear here for catalog completeness; display folds them
# under their canonical option and omits them from the topic count.
_TOPIC_DESTS = {
        "configure": (
                "show_conf",
                "show_global_conf",
                "save_conf",
                "save_global_conf",
                "update_conf",
                "update_global_conf",
                "remove_settings",
                "remove_global_settings",
                "clear_conf",
                "clear_global_conf",
                "use_conf",
        ),
        "storage": (
                "build_root",
                "artefacts_root",
                "artifacts_root",
                "storage_root",
                "dependencies_root",
                "downloads_root",
                "download_root",
                "cache_root",
                "deep-clean",
                "list_builds",
                "remove_builds",
                "remove_all_builds",
                "list_available_reports",
                "list_format",
        ),
        "output": (
                "raw_output",
                "scons_output",
                "standard_output",
                "minimal_output",
                "native_output",
                "normal_output",
                "terse_output",
                "terse_output_show_actions",
                "show_test_cases",
                "ignore_duplicates",
                "show_test_output",
                "suppress_process_output",
                "quiet_heartbeat",
        ),
        # ``develop`` membership comes from ``topics=("develop",)`` on
        # ``location_options`` registrations (co-located help_spec).
}

_TOPIC_BLURBS = {
        "configure": "Project and global configure.conf / ~/.cuppaconfig flags",
        "storage": "Build / dependency roots and local storage maintenance",
        "develop": "Local develop working copies and location branch policy",
        "output": "Transcript, colour, spawn processor, and heartbeat flags",
}

_TOPIC_ORDER = ( "configure", "storage", "develop", "output" )

# Effective / usual value shown as ``(current …)`` on the flag line. Prefer this
# over an "If not specified" leaf when the value is a fixed default (not derived
# from another setting). Early-exit help has no project env, so these are the
# package defaults — the same numbers operators see before configure.conf.
_CURRENT_VALUE = {
        "build_root": "_build",
        "artefacts_root": "_artefacts",
        "storage_root": "~/.cuppa",
        "dependencies_root": "~/.cuppa/dependencies",
        "downloads_root": "~/.cuppa/downloads",
}

# Keep an "If not specified then <derived>…" leaf only when the value tracks
# another setting (so changing that setting changes this one indirectly).
# Migrated flags use ``help_spec["derived_default"]`` instead.
_DERIVED_DEFAULT_DESTS = frozenset( (
        "dependencies_root",
        "downloads_root",
) )

# Related flags nested under a non-choice option (same ``related:`` chrome as
# choice help). Topic order lists ``--list-available-reports`` before
# ``--list-format`` so the related child follows its parent in the topic.
_OPTION_RELATED = {
        "list_available_reports": (
                {
                        "flag": "--list-format",
                        "choices": ( "text", "verbose", "json" ),
                        "blurb": (
                                "Output format for this listing (and other "
                                "--list-* reports)."
                        ),
                },
        ),
}

# Structured non-choice leaves: requires → prose → example(s) → refused with.
# When present, replaces free-form help splitting for topic / option pages.
# Spawn-processor consumers refused by --raw-output / --scons-output (and the
# reverse). Keep both directions in sync with process_output_options().
_PROCESSOR_REFUSED_BY_BACKEND = (
        "--minimal-output", "--terse-output", "--native-output",
)
_BACKEND_REFUSED_BY_PROCESSOR = ( "--raw-output", "--scons-output" )

_OPTION_STRUCTURE = {
        "remove_settings": {
                "prose": (
                        "Remove flags from the project configure.conf. "
                        "FLAG_LIST is a comma-separated list of CLI names "
                        "(e.g. terse-output or --terse-output), matching how "
                        "--save-conf records them. File keys (e.g. "
                        "terse_output) also work. Inspect with --show-conf."
                ),
                "examples": (
                        "--remove-settings=terse-output,native-output",
                ),
        },
        "remove_global_settings": {
                "prose": (
                        "Remove flags from ~/.cuppaconfig. FLAG_LIST is a "
                        "comma-separated list of CLI names (e.g. "
                        "terse-output or --terse-output), matching how "
                        "--save-conf records them. File keys (e.g. "
                        "terse_output) also work. Inspect with "
                        "--show-global-conf."
                ),
                "examples": (
                        "--remove-global-settings=terse-output,native-output",
                ),
        },
        "use_conf": {
                "prose": (
                        "Read and write CONFIGURATION_PATH instead of the "
                        "project configure.conf."
                ),
                "examples": ( "--use-conf=_cuppa/configure.conf", ),
        },
        "raw_output": {
                "prose": (
                        "Disable Cuppa colour and do not install the spawn "
                        "processor. Use --scons-output to skip only the "
                        "processor and keep colour."
                ),
                "refused_with": _PROCESSOR_REFUSED_BY_BACKEND,
        },
        "scons_output": {
                "prose": (
                        "Do not install Cuppa's spawn processor, so SCons "
                        "launches child processes itself. Cuppa colour on "
                        "logs and reports stays. Progress nodes and the "
                        "cuppa token mask still apply."
                ),
                "refused_with": _PROCESSOR_REFUSED_BY_BACKEND,
        },
        "terse_output_show_actions": {
                "requires": ( "--terse-output", ),
                "prose": (
                        "Prints the raw SCons action after each status line. "
                        "Developer aid used for refining the action names."
                ),
        },
        "show_test_cases": {
                "requires": ( "--terse-output", ),
                "prose": (
                        "Print a line for every test case executed within a "
                        "test binary. Failing cases are printed even without "
                        "this set."
                ),
        },
        "native_output": {
                "prose": (
                        "Pass toolchain diagnostic lines through with the "
                        "tool's own colour. Not a third transcript: works "
                        "with --normal-output or --terse-output. Enables "
                        "toolchain colour flags and skips Cuppa re-colouring."
                ),
                "refused_with": _BACKEND_REFUSED_BY_PROCESSOR,
        },
        "normal_output": {
                "prose": (
                        "Print the normal transcript. Overrides "
                        "--terse-output, including a choice saved in a "
                        "configuration file."
                ),
                "refused_with": ( "--terse-output", ),
        },
        "minimal_output": {
                "prose": (
                        "Show only errors and warnings in the output. "
                        "Requires Cuppa's spawn processor. Ignored with a "
                        "warning when --native-output is set."
                ),
                "refused_with": _BACKEND_REFUSED_BY_PROCESSOR,
        },
        "terse_output": {
                "prose": (
                        "On a clean tool run, print one success line and hide "
                        "the command. On a warning or failure, print the "
                        "command and the processed output. Does not imply "
                        "--minimal-output. [progress] checkpoints stay under -Q."
                ),
                "refused_with": (
                        "--raw-output", "--scons-output", "--normal-output",
                ),
        },
}

# Structured choice help (overrides flat help prose for topic / option pages).
_CHOICE_HELP = {
        "list_format": {
                "overview": (
                        "Output format for --list-* options (including --list-develop / "
                        "--list-publishers / --list-toolchains / --list-available-reports)."
                ),
                "choices": (
                        (
                                "text",
                                "default",
                                "Normal text output optimised for humans to read.",
                        ),
                        (
                                "verbose",
                                None,
                                "Same as text but with LOCATION information when used with "
                                "--list-dependencies and --list-downloads.",
                        ),
                        (
                                "json",
                                None,
                                "The full verbose output in machine-readable format.",
                        ),
                ),
                # Nested under a muted/bold ``related:`` heading — each entry is
                # a related flag (optional choice union) plus muted blurb.
                "related": (
                        {
                                "flag": "--list-scope",
                                "choices": (
                                        "all",
                                        "resolve",
                                        "referenced",
                                        "unreferenced",
                                        "compact",
                                ),
                                "blurb": (
                                        "Section filtering for dependency and "
                                        "download listings."
                                ),
                        },
                        {
                                "flag": "--list-location",
                                "blurb": (
                                        "Working-copy LOCATION overlay for "
                                        "--list-dependencies."
                                ),
                        },
                ),
        },
        "quiet_heartbeat": {
                "overview": (
                        "Alive animation style for quiet+TTY heartbeat and for "
                        "transfer/archive progress. Without a TTY or when "
                        "--verbosity= overrides quiet, heartbeat diversion is off."
                ),
                "choices": (
                        (
                                "pulse",
                                "default",
                                "ECG-style pulse.",
                        ),
                        (
                                "spinner",
                                None,
                                "Classic ASCII spinner.",
                        ),
                        (
                                "off",
                                None,
                                "Under -Q/-s, disables the status line.",
                        ),
                ),
        },
}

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
    return _TOPIC_ORDER


_catalog_loaded = False


def ensure_cuppa_option_catalog() -> None:
    """Register Cuppa-owned options into the help catalog once per process.

    Uses real ``AddOption`` when SCons allows it (works outside a project).
    Configure flags register at import; base/storage/output via
    ``add_base_options``.
    """
    global _catalog_loaded
    if _catalog_loaded and cuppa_options.option_catalog():
        return
    import cuppa.configure
    from cuppa.core import base_options
    cuppa.configure.add_configure_options()
    base_options.add_base_options()
    _catalog_loaded = True


def reset_help_catalog_state() -> None:
    """Tests: clear catalog load latch and option catalog."""
    global _catalog_loaded
    _catalog_loaded = False
    cuppa_options.reset_option_catalog()


def _primary_flag( record: dict ) -> str:
    flags = [ flag for flag in record.get( "flags" ) or () if flag.startswith( "--" ) ]
    if not flags:
        flags = list( record.get( "flags" ) or () )
    if flags:
        return flags[0]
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
    """``--flag`` info/bold; required ``=`` info/bold; green metavar or choice union."""
    flag = _primary_flag( record )
    choices = record.get( "choices" )
    meta = _display_metavar( record )
    if muted:
        if choices:
            return as_subdued(
                    "{}={{{}}}".format( flag, "|".join( str( c ) for c in choices ) )
            )
        if meta:
            return as_subdued( "{}={}".format( flag, meta ) )
        return as_subdued( flag )

    flag_part = as_emphasised( as_info( flag ) )
    if choices:
        # Required value: emphasise the equals like the flag.
        return flag_part + as_emphasised( as_info( "=" ) ) + _styled_choice_union( choices )
    if not meta:
        return flag_part
    return flag_part + as_emphasised( as_info( "=" ) ) + _as_success( meta )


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
    tagged = [
            record for record in catalog.values()
            if topic in ( record.get( "topics" ) or () )
    ]

    def sort_key( record ):
        order = record.get( "topic_order" )
        return (
                order is None,
                order if order is not None else 0,
                _primary_flag( record ),
        )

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


def _is_known_topic( topic: str ) -> bool:
    return topic in _TOPIC_ORDER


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
    """Resolve ``--offline``, ``offline``, or a unique flag substring."""
    ensure_cuppa_option_catalog()
    catalog = cuppa_options.option_catalog()
    key = token.strip()
    if not key:
        return None
    if key.startswith( "--" ):
        for record in catalog.values():
            if key in ( record.get( "flags" ) or () ):
                return record
        if "=" in key:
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


def _leaves_from_structure( spec: dict ) -> list[tuple[str, str]]:
    """``requires`` → ``prose`` → derived → ``example`` → ``refused with``."""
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
        return _leaves_from_structure( structured )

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


def _format_choice_block( record: dict, first: str, carried: str, width: int ) -> list[str]:
    """Nested overview / choices / related tree for enum options."""
    tee, elbow, pipe, gap = storage.glyphs()
    stub = pipe.rstrip()
    dest = record[ "dest" ]
    spec = _CHOICE_HELP.get( dest ) or {}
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

    if record.get( "choices" ) or record[ "dest" ] in _CHOICE_HELP:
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

    leaves = _split_help_leaves( record )
    for alias_rec, _kind in deprecated_aliases:
        leaves.append(
                (
                        "deprecated",
                        "Deprecated alias {}".format( _primary_flag( alias_rec ) ),
                )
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


def format_topic_index_lines( width: int = 78 ) -> list[str]:
    ensure_cuppa_option_catalog()
    tee, elbow, pipe, gap = storage.glyphs()
    stub = pipe.rstrip()
    lines = [
            "",
            _help_title(
                    "{} topics".format( as_emphasised( str( len( _TOPIC_ORDER ) ) ) )
            ),
            as_subdued( stub ),
    ]
    total = len( _TOPIC_ORDER )
    for index, topic in enumerate( _TOPIC_ORDER ):
        last = index == total - 1
        first = elbow if last else tee
        carried = gap if last else pipe
        blurb = _TOPIC_BLURBS.get( topic, "" )
        count = len( _primary_records_for_topic( topic ) )
        head = "{} {}{}".format(
                as_emphasised( as_info( topic ) ),
                as_subdued( "(" ),
                as_emphasised( str( count ) ),
        ) + as_subdued( ")" )
        lines.append( as_subdued( first ) + head )
        if blurb:
            storage.append_tree_prose(
                    lines,
                    blurb,
                    carried + "  ",
                    carried + "  ",
                    as_subdued,
                    width=width,
            )
        if not last:
            lines.append( as_subdued( stub ) )
    lines.extend( [
            "",
            as_subdued(
                    "Pass --help-topic=<topic>, --help-topic=--flag, or "
                    "cuppa help ... (short form). Bare --help / -h after -D "
                    "is still SCons' flat dump."
            ),
            "",
    ] )
    return lines


def format_topic_help_lines( topic: str, width: int = 78 ) -> list[str]:
    ensure_cuppa_option_catalog()
    if not _is_known_topic( topic ):
        known = ", ".join( _TOPIC_ORDER )
        return [
                "",
                _help_title( "unknown topic [{}]".format( topic ) ),
                as_subdued( "Known topics: {}.".format( known ) ),
                "",
        ]
    records = _primary_records_for_topic( topic )
    blurb = _TOPIC_BLURBS.get( topic, "" )
    tee, elbow, pipe, gap = storage.glyphs()
    stub = pipe.rstrip()
    headline = topic
    if blurb:
        headline = "{} — {}".format( topic, blurb )
    lines = [ "", _help_title( headline ), as_subdued( stub ) ]
    if not records:
        lines.append( as_subdued( elbow ) + as_subdued( "(no matching options yet)" ) )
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
        return [
                "",
                _help_title( "unknown option [{}]".format( token ) ),
                as_subdued( "Try --help-topic= for the topic index." ),
                "",
        ]
    alias = _alias_kind_and_target( record )
    if alias:
        canonical = cuppa_options.option_catalog().get( alias[1] )
        if canonical is not None:
            record = canonical

    tee, elbow, pipe, gap = storage.glyphs()
    stub = pipe.rstrip()
    flag = _primary_flag( record )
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


def parse_help_argv( argv ):
    """Return ``('index'|'topic'|'option'|'error', payload)`` or ``None``.

    Prefer Cuppa flag style ``--help-topic=`` / ``--help-topic``. Also accepts
    ``help ...`` as argv[0] convenience. Does not claim bare ``--help`` / ``-h``.
    """
    if not argv:
        return None
    if argv[0] == "help":
        rest = argv[1:]
        if not rest:
            return ( "index", None )
        token = rest[0]
        if _is_known_topic( token ) or token == "all":
            if token == "all":
                return (
                        "error",
                        "Topic [all] is not implemented yet; use cuppa -D --help.",
                )
            return ( "topic", token )
        return ( "option", token )

    topic = None
    for index, arg in enumerate( argv ):
        if arg.startswith( "--help-topic=" ):
            topic = arg.split( "=", 1 )[1]
            break
        if arg == "--help-topic" and index + 1 < len( argv ):
            topic = argv[ index + 1 ]
            break
        if arg == "--help-topic" and index + 1 >= len( argv ):
            topic = ""
            break
    if topic is None:
        return None
    topic = topic.strip()
    if not topic:
        return ( "index", None )
    if _is_known_topic( topic ):
        return ( "topic", topic )
    return ( "option", topic )


def render_help_request( kind, payload, out=None, width: int = 78 ) -> int:
    """Write a console report. Exit 0 on success, 2 on unknown topic/option.

    Enables colour for the report, then restores the previous ``use_colour``
    latch so unit tests that call this path do not leak colour into later cases.
    """
    was_colour = colouriser.use_colour
    colouriser.enable()
    try:
        if kind == "index":
            write_report_lines( format_topic_index_lines( width=width ), out=out )
            return 0
        if kind == "topic":
            lines = format_topic_help_lines( payload, width=width )
            write_report_lines( lines, out=out )
            return 0 if _is_known_topic( payload ) else 2
        if kind == "option":
            lines = format_option_help_lines( payload, width=width )
            write_report_lines( lines, out=out )
            unknown = any(
                    "unknown option" in strip_ansi( line ).lower() for line in lines
            )
            return 2 if unknown else 0
        if kind == "error":
            write_report_lines( [ "", _help_title( str( payload ) ), "" ], out=out )
            return 2
        return 2
    finally:
        colouriser.use_colour = was_colour


def argv_requests_structured_help( argv ) -> bool:
    return parse_help_argv( argv ) is not None
