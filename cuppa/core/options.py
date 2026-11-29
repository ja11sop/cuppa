
#          Copyright Jamie Allsop 2014-2026
# Distributed under the Boost Software License, Version 1.0.
#    (See accompanying file LICENSE_1_0.txt or copy at
#          http://www.boost.org/LICENSE_1_0.txt)

#-------------------------------------------------------------------------------
#   Options
#-------------------------------------------------------------------------------

# Scons
import re

import SCons.Script


# Tip ``cuppa.add_option`` registrations (project-only). Nested cascade sessions
# drop these — the child sconstruct never registered them.
_tip_local_flags: dict[str, bool] = {}

# Cuppa-owned and tip registrations for structured help (``cuppa help``).
# Keyed by dest; later registration with the same dest merges flag spellings
# (deprecated aliases that share a dest, e.g. ``--cascade`` /
# ``--build-and-publish-dependencies``).
_option_catalog: dict[str, dict] = {}

# Popped before ``AddOption`` — SCons/optparse does not accept these.
_CUPPA_OPTION_KWARGS = frozenset( (
        "topics",
        "topic_order",
        "help_spec",
        "tip_dependency",
        "dependency_kind",
) )

# Matches co-located alias prose so a second registration for the same dest
# keeps the canonical ``help_spec`` / topics.
_ALIAS_HELP_PROSE_RE = re.compile(
        r"^(Deprecated alias|US spelling alias|Alias) for --[\w-]+\.?$",
        re.IGNORECASE,
)


def reset_tip_local_options() -> None:
    """Clear tip-local option tracking (tests / process boundaries)."""
    _tip_local_flags.clear()


def reset_option_catalog() -> None:
    """Clear the structured-help catalog (tests / process boundaries)."""
    _option_catalog.clear()


def option_catalog() -> dict[str, dict]:
    """Return ``dest → record`` for options registered via ``add_option``."""
    return dict( _option_catalog )


def _option_strings( args ) -> list[str]:
    return [
            arg for arg in args
            if isinstance( arg, str ) and arg.startswith( "-" )
    ]


def _dest_from_registration( args, kwargs: dict ) -> str:
    dest = kwargs.get( "dest" )
    if dest:
        return str( dest )
    for flag in _option_strings( args ):
        if flag.startswith( "--" ):
            # optparse-style: ``--remove-settings`` → ``remove_settings``
            return flag[2:].replace( "-", "_" )
    return ""


def _option_takes_separate_value( kwargs: dict ) -> bool:
    """True when the following argv token is this option's value."""
    action = kwargs.get( "action" )
    if action in ( "store_true", "store_false", "help", "count" ):
        return False
    nargs = kwargs.get( "nargs" )
    if nargs in ( 0, ):
        return False
    # ``store`` / typed options / nargs>=1 / callback with a value.
    if action in ( None, "store", "append", "callback" ) or kwargs.get( "type" ):
        if nargs == "?" or nargs == "*":
            # Optional value — still skip a following non-flag token when present;
            # tip_forward_args only skips when the flag is in takes_value and the
            # exact form (no ``=``) is used, matching dependency-scoped drops.
            return True
        return True
    return False


def _option_value_optional( kwargs: dict ) -> bool:
    """True when the value is optional (``nargs='?'`` / ``'*'``) — help ``{=META}``."""
    if not _option_takes_separate_value( kwargs ):
        return False
    return kwargs.get( "nargs" ) in ( "?", "*" )


def _as_str_tuple( value ) -> tuple[str, ...]:
    if not value:
        return ()
    if isinstance( value, str ):
        return ( value, )
    return tuple( str( item ) for item in value )


def _normalize_help_spec( raw ) -> dict | None:
    """Immutable-ish help_spec for the catalog (None when absent)."""
    if not raw:
        return None
    if not isinstance( raw, dict ):
        raise TypeError( "help_spec must be a dict" )
    spec = dict( raw )
    for key in ( "requires", "refused_with", "examples", "topics" ):
        if key in spec:
            spec[ key ] = _as_str_tuple( spec[ key ] )
    related = spec.get( "related" )
    if related is not None:
        spec[ "related" ] = tuple( dict( entry ) for entry in related )
    choice_help = spec.get( "choice_help" )
    if choice_help is not None:
        spec[ "choice_help" ] = tuple( tuple( row ) for row in choice_help )
    return spec


def flat_help_from_spec( help_spec ) -> str:
    """SCons ``help=`` one-liner derived from structured ``help_spec``."""
    if not help_spec:
        return ""
    chunks = []
    prose = help_spec.get( "prose" )
    if prose:
        text = " ".join( str( prose ).split() ).strip()
        if text and not text.endswith( ( ".", "!", "?" ) ):
            text = text + "."
        if text:
            chunks.append( text )
    requires = help_spec.get( "requires" ) or ()
    if requires:
        chunks.append( "Requires {}.".format( " or ".join( requires ) ) )
    refused = help_spec.get( "refused_with" ) or ()
    if refused:
        chunks.append( "Refused with {}.".format( " or ".join( refused ) ) )
    derived = help_spec.get( "derived_default" )
    if derived:
        text = " ".join( str( derived ).split() ).strip()
        if text and not text.endswith( ( ".", "!", "?" ) ):
            text = text + "."
        if text:
            chunks.append( text )
    overview = help_spec.get( "overview" )
    if overview and not prose:
        text = " ".join( str( overview ).split() ).strip()
        if text and not text.endswith( ( ".", "!", "?" ) ):
            text = text + "."
        if text:
            chunks.append( text )
    return " ".join( chunks )


def _register_option( args, kwargs, *, tip_local: bool ) -> None:
    cuppa_kwargs = {
            key: kwargs.pop( key )
            for key in list( kwargs )
            if key in _CUPPA_OPTION_KWARGS
    }
    help_spec = _normalize_help_spec( cuppa_kwargs.get( "help_spec" ) )
    topics = _as_str_tuple( cuppa_kwargs.get( "topics" ) )
    # Tip ``cuppa.add_option`` flags always belong in ``project-local`` (and
    # may also multi-home into Cuppa topics via explicit ``topics=``). The
    # ``project`` macro dumps tip-local ∪ tip-dependency without needing
    # a ``project`` topic tag on each record.
    if tip_local and "project-local" not in topics:
        topics = topics + ( "project-local", )
    topic_order = cuppa_kwargs.get( "topic_order" )
    tip_dependency = bool( cuppa_kwargs.get( "tip_dependency" ) )
    dependency_kind = cuppa_kwargs.get( "dependency_kind" )
    if dependency_kind is not None:
        dependency_kind = str( dependency_kind )
    if help_spec is not None:
        # Structured help is the source of truth; flat -h is derived.
        kwargs[ "help" ] = flat_help_from_spec( help_spec )

    takes_value = _option_takes_separate_value( kwargs )
    value_optional = _option_value_optional( kwargs )
    flags = _option_strings( args )
    dest = _dest_from_registration( args, kwargs )
    existing = _option_catalog.get( dest ) if dest else None
    known_flags = set()
    if existing:
        known_flags.update( existing.get( "flags" ) or () )
        known_flags.update( existing.get( "deprecated_flags" ) or () )
        known_flags.update( existing.get( "alt_flags" ) or () )
    # Skip AddOption only when every flag spelling is already catalogued for
    # this dest (early ``--help-topic=`` then construct). New spellings that
    # share a dest (deprecated aliases) still need AddOption.
    if not ( dest and flags and set( flags ).issubset( known_flags ) ):
        SCons.Script.AddOption( *args, **kwargs )
    if dest:
        choices = kwargs.get( "choices" )
        alias_prose = (
                str( help_spec.get( "prose" ) or "" ).strip()
                if help_spec else ""
        )
        alias_only = bool(
                help_spec and _ALIAS_HELP_PROSE_RE.match( alias_prose )
        )
        if existing:
            if tip_local:
                existing[ "tip_local" ] = True
            if tip_dependency:
                existing[ "tip_dependency" ] = True
            if dependency_kind:
                existing[ "dependency_kind" ] = dependency_kind
            if alias_only:
                # Same dest, extra spelling — keep canonical help_spec / flags;
                # fold under the primary option (deprecated vs alt by prose).
                bucket = (
                        "deprecated_flags"
                        if alias_prose.lower().startswith( "deprecated" )
                        else "alt_flags"
                )
                merged = tuple(
                        dict.fromkeys(
                                tuple( existing.get( bucket ) or () )
                                + tuple( flags )
                        )
                )
                existing[ bucket ] = merged
            else:
                merged_flags = tuple(
                        dict.fromkeys(
                                tuple( existing.get( "flags" ) or () )
                                + tuple( flags )
                        )
                )
                existing[ "flags" ] = merged_flags
                if kwargs.get( "help" ):
                    existing[ "help" ] = kwargs.get( "help" ) or ""
                if kwargs.get( "metavar" ) is not None:
                    existing[ "metavar" ] = kwargs.get( "metavar" )
                if kwargs.get( "action" ) is not None:
                    existing[ "action" ] = kwargs.get( "action" )
                existing[ "takes_value" ] = takes_value
                existing[ "value_optional" ] = value_optional
                if choices is not None:
                    existing[ "choices" ] = tuple( choices )
                if "default" in kwargs:
                    existing[ "default" ] = kwargs.get( "default" )
                if topics:
                    existing[ "topics" ] = topics
                if topic_order is not None:
                    existing[ "topic_order" ] = topic_order
                if help_spec is not None:
                    existing[ "help_spec" ] = help_spec
        else:
            record = {
                    "dest": dest,
                    "flags": tuple( flags ),
                    "help": kwargs.get( "help" ) or "",
                    "metavar": kwargs.get( "metavar" ),
                    "action": kwargs.get( "action" ),
                    "tip_local": tip_local,
                    "tip_dependency": tip_dependency,
                    "dependency_kind": dependency_kind,
                    "takes_value": takes_value,
                    "value_optional": value_optional,
                    "choices": tuple( choices ) if choices else None,
                    "default": kwargs.get( "default" ),
                    "topics": topics,
                    "topic_order": topic_order,
                    "help_spec": help_spec,
            }
            if alias_only:
                # Alias registered before its canonical — keep spellings for
                # lookup; prose still declares the target.
                bucket = (
                        "deprecated_flags"
                        if alias_prose.lower().startswith( "deprecated" )
                        else "alt_flags"
                )
                record[ bucket ] = tuple( flags )
            _option_catalog[ dest ] = record
    for flag in flags:
        # Normalise short forms out of tip-local tracking (tips use long opts).
        if not flag.startswith( "--" ):
            continue
        if tip_local:
            _tip_local_flags[ flag ] = takes_value
        else:
            # Cuppa-owned registration via this wrapper must not linger as tip-local
            # if a prior tip registration reused the same string (tests).
            _tip_local_flags.pop( flag, None )


def add_option( *args, **kwargs ):
    """Register a Cuppa-owned CLI option (not dropped from nest argv).

    Cuppa-only kwargs (``topics``, ``topic_order``, ``help_spec``,
    ``tip_dependency``, ``dependency_kind``) are stored on the structured-help
    catalog and never forwarded to SCons ``AddOption``.
    """
    _register_option( args, kwargs, tip_local=False )


def add_tip_dependency_option( *args, **kwargs ):
    """Register a tip-constructed location/package dependency option.

    Same as :func:`add_option`, but marks the catalog record so the topic
    index nests the dependency name under ``project-dependencies`` (not
    ``plugins``).
    """
    kwargs[ "tip_dependency" ] = True
    _register_option( args, kwargs, tip_local=False )


def add_tip_option( *args, **kwargs ):
    """Register a tip/project ``cuppa.add_option`` flag (dropped from nest argv).

    Accepts the same Cuppa-only kwargs as :func:`add_option` (``topics``,
    ``topic_order``, ``help_spec``). When ``topics`` is omitted the flag is
    tagged ``project-local`` only; explicit topics still include
    ``project-local``. The ``project`` macro dumps tip-local together with
    tip-constructed dependency flags.
    """
    _register_option( args, kwargs, tip_local=True )


def register_help_option(
        *flags,
        dest,
        topics=(),
        topic_order=None,
        help_spec=None,
        metavar=None,
        choices=None,
        default=None,
        action=None,
        takes_value=False,
        origin="scons",
):
    """Catalog-only option (SCons built-ins, docs without ``AddOption``).

    Same ``help_spec`` / ``topics`` shape as ``add_option``, but does not call
    SCons. ``origin`` is stored for diagnostics (usually ``\"scons\"``).
    """
    dest = str( dest )
    flag_tuple = tuple( str( flag ) for flag in flags if flag )
    if not flag_tuple:
        raise ValueError( "register_help_option requires at least one flag" )
    spec = _normalize_help_spec( help_spec )
    topic_tuple = _as_str_tuple( topics )
    flat_help = flat_help_from_spec( spec ) if spec else ""
    choice_tuple = tuple( choices ) if choices else None
    _option_catalog[ dest ] = {
            "dest": dest,
            "flags": flag_tuple,
            "help": flat_help,
            "metavar": metavar,
            "action": action,
            "tip_local": False,
            "takes_value": bool( takes_value ),
            "value_optional": False,
            "choices": choice_tuple,
            "default": default,
            "topics": topic_tuple,
            "topic_order": topic_order,
            "help_spec": spec,
            "origin": origin,
    }


def tip_local_option_flags() -> frozenset[str]:
    """Long-option strings the tip registered via ``cuppa.add_option``."""
    return frozenset( _tip_local_flags.keys() )


def tip_local_option_takes_value() -> frozenset[str]:
    """Tip-local flags whose following argv token is the option value."""
    return frozenset(
            flag for flag, takes_value in _tip_local_flags.items() if takes_value
    )


def command_line_option( option ):
    """Return only an explicitly parsed command-line value, or ``None``."""
    try:
        value = SCons.Script.GetOption( option )
    except AttributeError:
        return None
    if value is None or value == '':
        return None
    return value


def resolve_conf_setting_key( token, known_keys=None ):
    """Map a ``--remove-settings`` token to the configure.conf dest key.

    Accepts the same shapes operators use with ``--save-conf``: long-opt
    spellings (``terse-output``, ``--terse-output``) and, for advanced use
    when inspecting a file, dest keys (``terse_output``, or hyphenated
    dests such as ``show-test-output``). Catalog flag→dest wins when the
    option is registered; otherwise exact and hyphen/underscore variants
    are tried against ``known_keys`` (typically loaded conf keys).
    """
    raw = ( token or "" ).strip()
    if not raw:
        return raw

    known = set( known_keys or () )
    bare = raw[2:] if raw.startswith( "--" ) else raw
    flag = "--" + bare

    for candidate in ( raw, bare ):
        if candidate in known or candidate in _option_catalog:
            return candidate

    for dest, record in _option_catalog.items():
        if flag in record.get( "flags", () ):
            return dest

    variants = []
    if "-" in bare:
        variants.append( bare.replace( "-", "_" ) )
    if "_" in bare:
        variants.append( bare.replace( "_", "-" ) )
    for candidate in variants:
        if candidate in known or candidate in _option_catalog:
            return candidate
        alt_flag = "--" + candidate
        for dest, record in _option_catalog.items():
            if alt_flag in record.get( "flags", () ):
                return dest

    return bare


class list_parser(object):

    def __init__( self, attribute ):
        self._attribute = attribute

    def __call__( self, option, opt, value, parser):
        setattr( parser.values, self._attribute, value.split(',') )
