#          Copyright Jamie Allsop 2026-2026
# Distributed under the Boost Software License, Version 1.0.
#    (See accompanying file LICENSE_1_0.txt or copy at
#          http://www.boost.org/LICENSE_1_0.txt)

#-------------------------------------------------------------------------------
#   Dependency storage actions — list (and later remove) dependency trees
#-------------------------------------------------------------------------------

"""Opt-in actions that report or remove what cuppa wrote under ``dependencies_root``.

Listings and removals run instead of a build. Report body and the mode banner go to stdout.
"""

import os
import re

from cuppa.colourise import (
    as_emphasised,
    as_error,
    as_info,
    as_info_label,
    as_remove_notice,
    as_subdued,
)
from cuppa.utility.console_report import ensure_report_stream
from cuppa.core import (
    dependency_downloads,
    dependency_identity,
    dependency_inventory,
    dependency_removal,
    dependency_storage,
    dependency_tree,
)
from cuppa.log import logger
from cuppa.utility.console_report import report_mode_banner
from cuppa.utility import storage
from cuppa.utility.terminal import visible_len


INDENT = '  '
RULE = '-'

# Leaf states that belong in the remove-name hint (project trees for the current selection).
_REMOVAL_HINT_STATES = frozenset( ( 'referenced', 'missing', 'cached' ) )

_LIST_SCOPES = frozenset( ( 'all', 'resolve', 'referenced', 'unreferenced', 'compact' ) )

_LIST_SCOPE_STATES = {
    'all': None,
    # compact: only resolve-selected / missing / develop-shadowed leaves (used-only).
    'compact': dependency_tree.REFERENCED_STATES,
    'unreferenced': frozenset( ( 'unreferenced', ) ),
}

_UNQUALIFIED_MARKER = ' (unqualified)'


def _is_unqualified_qualifier( qualifier ):
    return _UNQUALIFIED_MARKER in ( qualifier or '' ).lower()


def _unqualified_wipe_name( row ):
    """Prefer a registry-style name for ``name/@`` wipe tokens, or ``None``."""
    for key in ( 'dependency', 'short_name', 'stem' ):
        leaf = dependency_identity.wipe_token_leaf_name( row.get( key ) )
        if leaf:
            return leaf
    return None


def _unqualified_peer_key( row ):
    """Group stem and ``stem@branch`` siblings even when ``short_name`` differs.

    Listing may give the resolve-selected leaf a registry ``short_name`` (``widget``)
    while the unused unqualified stem still carries the encoded folder identity. On
    Windows that split is common; grouping only by ``list_identity_key`` then misses
    the duplicate and yields no ``name/@`` wipe token.
    """
    storage_type = row.get( 'type' ) or row.get( 'kind' ) or 'unknown'
    path = row.get( 'path' ) or ''
    folder = os.path.basename( str( path ).rstrip( '\\/' ) )
    stem, _qualifier = dependency_storage.split_location_folder_name( folder )
    if stem and storage_type in ( 'repository', 'unknown' ):
        return ( 'repository', stem )
    return dependency_identity.list_identity_key( row )


def mark_unqualified_duplicate_rows( rows, cuppa_env=None, dependencies_root=None ):
    """Flag unused ``@… (unqualified)`` siblings and return ``name/@`` wipe tokens.

    Marks leaves that sit beside a resolve-selected peer under the same folder
    stem, or beside a branch-qualified folder sibling (the location “both folders
    exist” case — including when resolve has not marked either leaf referenced).

    When ``--offline``, tokens whose inventory ``used_by`` names another project are
    omitted from the recommended wipe list (re-fetch may be unavailable).
    """
    by_key = {}
    for row in rows:
        by_key.setdefault( _unqualified_peer_key( row ), [] ).append( row )

    offline = bool( cuppa_env and cuppa_env.get( 'offline' ) )
    this_project = cuppa_env.get( 'sconstruct_dir' ) if cuppa_env else None
    inventory_by_path = {}
    if offline and dependencies_root:
        for entry in dependency_inventory.load_all_entries( dependencies_root ):
            path = entry.get( 'path' )
            if path:
                inventory_by_path[storage.real_path( path )] = entry

    tokens = []
    seen = set()
    for peers in by_key.values():
        has_selected = any(
                peer.get( 'state' ) in dependency_tree.REFERENCED_STATES
                for peer in peers
        )
        has_branch_sibling = any(
                not _is_unqualified_qualifier( peer.get( 'qualifier' ) )
                for peer in peers
        )
        if not ( has_selected or has_branch_sibling ):
            continue
        wipe_name = None
        ordered = sorted(
                peers,
                key=lambda peer: (
                        0 if peer.get( 'state' ) in dependency_tree.REFERENCED_STATES else 1
                ),
        )
        for peer in ordered:
            wipe_name = _unqualified_wipe_name( peer )
            if wipe_name:
                break
        for row in peers:
            if row.get( 'state' ) in dependency_tree.REFERENCED_STATES:
                continue
            if not _is_unqualified_qualifier( row.get( 'qualifier' ) ):
                continue
            row['removal_candidate'] = 'unqualified_duplicate'
            if offline:
                path = row.get( 'path' )
                real = storage.real_path( path ) if path and os.path.lexists( path ) else path
                entry = inventory_by_path.get( real ) or {}
                others = dependency_removal._other_project_used_by( entry, this_project )
                if others:
                    continue
            name = wipe_name or _unqualified_wipe_name( row )
            if not name:
                folder = os.path.basename( ( row.get( 'path' ) or '' ).rstrip( '\\/' ) )
                stem, _qual = dependency_storage.split_location_folder_name( folder )
                name = stem or folder or '-'
            if name in seen:
                continue
            seen.add( name )
            tokens.append( '{}/@'.format( name ) )
    tokens.sort( key=lambda token: token.lower() )
    return tokens


def write_unqualified_duplicate_wipe_hint( out, tokens, see_earlier_warnings=False ):
    """Print dry-run wipe advice for unused unqualified VCS stems (stdout)."""
    if not tokens:
        return
    out.write( "\n" )
    earlier = " (noted during resolve)" if see_earlier_warnings else ""
    out.write(
            as_remove_notice( "Unqualified stem duplicates" )
            + earlier
            + " are "
            + as_remove_notice( "removal candidates" )
            + " (shown as "
            + as_remove_notice( "@<default> (unqualified)" )
            + "; "
            + as_remove_notice( "name/@" )
            + " is the wipe shorthand for that stem). Dry-run:\n\n"
    )
    command = "cuppa -Q -D -n --force-wipe-dependencies={}".format(
            ','.join( tokens )
    )
    out.write( as_emphasised( command ) + "\n\n" )
    out.write( "Drop -n and re-run after confirming.\n" )


def _working_copy_index( cuppa_env ):
    """Map dependency aliases to configured develop= and publisher-forest paths."""
    from cuppa import develop
    from cuppa.package_managers import package_cascade

    index = {}

    def remember( key, kind, path ):
        if not key or not path:
            return
        token = str( key ).strip()
        if not token:
            return
        slot = index.setdefault( token, { 'dev': None, 'pub': None } )
        if not slot.get( kind ):
            slot[kind] = path

    try:
        for name in sorted( cuppa_env.get( 'dependencies' ) or {} ):
            factory = cuppa_env['dependencies'][name]
            dependency = getattr( factory, '__self__', factory )
            path = develop.configured_develop( dependency, cuppa_env )
            if not path or not os.path.isdir( path ):
                continue
            remember( name, 'dev', path )
            package = getattr( dependency, '_package', None )
            if package:
                remember( package, 'dev', path )
            short = getattr( dependency, '_name', None )
            if short:
                remember( short, 'dev', path )
    except Exception:
        pass

    try:
        root = package_cascade.publisher_lookup_root( cuppa_env )
    except Exception:
        root = None
    if root and os.path.isdir( root ):
        try:
            names = sorted( os.listdir( root ) )
        except OSError:
            names = []
        for name in names:
            if name.startswith( '.' ):
                continue
            path = os.path.join( root, name )
            if package_cascade._looks_like_publisher_tree( path ):
                remember( name, 'pub', path )
                # Meet nest / registry aliases that differ only by - vs _.
                remember( name.replace( '-', '_' ), 'pub', path )
                remember( name.replace( '_', '-' ), 'pub', path )

    return index


def _aliases_for_identity_node( node ):
    """Names that may match a develop / publisher index entry for one identity.

    Includes hyphen/underscore package variants so nest ``requires`` identities
    (``google_cloud_cpp``) meet publisher folders (``google-cloud-cpp``).
    """
    aliases = []
    for key in (
            node.get( 'registry_name' ),
            node.get( 'short_name' ),
            node.get( 'label_name' ),
            node.get( 'family_key' ),
            node.get( 'label' ),
    ):
        if not key:
            continue
        text = str( key ).strip()
        # Drop compact mark+path suffixes if label was already rewritten.
        if text.startswith( '[' ) or ' [' in text:
            text = text.split( ' [', 1 )[0].strip()
        if not text or text in aliases:
            continue
        aliases.append( text )
    expanded = []
    for alias in aliases:
        for variant in (
                alias,
                alias.replace( '-', '_' ),
                alias.replace( '_', '-' ),
        ):
            if variant and variant not in expanded:
                expanded.append( variant )
    return expanded


def _lookup_working_copies( index, aliases ):
    develop_path = None
    publisher_path = None
    for alias in aliases:
        slot = index.get( alias ) or {}
        if not develop_path and slot.get( 'dev' ):
            develop_path = slot['dev']
        if not publisher_path and slot.get( 'pub' ):
            publisher_path = slot['pub']
        if develop_path and publisher_path:
            break
    return develop_path, publisher_path


def apply_list_location_overlay( tree, cuppa_env, compact=False ):
    """Overlay working-copy paths for ``--list-location`` (non-storage).

    Verbose (``compact=False``): replace identity LOCATION with
    ``[dev]|[pub] <path>``. Compact: rewrite the DEPENDENCY identity label to
    ``name [dev]|[pub] <path>`` (replacing bracket detail, or appending when
    there was none) and leave LOCATION empty so the column stays unused.

    Returns ``(painted, painted_dev, painted_pub)``. No-op for
    ``--list-location=storage`` (default).
    """
    mode = dependency_identity.normalise_list_location(
            cuppa_env.get( 'list_location' )
    )
    if mode == 'storage' or not tree:
        return False, False, False

    develop_enabled = bool( cuppa_env.get( 'develop' ) )
    index = _working_copy_index( cuppa_env )
    painted = False
    painted_dev = False
    painted_pub = False

    def walk( node ):
        nonlocal painted, painted_dev, painted_pub
        if not isinstance( node, dict ):
            return
        if node.get( 'kind' ) == 'identity':
            develop_path, publisher_path = _lookup_working_copies(
                    index, _aliases_for_identity_node( node )
            )
            path, kind = dependency_identity.choose_working_copy_location(
                    mode, develop_path, publisher_path, develop_enabled,
            )
            if path and kind:
                display = storage.display_path( path )
                marked = dependency_identity.with_working_copy_mark(
                        display, kind
                )
                node['working_copy_kind'] = kind
                node['working_copy_path'] = path
                if compact:
                    name = (
                            node.get( 'label_name' )
                            or node.get( 'registry_name' )
                            or node.get( 'short_name' )
                            or node.get( 'label' )
                            or ''
                    )
                    node['label'] = '{} {}'.format( name, marked ).strip()
                    node['label_name'] = name
                    node['label_detail'] = None
                    node['compact_wc_location'] = marked
                    node['location'] = ''
                else:
                    node['location'] = marked
                    node.pop( 'compact_wc_location', None )
                painted = True
                if kind == 'dev':
                    painted_dev = True
                else:
                    painted_pub = True
        for child in node.get( 'children' ) or []:
            walk( child )

    for section in tree.get( 'sections' ) or tree.get( 'children' ) or []:
        walk( section )
    return painted, painted_dev, painted_pub


def emit_location_unqualified_duplicate_hints( out=None ):
    """If Location warned about stem/@branch pairs, print the wipe dry-run once.

    Call after the command's main report/footer (same placement as
    ``--list-dependencies``), once resolve has already fired any Location warnings.
    Writes to stdout so the advice remains visible under SCons ``-Q``.
    ``--list-dependencies`` merges and prints the same hint itself.
    """
    from cuppa.location import Location
    out = ensure_report_stream( out )
    tokens = Location.take_unqualified_duplicate_wipe_tokens()
    write_unqualified_duplicate_wipe_hint(
            out, tokens, see_earlier_warnings=bool( tokens )
    )


def normalise_list_scope( scope ):
    scope = ( scope or 'all' )
    if isinstance( scope, ( list, tuple ) ):
        scope = scope[0] if scope else 'all'
    scope = str( scope ).strip().lower()
    if scope not in _LIST_SCOPES:
        return 'all'
    return scope


def _list_identity_key( row ):
    """Group key matching ``dependency_tree.build_tree`` / downloads identity grouping."""
    return dependency_identity.list_identity_key( row )


def _referenced_identity_keys( rows ):
    keys = set()
    for row in rows:
        if row.get( 'state' ) in dependency_tree.REFERENCED_STATES:
            keys.add( _list_identity_key( row ) )
    return keys


def _grouping_for_scope( scope ):
    """``usage`` (used/unused) vs ``identity`` (referenced/unreferenced)."""
    if scope in ( 'all', 'compact' ):
        return 'usage'
    return 'identity'


def _section_label_for_scope( scope ):
    """Which tree section to keep when scope is not a both-sections view."""
    if scope == 'compact':
        return 'used'
    if scope in ( 'referenced', 'unreferenced' ):
        return scope
    return None


def _filter_rows_for_scope( rows, scope ):
    """Return rows for a list scope (Option A).

    ``all`` / ``resolve`` keep every row (grouping differs). ``compact`` keeps
    resolve-bound leaves only. ``referenced`` / ``unreferenced`` use resolve-identity
    membership (unused siblings stay with a referenced identity).
    """
    if scope in ( 'all', 'resolve' ):
        return list( rows )
    if scope == 'compact':
        states = _LIST_SCOPE_STATES['compact']
        return [ row for row in rows if row.get( 'state' ) in states ]
    referenced_keys = _referenced_identity_keys( rows )
    if scope == 'referenced':
        return [
                row for row in rows
                if _list_identity_key( row ) in referenced_keys
        ]
    if scope == 'unreferenced':
        return [
                row for row in rows
                if _list_identity_key( row ) not in referenced_keys
        ]
    return list( rows )


def apply_list_scope( data, scope, tree_builder=None ):
    """Filter listing data for Option A scopes.

    Used by ``--list-dependencies`` and ``--list-downloads``. Rebuilds the hierarchical
    tree and size rollups so text and JSON stay consistent.
    """
    scope = normalise_list_scope( scope )
    grouping = _grouping_for_scope( scope )
    rows = _filter_rows_for_scope( data.get( 'rows' ) or [], scope )
    filtered = dict( data )
    filtered['rows'] = rows
    filtered['scope'] = scope
    filtered['grouping'] = grouping
    # Tokens are computed before the scope filter. Used-only compact hides unused
    # siblings, so do not advertise wipe candidates the tree cannot show.
    if 'unqualified_duplicate_tokens' in data:
        if scope == 'compact':
            filtered['unqualified_duplicate_tokens'] = []
        else:
            filtered['unqualified_duplicate_tokens'] = list(
                    data.get( 'unqualified_duplicate_tokens' ) or []
            )

    downloads_listing = (
            'archive_count' in data
            or any( row.get( 'role' ) in ( 'archive', 'product' ) for row in rows )
            or any(
                    row.get( 'role' ) in ( 'archive', 'product' )
                    for row in ( data.get( 'rows' ) or [] )
            )
    )
    if tree_builder is None:
        if downloads_listing:
            tree_builder = dependency_downloads.build_downloads_tree
        else:
            tree_builder = dependency_tree.build_tree

    tree = tree_builder( rows, grouping=grouping )
    section_label = _section_label_for_scope( scope )
    if section_label is not None:
        tree = {
            'sections': [
                section for section in ( tree.get( 'sections' ) or [] )
                if section.get( 'label' ) == section_label and section.get( 'children' )
            ],
            'grouping': grouping,
        }
    filtered['tree'] = tree

    # compact is used-only (no unreferenced-state siblings). Identity ``referenced``
    # still carries unused siblings, so keep counting their reclaimable bytes.
    used_only = scope == 'compact'
    if downloads_listing:
        filtered['archive_count'] = sum(
                1 for row in rows if row.get( 'role' ) == 'archive'
        )
        filtered['total_bytes'] = sum(
                int( row.get( 'size_bytes' ) or 0 )
                for row in rows if row.get( 'role' ) == 'archive'
        )
        if used_only:
            filtered['unreferenced_bytes'] = 0
        else:
            filtered['unreferenced_bytes'] = sum(
                    int( row.get( 'size_bytes' ) or 0 )
                    for row in rows
                    if row.get( 'role' ) == 'archive' and row.get( 'state' ) == 'unreferenced'
            )
        return filtered

    filtered['total_bytes'] = sum( int( row.get( 'size_bytes' ) or 0 ) for row in rows )
    if used_only:
        filtered['unreferenced_bytes'] = 0
    else:
        filtered['unreferenced_bytes'] = sum(
                int( row.get( 'size_bytes' ) or 0 )
                for row in rows if row.get( 'state' ) == 'unreferenced'
        )
    filtered['missing_count'] = sum( 1 for row in rows if row.get( 'state' ) == 'missing' )
    filtered['has_download_marks'] = any( row.get( 'has_download' ) for row in rows )
    return filtered


def apply_list_dependencies_scope( data, scope ):
    """Backward-compatible name for dependency-tree ``apply_list_scope``."""
    return apply_list_scope( data, scope, tree_builder=dependency_tree.build_tree )

COLUMNS = [
    ( 'size', 'SIZE' ),
    ( 'type', 'TYPE' ),
    ( 'dependency', 'DEPENDENCY' ),
    ( 'qualifier', 'VERSION / BRANCH' ),
    ( 'tool_variant', 'TOOLCHAIN VARIANT' ),
    ( 'last_used', 'LAST USED' ),
    ( 'state', 'STATE' ),
]


def _last_used_epoch( iso_stamp ):
    if not iso_stamp:
        return None
    from datetime import datetime, timezone
    try:
        when = datetime.strptime(
                iso_stamp.replace( 'Z', '' ), '%Y-%m-%dT%H:%M:%S'
        ).replace( tzinfo=timezone.utc )
    except ValueError:
        return None
    return when.timestamp()


def _resolve_last_used_epoch( entry ):
    """Inventory resolve stamp only — never ``first_seen`` or path mtime."""
    if not entry or entry.get( 'last_used_source' ) != 'resolve':
        return None
    return _last_used_epoch( entry.get( 'last_used' ) )


def _age_epoch_for_entry( entry, path ):
    """Age for the LAST USED column.

    Prefer inventory ``last_used`` only when it was stamped by a real resolve
    (``last_used_source == 'resolve'``). Listing must not invent usage dates —
    fall back to the directory mtime (when the tree was written / last changed
    on disk). Never use ``first_seen`` (inventory creation time).
    """
    epoch = _resolve_last_used_epoch( entry )
    if epoch is not None:
        return epoch
    try:
        return os.path.getmtime( path )
    except OSError:
        return None


def _format_age_epoch( epoch ):
    if epoch is None:
        return '-'
    return storage.relative_age( epoch )


def _requires_entries_for_path( path, storage_type ):
    """Return normalised requires dicts from the traveling package manifest, if any."""
    if storage_type != 'gitlab' or not path or not os.path.isdir( path ):
        return []
    from cuppa.package_managers.cuppa_publish_manifest import read_traveling_manifest

    document = read_traveling_manifest( path )
    if not document:
        return []
    return list( document.get( 'dependencies' ) or [] )


def _enrich_path( path, described ):
    return dependency_identity.enrich_described( path, dict( described ) )


# Reclaim modes are mutually exclusive (same groups as
# ``dependency_removal.conflicting_dependency_modes``).
_REFUSED_WITH_REMOVE = (
        "--purge-dependencies",
        "--purge-all-dependencies",
        "--wipe-dependencies",
        "--force-wipe-all-dependencies",
        "--force-wipe-dependencies",
        "--force-wipe-unreferenced-dependencies",
)
_REFUSED_WITH_PURGE = (
        "--remove-dependencies",
        "--remove-all-dependencies",
        "--wipe-dependencies",
        "--force-wipe-all-dependencies",
        "--force-wipe-dependencies",
        "--force-wipe-unreferenced-dependencies",
)
_REFUSED_WITH_WIPE = (
        "--remove-dependencies",
        "--remove-all-dependencies",
        "--purge-dependencies",
        "--purge-all-dependencies",
        "--force-wipe-dependencies",
        "--force-wipe-unreferenced-dependencies",
)
_REFUSED_WITH_FORCE_WIPE = (
        "--remove-dependencies",
        "--remove-all-dependencies",
        "--purge-dependencies",
        "--purge-all-dependencies",
        "--wipe-dependencies",
        "--force-wipe-all-dependencies",
        "--force-wipe-unreferenced-dependencies",
)
_REFUSED_WITH_FORCE_WIPE_UNREF = (
        "--remove-dependencies",
        "--remove-all-dependencies",
        "--purge-dependencies",
        "--purge-all-dependencies",
        "--wipe-dependencies",
        "--force-wipe-all-dependencies",
        "--force-wipe-dependencies",
)


def add_dependency_action_options( add_option ):
    add_option(
            "--list-dependencies",
            dest="list_dependencies",
            action="store_true",
            topics=( "dependencies", ),
            topic_order=10,
            help_spec={
                    "prose": (
                            "List dependency trees under the dependencies "
                            "root and exit."
                    ),
                    "related": (
                            {
                                    "flag": "--list-format",
                                    "choices": ( "text", "verbose", "json" ),
                                    "blurb": "Output format for this listing.",
                            },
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
                                            "Section filtering for dependency "
                                            "and download listings."
                                    ),
                            },
                            {
                                    "flag": "--list-location",
                                    "blurb": (
                                            "Working-copy LOCATION overlay for "
                                            "this listing."
                                    ),
                            },
                            {
                                    "flag": "--exact-sizes",
                                    "blurb": (
                                            "Force a full remeasure of every "
                                            "dependency tree size."
                                    ),
                            },
                    ),
                    "examples": ( "--list-dependencies", ),
            },
    )
    add_option(
            "--list-downloads",
            dest="list_downloads",
            action="store_true",
            topics=( "dependencies", ),
            topic_order=20,
            help_spec={
                    "prose": (
                            "List cached archives under the downloads root "
                            "(and the trees they feed) and exit."
                    ),
                    "related": (
                            {
                                    "flag": "--list-format",
                                    "choices": ( "text", "verbose", "json" ),
                                    "blurb": "Output format for this listing.",
                            },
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
                                            "Section filtering for dependency "
                                            "and download listings."
                                    ),
                            },
                    ),
                    "examples": ( "--list-downloads", ),
            },
    )
    add_option(
            "--list-scope",
            dest="list_scope",
            choices=(
                    "all",
                    "resolve",
                    "referenced",
                    "unreferenced",
                    "compact",
            ),
            nargs=1,
            action="store",
            topics=( "dependencies", ),
            topic_order=30,
            help_spec={
                    "overview": (
                            "Which part --list-dependencies and "
                            "--list-downloads show. Orthogonal to "
                            "--list-format and --list-location. Ignored by "
                            "--list-builds and --list-develop."
                    ),
                    "choice_help": (
                            (
                                    "all",
                                    "default",
                                    "Referenced then unreferenced storage.",
                            ),
                            (
                                    "resolve",
                                    None,
                                    "Referenced then unreferenced; unused "
                                    "siblings stay under referenced "
                                    "identities.",
                            ),
                            (
                                    "referenced",
                                    None,
                                    "Resolved identities, including unused "
                                    "sibling leaves.",
                            ),
                            (
                                    "unreferenced",
                                    None,
                                    "Orphaned storage not selected by the "
                                    "current resolve.",
                            ),
                            (
                                    "compact",
                                    None,
                                    "Referenced identities narrowed to "
                                    "leaves selected by the current resolve.",
                            ),
                    ),
                    "related": (
                            {
                                    "flag": "--list-format",
                                    "choices": ( "text", "verbose", "json" ),
                                    "blurb": (
                                            "Presentation format (independent "
                                            "of scope)."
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
    )
    add_option(
            "--list-location",
            dest="list_location",
            choices=dependency_identity.LIST_LOCATION_CHOICES,
            nargs=1,
            action="store",
            default="storage",
            topics=( "dependencies", ),
            topic_order=40,
            help_spec={
                    "overview": (
                            "Working-copy overlay for --list-dependencies. "
                            "Compact text puts the mark and path on the "
                            "identity DEPENDENCY label; verbose keeps a "
                            "LOCATION column. Orthogonal to --list-format "
                            "and --list-scope. Ignored by --list-downloads "
                            "and other list reports."
                    ),
                    "choice_help": (
                            (
                                    "storage",
                                    "default",
                                    "Registry / URL / extract LOCATION when "
                                    "verbose.",
                            ),
                            (
                                    "publishers",
                                    None,
                                    "[pub] forest path under "
                                    "--publisher-root.",
                            ),
                            (
                                    "develop",
                                    None,
                                    "[dev] configured develop= path.",
                            ),
                            (
                                    "active",
                                    None,
                                    "Develop when --develop is on, else "
                                    "publishers, else storage.",
                            ),
                    ),
            },
    )
    add_option(
            "--list-dependencies-scope",
            dest="list_dependencies_scope",
            choices=(
                    "all",
                    "resolve",
                    "referenced",
                    "unreferenced",
                    "compact",
            ),
            nargs=1,
            action="store",
            topics=( "dependencies", ),
            topic_order=45,
            help_spec={
                    # Alias prose folds this spelling under --list-scope.
                    "prose": "Deprecated alias for --list-scope.",
            },
    )
    add_option(
            "--exact-sizes",
            dest="exact_sizes",
            action="store_true",
            topics=( "dependencies", ),
            topic_order=50,
            help_spec={
                    "prose": (
                            "Force a full remeasure of every dependency tree "
                            "size (updates the inventory). Without this flag, "
                            "--list-dependencies still upgrades missing or "
                            "estimated sizes to exact on first encounter."
                    ),
            },
    )
    add_option(
            "--refresh-downloads",
            dest="refresh_downloads",
            nargs="?",
            action="store",
            type="string",
            const="",
            default=None,
            metavar="NAMES",
            topics=( "dependencies", ),
            topic_order=60,
            help_spec={
                    "prose": (
                            "Re-fetch GitLab package archives (and re-extract) "
                            "for this configure so same-version registry "
                            "overwrites are not sticky. Bare flag = all "
                            "project-used GitLab package dependencies; NAMES = "
                            "comma-separated Cuppa dependency names (or "
                            "registry package names). Skips deps using "
                            "--develop / a local stage. Does not delete under "
                            "-n/--no-exec. Complements "
                            "--purge-dependencies / --wipe-dependencies; does "
                            "not replace them."
                    ),
                    "refused_with": ( "--offline", ),
                    "examples": (
                            "--refresh-downloads",
                            "--refresh-downloads=protobuf,abseil_cpp",
                    ),
            },
    )
    add_option(
            "--remove-dependencies",
            dest="remove_dependencies",
            type="string",
            nargs=1,
            action="store",
            metavar="DEPENDENCY_LIST",
            topics=( "dependencies", ),
            topic_order=200,
            help_spec={
                    "prose": (
                            "Remove named project-used dependencies for the "
                            "current selection (comma-separated names or "
                            "dependency tokens), then exit. Matching downloads "
                            "and deliberately retained extracts stay."
                    ),
                    "refused_with": _REFUSED_WITH_REMOVE,
                    "related": (
                            {
                                    "flag": "--deep-clean",
                                    "blurb": (
                                            "Cold rebuild of the current "
                                            "selection without wiping "
                                            "dependency extracts."
                                    ),
                            },
                            {
                                    "flag": "--purge-dependencies",
                                    "blurb": (
                                            "Same as remove plus matching "
                                            "downloads."
                                    ),
                            },
                            {
                                    "flag": "--wipe-dependencies",
                                    "blurb": (
                                            "Also delete retained extracts so "
                                            "the next build re-fetches."
                                    ),
                            },
                    ),
                    "examples": ( "--remove-dependencies=boost,fmt", ),
            },
    )
    add_option(
            "--remove-all-dependencies",
            dest="remove_all_dependencies",
            action="store_true",
            topics=( "dependencies", ),
            topic_order=210,
            help_spec={
                    "prose": (
                            "Remove every project-used dependency for the "
                            "current selection, then exit."
                    ),
                    "refused_with": _REFUSED_WITH_REMOVE,
            },
    )
    add_option(
            "--purge-dependencies",
            dest="purge_dependencies",
            type="string",
            nargs=1,
            action="store",
            metavar="DEPENDENCY_LIST",
            topics=( "dependencies", ),
            topic_order=220,
            help_spec={
                    "prose": (
                            "Remove named project-used dependencies and their "
                            "matching downloads for the current selection, "
                            "then exit. Source/archive extracts that "
                            "storage_clean preserves stay."
                    ),
                    "refused_with": _REFUSED_WITH_PURGE,
                    "examples": ( "--purge-dependencies=fmt", ),
            },
    )
    add_option(
            "--purge-all-dependencies",
            dest="purge_all_dependencies",
            action="store_true",
            topics=( "dependencies", ),
            topic_order=230,
            help_spec={
                    "prose": (
                            "Remove every project-used dependency and matching "
                            "downloads for the current selection, then exit."
                    ),
                    "refused_with": _REFUSED_WITH_PURGE,
            },
    )
    add_option(
            "--wipe-dependencies",
            dest="wipe_dependencies",
            type="string",
            nargs=1,
            action="store",
            metavar="DEPENDENCY_LIST",
            topics=( "dependencies", ),
            topic_order=240,
            help_spec={
                    "prose": (
                            "Clear-down named project-used dependency extracts "
                            "and matching downloads for the current selection, "
                            "then exit. Unlike purge, archive extracts are "
                            "deleted too so the next build re-fetches. For "
                            "specific versions or branches from the list tree, "
                            "use --force-wipe-dependencies."
                    ),
                    "refused_with": _REFUSED_WITH_WIPE,
                    "examples": ( "--wipe-dependencies=boost", ),
            },
    )
    add_option(
            "--force-wipe-all-dependencies",
            dest="force_wipe_all_dependencies",
            action="store_true",
            topics=( "dependencies", ),
            topic_order=250,
            help_spec={
                    "prose": (
                            "Power tool: clear-down every project-used "
                            "dependency extract and matching downloads for "
                            "the current selection, then exit (not "
                            "unreferenced leftovers)."
                    ),
                    "refused_with": _REFUSED_WITH_WIPE,
            },
    )
    add_option(
            "--force-wipe-dependencies",
            dest="force_wipe_dependencies",
            type="string",
            nargs=1,
            action="store",
            metavar="TOKEN_LIST",
            topics=( "dependencies", ),
            topic_order=260,
            help_spec={
                    "prose": (
                            "Power tool: clear-down list-tree leaves by "
                            "[selector]name/qualifier (for example "
                            "[source]boost/1.8*, fmt/@11.1.1, or widget/@) "
                            "and matching downloads, regardless of "
                            "referenced/unreferenced/in use, then exit."
                    ),
                    "refused_with": _REFUSED_WITH_FORCE_WIPE,
                    "examples": (
                            "--force-wipe-dependencies=[source]boost/1.8*",
                            "--force-wipe-dependencies=fmt/@11.1.1",
                    ),
            },
    )
    add_option(
            "--force-wipe-unreferenced-dependencies",
            dest="force_wipe_unreferenced_dependencies",
            action="store_true",
            topics=( "dependencies", ),
            topic_order=270,
            help_spec={
                    "prose": (
                            "Power tool: clear-down every dependency tree and "
                            "matching download this resolve marks as "
                            "unreferenced (orphans), then exit."
                    ),
                    "refused_with": _REFUSED_WITH_FORCE_WIPE_UNREF,
            },
    )


def process_dependency_action_options( cuppa_env ):
    cuppa_env['list_dependencies'] = bool( cuppa_env.get_option( 'list_dependencies' ) )
    cuppa_env['list_downloads'] = bool( cuppa_env.get_option( 'list_downloads' ) )
    raw_refresh = cuppa_env.get_option( 'refresh_downloads' )
    if isinstance( raw_refresh, ( list, tuple ) ):
        raw_refresh = raw_refresh[0] if raw_refresh else None
    # None = flag absent; '' = bare flag (all packages); 'a,b' = selective.
    cuppa_env['refresh_downloads'] = raw_refresh
    if raw_refresh is not None:
        from cuppa.package_managers.gitlab import begin_refresh_downloads_session
        begin_refresh_downloads_session( raw_refresh )
    cuppa_env['exact_sizes'] = bool( cuppa_env.get_option( 'exact_sizes' ) )
    cuppa_env['remove_all_dependencies'] = bool( cuppa_env.get_option( 'remove_all_dependencies' ) )
    cuppa_env['purge_all_dependencies'] = bool( cuppa_env.get_option( 'purge_all_dependencies' ) )
    cuppa_env['force_wipe_all_dependencies'] = bool(
            cuppa_env.get_option( 'force_wipe_all_dependencies' )
    )
    cuppa_env['force_wipe_unreferenced_dependencies'] = bool(
            cuppa_env.get_option( 'force_wipe_unreferenced_dependencies' )
    )
    remove = cuppa_env.get_option( 'remove_dependencies' )
    if isinstance( remove, ( list, tuple ) ):
        remove = remove[0] if remove else None
    cuppa_env['remove_dependencies'] = remove
    purge = cuppa_env.get_option( 'purge_dependencies' )
    if isinstance( purge, ( list, tuple ) ):
        purge = purge[0] if purge else None
    cuppa_env['purge_dependencies'] = purge
    wipe = cuppa_env.get_option( 'wipe_dependencies' )
    if isinstance( wipe, ( list, tuple ) ):
        wipe = wipe[0] if wipe else None
    cuppa_env['wipe_dependencies'] = wipe
    force_wipe = cuppa_env.get_option( 'force_wipe_dependencies' )
    if isinstance( force_wipe, ( list, tuple ) ):
        force_wipe = force_wipe[0] if force_wipe else None
    cuppa_env['force_wipe_dependencies'] = force_wipe
    def _scope_option( name ):
        value = cuppa_env.get_option( name )
        if isinstance( value, ( list, tuple ) ):
            value = value[0] if value else None
        return value

    scope = normalise_list_scope(
            _scope_option( 'list_scope' ) or _scope_option( 'list_dependencies_scope' )
    )
    cuppa_env['list_scope'] = scope
    cuppa_env['list_dependencies_scope'] = scope
    cuppa_env['list_location'] = dependency_identity.normalise_list_location(
            _scope_option( 'list_location' )
    )


def wants_dependency_action( cuppa_env ):
    return bool(
        cuppa_env.get( 'list_dependencies' )
        or cuppa_env.get( 'list_downloads' )
        or cuppa_env.get( 'remove_dependencies' )
        or cuppa_env.get( 'remove_all_dependencies' )
        or cuppa_env.get( 'purge_dependencies' )
        or cuppa_env.get( 'purge_all_dependencies' )
        or cuppa_env.get( 'wipe_dependencies' )
        or cuppa_env.get( 'force_wipe_dependencies' )
        or cuppa_env.get( 'force_wipe_all_dependencies' )
        or cuppa_env.get( 'force_wipe_unreferenced_dependencies' )
    )


def _dependencies_root( cuppa_env ):
    root = cuppa_env.get( 'dependencies_root' )
    if not root:
        raise storage.StorageError( "dependencies_root is not configured" )
    if not os.path.isabs( root ):
        root = os.path.abspath( os.path.join( cuppa_env['sconstruct_dir'], root ) )
    return root


def _isdir( path ):
    return os.path.isdir( path ) and not os.path.islink( path )


def _walk_dependency_trees( dependencies_root ):
    """Yield ownership-unit directories under the root — never nested source folders.

    Layouts recognised:

    - ``<tool_variant>/<package>/<version>/`` — GitLab / Boost package extracts
    - ``conan/<name>/<fingerprint>/`` — Conan consumer installs
    - ``toolchains/<identity>/<qualifier>/`` — fetched compiler installs
    - anything else at the top level (``git_*``, archive folders, …) — one row per
      top-level directory; do not recurse into VCS trees
    """
    if not os.path.isdir( dependencies_root ):
        return

    skip_names = { dependency_inventory.INVENTORY_DIR_NAME }

    for name in sorted( os.listdir( dependencies_root ) ):
        if name in skip_names or name.startswith( '.' ):
            continue
        top = os.path.join( dependencies_root, name )
        if not _isdir( top ):
            continue

        if name == 'conan':
            for dep_name in sorted( os.listdir( top ) ):
                dep_dir = os.path.join( top, dep_name )
                if not _isdir( dep_dir ):
                    continue
                for fingerprint in sorted( os.listdir( dep_dir ) ):
                    finger_dir = os.path.join( dep_dir, fingerprint )
                    if _isdir( finger_dir ):
                        yield finger_dir
            continue

        if name == 'toolchains':
            # toolchains/<identity>/<qualifier>/ (e.g. toolchains/clang/profiles_…)
            for identity in sorted( os.listdir( top ) ):
                identity_dir = os.path.join( top, identity )
                if not _isdir( identity_dir ):
                    continue
                for qualifier in sorted( os.listdir( identity_dir ) ):
                    extract_dir = os.path.join( identity_dir, qualifier )
                    if _isdir( extract_dir ):
                        yield extract_dir
            continue

        if dependency_storage.looks_like_tool_variant_dir( name ):
            for package in sorted( os.listdir( top ) ):
                package_dir = os.path.join( top, package )
                if not _isdir( package_dir ):
                    continue
                versions = [
                    v for v in sorted( os.listdir( package_dir ) )
                    if _isdir( os.path.join( package_dir, v ) )
                ]
                if versions:
                    for version in versions:
                        yield os.path.join( package_dir, version )
                else:
                    # Incomplete package tree — still report the package folder.
                    yield package_dir
            continue

        # Location / archive trees: the top-level folder is the ownership unit.
        yield top


def _backfill_gitlab_remote_locations( rows, dependencies_root, by_path ):
    """Fill missing GitLab ``remote_location`` from known registry URLs.

    Disk layout alone cannot invent the registry host/project path. Fill gaps in order:

    1. Same-package sibling — any version of package *P* with a URL supplies the base for
       other versions of *P* (version segment substituted).
    2. Shared registry — when every known GitLab URL shares one registry prefix (typical for
       a company dependencies root), unreferenced packages that were never resolved in this
       listing still get ``{registry}/{package}/{version}``.

    Inferred URLs are written back to the inventory so later listings keep them.
    """
    templates = {}
    remotes = []
    for row in rows:
        if row.get( 'type' ) != 'gitlab':
            continue
        remote = row.get( 'remote_location' )
        if not remote:
            continue
        remotes.append( remote )
        package, _version = dependency_identity.gitlab_package_from_remote( remote )
        if package and package not in templates:
            templates[package] = remote
    if by_path:
        for entry in by_path.values():
            if entry.get( 'type' ) != 'gitlab':
                continue
            remote = entry.get( 'remote_location' ) or entry.get( 'source_url' )
            if not remote:
                continue
            remotes.append( remote )
            package, _version = dependency_identity.gitlab_package_from_remote( remote )
            if package and package not in templates:
                templates[package] = remote

    registry_bases = set()
    for remote in remotes:
        base = dependency_identity.gitlab_registry_base( remote )
        if base:
            registry_bases.add( base )
    shared_registry = next( iter( registry_bases ) ) if len( registry_bases ) == 1 else None

    if not templates and not shared_registry:
        return

    def _persist( row, remote ):
        row['remote_location'] = remote
        path = row.get( 'path' )
        if not path or not by_path:
            return
        real = storage.real_path( path ) if os.path.exists( path ) else path
        entry = by_path.get( real )
        if entry is None or entry.get( 'remote_location' ):
            return
        entry['remote_location'] = remote
        try:
            dependency_inventory.write_entry(
                    dependencies_root, entry, key=entry.get( '_key' )
            )
        except storage.StorageError:
            pass

    for row in rows:
        if row.get( 'type' ) != 'gitlab' or row.get( 'remote_location' ):
            continue
        package, path_version = dependency_identity.gitlab_package_from_path(
                row.get( 'path' ) or ''
        )
        if not package:
            package = row.get( 'short_name' )
        version = row.get( 'qualifier' )
        if version in ( None, '', '-' ):
            version = path_version
        if not package or not version:
            continue
        remote = None
        template = templates.get( package )
        if template:
            remote = dependency_identity.gitlab_remote_for_version( template, version )
        elif shared_registry:
            remote = dependency_identity.gitlab_remote_for_package_version(
                    shared_registry, package, version
            )
        if remote:
            _persist( row, remote )


def _collect_rows( construct, cuppa_env, names=None, out=None ):
    dependencies_root = _dependencies_root( cuppa_env )
    downloads_root = cuppa_env.get( 'downloads_root' ) or cuppa_env.get( 'cache_root' )
    exact = bool( cuppa_env.get( 'exact_sizes' ) )
    sconstruct_dir = cuppa_env.get( 'sconstruct_dir' )

    if names is None:
        names = dependency_storage.default_dependency_names( cuppa_env )
    selections = dependency_storage.selection_build_envs( construct, cuppa_env )
    owned, skips = dependency_storage.resolve_named_dependencies(
            construct, cuppa_env, names, selections=selections
    )

    referenced = set()
    cached = set()
    for item in owned:
        if item.category == 'dependencies' and not item.develop:
            referenced.add( storage.real_path( item.path ) )
        elif item.category == 'cached':
            cached.add( storage.real_path( item.path ) )

    # Selected --toolchains= extracts under toolchains/ count as referenced for listing.
    referenced.update( dependency_storage.active_toolchain_extract_paths( cuppa_env ) )

    # Touch inventory for active dependency trees and develop-shadowed cached stems.
    for item in owned:
        if item.category not in ( 'dependencies', 'cached' ) or item.develop:
            continue
        if not os.path.isdir( item.path ):
            continue
        described = _enrich_path(
                item.path,
                {
                    'type': item.storage_type,
                    'dependency': item.dependency,
                    'qualifier': item.qualifier,
                    'tool_variant': item.tool_variant,
                },
        )
        try:
            dependency_inventory.touch_entry(
                    dependencies_root,
                    item.path,
                    storage_type=item.storage_type,
                    dependency=item.dependency,
                    qualifier=item.qualifier if item.qualifier is not None else described.get( 'qualifier' ),
                    tool_variant=item.tool_variant,
                    downloads=[
                        p.path for p in owned
                        if p.dependency == item.dependency and p.category == 'downloads'
                    ],
                    sconstruct_dir=sconstruct_dir,
                    exact_sizes=exact,
                    # Defer sizing to the refresh pass below (one exact walk per upgrade).
                    refresh_size=False,
                    # Listing must not stamp last_used — that is for real resolve/build use.
                    update_last_used=False,
                    short_name=described.get( 'short_name' ),
                    stem=described.get( 'stem' ),
                    source_url=described.get( 'source_url' ) or item.remote_location,
                    remote_location=item.remote_location or described.get( 'source_url' ),
            )
        except storage.StorageError as error:
            skips.append( dependency_storage.Skip(
                    dependency=item.dependency, reason=str( error )
            ) )

    by_path = {}
    for entry in dependency_inventory.load_all_entries( dependencies_root ):
        path = entry.get( 'path' )
        if not path:
            continue
        real = storage.real_path( path ) if os.path.exists( path ) else path
        # Drop pre-layout inventory for toolchains/ or toolchains/<id> (not ownership units).
        if dependency_storage.is_stale_toolchain_inventory_path( path, dependencies_root ):
            try:
                dependency_inventory.delete_entry_for_path( dependencies_root, path )
            except storage.StorageError:
                pass
            continue
        # Refresh type if an older entry lacks it, or still says archive under toolchains/.
        classified = dependency_storage.classify_storage_type( real, dependencies_root )
        if not entry.get( 'type' ) or (
                classified == 'toolchain' and entry.get( 'type' ) != 'toolchain'
        ):
            entry['type'] = classified
            entry['kind'] = classified
        by_path[real] = entry

    for path in _walk_dependency_trees( dependencies_root ):
        real = storage.real_path( path )
        described = _enrich_path(
                path,
                dependency_storage.describe_tree_path( path, dependencies_root ),
        )
        if real in by_path:
            # Ensure walked trees keep a current type classification and identity.
            existing = by_path[real]
            changed = False
            if existing.get( 'type' ) in ( None, '', 'unknown' ) or (
                    described.get( 'type' ) == 'toolchain'
                    and existing.get( 'type' ) != 'toolchain'
            ):
                existing['type'] = described['type']
                existing['kind'] = described['type']
                changed = True
            if described.get( 'type' ) == 'toolchain':
                if described.get( 'dependency' ):
                    existing['dependency'] = described['dependency']
                    changed = True
                if described.get( 'short_name' ):
                    existing['short_name'] = described['short_name']
                    existing['stem'] = described.get( 'stem' ) or described['short_name']
                    changed = True
                if described.get( 'qualifier' ):
                    existing['qualifier'] = described['qualifier']
                    changed = True
            old_short = existing.get( 'short_name' )
            new_short = described.get( 'short_name' )
            # Refresh when missing, or when an archive still carries the encoded folder.
            refresh_identity = bool( new_short ) and (
                    not old_short
                    or (
                        described.get( 'type' ) == 'archive'
                        and (
                            str( old_short ).startswith( 'https_' )
                            or old_short == existing.get( 'dependency' )
                        )
                    )
            )
            if refresh_identity:
                existing['short_name'] = new_short
                existing['stem'] = described.get( 'stem' )
                changed = True
            if described.get( 'qualifier' ) and existing.get( 'qualifier' ) in (
                    None, '', '-'
            ):
                existing['qualifier'] = described['qualifier']
                changed = True
            if described.get( 'source_url' ) and not existing.get( 'source_url' ):
                existing['source_url'] = described['source_url']
                changed = True
            if described.get( 'source_url' ) and not existing.get( 'remote_location' ):
                existing['remote_location'] = described['source_url']
                changed = True
            if changed:
                try:
                    dependency_inventory.write_entry(
                            dependencies_root, existing, key=existing.get( '_key' )
                    )
                except storage.StorageError:
                    pass
            continue
        try:
            entry = dependency_inventory.touch_entry(
                    dependencies_root,
                    path,
                    storage_type=described['type'],
                    dependency=described['dependency'],
                    qualifier=described['qualifier'],
                    tool_variant=described['tool_variant'],
                    exact_sizes=exact,
                    refresh_size=False,
                    update_last_used=False,
                    short_name=described.get( 'short_name' ),
                    stem=described.get( 'stem' ),
                    source_url=described.get( 'source_url' ),
                    remote_location=described.get( 'source_url' ),
            )
        except storage.StorageError:
            entry = {
                'path': real,
                'type': described['type'],
                'kind': described['type'],
                'dependency': described['dependency'],
                'qualifier': described['qualifier'],
                'tool_variant': described['tool_variant'],
                'short_name': described.get( 'short_name' ),
                'stem': described.get( 'stem' ),
                'source_url': described.get( 'source_url' ),
                'last_used': None,
                '_provisional': True,
            }
        by_path[real] = entry

    # Exact sizes: --exact-sizes forces every tree; otherwise upgrade missing/sampled
    # (and remasure stale entries) so listing never keeps a leading ~ estimate.
    rows = []
    total_bytes = 0
    unreferenced_bytes = 0
    missing_count = 0
    estimated = False
    row_paths = set()
    measure_queue = []
    for real, entry in sorted( by_path.items(), key=lambda item: (
            item[1].get( 'dependency' ) or '',
            item[1].get( 'qualifier' ) or '',
            item[1].get( 'tool_variant' ) or '',
            item[0],
    ) ):
        path = entry.get( 'path' ) or real
        if not os.path.isdir( path ):
            continue
        upgrade = dependency_inventory.size_should_upgrade_to_exact( entry )
        stale = dependency_inventory.size_needs_refresh( entry, path )
        if exact or upgrade or stale:
            measure_queue.append( ( real, entry, path, upgrade ) )

    if measure_queue and out is not None:
        lazy_upgrades = sum( 1 for _r, _e, _p, upgrade in measure_queue if upgrade )
        if exact:
            out.write( as_subdued(
                    "Measuring exact sizes for {} trees (--exact-sizes; "
                    "this may take a while)...".format( len( measure_queue ) )
            ) + "\n" )
        elif lazy_upgrades:
            out.write( as_subdued(
                    "Measuring exact sizes for {} trees "
                    "(missing or estimated inventory; this may take a while)...".format(
                            len( measure_queue )
                    )
            ) + "\n" )
        else:
            out.write( as_subdued(
                    "Refreshing sizes for {} changed trees...".format( len( measure_queue ) )
            ) + "\n" )

    measured_by_real = {}
    for real, entry, path, _upgrade in measure_queue:
        # Listing always writes exact sizes so estimates are not sticky.
        size_info = dependency_inventory.measure_size( path, exact=True )
        measured_by_real[real] = size_info
        if not entry.get( '_provisional' ):
            entry['size'] = size_info
            try:
                dependency_inventory.write_entry(
                        dependencies_root, entry, key=entry.get( '_key' )
                )
            except storage.StorageError:
                pass

    for real, entry in sorted( by_path.items(), key=lambda item: (
            item[1].get( 'dependency' ) or '',
            item[1].get( 'qualifier' ) or '',
            item[1].get( 'tool_variant' ) or '',
            item[0],
    ) ):
        path = entry.get( 'path' ) or real
        if not os.path.isdir( path ):
            continue
        size_info = measured_by_real.get( real ) or entry.get( 'size' )
        if not size_info:
            size_info = dependency_inventory.measure_size( path, exact=True )
            if not entry.get( '_provisional' ):
                entry['size'] = size_info
                try:
                    dependency_inventory.write_entry(
                            dependencies_root, entry, key=entry.get( '_key' )
                    )
                except storage.StorageError:
                    pass
        bytes_ = int( ( size_info or {} ).get( 'bytes' ) or 0 )
        total_bytes += bytes_
        if real in referenced:
            state = 'referenced'
        elif real in cached:
            # Present under --develop: registry identity known, checkout is the working copy.
            state = 'cached'
        else:
            state = 'unreferenced'
        if state == 'unreferenced':
            unreferenced_bytes += bytes_
        if ( size_info or {} ).get( 'method' ) == 'sampled':
            estimated = True

        storage_type = entry.get( 'type' ) or entry.get( 'kind' ) or 'unknown'
        dependency_name = entry.get( 'dependency' ) or '-'
        # Prefer registry name from resolve when the walk only had the encoded folder.
        if real in cached or real in referenced:
            for item in owned:
                if storage.real_path( item.path ) == real and item.dependency:
                    dependency_name = item.dependency
                    if item.qualifier is not None or item.category == 'cached':
                        entry['qualifier'] = item.qualifier
                    break

        if (
                not entry.get( 'short_name' )
                or (
                    storage_type == 'archive'
                    and str( entry.get( 'short_name' ) or '' ).startswith( 'https_' )
                )
        ):
            described = _enrich_path( path, {
                'type': storage_type,
                'dependency': dependency_name,
                'qualifier': entry.get( 'qualifier' ),
                'tool_variant': entry.get( 'tool_variant' ),
            } )
            entry['short_name'] = described.get( 'short_name' )
            entry['stem'] = described.get( 'stem' )
            if described.get( 'source_url' ):
                entry['source_url'] = described.get( 'source_url' )
                if not entry.get( 'remote_location' ):
                    entry['remote_location'] = described.get( 'source_url' )
            if described.get( 'qualifier' ) and entry.get( 'qualifier' ) in (
                    None, '', '-'
            ):
                entry['qualifier'] = described['qualifier']

        age_epoch = _age_epoch_for_entry( entry, path )
        remote_location = None
        package_archive = None
        version_bound = None
        for item in owned:
            if storage.real_path( item.path ) == real and item.remote_location:
                remote_location = item.remote_location
            # Tip bound stamps only the resolve-selected concrete version — not
            # unused sibling extracts under the same package identity.
            if (
                    item.dependency == dependency_name
                    and getattr( item, 'version_bound', None )
                    and version_bound is None
                    and str( item.qualifier or '' ) == str(
                            entry.get( 'qualifier' ) or ''
                    )
            ):
                version_bound = item.version_bound
            if (
                    item.dependency == dependency_name
                    and item.category == 'downloads'
                    and item.path
            ):
                name = os.path.basename( item.path.rstrip( '\\/' ) )
                tool = entry.get( 'tool_variant' ) or item.tool_variant
                if tool and tool in name:
                    package_archive = name
                elif package_archive is None:
                    package_archive = name
        if not remote_location:
            remote_location = (
                entry.get( 'remote_location' ) or entry.get( 'source_url' )
            )
        location = dependency_identity.location_display(
                path, dependencies_root,
                source_url=remote_location or entry.get( 'source_url' ),
        )
        package_name = entry.get( 'short_name' )
        if storage_type == 'gitlab':
            from_path, _ = dependency_identity.gitlab_package_from_path( path )
            package_name = from_path or package_name
            if not package_archive:
                package_archive = dependency_identity.gitlab_archive_name(
                        package_name, entry.get( 'tool_variant' )
                )
        download_path = dependency_identity.find_cached_download(
                downloads_root,
                storage_type=storage_type,
                path=path,
                package=package_name,
                version=entry.get( 'qualifier' ),
                tool_variant=entry.get( 'tool_variant' ),
                package_archive=package_archive,
                inventory_downloads=entry.get( 'downloads' ),
        )
        rows.append( {
            'size': dependency_inventory.format_size_cell( size_info ),
            'size_bytes': bytes_,
            'type': storage_type,
            'dependency': dependency_name,
            'qualifier': entry.get( 'qualifier' ) or '-',
            'tool_variant': entry.get( 'tool_variant' ) or '-',
            'last_used': _format_age_epoch( age_epoch ),
            'last_used_epoch': age_epoch,
            'state': state,
            'path': path,
            'kind': storage_type,
            'short_name': entry.get( 'short_name' ),
            'stem': entry.get( 'stem' ),
            'source_url': entry.get( 'source_url' ),
            'remote_location': remote_location,
            'package_archive': package_archive,
            'location': location,
            'has_download': bool( download_path ),
            'download_path': download_path,
            'requires': _requires_entries_for_path( path, storage_type ),
            'version_bound': version_bound,
        } )
        row_paths.add( real )

    # Expected trees from resolve that are not on disk — STATE missing.
    for item in owned:
        if item.category != 'dependencies' or item.develop:
            continue
        if os.path.isdir( item.path ):
            continue
        real = storage.real_path( item.path )
        if real in row_paths:
            continue
        row_paths.add( real )
        qualifier = item.qualifier
        folder = os.path.basename( item.path.rstrip( '\\/' ) )
        stem, folder_qualifier = dependency_storage.split_location_folder_name( folder )
        if not qualifier:
            qualifier = folder_qualifier
        storage_type = item.storage_type or 'unknown'
        described = _enrich_path( item.path, {
            'type': storage_type,
            'dependency': item.dependency,
            'qualifier': qualifier,
            'tool_variant': item.tool_variant,
        } )
        # Missing trees have no .git — fall back to configured identity.
        short = described.get( 'short_name' ) or stem or item.dependency
        remote_location = item.remote_location or described.get( 'source_url' )
        package_name, _ver = dependency_identity.gitlab_package_from_remote( remote_location )
        package_archive = None
        if storage_type == 'gitlab':
            package_archive = dependency_identity.gitlab_archive_name(
                    package_name, item.tool_variant
            )
        location = dependency_identity.location_display(
                item.path, dependencies_root,
                source_url=remote_location or described.get( 'source_url' ),
        )
        download_path = dependency_identity.find_cached_download(
                downloads_root,
                storage_type=storage_type,
                path=item.path,
                package=package_name or short,
                version=qualifier,
                tool_variant=item.tool_variant,
                package_archive=package_archive,
        )
        # If an inventory entry still exists (unusual after remove/wipe), surface its
        # resolve stamp; otherwise LAST USED stays unset (no ghost age).
        entry = by_path.get( real ) or {}
        if not entry:
            for key, candidate in by_path.items():
                candidate_path = candidate.get( 'path' ) or key
                if storage.real_path( candidate_path ) == real or candidate_path == item.path:
                    entry = candidate
                    break
        age_epoch = _resolve_last_used_epoch( entry )
        rows.append( {
            'size': '-',
            'size_bytes': 0,
            'type': storage_type,
            'dependency': item.dependency or '-',
            'qualifier': qualifier or '-',
            'tool_variant': item.tool_variant or '-',
            'last_used': _format_age_epoch( age_epoch ),
            'last_used_epoch': age_epoch,
            'state': 'missing',
            'path': item.path,
            'kind': storage_type,
            'short_name': short,
            'stem': described.get( 'stem' ) or stem,
            'source_url': described.get( 'source_url' ),
            'remote_location': remote_location,
            'package_archive': package_archive,
            'location': location,
            'has_download': bool( download_path ),
            'download_path': download_path,
            'version_bound': getattr( item, 'version_bound', None ),
        } )
        missing_count += 1

    _backfill_gitlab_remote_locations( rows, dependencies_root, by_path )

    default_branch = cuppa_env.get( 'location_default_branch' )
    for row in rows:
        path = ( row.get( 'path' ) or '' ).rstrip( '\\/' )
        folder = os.path.basename( path )
        parent = os.path.dirname( path )
        has_canonical_sibling = False
        if default_branch and folder and parent:
            sibling = os.path.join( parent, '{}@{}'.format( folder, default_branch ) )
            has_canonical_sibling = os.path.isdir( sibling )
        labelled = dependency_identity.unqualified_default_branch_label(
                folder,
                default_branch,
                storage_type=row.get( 'type' ),
                has_canonical_sibling=has_canonical_sibling,
        )
        if labelled:
            row['qualifier'] = labelled

    unqualified_duplicate_tokens = mark_unqualified_duplicate_rows(
            rows, cuppa_env=cuppa_env, dependencies_root=dependencies_root,
    )

    from cuppa.core import toolchain_actions
    toolchain_actions.attach_toolchain_session_names( rows, cuppa_env )

    rows.sort( key=lambda row: (
            row.get( 'dependency' ) or '',
            row.get( 'toolchain_session_name' ) or row.get( 'qualifier' ) or '',
            row.get( 'tool_variant' ) or '',
            row.get( 'path' ) or '',
    ) )

    # Traveling-manifest closure of tip GitLab extracts counts as referenced for
    # wipe / scope; nest-only packages leave the top-level unreferenced section.
    dependency_tree.promote_requires_closure( rows )
    unreferenced_bytes = sum(
            int( row.get( 'size_bytes' ) or 0 )
            for row in rows
            if row.get( 'state' ) == 'unreferenced'
    )
    referenced = set()
    for row in rows:
        if row.get( 'state' ) in dependency_tree.REFERENCED_STATES and row.get( 'path' ):
            referenced.add( storage.real_path( row['path'] ) )

    tree = dependency_tree.build_tree( rows )

    return {
        'dependencies_root': dependencies_root,
        'downloads_root': downloads_root,
        'rows': rows,
        'tree': tree,
        'skips': skips,
        'total_bytes': total_bytes,
        'unreferenced_bytes': unreferenced_bytes,
        'missing_count': missing_count,
        'estimated': estimated,
        'referenced_paths': referenced,
        'has_download_marks': any( row.get( 'has_download' ) for row in rows ),
        'unqualified_duplicate_tokens': unqualified_duplicate_tokens,
    }


def _write_ruled_table( out, columns, rows ):
    lines = storage.render_table( columns, rows )
    if not lines:
        return 0
    # Rule length follows visible columns; ANSI on subdued/info cells must not stretch it.
    width = max( visible_len( line ) for line in lines )
    rule = as_subdued( INDENT + RULE * width )
    out.write( rule + "\n" )
    out.write( INDENT + lines[0] + "\n" )
    out.write( rule + "\n" )
    for line in lines[1:]:
        out.write( INDENT + line + "\n" )
    out.write( rule + "\n" )
    return width


def _render_skip_tree( skips ):
    if not skips:
        return []
    tee, elbow, _pipe, _gap = storage.glyphs()
    lines = [ "Skipped dependencies:" ]
    for index, skip in enumerate( skips ):
        last = index == len( skips ) - 1
        branch = elbow if last else tee
        lines.append( "{}{} [{}]: {}".format(
                INDENT, branch, skip.dependency, skip.reason
        ) )
    return lines


def _write_ruled_tree( out, tree, verbose=False, tree_header='DEPENDENCY' ):
    """Write a ruled SIZE / LAST USED / REMARK / DEPENDENCY table for ``tree``.

    Returns False when there is nothing to show (no lines, or header only).
    """
    lines, _columns = dependency_tree.render_tree_lines(
            tree, verbose=verbose, tree_header=tree_header,
    )
    # Header-only means empty sections — treat as no tree so callers can fall back.
    if len( lines ) <= 1:
        return False
    width = max( visible_len( line ) for line in lines )
    rule = as_subdued( INDENT + RULE * width )
    out.write( rule + "\n" )
    out.write( INDENT + lines[0] + "\n" )
    out.write( rule + "\n" )
    for line in lines[1:]:
        out.write( INDENT + line + "\n" )
    out.write( rule + "\n" )
    return True


def _write_collating( out ):
    out.write( as_subdued( "Collating dependency tree..." ) + "\n" )


def write_unknown_remove_names_error( construct, cuppa_env, error, out=None ):
    """Stdout report when ``--remove-dependencies`` names are not project-used."""
    out = ensure_report_stream( out )
    unknown = list( error.unknown )
    highlighted = [
            as_emphasised( as_error( name ) ) for name in unknown
    ]
    if len( highlighted ) == 1:
        out.write(
            "error: {} is not a used dependency for the specified build variants "
            "in this project.\n".format( highlighted[0] )
        )
    else:
        out.write(
            "error: {} are not used dependencies for the specified build variants "
            "in this project.\n".format( ', '.join( highlighted ) )
        )

    project_used = list( error.project_used )
    if not project_used:
        out.write( "\n" )
        out.write( "This project has no dependencies that can be removed.\n" )
        return

    out.write( "\n" )
    out.write( "Known dependencies which can be removed are:\n\n" )
    _write_collating( out )

    try:
        data = _collect_rows( construct, cuppa_env, names=project_used, out=out )
    except storage.StorageError as storage_error:
        out.write( "  (could not list trees: {})\n".format( storage_error ) )
        out.write( "  Names: {}\n".format( ', '.join( project_used ) ) )
        return

    project_set = set( project_used )
    hint_rows = [
            row for row in data['rows']
            if row.get( 'state' ) in _REMOVAL_HINT_STATES
            and row.get( 'dependency' ) in project_set
    ]
    # Default build_tree grouping is usage (used/unused); identity grouping uses
    # referenced/unreferenced. Keep the primary in-use section either way.
    tree = dependency_tree.build_tree( hint_rows )
    tree = {
        'sections': [
                section for section in tree.get( 'sections' ) or []
                if section.get( 'label' ) in ( 'used', 'referenced' )
                and section.get( 'children' )
        ],
    }
    if not _write_ruled_tree( out, tree ):
        out.write( "  {}\n".format( ', '.join( project_used ) ) )
    emit_location_unqualified_duplicate_hints( out=out )


def _paint_cli_advice( text ):
    """Paint ``--flags`` as emphasised info and ``<placeholders>`` as info.

    Angle-bracket placeholders avoid clashing with list-tree ``[selector]`` syntax.
    ``--flag=<value>`` / ``--flag=literal`` paint the flag emphasised and the
    value info (same pattern as cascade plan banners).
    """
    pattern = re.compile(
            r'(--[a-zA-Z][\w-]*(?:=(?:<[^>\s]+>|[^\s]+))?|<[^>\s]+>)'
    )
    parts = []
    last = 0
    for match in pattern.finditer( text ):
        if match.start() > last:
            parts.append( text[last:match.start()] )
        token = match.group( 1 )
        if token.startswith( '--' ):
            if '=' in token:
                flag, _, value = token.partition( '=' )
                parts.append(
                        as_emphasised( as_info( flag ) ) + '=' + as_info( value )
                )
            else:
                parts.append( as_emphasised( as_info( token ) ) )
        else:
            parts.append( as_info( token ) )
        last = match.end()
    parts.append( text[last:] )
    return ''.join( parts )


def _reclaim_vocab( scope ):
    """Section words matching ``--list-scope`` grouping (usage vs resolve-identity)."""
    scope = normalise_list_scope( scope )
    if scope in ( 'all', 'compact' ):
        return 'in use', 'unused'
    return 'referenced', 'unreferenced'


def write_reclaim_storage_hint( out, data ):
    """Scope-aware reclaim tree after ``--list-dependencies``.

    Prefer named remove/purge/wipe and ``--force-wipe-dependencies`` over the
    orphan sweep. Vocabulary tracks the report: used/unused vs referenced /
    unreferenced. Only emits sections for leaf kinds present in ``data['rows']``.
    """
    rows = data.get( 'rows' ) or []
    scope = data.get( 'scope' ) or 'all'
    has_bound = any(
            row.get( 'state' ) in dependency_tree.REFERENCED_STATES for row in rows
    )
    has_orphan = any( row.get( 'state' ) == 'unreferenced' for row in rows )
    if not has_bound and not has_orphan:
        return

    bound_word, orphan_word = _reclaim_vocab( scope )
    tee, elbow, pipe, gap = storage.glyphs()

    def write_intro( word ):
        article = 'an' if word[0].lower() in 'aeiou' or word.startswith( 'in ' ) else 'a'
        out.write( "\nTo reclaim storage from {} {} dependency use one of:\n".format(
                article, word
        ) )
        out.write( as_subdued( pipe.rstrip() ) + "\n" )

    def write_option( branch, command, detail, last=False ):
        out.write( as_subdued( branch ) )
        out.write( _paint_cli_advice( command ) + "\n" )
        under = gap if last else pipe
        out.write( as_subdued( under + elbow ) )
        out.write( as_subdued( detail ) + "\n" )

    if has_bound:
        write_intro( bound_word )
        write_option(
                tee,
                "cuppa -Q -D -n --remove-dependencies=<filter>",
                "delete this context's build products (or the selected package "
                "tree); downloads stay",
        )
        write_option(
                tee,
                "cuppa -Q -D -n --purge-dependencies=<filter>",
                "same as remove, and delete the matching download archive "
                "(extract stays)",
        )
        write_option(
                elbow,
                "cuppa -Q -D -n --wipe-dependencies=<filter>",
                "delete the whole extract and its download "
                "(next online build re-fetches)",
                last=True,
        )

    if has_orphan:
        write_intro( orphan_word )
        write_option(
                tee,
                "cuppa -Q -D -n --force-wipe-dependencies=<filter>",
                "wipe named list-tree leaves (including unused siblings under "
                "a used identity)",
        )
        write_option(
                elbow,
                "cuppa -Q -D -n --force-wipe-unreferenced-dependencies",
                "orphan sweep for every unreferenced leaf this resolve sees "
                "(prefer named filters above)",
                last=True,
        )

    out.write( "\n" )
    _write_filter_note( out )
    out.write( "\nDrop -n and re-run after confirming.\n" )


def _paint_fnmatch_note_detail( text ):
    """Subdue fnmatch prose; keep ``name`` / ``qualifier`` as info."""
    pattern = re.compile( r'\b(name|qualifier)\b' )
    parts = []
    last = 0
    for match in pattern.finditer( text ):
        if match.start() > last:
            parts.append( as_subdued( text[last:match.start()] ) )
        parts.append( as_info( match.group( 1 ) ) )
        last = match.end()
    if last < len( text ):
        parts.append( as_subdued( text[last:] ) )
    return ''.join( parts )


def _paint_filter_examples_detail( text ):
    """Paint an ``e.g. …`` wrap piece: subdued connectives, plain example tokens."""
    if text.startswith( 'e.g. ' ):
        out = as_subdued( 'e.g. ' )
        rest = text[len( 'e.g. ' ):]
    else:
        out = ''
        rest = text

    # Split on subdued connectives while keeping boost,conan as one token.
    # Tokens are either quoted ('…') or unquoted runs without ', ' / ' or '.
    pattern = re.compile( r"(, | or )" )
    parts = pattern.split( rest )
    for part in parts:
        if part in ( ', ', ' or ' ):
            out += as_subdued( part )
        else:
            out += part
    return out


def _write_filter_note( out, width=None ):
    """Footer note: filter forms (info), then a wrapped fnmatch / examples tree."""
    forms = (
            'name',
            '[selector]name',
            'name/qualifier',
            '[selector]name/qualifier',
    )
    examples_text = (
            "e.g. boost, boost,conan, boost/1.86, 'boost/1.8*' or "
            "'[source]boost/[4-9].*'"
    )
    fnmatch_text = (
            "fnmatch wildcards (*,?,[...]) are supported for name and qualifier; "
            "quote wildcards for the shell"
    )
    tee, elbow, pipe, gap = storage.glyphs()
    note_indent = '      '
    prose_width = storage.WIDEST_PROSE if width is None else width

    # Same wrap width for every sibling branch (tee and elbow are equal length).
    branch_width = len( note_indent + tee )
    wrap_width = max( prose_width - branch_width, storage.NARROWEST_PROSE )

    def write_wrapped( first_branch, carried_branch, text, paint ):
        branch = first_branch
        for piece in storage.wrapped( text, wrap_width ):
            out.write( as_subdued( branch ) )
            out.write( paint( piece ) + "\n" )
            branch = carried_branch

    out.write( "Note: " )
    out.write( as_info( "<filter>" ) )
    out.write( as_subdued( " is a comma-separated list of " ) )
    for index, form in enumerate( forms ):
        if index:
            out.write( as_subdued( ", " ) )
        out.write( as_info( form ) )
    out.write( "\n" )
    write_wrapped(
            note_indent + tee,
            note_indent + pipe,
            fnmatch_text,
            _paint_fnmatch_note_detail,
    )
    write_wrapped(
            note_indent + elbow,
            note_indent + gap,
            examples_text,
            _paint_filter_examples_detail,
    )


def write_list_dependencies_report( out, data, cuppa_env, verbose=False ):
    """Write the human-readable ``--list-dependencies`` report body.

    Callers collect and scope ``data`` first. Progress lines such as
    ``Collating dependency tree...`` stay with the CLI entry point so a docs
    sample can reuse this writer without them.
    """
    rows = data.get( 'rows' ) or []
    tree = data.get( 'tree' ) or dependency_tree.build_tree( rows )
    root = data.get( 'dependencies_root' )
    out.write( "\n" )
    out.write( "Dependencies in {}\n".format(
            as_info( storage.display_path( root ) ) if root else '-'
    ) )
    names = dependency_storage.default_dependency_names( cuppa_env )
    if names:
        out.write( "Default dependencies: {}\n".format(
                as_info( ', '.join( names ) )
        ) )

    _write_ruled_tree( out, tree, verbose=verbose )

    total = storage.human_size( data.get( 'total_bytes' ) or 0 )
    unref = storage.human_size( data.get( 'unreferenced_bytes' ) or 0 )
    estimate_note = ''
    if data.get( 'estimated' ):
        estimate_note = '   (~ estimated; --exact-sizes measures)'
    missing = int( data.get( 'missing_count' ) or 0 )
    missing_note = ''
    if missing:
        # Prefer soak wording when every gap has a retrieve story (registry / [dl]).
        retrievable = sum(
                1 for row in rows
                if row.get( 'state' ) == 'missing' and (
                        row.get( 'remote_location' )
                        or row.get( 'source_url' )
                        or row.get( 'has_download' )
                        or row.get( 'download_path' )
                )
        )
        gap_word = 'not extracted' if retrievable == missing else 'missing'
        missing_note = ', {} {}'.format( missing, gap_word )
    scope = data.get( 'scope' ) or 'all'
    if scope in ( 'referenced', 'compact' ):
        label = 'compact' if scope == 'compact' else 'referenced'
        out.write( "{}{} entries, {} total, {} {}{}{}\n".format(
                INDENT,
                len( rows ),
                total,
                total,
                label,
                missing_note,
                estimate_note,
        ) )
    else:
        out.write( "{}{} entries, {} total, {} unreferenced{}{}\n".format(
                INDENT,
                len( rows ),
                total,
                unref,
                missing_note,
                estimate_note,
        ) )

    for line in _render_skip_tree( data.get( 'skips' ) or [] ):
        out.write( line + "\n" )

    if verbose and data.get( 'has_download_marks' ):
        downloads_root = data.get( 'downloads_root' ) or cuppa_env.get( 'downloads_root' )
        out.write( "\n" )
        out.write( "{} = the archive present under downloads".format(
                as_info( dependency_identity.DOWNLOAD_MARK )
        ) )
        if downloads_root:
            out.write( " ({})".format(
                    as_info( storage.display_path( downloads_root ) )
            ) )
        out.write( ".\n" )
        out.write( "        If re-extracting a dependency fails, remove the corrupt "
                   "archive there using\n" )
        out.write( "        {}\n".format(
                _paint_cli_advice( "--purge-dependencies=<filter>" )
        ) )

    if data.get( 'has_dev_marks' ) or data.get( 'has_pub_marks' ):
        if data.get( 'has_dev_marks' ):
            out.write( "\n" )
            out.write( "{} = the configured develop={} working copy\n".format(
                    as_info( dependency_identity.WORKING_COPY_DEV_MARK ),
                    as_info( "<path>" ),
            ) )
        if data.get( 'has_pub_marks' ):
            from cuppa.package_managers import package_cascade
            try:
                publisher_root = package_cascade.publisher_lookup_root( cuppa_env )
            except Exception:
                publisher_root = None
            out.write( "\n" )
            out.write( "{} = the {} under the in-force publisher root\n".format(
                    as_info( dependency_identity.WORKING_COPY_PUB_MARK ),
                    as_info( "<publisher_path>" ),
            ) )
            if publisher_root:
                out.write( "        (as provided by {}, otherwise {}).\n".format(
                        _paint_cli_advice( "--publisher-root" ),
                        as_info( storage.display_path( publisher_root ) ),
                ) )
            else:
                out.write( "        (as provided by {}, otherwise {}).\n".format(
                        _paint_cli_advice( "--publisher-root" ),
                        as_info( "<storage-root>/publishers" ),
                ) )
        mode = dependency_identity.normalise_list_location(
                cuppa_env.get( 'list_location' )
        )
        if mode == 'active':
            out.write( "With {}, develop wins only when {} is "
                       "on (same precedence as cascade resolve).\n".format(
                    _paint_cli_advice( "--list-location=active" ),
                    _paint_cli_advice( "--develop" ),
            ) )

    write_reclaim_storage_hint( out, data )

    tokens = list( data.get( 'unqualified_duplicate_tokens' ) or [] )
    from cuppa.location import Location
    location_tokens = Location.take_unqualified_duplicate_wipe_tokens()
    for token in location_tokens:
        if token not in tokens:
            tokens.append( token )
    tokens.sort( key=lambda token: token.lower() )
    write_unqualified_duplicate_wipe_hint(
            out, tokens, see_earlier_warnings=bool( location_tokens )
    )

    if any( row.get( 'state' ) == 'cached' for row in rows ):
        out.write( "\n" )
        out.write( 'You can view the state of dependencies marked as "develop" with:\n\n' )
        out.write( as_emphasised( "cuppa -D --list-develop" ) + "\n" )


def write_list_downloads_report( out, data, cuppa_env, verbose=False ):
    """Write the human-readable ``--list-downloads`` report body.

    Callers collect and scope ``data`` first. The collating progress line stays
    with the CLI entry point so a docs sample can reuse this writer without it.
    """
    rows = data.get( 'rows' ) or []
    tree = data.get( 'tree' ) or dependency_downloads.build_downloads_tree( rows )
    root = data.get( 'downloads_root' )
    out.write( "\n" )
    out.write( "Downloads in {}\n".format(
            as_info( storage.display_path( root ) ) if root else '-'
    ) )
    names = dependency_storage.default_dependency_names( cuppa_env )
    if names:
        out.write( "Default dependencies: {}\n".format(
                as_info( ', '.join( names ) )
        ) )

    _write_ruled_tree(
            out, tree, verbose=verbose, tree_header='DEPENDENCY / DOWNLOAD',
    )

    archive_count = int( data.get( 'archive_count' ) or 0 )
    total = storage.human_size( data.get( 'total_bytes' ) or 0 )
    unref = storage.human_size( data.get( 'unreferenced_bytes' ) or 0 )
    scope = data.get( 'scope' ) or 'all'
    if scope in ( 'referenced', 'compact' ):
        label = 'compact' if scope == 'compact' else 'referenced'
        out.write( "{}{} archives, {} download total, {} {}\n".format(
                INDENT,
                archive_count,
                total,
                total,
                label,
        ) )
    else:
        out.write( "{}{} archives, {} download total, {} unreferenced\n".format(
                INDENT,
                archive_count,
                total,
                unref,
        ) )

    for line in _render_skip_tree( data.get( 'skips' ) or [] ):
        out.write( line + "\n" )

    if any( row.get( 'role' ) == 'product' for row in rows ):
        out.write( "\n" )
        out.write(
            "{} = dependency extracted from the download above\n".format(
                    as_info( dependency_identity.EXTRACT_MARK )
            )
        )

    if (
            ( data.get( 'scope' ) or 'all' ) in ( 'all', 'resolve', 'referenced', 'unreferenced' )
            and any(
                    row.get( 'state' ) == 'unreferenced' and row.get( 'role' ) == 'archive'
                    for row in rows
            )
    ):
        out.write( "\n" )
        out.write(
            "Review unreferenced downloads. Deleting only a dependency tree leaves the "
            "download in place.\n"
        )

    emit_location_unqualified_duplicate_hints( out=out )


def list_dependencies( construct, cuppa_env, out=None ):
    """``--list-dependencies``. Always exits 0 unless a storage error is raised."""
    out = ensure_report_stream( out )
    list_format = cuppa_env.get( 'list_format' ) or 'text'
    if list_format != 'json':
        _write_collating( out )
    # Progress lines go to the same stream as the table; omit for JSON payloads.
    progress_out = None if list_format == 'json' else out
    data = apply_list_scope(
            _collect_rows( construct, cuppa_env, out=progress_out ),
            cuppa_env.get( 'list_scope' ) or 'all',
            tree_builder=dependency_tree.build_tree,
    )
    root = data['dependencies_root']
    rows = data['rows']
    tree = data.get( 'tree' ) or dependency_tree.build_tree( rows )
    verbose = list_format == 'verbose'
    list_location = dependency_identity.normalise_list_location(
            cuppa_env.get( 'list_location' )
    )
    painted = False
    painted_dev = False
    painted_pub = False
    if list_location != 'storage':
        # Compact text: mark+path on the identity DEPENDENCY label.
        # Verbose / JSON: LOCATION field (JSON has no column layout).
        use_compact_label = ( list_format == 'text' )
        painted, painted_dev, painted_pub = apply_list_location_overlay(
                tree, cuppa_env, compact=use_compact_label,
        )
    data['tree'] = tree
    data['list_location'] = list_location
    data['has_working_copy_marks'] = painted
    data['has_dev_marks'] = painted_dev
    data['has_pub_marks'] = painted_pub

    if list_format == 'json':
        payload = {
            'dependencies_root': root,
            'scope': data.get( 'scope' ) or 'all',
            'list_location': list_location,
            'tree': dependency_tree.tree_to_json( tree ),
            'entries': [
                {
                    'size': row['size'],
                    'size_bytes': row['size_bytes'],
                    'dependency': row['dependency'],
                    'qualifier': row['qualifier'],
                    'tool_variant': row['tool_variant'],
                    'last_used': row['last_used'],
                    'state': row['state'],
                    'path': row['path'],
                    'type': row['type'],
                    'kind': row['kind'],
                    'short_name': row.get( 'short_name' ),
                    'stem': row.get( 'stem' ),
                    'source_url': row.get( 'source_url' ),
                    'remote_location': row.get( 'remote_location' ),
                    'location': row.get( 'location' ),
                    'has_download': bool( row.get( 'has_download' ) ),
                    'download_path': row.get( 'download_path' ),
                    'toolchain_session_name': row.get( 'toolchain_session_name' ),
                    'requires': row.get( 'requires' ) or [],
                }
                for row in rows
            ],
            'total_bytes': data['total_bytes'],
            'unreferenced_bytes': data['unreferenced_bytes'],
            'missing_count': data.get( 'missing_count' ) or 0,
            'unqualified_duplicate_tokens': data.get( 'unqualified_duplicate_tokens' ) or [],
            'skips': [
                { 'dependency': s.dependency, 'reason': s.reason } for s in data['skips']
            ],
        }
        out.write( storage.render_json_payload( payload ) + "\n" )
        return 0

    write_list_dependencies_report( out, data, cuppa_env, verbose=verbose )
    return 0


def list_downloads( construct, cuppa_env, out=None ):
    """``--list-downloads``. Always exits 0 unless a storage error is raised."""
    out = ensure_report_stream( out )
    list_format = cuppa_env.get( 'list_format' ) or 'text'
    if list_format != 'json':
        out.write( as_subdued( "Collating downloads tree..." ) + "\n" )
    data = apply_list_scope(
            dependency_downloads.collect_download_rows( construct, cuppa_env ),
            cuppa_env.get( 'list_scope' ) or 'all',
            tree_builder=dependency_downloads.build_downloads_tree,
    )
    root = data.get( 'downloads_root' )
    rows = data.get( 'rows' ) or []
    tree = data.get( 'tree' ) or dependency_downloads.build_downloads_tree( rows )
    verbose = list_format == 'verbose'

    if list_format == 'json':
        payload = {
            'downloads_root': root,
            'dependencies_root': data.get( 'dependencies_root' ),
            'scope': data.get( 'scope' ) or 'all',
            'tree': dependency_tree.tree_to_json( tree ),
            'entries': [
                {
                    'kind': row.get( 'role' ),
                    'size': storage.human_size( int( row.get( 'size_bytes' ) or 0 ) ),
                    'size_bytes': int( row.get( 'size_bytes' ) or 0 ),
                    'dependency': row.get( 'dependency' ),
                    'short_name': row.get( 'short_name' ),
                    'qualifier': row.get( 'qualifier' ),
                    'tool_variant': row.get( 'tool_variant' ),
                    'state': row.get( 'state' ),
                    'type': row.get( 'type' ),
                    'path': row.get( 'path' ),
                    'label': row.get( 'label' ),
                    'location': row.get( 'location' ),
                    'source_url': row.get( 'source_url' ),
                    'remote_location': row.get( 'remote_location' ),
                }
                for row in rows
            ],
            'archive_count': data.get( 'archive_count' ) or 0,
            'total_bytes': data.get( 'total_bytes' ) or 0,
            'unreferenced_bytes': data.get( 'unreferenced_bytes' ) or 0,
            'skips': [
                { 'dependency': s.dependency, 'reason': s.reason } for s in data.get( 'skips' ) or []
            ],
        }
        out.write( storage.render_json_payload( payload ) + "\n" )
        return 0

    write_list_downloads_report( out, data, cuppa_env, verbose=verbose )
    return 0


def run( construct, cuppa_env, out=None ):
    out = ensure_report_stream( out )
    try:
        conflict = dependency_removal.conflicting_dependency_modes( cuppa_env )
        if conflict:
            out.write(
                    "error: do not combine remove/purge/wipe modes in one invocation "
                    "(got: {})\n".format( ", ".join( conflict ) )
            )
            return 1

        if cuppa_env.get( 'force_wipe_unreferenced_dependencies' ):
            report_mode_banner( as_info_label(
                    "Running in FORCE WIPE UNREFERENCED DEPENDENCIES mode, "
                    "no building will be attempted"
            ), out=out )
            return dependency_removal.force_wipe_unreferenced_dependencies(
                    construct, cuppa_env, out=out
            )

        if cuppa_env.get( 'force_wipe_dependencies' ):
            report_mode_banner( as_info_label(
                    "Running in FORCE WIPE DEPENDENCIES mode, "
                    "no building will be attempted"
            ), out=out )
            return dependency_removal.force_wipe_dependencies(
                    construct, cuppa_env, out=out
            )

        if (
                cuppa_env.get( 'force_wipe_all_dependencies' )
                or cuppa_env.get( 'wipe_dependencies' )
        ):
            report_mode_banner( as_info_label(
                    "Running in WIPE DEPENDENCIES mode, no building will be attempted" ), out=out )
            return dependency_removal.remove_dependencies( construct, cuppa_env, out=out )

        if (
                cuppa_env.get( 'purge_all_dependencies' )
                or cuppa_env.get( 'purge_dependencies' )
        ):
            report_mode_banner( as_info_label(
                    "Running in PURGE DEPENDENCIES mode, no building will be attempted" ), out=out )
            return dependency_removal.remove_dependencies( construct, cuppa_env, out=out )

        if cuppa_env.get( 'remove_all_dependencies' ) or cuppa_env.get( 'remove_dependencies' ):
            report_mode_banner( as_info_label(
                    "Running in REMOVE DEPENDENCIES mode, no building will be attempted" ), out=out )
            return dependency_removal.remove_dependencies( construct, cuppa_env, out=out )

        if cuppa_env.get( 'list_downloads' ):
            report_mode_banner( as_info_label(
                    "Running in LIST DOWNLOADS mode, no building will be attempted" ), out=out )
            return list_downloads( construct, cuppa_env, out=out )

        if cuppa_env.get( 'list_dependencies' ):
            report_mode_banner( as_info_label(
                    "Running in LIST DEPENDENCIES mode, no building will be attempted" ), out=out )
            return list_dependencies( construct, cuppa_env, out=out )
    except storage.StorageError as error:
        logger.error( as_error( str( error ) ) )
        out.write( "error: {}\n".format( error ) )
        return 1
    return 0
