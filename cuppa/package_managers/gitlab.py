
#          Copyright Jamie Allsop 2024-2026
# Distributed under the Boost Software License, Version 1.0.
#    (See accompanying file LICENSE_1_0.txt or copy at
#          http://www.boost.org/LICENSE_1_0.txt)

#-------------------------------------------------------------------------------
#   Gitlab Package Manager
#-------------------------------------------------------------------------------

# Python imports
import platform
import os
import shutil
import tarfile
import zipfile

# cuppa imports
import cuppa.core.storage_options

from cuppa.log import logger, register_secret
from cuppa.colourise import as_error, as_info, as_notice, as_info_label, as_warning
from cuppa.utility.scons_nodes import resolve_existing_node_path as _resolve_node_path
from cuppa.utility.storage import display_path


# --refresh-downloads session (configure-time force re-fetch of package archives).
# None = flag absent; True = bare (all GitLab packages); set = selective names.
_refresh_downloads_selection = None
_refresh_downloads_seen = set()


def begin_refresh_downloads_session( raw_option ):
    """Start a configure session from ``process_dependency_action_options``.

    ``raw_option`` is ``''`` (bare flag) or a comma-separated name list.
    """
    global _refresh_downloads_selection, _refresh_downloads_seen
    _refresh_downloads_seen = set()
    if raw_option is None:
        _refresh_downloads_selection = None
        return
    text = str( raw_option ).strip()
    if not text:
        _refresh_downloads_selection = True
        return
    names = { part.strip() for part in text.split( ',' ) if part.strip() }
    _refresh_downloads_selection = names


def reset_refresh_downloads_session_for_tests():
    """Clear session state between unit tests."""
    global _refresh_downloads_selection, _refresh_downloads_seen
    _refresh_downloads_selection = None
    _refresh_downloads_seen = set()


def _env_terse( env ):
    if env is None:
        return False
    getter = getattr( env, "get", None )
    if callable( getter ):
        return bool( getter( "terse_output" ) )
    try:
        return bool( env[ "terse_output" ] )
    except Exception:
        return False


def _package_build_info( env, message ):
    """Staging / create / seed chatter. Status lines own it under terse."""
    if _env_terse( env ):
        logger.debug( message )
    else:
        logger.info( message )


def refresh_downloads_applies( dependency_name, package_name ):
    """Whether this package should drop cache before download for the session."""
    selection = _refresh_downloads_selection
    if selection is None:
        return False
    if selection is True:
        return True
    return bool(
            ( dependency_name and dependency_name in selection )
            or ( package_name and package_name in selection )
    )


def note_refresh_downloads_seen( dependency_name, package_name ):
    """Record names that matched a selective ``--refresh-downloads=LIST``."""
    selection = _refresh_downloads_selection
    if not isinstance( selection, set ):
        return
    if dependency_name and dependency_name in selection:
        _refresh_downloads_seen.add( dependency_name )
    if package_name and package_name in selection:
        _refresh_downloads_seen.add( package_name )


def audit_refresh_downloads( env=None ):
    """Refuse if selective ``--refresh-downloads=LIST`` named unknown deps."""
    selection = _refresh_downloads_selection
    if not isinstance( selection, set ):
        return
    missing = sorted( selection - _refresh_downloads_seen )
    if not missing:
        return
    import SCons.Errors
    from cuppa.colourise import as_error
    listed = ", ".join( missing )
    logger.error(
            "--refresh-downloads named unknown GitLab package "
            "dependency(ies): [{}]".format( as_error( listed ) )
    )
    raise SCons.Errors.StopError(
            "--refresh-downloads named unknown GitLab package "
            "dependency(ies): [{}]. Use Cuppa dependency names or "
            "registry package names that this project constructs, "
            "or pass the bare flag for all project-used packages."
            .format( listed )
    )


def _remove_package_consume_cache( cache_dir, package_dir, label ):
    """Delete archive cache dir contents and the extract package_dir."""
    removed = []
    if cache_dir and os.path.isdir( cache_dir ):
        for name in os.listdir( cache_dir ):
            path = os.path.join( cache_dir, name )
            try:
                if os.path.isdir( path ) and not os.path.islink( path ):
                    shutil.rmtree( path )
                else:
                    os.remove( path )
                removed.append( path )
            except OSError as error:
                logger.error(
                        "Failed to remove package archive [{}] while "
                        "refreshing [{}]: {}".format(
                                as_error( path ),
                                as_error( label ),
                                as_error( str( error ) ),
                        )
                )
                raise GitlabPackageDependencyException(
                        "Failed to remove package archive [{}] while "
                        "refreshing [{}]: {}".format( path, label, error )
                )
    if package_dir and os.path.isdir( package_dir ):
        try:
            shutil.rmtree( package_dir )
            removed.append( package_dir )
        except OSError as error:
            logger.error(
                    "Failed to remove package extract [{}] while "
                    "refreshing [{}]: {}".format(
                            as_error( package_dir ),
                            as_error( label ),
                            as_error( str( error ) ),
                    )
            )
            raise GitlabPackageDependencyException(
                    "Failed to remove package extract [{}] while "
                    "refreshing [{}]: {}".format( package_dir, label, error )
            )
    return removed


def lib_copy_ignore_names( names, package_dir_name, package_file_name ):
    """Names to skip when copying ``source_lib_dir`` (often ``abs_final_dir``).

    Staging lives under ``final/<package>/<version>/``, so copying ``final/``
    into that tree without this filter nests forever.
    """
    ignored = set()
    for name in names:
        if name in ( 'modules', package_dir_name ):
            ignored.add( name )
        elif name == package_file_name:
            ignored.add( name )
        elif name.endswith( ( '.packaged', '.published', '.tar.gz', '.zip' ) ):
            ignored.add( name )
    return ignored


def remove_prefix( text, prefix ):
    if text.startswith( prefix ):
        return text[len(prefix):]
    return text


def remove_suffix( text, suffix ):
    if text.endswith( suffix ):
        return text[:-len(suffix)]
    return text


def tool_variant( env, variant=None, toolchain_token=None ):
    """``{toolchain}_{variant}_{arch}_{abi}`` for package extract / archive stems.

    Construction Environments carry ``toolchain`` / ``target_arch`` / ``abi`` from
    ``make_env``. Tip cascade runs against baseline ``cuppa_env``, which is not a
    Construction Environment: construct records the tip's package-identity facts
    on it (``tip_package_toolchain`` / ``tip_package_arch`` / ``tip_package_abi``)
    when build envs are created. Falls back to the first ``active_toolchains``
    entry when the tip token was not recorded. Never invents host/dialect guesses.
    """
    token = toolchain_token
    if token is None:
        toolchain = _env_lookup( env, "toolchain" )
        if toolchain is not None:
            token = toolchain.package_name()
        else:
            tip_token = _env_lookup( env, "tip_package_toolchain" )
            if tip_token:
                token = tip_token
            else:
                tools = _env_lookup( env, "active_toolchains" ) or []
                for tool in tools:
                    name_fn = getattr( tool, "package_name", None )
                    if callable( name_fn ):
                        token = name_fn()
                        break
        if not token:
            raise KeyError( "toolchain" )
    if variant:
        variant_name = variant
    else:
        variant_obj = _env_lookup( env, "variant" )
        if variant_obj is None:
            raise KeyError( "variant" )
        variant_name = (
                variant_obj.name() if hasattr( variant_obj, "name" ) else str( variant_obj )
        )
    arch = _env_lookup( env, "target_arch" )
    if not arch:
        arch = _env_lookup( env, "tip_package_arch" )
    abi = _env_lookup( env, "abi" )
    if abi is None or abi == "":
        abi = _env_lookup( env, "tip_package_abi" )
    if not arch:
        raise KeyError( "target_arch" )
    if abi is None or abi == "":
        raise KeyError( "abi" )
    return "{toolchain}_{variant}_{arch}_{abi}".format(
            toolchain = token,
            variant = variant_name,
            arch = arch,
            abi = abi,
    )


def _env_lookup( env, key, default=None ):
    getter = getattr( env, "get", None )
    if callable( getter ):
        return getter( key, default )
    try:
        return env[key]
    except ( KeyError, TypeError ):
        return default


def os_release_id():
    """Linux ``/etc/os-release`` ID (``debian``, ``ubuntu``, …), else a platform fallback.

    Archive names embed this so packages stay OS-scoped. Windows and macOS have no
    freedesktop os-release; fall back to a stable label rather than raising.
    """
    try:
        return platform.freedesktop_os_release()['ID']
    except ( AttributeError, KeyError, OSError, TypeError, ValueError ):
        system = platform.system().lower()
        if system == 'windows':
            return 'windows'
        if system == 'darwin':
            return 'macos'
        return system or 'unknown'


def package_archive_extension():
    """Preferred package archive suffix: ``.zip`` on Windows, ``.tar.gz`` elsewhere."""
    if platform.system() == 'Windows':
        return '.zip'
    return '.tar.gz'


def package_archive_extensions():
    """Preferred then alternate archive suffixes for resolve fallback."""
    preferred = package_archive_extension()
    alternate = '.tar.gz' if preferred == '.zip' else '.zip'
    return preferred, alternate


def package_file_stem(
        env,
        package=None,
        variant=None,
        system=None,
        toolchain_token=None,
        omit_os=False
):
    """Basename without archive extension.

    Default ``{package}_{os}_{tool_variant}``. With ``omit_os``, ``{package}_{tool_variant}``.
    """
    build_name = tool_variant( env, variant, toolchain_token=toolchain_token )
    if omit_os:
        return "{package}_{build_name}".format(
                package    = str(package),
                build_name = build_name,
        )
    if system is None:
        system = os_release_id()
    return "{package}_{system}_{build_name}".format(
            package    = str(package),
            system     = system,
            build_name = build_name,
    )


def package_file_name(
        env,
        package=None,
        variant=None,
        target_dir=None,
        system=None,
        toolchain_token=None,
        omit_os=False
):
    name = package_file_stem(
            env,
            package=package,
            variant=variant,
            system=system,
            toolchain_token=toolchain_token,
            omit_os=omit_os,
    ) + package_archive_extension()
    if target_dir:
        return os.path.join( target_dir, name )
    return name


def resolve_existing_package_archive( directory, stem ):
    """Return an existing archive path under ``directory`` for ``stem``, preferring the platform extension.

    Looks for ``stem`` + preferred extension, then the alternate (``.zip`` / ``.tar.gz``), so a
    Windows build can still use a previously published ``*.tar.gz``.
    """
    if not directory or not stem:
        return None
    for extension in package_archive_extensions():
        candidate = os.path.join( directory, stem + extension )
        if os.path.isfile( candidate ):
            return candidate
    return None


def strip_package_archive_extension( name ):
    """Remove a trailing ``.tar.gz`` or ``.zip`` from an archive basename."""
    text = str( name )
    for extension in ( '.tar.gz', '.zip' ):
        if text.endswith( extension ):
            return text[:-len( extension )]
    return text


def create_package_archive( archive_path, working_dir, source_dir, show_progress=None, reporter=None ):
    """Create ``archive_path`` from ``working_dir/source_dir`` (zip on Windows, tar.gz elsewhere).

    Reports compress progress through the shared transfer reporter when allowed
    (alive + progress bar / compact / muted per console mode).
    """
    from cuppa.utility.download import _maybe_reporter

    root = os.path.join( working_dir, source_dir )
    files = []
    total = 0
    for dirpath, _dirnames, filenames in os.walk( root ):
        for filename in filenames:
            full = os.path.join( dirpath, filename )
            files.append( full )
            try:
                total += os.path.getsize( full )
            except OSError:
                pass

    progress = _maybe_reporter( show_progress, reporter, 'Compressing' )
    label = os.path.basename( archive_path ) or archive_path
    bytes_so_far = [ 0 ]
    if progress:
        progress.begin( label, total if total > 0 else None, action='Compressing' )

    try:
        if archive_path.endswith( '.zip' ):
            with zipfile.ZipFile( archive_path, 'w', zipfile.ZIP_DEFLATED ) as archive:
                for full in files:
                    arcname = os.path.relpath( full, working_dir )
                    archive.write( full, arcname )
                    try:
                        bytes_so_far[0] += os.path.getsize( full )
                    except OSError:
                        pass
                    if progress:
                        progress.update( bytes_so_far[0] )
        else:
            with tarfile.open( archive_path, 'w:gz' ) as handle:
                for full in files:
                    arcname = os.path.relpath( full, working_dir )
                    handle.add( full, arcname=arcname )
                    try:
                        bytes_so_far[0] += os.path.getsize( full )
                    except OSError:
                        pass
                    if progress:
                        progress.update( bytes_so_far[0] )
        if progress:
            progress.done( bytes_so_far[0] if bytes_so_far[0] else total )
        return 0
    except Exception:
        if progress is not None:
            try:
                progress.done( bytes_so_far[0] )
            except Exception:
                pass
        raise


def newest_mtime_under( root ):
    """Return the newest file mtime under ``root``, or ``0.0`` when absent or empty.

    ``root`` may be a file (for example ``cuppa-dependency.json``) or a directory.
    ``os.walk`` only yields directory trees, so a bare file must be handled first.
    """
    if not root or not os.path.exists( root ):
        return 0.0
    if os.path.isfile( root ):
        try:
            return os.path.getmtime( root )
        except OSError:
            return 0.0
    newest = 0.0
    for dirpath, _dirnames, filenames in os.walk( root ):
        for filename in filenames:
            path = os.path.join( dirpath, filename )
            try:
                newest = max( newest, os.path.getmtime( path ) )
            except OSError:
                pass
    return newest


def package_archive_is_up_to_date( archive_path, staging_roots ):
    """Return True when ``archive_path`` exists and is not older than staged package content."""
    if not archive_path or not os.path.isfile( archive_path ):
        return False
    try:
        archive_mtime = os.path.getmtime( archive_path )
    except OSError:
        return False
    for root in staging_roots:
        if newest_mtime_under( root ) > archive_mtime:
            return False
    return True


def staging_tree_needs_refresh( source_root, staging_root ):
    """Return True when ``staging_root`` is missing or older than ``source_root``.

    Same-path source and staging (identity) never refreshes — that would
    ``rmtree`` the only copy. Absent source does not refresh either.
    """
    if not source_root or not os.path.exists( source_root ):
        return False
    if not staging_root or not os.path.exists( staging_root ):
        return True
    source_real = os.path.realpath( source_root )
    staging_real = os.path.realpath( staging_root )
    if source_real == staging_real:
        return False
    return newest_mtime_under( source_root ) > newest_mtime_under( staging_root )


def refresh_staging_tree( source_root, staging_root, ignore=None ):
    """Replace ``staging_root`` from ``source_root`` when a refresh is needed.

    Returns True when a copy was performed.
    """
    if not staging_tree_needs_refresh( source_root, staging_root ):
        return False
    if os.path.exists( staging_root ):
        shutil.rmtree( staging_root )
    parent = os.path.dirname( staging_root )
    if parent:
        os.makedirs( parent, exist_ok=True )
    shutil.copytree( source_root, staging_root, ignore=ignore )
    return True


def path_outside_package_final( path, abs_final_dir ):
    """True when ``path`` is not ``abs_final_dir`` and not nested under it."""
    if not path or not abs_final_dir:
        return True
    real = os.path.realpath( path )
    final = os.path.realpath( abs_final_dir )
    if real == final:
        return False
    return not real.startswith( final + os.sep )


def package_sidecar_id( package_file_path, suffix ):
    """Sidecar stamp basename (``.packaged`` / ``.published``) for a package archive path."""
    return (
            strip_package_archive_extension(
                    package_file_path.replace( "/", "_" )
            ).replace( ".", "_" ) + suffix
    )


def extract_package_archive( archive_path, extraction_dir ):
    """Extract a GitLab package archive into ``extraction_dir`` (preserves ``package/version/…``)."""
    from cuppa.utility.download import (
        DownloadError,
        extract_tar_archive,
        extract_zip_archive,
    )
    try:
        if archive_path.endswith( '.zip' ):
            extract_zip_archive( archive_path, extraction_dir )
        else:
            extract_tar_archive( archive_path, extraction_dir )
        return 0
    except DownloadError as error:
        logger.error( "Failed to extract package archive [{}]: {}".format(
                archive_path, error.parameter
        ) )
        return 1


def package_url(
        env,
        registry=None,
        package=None,
        version=None,
        variant=None,
        system=None,
        toolchain_token=None,
        omit_os=False
):
    return "{registry}/packages/generic/{package}/{version}/{package_file}".format(
            registry = str(registry),
            package = str(package),
            version = str(version),
            package_file = package_file_name(
                    env,
                    package=package,
                    variant=variant,
                    system=system,
                    toolchain_token=toolchain_token,
                    omit_os=omit_os,
            )
    )


def consume_os_id( env, package_os=None ):
    """OS segment: per-dep, then ``--package-gitlab-os-override``, then host."""
    from cuppa.toolchains.identity import option_text, package_os_override
    explicit = option_text( package_os )
    if explicit:
        return explicit
    project = package_os_override( env )
    if project:
        return project
    return os_release_id()


def consume_os_shapes( env, package_os=None, fallback=None ):
    """Ordered ``(omit_os, system)`` pairs for lookup.

    An explicit OS override locks the include shape. Otherwise the preferred
    shape follows ``--package-gitlab-os-identity`` (default include); fallback
    also tries the other encoding.
    """
    from cuppa.toolchains.identity import (
        OS_IDENTITY_OMIT,
        option_text,
        package_identity_fallback_enabled,
        package_os_identity,
        package_os_override,
    )
    if fallback is None:
        fallback = package_identity_fallback_enabled( env )
    explicit = option_text( package_os ) or package_os_override( env )
    if explicit:
        return [ ( False, explicit ) ]
    omit_preferred = package_os_identity( env ) == OS_IDENTITY_OMIT
    host = consume_os_id( env )
    if omit_preferred:
        shapes = [ ( True, None ) ]
        if fallback:
            shapes.append( ( False, host ) )
        return shapes
    shapes = [ ( False, host ) ]
    if fallback:
        shapes.append( ( True, None ) )
    return shapes


def consume_toolchain_tokens( env, package_toolchain=None, fallback=None ):
    """Ordered toolchain tokens for GitLab lookup (preferred, then full↔major)."""
    from cuppa.toolchains.identity import (
        option_text,
        package_identity_fallback_enabled,
        paired_package_tokens,
    )
    if fallback is None:
        fallback = package_identity_fallback_enabled( env )
    explicit = option_text( package_toolchain )
    preferred = explicit or env['toolchain'].package_name()
    if not fallback:
        return [ preferred ]
    return paired_package_tokens( preferred, env.get( 'toolchain' ) )


def consume_package_file_stems(
        env,
        package=None,
        variant=None,
        package_os=None,
        package_toolchain=None,
        fallback=None
):
    """Lookup stems in resolution order (OS override applied; dual identity when enabled)."""
    tokens = consume_toolchain_tokens(
            env,
            package_toolchain=package_toolchain,
            fallback=fallback,
    )
    stems = []
    for omit_os, system in consume_os_shapes( env, package_os, fallback=fallback ):
        for token in tokens:
            stems.append( package_file_stem(
                    env,
                    package=package,
                    variant=variant,
                    system=system,
                    toolchain_token=token,
                    omit_os=omit_os,
            ) )
    return stems


def consume_archive_candidates(
        env,
        registry=None,
        package=None,
        version=None,
        variant=None,
        package_os=None,
        package_toolchain=None,
        fallback=None
):
    """``(stem, filename, url, toolchain_token)`` tuples for consume lookup."""
    tokens = consume_toolchain_tokens(
            env,
            package_toolchain=package_toolchain,
            fallback=fallback,
    )
    candidates = []
    for omit_os, system in consume_os_shapes( env, package_os, fallback=fallback ):
        for token in tokens:
            stem = package_file_stem(
                    env,
                    package=package,
                    variant=variant,
                    system=system,
                    toolchain_token=token,
                    omit_os=omit_os,
            )
            filename = stem + package_archive_extension()
            url = package_url(
                    env,
                    registry=registry,
                    package=package,
                    version=version,
                    variant=variant,
                    system=system,
                    toolchain_token=token,
                    omit_os=omit_os,
            )
            candidates.append( ( stem, filename, url, token ) )
    return candidates


def resolve_cached_consume_archive( directory, stems ):
    """First existing archive among consume stems, preferring each stem's platform extension."""
    for stem in stems:
        existing = resolve_existing_package_archive( directory, stem )
        if existing:
            return existing, stem
    return None, None


def download_first_available_package(
        candidates,
        dest_dir,
        custom_token=None,
        download=None,
        log_id=None,
        env=None,
):
    """Download the first candidate that exists; skip 404s until the list is exhausted.

    ``candidates`` is a sequence of ``(stem, filename, url, token)``.
    Returns ``(dest_path, filename, stem)``. Raises ``DownloadError`` when none succeed.
    """
    from cuppa.utility.download import DownloadError, is_http_not_found
    if download is None:
        download = download_registry_package
    tried = []
    last_error = None
    last_index = len( candidates ) - 1
    for index, item in enumerate( candidates ):
        stem, filename, url, _token = item
        dest_path = os.path.join( dest_dir, filename )
        tried.append( filename )
        # Under terse, heartbeat + ``[collect]`` own the story; keep this at debug.
        message = "Downloading package archive [{}]{}...".format(
                as_info( filename ),
                " for [{}]".format( as_info( log_id ) ) if log_id else "",
        )
        if _env_terse( env ):
            logger.debug( message )
        else:
            logger.info( message )
        try:
            download(
                    url,
                    dest_path,
                    custom_token=custom_token,
                    label=filename,
            )
            return dest_path, filename, stem
        except DownloadError as error:
            last_error = error
            if is_http_not_found( error ) and index < last_index:
                logger.info(
                    "Archive [{}] was not in the registry (404); trying the next identity stem.".format(
                            as_info( filename )
                    )
                )
                continue
            break
    names = ", ".join( tried )
    detail = last_error.parameter if last_error is not None else "no candidates"
    raise DownloadError(
        "Failed to download any of [{}]: {}".format( names, detail ),
        http_status=getattr( last_error, 'http_status', None ),
    )


def get_header_token( custom_token=None ):
    """Return a ``Name: value`` header string for curl/wget-style tools."""
    if custom_token and custom_token in os.environ:
        return "PRIVATE-TOKEN: {}".format( os.environ[custom_token] )
    elif 'GITLAB_REGISTRY_TOKEN' in os.environ:
        return "PRIVATE-TOKEN: {}".format( os.environ['GITLAB_REGISTRY_TOKEN'] )
    elif 'CI_JOB_TOKEN' in os.environ:
        return "JOB-TOKEN: {}".format( os.environ['CI_JOB_TOKEN'] )
    logger.error( "Could not find token for package registry" )
    return str(None)


def registry_auth_headers( custom_token=None ):
    """Return a header mapping for ``download_file``, with the token registered for masking."""
    raw = get_header_token( custom_token )
    if not raw or raw == 'None' or ': ' not in raw:
        return {}
    name, value = raw.split( ': ', 1 )
    if value:
        register_secret( value )
    return { name: value }


def download_registry_package( url, dest_path, custom_token=None, label=None ):
    """Fetch a GitLab generic package archive via ``download_file`` (progress + auth headers).

    Raises ``DownloadError`` on failure (callers map that to their own exception types).
    """
    from cuppa.utility.download import download_file
    return download_file(
            url,
            dest_path,
            label=label or os.path.basename( dest_path ) or url,
            headers=registry_auth_headers( custom_token ),
    )


def upload_registry_package( url, source_path, custom_token=None, label=None ):
    """Publish a GitLab generic package archive via ``upload_file`` (progress + auth headers).

    Raises ``UploadError`` on failure.
    """
    from cuppa.utility.download import upload_file
    return upload_file(
            url,
            source_path,
            label=label or os.path.basename( source_path ) or url,
            headers=registry_auth_headers( custom_token ),
    )


class GitlabPackagePublisher:

    def __init__(
        self,
        env,
        source_include_dir=None,
        offset_include_dir=None,
        source_lib_dir=None,
        registry=None,
        package=None,
        version=None,
        variant=None,
        custom_token=None,
        dependencies=None,
        default_use_libs=None,
        link=None,
        lib_groups=None,
        public_defines=None,
        library_prefix=None,
        pkg_config_dir=None,
    ):
        from SCons.Script import Flatten
        from cuppa.package_managers.publish_version import (
                is_floating_publish_version,
                resolve_publisher_version,
        )

        seed_version, concrete_version = resolve_publisher_version(
                env,
                package,
                version,
                registry=registry,
                custom_token=custom_token,
        )
        # Seed may keep latest/current; stage path, archive identity, and upload
        # URL always use the concrete pin (package-build-publish-deps Q10).
        self._seed_version = seed_version
        self._preserves_floating_seed = is_floating_publish_version( version )
        self._version = concrete_version

        self._source_include_dir = env.Dir( str(source_include_dir) )
        self._source_lib_dir     = env.Dir( str(source_lib_dir) )
        self._package_folder     = os.path.join( package, str(concrete_version) )
        self._package_base_dir   = env.Dir( os.path.join( env['final_dir'], self._package_folder ) )
        self._target_include_dir = env.Dir( os.path.join( str(self._package_base_dir), "include" ) )
        self._dependencies = list( dependencies ) if dependencies else []
        self._default_use_libs = default_use_libs
        self._link = link
        self._lib_groups = lib_groups
        self._public_defines = public_defines
        self._library_prefix = library_prefix
        self._pkg_config_dir = pkg_config_dir
        self._registry = registry
        self._package = package
        self._custom_token = custom_token
        self._variant = variant

        if not offset_include_dir is None:
            self._target_include_dir = env.Dir( os.path.join( str(self._target_include_dir), offset_include_dir ) )

        self._target_lib_dir    = env.Dir( os.path.join( env['final_dir'], self._package_folder, "lib" ) )
        self._package_variant   = tool_variant( env, variant=variant )
        from cuppa.toolchains.identity import OS_IDENTITY_OMIT, package_os_identity
        omit_os = package_os_identity( env ) == OS_IDENTITY_OMIT
        self._omit_os = omit_os
        self._package_file_name = package_file_name(
                env, package=package, variant=variant, omit_os=omit_os
        )
        self._abs_final_dir = env['abs_final_dir']
        self._package_archive = env.File(
                os.path.join( self._abs_final_dir, self._package_file_name )
        )
        self._package_source_dir = package

        self._clean_targets = Flatten( [
                self._target_lib_dir,
                self._package_base_dir
        ] )

        self._package_location = package_url(
                env,
                registry=registry,
                package=package,
                version=concrete_version,
                omit_os=omit_os,
        )

        self._package_file_path = os.path.join( self._package_folder, self._package_file_name )

        sidecar = package_sidecar_id( self._package_file_path, '' )
        self._package_built_id = env.File( sidecar + '.packaged' )
        self._package_published_id = env.File( sidecar + '.published' )

        # Defer until after resolve ``[ready]`` so plan/begin are not inside
        # prepare→ready (multi-toolchain BuildWith still reading).
        from cuppa.package_managers.package_cascade import defer_tip_cascade
        defer_tip_cascade( env, self )


    def _public_defines_for( self, package_dir, env ):
        """Author list, or the CMake answer when the publisher passed the marker."""
        from cuppa.package_managers.package_public_defines import resolve_public_defines

        return resolve_public_defines(
                getattr( self, '_public_defines', None ), package_dir, env,
        )


    def build_package( self, target, source, env ):

        from SCons.Script import Touch

        source_include = _resolve_node_path( self._source_include_dir )
        target_include = str( self._target_include_dir )
        if refresh_staging_tree( source_include, target_include ):
            _package_build_info( env, "For package [{}], refreshed include staging [{}] from [{}]".format(
                    as_info( self._package_file_name ),
                    as_info( target_include ),
                    as_notice( source_include ),
            ) )

        source_lib = _resolve_node_path( self._source_lib_dir )
        target_lib = str( self._target_lib_dir )
        package_dir_name = os.path.normpath( str( self._package_source_dir ) )
        package_file_name = os.path.basename( str( self._package_file_name ) )
        lib_ignore = lambda _directory, names: lib_copy_ignore_names(
                names, package_dir_name, package_file_name
        )
        if refresh_staging_tree( source_lib, target_lib, ignore=lib_ignore ):
            _package_build_info( env, "For package [{}], refreshed lib staging [{}] from [{}]".format(
                    as_info( self._package_file_name ),
                    as_info( target_lib ),
                    as_notice( source_lib ),
            ) )

        source_modules = os.path.join( source_lib, 'modules' )
        target_modules = os.path.join( str( self._package_base_dir ), 'modules' )
        if os.path.isdir( source_modules ) and refresh_staging_tree(
                source_modules, target_modules
        ):
            _package_build_info( env, "For package [{}], refreshed modules staging [{}] from [{}]".format(
                    as_info( self._package_file_name ),
                    as_info( target_modules ),
                    as_notice( source_modules ),
            ) )

        from cuppa.package_managers.cuppa_publish_manifest import (
                remove_legacy_dependency_manifest,
                write_publish_manifest,
        )
        package_base = str( self._package_base_dir )
        if remove_legacy_dependency_manifest( package_base ):
            _package_build_info(
                    env,
                    "Removed legacy cuppa-dependency.json under [{}] "
                    "(traveling SoT is cuppa-publish.json)".format(
                            as_info( package_base )
                    ),
            )
        public_defines = self._public_defines_for( package_base, env )
        publish_path_written = write_publish_manifest(
                package_base,
                getattr( self, '_package', None ),
                getattr( self, '_version', None ),
                dependencies=getattr( self, '_dependencies', None ),
                env=env,
                default_use_libs=getattr( self, '_default_use_libs', None ),
                link=getattr( self, '_link', None ),
                lib_groups=getattr( self, '_lib_groups', None ),
                public_defines=public_defines,
                library_prefix=getattr( self, '_library_prefix', None ),
                pkg_config_dir=getattr( self, '_pkg_config_dir', None ),
        )
        _package_build_info( env, "Wrote [{}] for package [{}]".format(
                as_info( publish_path_written ),
                as_info( self._package_file_name ),
        ) )
        sconstruct_dir = None
        try:
            sconstruct_dir = env[ 'sconstruct_dir' ]
        except Exception:
            getter = getattr( env, 'get', None )
            if callable( getter ):
                sconstruct_dir = getter( 'sconstruct_dir' )
        if sconstruct_dir:
            seed_version = getattr( self, '_version', None )
            if getattr( self, '_preserves_floating_seed', False ):
                seed_version = getattr( self, '_seed_version', seed_version )
            seed_path = write_publish_manifest(
                    str( sconstruct_dir ),
                    getattr( self, '_package', None ),
                    seed_version,
                    dependencies=getattr( self, '_dependencies', None ),
                    env=env,
                    default_use_libs=getattr( self, '_default_use_libs', None ),
                    link=getattr( self, '_link', None ),
                    lib_groups=getattr( self, '_lib_groups', None ),
                    public_defines=public_defines,
                    library_prefix=getattr( self, '_library_prefix', None ),
                    pkg_config_dir=getattr( self, '_pkg_config_dir', None ),
            )
            _package_build_info( env, "Seeded publisher-tree [{}] for cascade discovery".format(
                    as_info( seed_path ),
            ) )

        _package_build_info( env, "Creating package [{}]...".format( as_info( str(target[0]) ) ) )
        archive_path = str( self._package_archive )
        staging_roots = [
                str( self._target_include_dir ),
                str( self._target_lib_dir ),
        ]
        modules_dir = os.path.join( package_base, 'modules' )
        if os.path.isdir( modules_dir ):
            staging_roots.append( modules_dir )
        staging_roots.append( publish_path_written )

        if package_archive_is_up_to_date( archive_path, staging_roots ):
            force = False
            getter = getattr( env, 'get_option', None )
            if callable( getter ):
                force = bool( getter( 'force' ) )
            if not force:
                _package_build_info(
                        env,
                        "Package archive [{}] is up to date; skipping recreate".format(
                                as_info( archive_path )
                        ),
                )
                env.Execute( Touch( target[0] ) )
                return None
            _package_build_info(
                    env,
                    "Package archive [{}] is up to date; --force recreating".format(
                            as_info( archive_path )
                    ),
            )

        returncode = create_package_archive(
                archive_path,
                env['abs_final_dir'],
                self._package_source_dir,
        )
        if returncode != 0:
            logger.error( "Creating package archive [{}] failed with return code [{}]".format(
                    as_error( archive_path ),
                    as_error( str( returncode ) ) )
            )
            return returncode

        try:
            import cuppa.progress
            stage = os.path.join( env['abs_final_dir'], self._package_source_dir )
            cuppa.progress.write_terse_transfer_action(
                    env, "compress", stage, archive_path,
                    closes_parent=True,
            )
        except Exception:
            pass

        env.Execute( Touch( target[0] ) )
        _package_build_info( env, "Package [{}] created".format( as_info( archive_path ) ) )

        return None


    def amend_package( self, target, source, env ):
        """Rewrite ``cuppa-publish.json`` and retar without restaging binaries.

        Prefer an existing ``final/<package>/<version>/`` stage (mode A). Otherwise
        extract a local archive into ``abs_final_dir`` (mode B), or download that
        archive from the registry first. Does not copy from ``source_include_dir`` /
        ``source_lib_dir``. Removes any legacy ``cuppa-dependency.json`` twin.
        """
        from SCons.Script import Touch

        from cuppa.package_managers.package_amend import package_stage_has_payload
        from cuppa.utility.download import DownloadError

        package_base = str( self._package_base_dir )
        archive_path = str( self._package_archive )
        abs_final = self._abs_final_dir

        stage_ok = package_stage_has_payload( package_base )
        archive_ok = os.path.isfile( archive_path )

        if not stage_ok and not archive_ok:
            url = getattr( self, '_package_location', None )
            if not url:
                logger.error(
                        "Cannot amend package [{}]: no staged tree at [{}], "
                        "no local archive at [{}], and no registry URL"
                        .format(
                                as_error( self._package_file_name ),
                                as_error( package_base ),
                                as_error( archive_path ),
                        )
                )
                return 1
            logger.info(
                    "Downloading package archive [{}] for metadata amend..."
                    .format( as_info( archive_path ) )
            )
            try:
                download_registry_package(
                        url,
                        archive_path,
                        custom_token=getattr( self, '_custom_token', None ),
                        label=os.path.basename( archive_path ),
                )
            except DownloadError as error:
                logger.error(
                        "Failed to download package archive for amend [{}]: {}"
                        .format( as_error( archive_path ), error )
                )
                return 1
            archive_ok = os.path.isfile( archive_path )

        if not stage_ok and archive_ok:
            _package_build_info(
                    env,
                    "Extracting [{}] into [{}] for metadata amend..."
                    .format( as_info( archive_path ), as_info( abs_final ) ),
            )
            returncode = extract_package_archive( archive_path, abs_final )
            if returncode != 0:
                return returncode
            stage_ok = package_stage_has_payload( package_base )

        if not stage_ok:
            logger.error(
                    "Cannot amend package [{}]: no usable stage under [{}] "
                    "(need include/ or lib/ after extract)"
                    .format( as_error( self._package_file_name ), as_error( package_base ) )
            )
            return 1

        from cuppa.package_managers.cuppa_publish_manifest import (
                remove_legacy_dependency_manifest,
                write_publish_manifest,
        )
        if remove_legacy_dependency_manifest( package_base ):
            _package_build_info(
                    env,
                    "Removed legacy cuppa-dependency.json under [{}] "
                    "(traveling SoT is cuppa-publish.json)".format(
                            as_info( package_base )
                    ),
            )
        public_defines = self._public_defines_for( package_base, env )
        publish_path_written = write_publish_manifest(
                package_base,
                getattr( self, '_package', None ),
                getattr( self, '_version', None ),
                dependencies=getattr( self, '_dependencies', None ),
                env=env,
                default_use_libs=getattr( self, '_default_use_libs', None ),
                link=getattr( self, '_link', None ),
                lib_groups=getattr( self, '_lib_groups', None ),
                public_defines=public_defines,
                library_prefix=getattr( self, '_library_prefix', None ),
                pkg_config_dir=getattr( self, '_pkg_config_dir', None ),
        )
        _package_build_info( env, "Amended [{}] for package [{}]".format(
                as_info( publish_path_written ),
                as_info( self._package_file_name ),
        ) )
        # Same publisher-tree seed as build_package: cascade walks
        # cuppa-publish.json next to sconstruct (_edges_from_publish_file),
        # not the staged final/<pkg>/<ver>/ copy. Without this, amend leaves
        # the DAG walk stuck at the tip roots when the root seed is missing
        # or stale (soak: 9 → 2 packages after root seed deleted).
        sconstruct_dir = None
        try:
            sconstruct_dir = env[ 'sconstruct_dir' ]
        except Exception:
            getter = getattr( env, 'get', None )
            if callable( getter ):
                sconstruct_dir = getter( 'sconstruct_dir' )
        if sconstruct_dir:
            seed_version = getattr( self, '_version', None )
            if getattr( self, '_preserves_floating_seed', False ):
                seed_version = getattr( self, '_seed_version', seed_version )
            seed_path = write_publish_manifest(
                    str( sconstruct_dir ),
                    getattr( self, '_package', None ),
                    seed_version,
                    dependencies=getattr( self, '_dependencies', None ),
                    env=env,
                    default_use_libs=getattr( self, '_default_use_libs', None ),
                    link=getattr( self, '_link', None ),
                    lib_groups=getattr( self, '_lib_groups', None ),
                    public_defines=public_defines,
                    library_prefix=getattr( self, '_library_prefix', None ),
                    pkg_config_dir=getattr( self, '_pkg_config_dir', None ),
            )
            _package_build_info( env, "Seeded publisher-tree [{}] for cascade discovery".format(
                    as_info( seed_path ),
            ) )

        # AlwaysBuild keeps the amend Command running under cascade nests, but
        # skip the retar when traveling metadata (and payload) did not change
        # relative to the existing archive — same freshness check as build_package.
        staging_roots = [
                str( self._target_include_dir ),
                str( self._target_lib_dir ),
        ]
        modules_dir = os.path.join( package_base, 'modules' )
        if os.path.isdir( modules_dir ):
            staging_roots.append( modules_dir )
        staging_roots.append( publish_path_written )

        if package_archive_is_up_to_date( archive_path, staging_roots ):
            force = False
            getter = getattr( env, 'get_option', None )
            if callable( getter ):
                force = bool( getter( 'force' ) )
            if not force:
                _package_build_info(
                        env,
                        "Package archive [{}] already matches amended stage; "
                        "skipping recreate".format( as_info( archive_path ) ),
                )
                env.Execute( Touch( target[0] ) )
                _package_build_info( env, "Package [{}] amend up to date".format(
                        as_info( archive_path )
                ) )
                return None
            _package_build_info(
                    env,
                    "Package archive [{}] already matches amended stage; "
                    "--force recreating".format( as_info( archive_path ) ),
            )

        _package_build_info( env, "Recreating package [{}] after metadata amend...".format(
                as_info( archive_path )
        ) )
        returncode = create_package_archive(
                archive_path,
                abs_final,
                self._package_source_dir,
        )
        if returncode != 0:
            logger.error( "Creating package archive [{}] failed with return code [{}]".format(
                    as_error( archive_path ),
                    as_error( str( returncode ) ) )
            )
            return returncode

        try:
            import cuppa.progress
            stage = os.path.join( abs_final, self._package_source_dir )
            cuppa.progress.write_terse_transfer_action(
                    env, "compress", stage, archive_path,
                    closes_parent=True,
            )
        except Exception:
            pass

        env.Execute( Touch( target[0] ) )
        _package_build_info( env, "Package [{}] amended".format( as_info( archive_path ) ) )
        return None


    def publish_package( self, target, source, env ):

        from SCons.Script import Touch
        from cuppa.utility.download import UploadError

        archive_path = str( self._package_archive )
        location = getattr( self, '_package_location', None ) or archive_path
        _package_build_info( env, "Publishing package [{}] to [{}]...".format(
                as_info( archive_path ),
                as_info( location ),
        ) )

        try:
            upload_registry_package(
                    location,
                    archive_path,
                    custom_token=getattr( self, '_custom_token', None ),
                    label=os.path.basename( archive_path ) or archive_path,
            )
        except UploadError as error:
            logger.error( "Publishing [{}] to [{}] failed: {}".format(
                    as_error( archive_path ),
                    as_error( location ),
                    as_error( str( error.parameter ) ),
            ) )
            return 1

        env.Execute( Touch( target[0] ) )
        _package_build_info( env, "Package [{}] published".format( as_info( archive_path ) ) )
        try:
            import cuppa.progress
            cuppa.progress.write_terse_transfer_action(
                    env,
                    "publish",
                    archive_path,
                    location,
                    closes_parent=True,
            )
        except Exception:
            pass
        try:
            from cuppa.package_managers.package_cascade import record_nested_upload
            record_nested_upload(
                    package_dir=str( self._package_base_dir ),
                    archive_path=archive_path,
            )
        except Exception:
            pass

        return None


    def package_variant( self ):
        return self._package_variant


    def sources( self ):
        # List include/lib as SCons sources when they live outside ``abs_final_dir``.
        # Do not add dirs under (or equal to) ``abs_final_dir``: the archive and
        # stamps live there, and listing that tree as a Command source creates a
        # dependency cycle. Library rebuilds in the usual Cuppa-built case are
        # already covered by the ``source`` argument to ``env.PublishPackage``.
        abs_final = getattr( self, '_abs_final_dir', None )
        if abs_final is None and self._package_archive is not None:
            abs_final = os.path.dirname( str( self._package_archive ) )
        result = []
        for node in ( self._source_include_dir, self._source_lib_dir ):
            if node is None:
                continue
            if path_outside_package_final( str( node ), abs_final ):
                result.append( node )
        return result



    def package_published( self ):
        return self._package_published_id


    def package( self ):
        return self._package_built_id


    def package_archive( self ):
        return self._package_archive


    def clean_targets( self ):
        return self._clean_targets



class GitlabPackageInstaller:

    def __init__(
            self,
            env,
            target_dir=None,
            registry=None,
            package=None,
            version=None,
            variant=None,
            library_prefix=None,
            pkg_config_dir=None,
            custom_token=None
        ):

        self._env = env
        if not target_dir:
            self._target_dir = env['dependencies_root']
            if not os.path.isabs( self._target_dir ):
                self._target_dir = os.path.abspath( os.path.join( env['sconstruct_dir'], self._target_dir ) )
        else:
            self._target_dir = str(target_dir)

        self._candidates = consume_archive_candidates(
                env,
                registry=registry,
                package=package,
                version=version,
                variant=variant,
        )
        stems = [ item[0] for item in self._candidates ]
        preferred_file = self._candidates[0][1] if self._candidates else package_file_name(
                env, package=package, variant=variant
        )
        preferred_target = os.path.join( self._target_dir, preferred_file )
        existing, _stem = resolve_cached_consume_archive( self._target_dir, stems )
        self._download_target = existing or preferred_target
        download_dir = os.path.split( self._download_target )[0]
        self._extraction_dir = os.path.join( download_dir, tool_variant( env, variant=variant ) )
        self._package_dir = os.path.join( self._extraction_dir, package, version )
        self._include_dir = os.path.join( self._package_dir, 'include' )
        self._lib_dir = os.path.join( self._package_dir, 'lib' )

        self._pkg_config_dir = None
        if pkg_config_dir:
            if os.path.isabs(pkg_config_dir):
                self._pkg_config_dir = pkg_config_dir
            else:
                self._pkg_config_dir = os.path.join( self._package_dir, pkg_config_dir )

        self._library_prefix = library_prefix

        if not os.path.exists( self._extraction_dir ):
            os.makedirs( self._extraction_dir )

        self._custom_token = custom_token
        self._package_file = os.path.basename( self._download_target )


    def __call__( self, target, source, env ):

        if not os.path.exists( self._download_target ):
            from cuppa.utility.download import DownloadError
            try:
                dest, filename, _stem = download_first_available_package(
                        self._candidates,
                        self._target_dir,
                        custom_token=self._custom_token,
                        env=env,
                )
                self._download_target = dest
                self._package_file = filename
            except DownloadError as error:
                logger.error( "Failed to download [{}]: {}".format(
                        as_error( self._package_file ),
                        as_error( str( error.parameter ) ),
                ) )
                return 1

        if not os.path.exists( str(target[0]) ):
            logger.info( "Extracting [{}] into [{}]".format(
                    as_info( self._download_target ),
                    as_info( self._extraction_dir ),
            ) )
            returncode = extract_package_archive( self._download_target, self._extraction_dir )
            if returncode != 0:
                logger.error( "Extracting [{}] failed with return code [{}]".format(
                        as_error( self._download_target ),
                        as_error( str( returncode ) ) )
                )
                return returncode

        return None


    def download_target( self ):
        return self._download_target


    def extraction_dir( self ):
        return self._extraction_dir


    def package_dir( self ):
        return self._package_dir


    def include_dir( self ):
        return self._include_dir


    def lib_dir( self ):
        return self._lib_dir


    def build_with( self, env, libs=[], depends_on=[] ):

        from SCons.Script import Flatten

        includes = env.AppendUnique( SYSINCPATH = self.include_dir() )
        env.Depends( includes, depends_on )

        libs = Flatten( libs )

        if self._pkg_config_dir:
            library_prefix = self._library_prefix and self._library_prefix or ""

            libraries = []
            for lib in libs:
                prefix = lib.startswith( library_prefix ) and "" or library_prefix
                libraries.append( prefix + lib )

            command = 'pkg-config --with-path={pkg_config_dir} {libraries} --libs --cflags'.format(
                    pkg_config_dir=self._pkg_config_dir,
                    libraries=" ".join( libraries )
            )

            logger.debug( "Using pkg-config command [{}]".format( as_info( command ) ) )

            env.ParseConfig( command )
        else:
            from cuppa.toolchains.link_append import append_static_libs
            append_static_libs( env, self.static_libs( env, libs ) )


    def static_libs( self, env, libs ):

        from SCons.Script import Flatten

        libs = Flatten( libs )
        env = self._env
        staticlibs = []
        library_prefix = self._library_prefix and self._library_prefix or ""
        for lib in libs:
            prefix = lib.startswith( library_prefix ) and "" or library_prefix
            library_path = os.path.join( self._lib_dir, env['LIBPREFIX'] + prefix + lib + env['LIBSUFFIX'] )
            staticlibs.append( env.File( library_path ) )
        return staticlibs


class GitlabPackageDependencyException(Exception):
    def __init__(self, value):
        self.parameter = value
    def __str__(self):
        return repr(self.parameter)


class GitlabPackageDependency:

    _options = {
        "registry"       : {
            "help": "package registry to build against",
            "metavar": "REGISTRY_URL",
        },
        "package"        : {
            "help": "package to build against from the specified registry",
            "metavar": "PACKAGE_NAME",
        },
        "version"        : {
            "help": "package version to build against",
            "metavar": "VERSION",
        },
        "variant"        : {
            "help": "package variant to build against",
            "metavar": "VARIANT",
        },
        "library-prefix" : {
            "help": "package library prefix that can be used (or omitted) when referencing libs from the package",
            "metavar": "LIBRARY_PREFIX",
        },
        "pkg-config-dir" : {
            "help": "package pkg-config folder to use to find pc files",
            "metavar": "PKG_CONFIG_DIR",
        },
        "develop"        : {
            "help": "local package to build against when in develop mode",
            "metavar": "DEVELOP_PATH",
        },
        "package-source" : {
            "help": "repository this package is published from, optionally pinned as url@branch; "
                    "used to clone a develop working copy and to find a publisher tree for cascade",
            "metavar": "URL[@BRANCH]",
        },
        "custom-token"   : {
            "help": "custom token that should be used to authenticate with the registry",
            "metavar": "TOKEN",
        },
        "os-override"    : {
            "help": "OS segment override for registry lookup (does not change published stems)",
            "scope": "package-manager-override",
            "metavar": "OS_ID",
        },
        "toolchain-override": {
            "help": "toolchain token override for registry lookup (for example gcc152 or gcc15)",
            "scope": "package-manager-override",
            "metavar": "TOOLCHAIN_TOKEN",
        },
    }

    @classmethod
    def option_id( cls, manager, name, option, attributes=None ):
        """Return the registered option id.

        Existing package settings retain ``<name>-<manager>-<setting>``. Loud
        consume overrides reserve ``package-<manager>-<override>-<name>`` so a
        project-supplied dependency name cannot occupy the leading namespace.
        """
        attributes = attributes or {}
        if attributes.get( 'scope' ) == 'package-manager-override':
            return "-".join( [ "package", manager, option, name ] )
        return "-".join( [ name, manager, option ] )


    class add_option_factory:

        def __init__( self, manager, name, add_option ):
            self._manager = manager
            self._name = name
            self._add_option = add_option

        def __call__( self, option, attributes ):
            option_id = GitlabPackageDependency.option_id(
                    self._manager, self._name, option, attributes
            )
            # Auto-topic: package dependency name (cuppa help <name>).
            kwargs = {
                    "dest": option_id,
                    "type": "string",
                    "nargs": 1,
                    "action": "store",
                    "topics": ( self._name, ),
                    "dependency_kind": "gitlab-package",
                    "help": "{}: {}".format( self._name, attributes["help"] ),
            }
            metavar = attributes.get( "metavar" )
            if metavar:
                kwargs[ "metavar" ] = metavar
            self._add_option( "--" + option_id, **kwargs )


    @classmethod
    def add_options( cls, manager, name, add_option ):
        AddOption = cls.add_option_factory( manager, name, add_option )
        for option, attributes in cls._options.items():
            AddOption( option, attributes )


    @classmethod
    def _member( cls, option ):
        return "_" + option.replace( "-", "_" )


    @classmethod
    def _arg( cls, option ):
        return option.replace( "-", "_" )


    @classmethod
    def _id( cls, package, version, variant ):
        return "/".join( [ package, version, variant ] )


    @classmethod
    def package_id( cls, package, env ):

        manager = getattr( package, '_package_manager', 'gitlab' )
        name = getattr( package, '_name', None ) or getattr( package, '_package', None )
        for option, attributes in cls._options.items():
            option_id = cls.option_id( manager, name, option, attributes )
            logger.trace( "Getting option for [{}]".format( as_notice(option_id) ) )
            env_option = env.get_option( option_id )
            if env_option:
                logger.trace( "Setting option for [{}] to [{}]".format(
                        as_notice(option_id),
                        as_info(str(env_option))
                ) )
                setattr( package, cls._member(option), env_option )

        if not package._variant:
            package._variant = "rel"

        package.default_version( package._version, env )

        use_develop = env.get_option( "develop" )

        # Extraction dirs are per tool_variant; without this key a multi-toolchain run
        # reuses the first package instance and only resolves one tree.
        try:
            build_id = tool_variant( env, variant=package._variant )
        except ( KeyError, AttributeError, TypeError ):
            build_id = None

        from cuppa.toolchains.identity import (
            option_text,
            package_identity_fallback_enabled,
            package_os_identity,
            package_os_override,
        )

        identity = (
            package._registry,
            package._package,
            package._version,
            package._variant,
            use_develop,
            build_id,
            option_text( getattr( package, '_os_override', None ) ),
            option_text( getattr( package, '_toolchain_override', None ) ),
            package_os_override( env ),
            package_identity_fallback_enabled( env ),
            package_os_identity( env ),
        )

        short_id = cls._id( package._package, package._version, package._variant )

        logger.debug( "Identity for package [{}] is [{}]".format( as_info(short_id), as_notice(str(identity)) ) )

        args = {}

        for option in cls._options:
            args[cls._arg(option)] = getattr( package, cls._member(option), None )

        return { "id": identity, "args": args }


    def _label_terse_package( self, kind=None ):
        name = self._dependency_name
        if not name or not getattr( self, "_package_dir", None ):
            return
        import cuppa.progress
        folder = "{}/{}".format( self._package, self.version() )
        if kind is None:
            kind = getattr( self, "_terse_location_kind", None ) or "package"
        self._terse_location_kind = kind
        cuppa.progress.label_terse_location(
                self._cuppa_env, name, self._package_dir, scope="sconstruct",
                build_folder=folder, kind=kind,
        )

    def _note_local_stage( self, flag_label ):
        """Info when not terse; location map already covers ``--terse-output``."""
        if self._clean:
            return
        self._label_terse_package()
        if self._cuppa_env.get( "terse_output" ):
            return
        logger.info(
                "{}: using locally staged package [{}] from [{}]"
                .format(
                        flag_label,
                        as_info( self._package_id ),
                        as_notice( display_path( self._package_dir ) ),
                )
        )


    def _terse_retrieve( self ):
        import cuppa.progress
        return cuppa.progress.terse_resolve_child_enabled(
                self._cuppa_env, self._dependency_name,
        )


    def _terse_collect( self, status="ok", remark="", registry="", archive_path="" ):
        """``→ [collect]  <name> · ver · <registry> → <downloads>/packages/<name>/file``."""
        import cuppa.progress
        reg_token = ""
        if registry:
            reg_token = cuppa.progress.label_terse_registry( self._cuppa_env, registry )
        archive = os.path.basename( str( archive_path or "" ) )
        return cuppa.progress.write_terse_package_collect(
                self._cuppa_env,
                self._dependency_name,
                self.version(),
                reg_token,
                archive,
                status=status,
                remark=remark,
        )


    def _terse_extract( self, status="ok", remark="", archive_path="" ):
        """``→ [extract]  <name> · ver · <downloads>/…/file → <dependencies>/<stem>/<name>``."""
        import cuppa.progress
        archive = os.path.basename( str( archive_path or "" ) )
        return cuppa.progress.write_terse_package_extract(
                self._cuppa_env,
                self._dependency_name,
                self.version(),
                archive,
                getattr( self, "_tool_variant", "" ) or "",
                status=status,
                remark=remark,
        )


    def _terse_refresh( self, *fields ):
        """``→ [refresh]  <name> · ver · cleared cache · re-fetching`` (force path)."""
        import cuppa.progress
        self._label_terse_package()
        return cuppa.progress.write_terse_resolve_child(
                self._cuppa_env,
                "refresh",
                self._dependency_name,
                self.version(),
                *fields,
        )

    def is_option_set( self, option ):
        return option in self._cuppa_env and self._cuppa_env[option] or False


    def __init__(
            self,
            cuppa_env,
            registry=None,
            package=None,
            version=None,
            variant=None,
            library_prefix=None,
            pkg_config_dir=None,
            custom_token=None,
            develop=None,
            package_source=None,
            os_override=None,
            toolchain_override=None,
            dependency_name=None,
        ):

        from cuppa.toolchains.identity import option_text
        self._os_override = option_text( os_override )
        self._toolchain_override = option_text( toolchain_override )

        self._cuppa_env = cuppa_env
        self._env = None
        self._offline = self.is_option_set( "offline" )
        self._clean = self.is_option_set( "clean" )
        self._dump = self.is_option_set( "dump" )
        self._dependency_name = dependency_name

        use_develop = self.is_option_set( "develop" )
        self._develop = develop
        # Metadata only: where this package is published from, for --clone-develop and for
        # cascade to find a publisher tree. Nothing about consuming the package uses it.
        self._package_source = package_source

        self._registry = registry
        self._package = package
        self._version = version
        self.version()

        self._variant = variant

        if not self._variant:
            self._variant = "rel"

        # None means "not passed": the traveling manifest supplies the value.
        # A string, including "", is the consumer override.
        self._library_prefix_argument = library_prefix
        self._pkg_config_dir_argument = pkg_config_dir

        self._package_id = "/".join( [ package, self.version(), self._variant ] )

        # Count selective --refresh-downloads names even when this construction
        # later skips network work (develop, dump, storage resolve-only).
        if refresh_downloads_applies( self._dependency_name, self._package ):
            note_refresh_downloads_seen( self._dependency_name, self._package )

        cuppa.core.storage_options.report_roots( cuppa_env )

        cache_dir = os.path.join(
                cuppa_env['downloads_root'], 'packages', package, self.version()
        )
        candidates = consume_archive_candidates(
                cuppa_env,
                registry=registry,
                package=package,
                version=self.version(),
                variant=self._variant,
                package_os=self._os_override,
                package_toolchain=self._toolchain_override,
        )
        stems = [ item[0] for item in candidates ]
        preferred_file = candidates[0][1] if candidates else package_file_name(
                cuppa_env, package=package, variant=self._variant
        )
        preferred_target = os.path.join( cache_dir, preferred_file )
        existing, _existing_stem = resolve_cached_consume_archive( cache_dir, stems )
        self._download_target = existing or preferred_target
        package_file = os.path.basename( self._download_target )

        extraction_root = cuppa_env['dependencies_root']
        if not os.path.isabs( extraction_root ):
            extraction_root = os.path.abspath( os.path.join( cuppa_env['sconstruct_dir'], extraction_root ) )

        self._tool_variant = tool_variant( cuppa_env, variant=self._variant )
        self._extraction_dir = os.path.join( extraction_root, self._tool_variant )

        self._package_dir = os.path.join( self._extraction_dir, package, self.version() )
        self._using_develop = bool( self._develop and use_develop )
        self._develop_is_publisher_source = False

        if self._using_develop:
            # Anchored to the sconstruct directory, not the working directory, so
            # develop="../../widget" means the same thing wherever cuppa is invoked
            # from and matches the path --list-develop reports.
            from cuppa.location import develop_location
            from cuppa.package_managers.package_cascade import (
                    develop_is_publisher_source,
                    develop_names_a_publisher_tree,
            )
            self._develop = develop_location( cuppa_env['sconstruct_dir'], self._develop )
            if develop_is_publisher_source( cuppa_env, self._develop ):
                # Publisher source tree: tip consumes the local stage under
                # final/<package>/<version>/ (discover by default; nest-build with
                # --stage-develop). Nested sessions fall through to the registry.
                self._using_develop = False
                self._develop_is_publisher_source = True
                logger.info(
                        "Package [{}] develop tree [{}] is a publisher source; "
                        "this build will consume its local package stage"
                        .format(
                                as_info( self._package_id ),
                                as_notice( display_path( self._develop ) )
                        )
                )
            else:
                self._package_dir = self._develop
                if (
                        not develop_names_a_publisher_tree( self._develop )
                        and (
                                os.path.isdir( os.path.join( self._develop, "include" ) )
                                or os.path.isdir( os.path.join( self._develop, "lib" ) )
                        )
                ):
                    logger.info(
                            "Note: develop= for [{}] names a built package prefix at "
                            "[{}]; a publisher source tree (with an sconstruct) is "
                            "built locally under --develop instead"
                            .format(
                                    as_info( self._package_id ),
                                    as_notice( display_path( self._develop ) )
                            )
                    )

        self._include_dir = os.path.join( self._package_dir, 'include' )
        self._lib_dir = os.path.join( self._package_dir, 'lib' )

        # dump / storage resolve-only: paths are known; do not download, extract, or nest.
        # --offline still extracts from a cached archive when one is present.
        # -c / --clean: may nest-clean publisher develop trees when --stage-develop is set.
        if self._dump or self._cuppa_env.get( 'storage_resolve_only' ):
            return

        if self._develop_is_publisher_source:
            from cuppa.package_managers.package_cascade import (
                    consume_develop_package_stage,
            )
            stage = consume_develop_package_stage(
                    cuppa_env,
                    self._develop,
                    package,
                    self.version(),
                    label=self._package_id,
            )
            if stage:
                self._package_dir = stage
                self._include_dir = os.path.join( self._package_dir, 'include' )
                self._lib_dir = os.path.join( self._package_dir, 'lib' )
                self._terse_location_kind = "develop_package"
                self._note_local_stage( "--develop" )
                return
            if self._clean:
                return
            # Nested session: fall through to registry download.

        # Forest tip consume: develop already handled above. Ranking: active
        # --develop wins; otherwise tip links publisher-root stages
        # (--build-cascade-dependencies nests on miss;
        # --consume-cascade-dependencies binds only). No extract mutate.
        if (
                not self._using_develop
                and not self._develop_is_publisher_source
        ):
            from cuppa.package_managers.package_cascade import (
                    build_cascade_dependencies_enabled,
                    cascade_enabled,
                    consume_build_cascade_package_stage,
                    consume_cascade_dependencies_enabled,
            )
            if cascade_enabled( cuppa_env ) and (
                    build_cascade_dependencies_enabled( cuppa_env )
                    or consume_cascade_dependencies_enabled( cuppa_env )
            ):
                stage = consume_build_cascade_package_stage(
                        cuppa_env,
                        package,
                        self.version(),
                        name=self._dependency_name or package,
                        registry=self._registry,
                        package_source=self._package_source,
                        label=self._package_id,
                )
                if stage:
                    self._package_dir = stage
                    self._include_dir = os.path.join( self._package_dir, 'include' )
                    self._lib_dir = os.path.join( self._package_dir, 'lib' )
                    bind_flag = (
                            "--build-cascade-dependencies"
                            if build_cascade_dependencies_enabled( cuppa_env )
                            else "--consume-cascade-dependencies"
                    )
                    self._terse_location_kind = "staged_package"
                    self._note_local_stage( bind_flag )
                    return

        if self._clean:
            return

        if self._using_develop:
            self._terse_location_kind = "develop_package"
            self._label_terse_package()
            if not cuppa_env.get( "terse_output" ):
                logger.info( "--develop specified so using package [{}] from [{}]".format(
                        as_info( self._package_id ),
                        # Anchoring leaves the `..` segments that got here; they are noise
                        # in a message, and the develop reports already drop them.
                        as_notice( display_path( self._package_dir ) )
                ) )
            return

        want_refresh = refresh_downloads_applies(
                self._dependency_name, self._package
        )
        # Durable ``[refresh]`` waits until the re-fetch (download) finishes —
        # heartbeat owns the live bar; then ``cache re-fetched`` (like ``[update]``).
        self._force_refresh_pending = False
        if want_refresh:
            no_exec = bool(
                    self.is_option_set( "no_exec" )
                    or self._cuppa_env.get( 'no_exec' )
            )
            if no_exec:
                # Dry-run: no work completes — record the decision now.
                message = (
                        "--refresh-downloads: would re-fetch package [{}] "
                        "(skipped under -n / --no-exec)".format(
                                as_info( self._package_id )
                        )
                )
                if not self._terse_refresh( "would re-fetch" ):
                    logger.info( message )
                else:
                    logger.debug( message )
            elif self._offline:
                logger.error(
                        "--refresh-downloads cannot run in OFFLINE mode "
                        "(package [{}])".format( as_error( self._package_id ) )
                )
                raise GitlabPackageDependencyException(
                        "--refresh-downloads cannot run in OFFLINE mode "
                        "(package [{}]). Drop --offline to re-fetch, or omit "
                        "--refresh-downloads.".format( self._package_id )
                )
            else:
                self._label_terse_package()
                removed = _remove_package_consume_cache(
                        cache_dir, self._package_dir, self._package_id
                )
                if removed:
                    message = (
                            "--refresh-downloads: cleared {} path(s) for "
                            "package [{}]; re-fetching".format(
                                    as_info( str( len( removed ) ) ),
                                    as_info( self._package_id ),
                            )
                    )
                else:
                    message = (
                            "--refresh-downloads: no cached archive/extract "
                            "for package [{}]; fetching".format(
                                    as_info( self._package_id )
                            )
                    )
                # Start-of-work chatter only; durable ``[refresh]`` after download.
                if self._cuppa_env.get( "terse_output" ):
                    logger.debug( message )
                else:
                    logger.info( message )
                self._force_refresh_pending = True
                # Prefer the configured stem after a force clear (do not reuse a
                # sibling stem that survived a partial remove).
                self._download_target = preferred_target
                package_file = os.path.basename( self._download_target )

        if not os.path.exists( self._extraction_dir ):
            os.makedirs( self._extraction_dir )

        # Prefer an already-cached alternate extension or identity stem.
        existing, _existing_stem = resolve_cached_consume_archive( cache_dir, stems )
        if existing:
            self._download_target = existing
            package_file = os.path.basename( existing )

        # Online conditional freshness: HEAD before reuse when an archive is
        # already cached. Force --refresh-downloads already handled above.
        # Plan: design/archive/package-download-freshness.md.
        no_exec = bool(
                self.is_option_set( "no_exec" )
                or self._cuppa_env.get( 'no_exec' )
        )
        if (
                not self._offline
                and not want_refresh
                and os.path.exists( self._download_target )
        ):
            from cuppa.package_managers.package_download_freshness import (
                    MATCH,
                    STALE,
                    UNVERIFIED,
                    check_cached_archive_freshness,
                    url_for_cached_archive,
            )
            freshness_url = url_for_cached_archive(
                    candidates, self._download_target
            )
            if freshness_url:
                outcome, _identity, detail = check_cached_archive_freshness(
                        freshness_url,
                        self._download_target,
                        custom_token=custom_token,
                )
                if outcome == STALE:
                    if no_exec:
                        logger.info(
                                "Package archive [{}] for [{}] is not current "
                                "on the registry{}; would re-fetch "
                                "(skipped under -n / --no-exec)".format(
                                        as_info( package_file ),
                                        as_info( self._package_id ),
                                        " ({})".format( detail ) if detail else "",
                                )
                        )
                    else:
                        removed = _remove_package_consume_cache(
                                cache_dir, self._package_dir, self._package_id
                        )
                        logger.info(
                                "Package archive [{}] for [{}] changed on the "
                                "registry{}; cleared {} path(s) and "
                                "re-fetching".format(
                                        as_info( package_file ),
                                        as_info( self._package_id ),
                                        " ({})".format( detail ) if detail else "",
                                        as_info( str( len( removed ) ) ),
                                )
                        )
                        self._download_target = preferred_target
                        package_file = os.path.basename( self._download_target )
                elif outcome == UNVERIFIED:
                    self._label_terse_package()
                    remark = "unverified · using cached archive"
                    if not self._terse_collect(
                            status="warn",
                            remark=remark,
                            registry=registry,
                            archive_path=self._download_target,
                    ):
                        logger.warn(
                                "Could not verify package archive [{}] for "
                                "[{}] against the registry ({}). "
                                "This build is using the cached archive, "
                                "which might not be current.".format(
                                        as_info( package_file ),
                                        as_info( self._package_id ),
                                        as_warning( detail or "check failed" ),
                                )
                        )
                elif outcome == MATCH:
                    logger.debug(
                            "Package archive [{}] for [{}] matches the "
                            "registry".format(
                                    as_info( package_file ),
                                    as_info( self._package_id ),
                            )
                    )

        # The package file doesn't exist so lets attempt to download it
        if not self._offline:
            if not os.path.exists( self._download_target ):
                if not os.path.isdir( cache_dir ):
                    os.makedirs( cache_dir )
                from cuppa.utility.download import DownloadError
                self._label_terse_package()
                terse = self._terse_retrieve()
                if not terse:
                    logger.info( "Downloading package [{}] from [{}] (stems [{}])...".format(
                            as_info( self._package_id ),
                            as_notice( registry ),
                            as_info( ", ".join( stems ) )
                    ) )
                try:
                    dest, package_file, _stem = download_first_available_package(
                            candidates,
                            cache_dir,
                            custom_token=custom_token,
                            log_id=self._package_id,
                            env=self._cuppa_env,
                    )
                    self._download_target = dest
                    from cuppa.package_managers.package_download_freshness import (
                            record_archive_freshness_from_head,
                            url_for_cached_archive,
                    )
                    freshness_url = url_for_cached_archive(
                            candidates, self._download_target
                    )
                    if freshness_url:
                        record_archive_freshness_from_head(
                                freshness_url,
                                self._download_target,
                                custom_token=custom_token,
                        )
                except DownloadError as error:
                    from cuppa.utility.download import is_http_not_found
                    from cuppa.package_managers.package_cascade import (
                            register_deferred_cascade_fetch,
                            tip_package_is_cascade_eligible,
                    )
                    # Slice F: tip + cascade + eligible pin — wait for nested publish
                    # rather than dying before PublishPackage can run.
                    if (
                            is_http_not_found( error )
                            and tip_package_is_cascade_eligible(
                                    cuppa_env,
                                    package,
                                    package,
                                    self.version(),
                            )
                    ):
                        self._cascade_fetch_deferred = True
                        register_deferred_cascade_fetch(
                                package, self.version(), self._package_dir
                        )
                        logger.info(
                                "Package [{}] is not in the registry yet (404); "
                                "deferring tip consume until "
                                "--cascade publishes it"
                                .format( as_info( self._package_id ) )
                        )
                        return
                    self._terse_collect(
                            status="error",
                            remark="collect failed, no package available",
                            registry=registry,
                            archive_path=self._download_target,
                    )
                    if not terse:
                        logger.error( "Downloading package archives [{}] failed: {}".format(
                                as_error( ", ".join( stems ) ),
                                as_error( str( error.parameter ) ),
                        ) )
                    raise GitlabPackageDependencyException(
                        "Failed to download [{}]: {}".format(
                                ", ".join( stems ),
                                error.parameter,
                        )
                    )
                if getattr( self, "_force_refresh_pending", False ):
                    # Re-fetch (download) finished — durable refresh before collect.
                    if not self._terse_refresh( "cache re-fetched" ):
                        logger.info(
                                "--refresh-downloads: package [{}] cache "
                                "re-fetched".format( as_info( self._package_id ) )
                        )
                    self._force_refresh_pending = False
                self._terse_collect(
                        registry=registry,
                        archive_path=self._download_target,
                )
                if not terse:
                    logger.info( "Package archive [{}] downloaded successfully for package [{}] from [{}]".format(
                            as_info( package_file ),
                            as_info( self._package_id ),
                            as_notice( registry )
                    ) )
        elif self._offline and not os.path.exists(self._download_target):
            logger.error(
                "Running in {offline} mode and [{download_target}] does not exist so package cannot be retrieved at this time.".format(
                    offline = as_info_label("OFFLINE"),
                    download_target = as_error(self._download_target)
            ) )
            raise GitlabPackageDependencyException(
                "Running in {offline} mode and [{download_target}] does not exist so package cannot be retrieved at this time.".format(
                    offline = "OFFLINE",
                    download_target = self._download_target
            ) )

        # If there is no include_dir then we didn't successfully extract this before
        if not os.path.exists( self._include_dir ):
            if os.path.exists( self._download_target ):
                # Map may already exist after collect; safe if this is extract-only
                # from a cached archive (no download this run).
                self._label_terse_package()
                logger.debug( "Extracting package [{}] to [{}]".format(
                        as_info( self._download_target ),
                        as_info( self._extraction_dir ),
                ) )
                terse = self._terse_retrieve()
                if not terse:
                    logger.info( "Extracting package archive [{}] to [{}]...".format(
                            as_info( package_file ),
                            as_info( self._extraction_dir )
                    ) )
                returncode = extract_package_archive( self._download_target, self._extraction_dir )
                if returncode != 0:
                    self._terse_extract(
                            status="error",
                            remark="extract failed",
                            archive_path=self._download_target,
                    )
                    if not terse:
                        logger.error( "Extracting [{}] failed with return code [{}]".format(
                                as_error( self._download_target ),
                                as_error( str( returncode ) )
                        ) )
                    raise GitlabPackageDependencyException(
                        "Extracting [{}] failed with return code [{}]".format(
                                self._download_target, str( returncode )
                        )
                    )
                self._terse_extract( archive_path=self._download_target )
                if not terse:
                    logger.info( "Package archive [{}] successfully extracted to [{}]".format(
                            as_info( package_file ),
                            as_info( self._extraction_dir )
                    ) )
            else:
                logger.error( "Cannot extract [{}] for package [{}] as the file does not exist".format(
                        as_error( self._download_target ),
                        as_error( self._package_id )
                ) )
        else:
            if not self._terse_retrieve():
                logger.info( "Using package [{}] from [{}]".format(
                        as_info( self._package_id ),
                        as_notice( os.path.join( self._extraction_dir, package, self.version() ) )
                ) )


    # Observers
    def version( self ):
        return self._version


    def download_target( self ):
        return self._download_target


    def extraction_dir( self ):
        return self._extraction_dir


    def package_dir( self ):
        return self._package_dir


    def include_dir( self ):
        return self._include_dir


    def lib_dir( self ):
        return self._lib_dir


    def local( self ):
        return self._extraction_dir


    def storage_paths( self ):
        """On-disk paths this package owns under the storage roots (optional protocol)."""
        paths = {
            'dependencies': [],
            'downloads': [],
            'build': [],
            'develop': [],
        }
        if getattr( self, '_using_develop', False ):
            if self._package_dir:
                paths['develop'].append( self._package_dir )
            return paths

        if getattr( self, '_develop_is_publisher_source', False ) and self._develop:
            paths['develop'].append( self._develop )
            return paths

        if getattr( self, '_package_dir', None ):
            paths['dependencies'].append( self._package_dir )
        if getattr( self, '_download_target', None ):
            paths['downloads'].append( self._download_target )
        return paths


    def storage_qualifier( self ):
        return self.version()


    def storage_tool_variant( self ):
        return getattr( self, '_tool_variant', None )


    def remote_location( self ):
        """Registry identity string for listing (registry/package/version)."""
        registry = getattr( self, '_registry', None )
        package = getattr( self, '_package', None )
        version = self.version()
        parts = [ part for part in ( registry, package, version ) if part ]
        return '/'.join( str( part ) for part in parts ) if parts else None


    def _resolved_library_prefix( self ):
        """Consumer argument wins. Otherwise the traveling manifest. Else none."""
        argument = getattr( self, '_library_prefix_argument', None )
        if argument is not None:
            return argument or ""
        pinned = getattr( self, '_library_prefix', None )
        if pinned:
            return pinned
        from cuppa.package_managers.cuppa_publish_manifest import package_library_prefix
        package_dir = getattr( self, '_package_dir', None )
        if not package_dir:
            return ""
        return package_library_prefix( package_dir ) or ""


    def _resolved_pkg_config_dir( self ):
        """Absolute pkg-config directory, or ``None`` when pkg-config is off.

        Consumer argument wins, including ``""`` to turn it off. Otherwise the
        traveling manifest. A missing manifest key does not mean ``lib/pkgconfig``.
        A path already stored on ``_pkg_config_dir`` (tests, older call sites)
        is used when the consumer did not pass an argument.
        """
        argument = getattr( self, '_pkg_config_dir_argument', None )
        if argument is not None:
            spec = str( argument ).strip()
            if not spec:
                return None
        else:
            pinned = getattr( self, '_pkg_config_dir', None )
            if pinned:
                return pinned
            from cuppa.package_managers.cuppa_publish_manifest import package_pkg_config_dir
            package_dir = getattr( self, '_package_dir', None )
            if not package_dir:
                return None
            spec = package_pkg_config_dir( package_dir )
            if not spec:
                return None
        if os.path.isabs( spec ):
            return os.path.abspath( spec )
        package_dir = getattr( self, '_package_dir', None )
        if not package_dir:
            return None
        return os.path.abspath( os.path.join( package_dir, spec ) )


    # Package Interface

    def initialise_build_variant( self, env, toolchain, variant, dependency_name=None ):
        logger.debug( "Initialise build variant for [{}:{}] for package [{}] by adding SYSINCPATH of [{}]".format(
                as_notice( str(toolchain.name()) ),
                as_notice( str(variant) ),
                as_info( self._package_id ),
                as_info( self._include_dir )
        ) )
        self._env = env
        env.AppendUnique( SYSINCPATH = self._include_dir )
        from cuppa.package_managers.package_public_defines import install_cppdefines
        from cuppa.package_managers.cuppa_publish_manifest import package_public_defines
        install_cppdefines( env, package_public_defines( self._package_dir ) )
        modules_dir = os.path.join( self._package_dir, 'modules' )
        if os.path.isdir( modules_dir ):
            from cuppa.cpp.cxx_modules import load_packaged_modules
            load_packaged_modules( env, modules_dir )

        from cuppa.package_managers.runtime_paths import apply_package_runtime_paths
        bin_dir = os.path.join( self._package_dir, 'bin' )
        apply_package_runtime_paths(
                env,
                lib_dirs=[ self._lib_dir ],
                bin_dirs=[ bin_dir ] if os.path.isdir( bin_dir ) else (),
        )

        apply_name = dependency_name or self._package
        from cuppa.package_managers.cuppa_dependency_apply import (
                apply_stack,
                apply_transitive_build_with,
        )
        apply_transitive_build_with(
                env,
                self._package_dir,
                apply_name,
                self._registry,
        )

        # Primary BuildWith / auto-enable only — not transitive includes.
        if not apply_stack( env ):
            self._apply_default_use_libs( env, dependency_name=apply_name )


    def _link_contrib_key( self, dependency_name=None ):
        return dependency_name or self._package_id


    def _package_link_mode( self ):
        from cuppa.package_managers.cuppa_dependency_manifest import package_link_mode
        from cuppa.package_managers.package_link_libs import normalise_link_mode

        return normalise_link_mode( package_link_mode( self._package_dir ) )


    def _resolve_default_use_libs( self, dependency_name=None ):
        """Return the default link stems for this package (possibly empty).

        Explicit ``default_use_libs`` in the manifest wins (including ``[]``).
        When the key is omitted, a narrow heuristic may supply a single stem.
        """
        from cuppa.package_managers.cuppa_dependency_manifest import package_default_use_libs
        from cuppa.package_managers.package_link_libs import (
                env_lib_naming,
                heuristic_default_use_libs,
                list_linkable_lib_stems,
        )

        explicit = package_default_use_libs( self._package_dir )
        if explicit is not None:
            return explicit

        env = self._env
        lib_prefix, lib_suffix, shlib_prefix, shlib_suffix = env_lib_naming( env )
        stems = list_linkable_lib_stems(
                self._lib_dir,
                lib_prefix,
                lib_suffix,
                shlib_prefix,
                shlib_suffix,
                library_prefix=self._resolved_library_prefix(),
        )
        return heuristic_default_use_libs(
                stems,
                package_slug=self._package,
                dependency_name=dependency_name,
        )


    def _apply_default_use_libs( self, env, dependency_name=None ):
        applied = getattr( self, '_default_use_libs_applied', None )
        if applied is None:
            applied = set()
            self._default_use_libs_applied = applied
        env_key = id( env )
        if env_key in applied:
            return
        applied.add( env_key )

        defaults = self._resolve_default_use_libs( dependency_name=dependency_name )
        if not defaults:
            logger.debug(
                    "No default_use_libs for package [{}]; headers / runtime ENV only".format(
                            as_info( self._package_id )
                    )
            )
            return

        # Under terse the package already appears on the resolve location map;
        # do not punch a second configure info line (same idea as develop /
        # "Using package" gating). Keep the fact at debug for -d soaks.
        message = "Applying default_use_libs {} for package [{}]".format(
                as_info( str( defaults ) ),
                as_notice( self._package_id ),
        )
        if self._cuppa_env.get( "terse_output" ):
            logger.debug( message )
        else:
            logger.info( message )
        self.use_libs( defaults, dependency_name=dependency_name )


    def _resolve_dependency_package_dir( self, name ):
        """Package root for a BuildWith dependency name, or ``None``."""
        env = getattr( self, "_env", None )
        if env is None or not name:
            return None
        try:
            from cuppa.package_managers.package_paths import package_dir
            return package_dir( env, name )
        except Exception:
            return None


    def parse_pkg_config( self, libs ):
        env = self._env
        library_prefix = self._resolved_library_prefix()
        pkg_config_dir = self._resolved_pkg_config_dir()

        # Packages are not retrieved when cleaning, so their .pc files are only
        # present if a previous build downloaded them. The flags they provide
        # affect compiling and linking, not the targets to be removed, so
        # skipping them does not leave anything behind.
        if self._clean and not os.path.isdir( pkg_config_dir or "" ):
            logger.info( "Package [{}] was not retrieved so pkg-config data in [{}] is not available."
                         " Skipping it as it is not needed to clean".format(
                    as_info( self._package_id ),
                    as_notice( pkg_config_dir )
            ) )
            return

        libraries = []
        for lib in libs:
            prefix = lib.startswith( library_prefix ) and "" or library_prefix
            libraries.append( prefix + lib )

        from cuppa.package_managers.pkgconfig_paths import (
                dependency_pkg_config_dirs,
                merge_pkg_config_search_dirs,
                pkg_config_with_path_args,
        )

        # Parent .pc Requires: modules may live in other Cuppa extracts.
        # Compose repeated --with-path so those resolve before /usr.
        search_dirs = merge_pkg_config_search_dirs(
                pkg_config_dir,
                dependency_pkg_config_dirs(
                        getattr( self, "_package_dir", None ),
                        self._resolve_dependency_package_dir,
                ),
        )
        with_path = pkg_config_with_path_args( search_dirs )
        if not with_path:
            logger.error(
                    "Package [{}] has no pkg-config search path for libraries {}".format(
                            as_info( self._package_id ),
                            as_notice( str( libraries ) ),
                    )
            )
            return

        command = 'pkg-config {with_path} --libs --cflags {libraries}'.format(
                with_path=with_path,
                libraries=" ".join( libraries )
        )

        logger.debug( "Using pkg-config command [{}] to determine appropriate compile and linker flags for package [{}]".format(
                as_info( command ),
                as_notice( self._package_id )
        ) )
        env.ParseConfig( command )


    def _resolve_lib_groups( self ):
        """Return author ``lib_groups`` from the traveling manifest, if any."""
        from cuppa.package_managers.cuppa_dependency_manifest import package_lib_groups

        return package_lib_groups( self._package_dir )


    def use_libs( self, libs, depends_on=[], dependency_name=None ):

        from SCons.Script import Flatten
        import SCons.Errors
        from cuppa.package_managers.package_lib_groups import expand_use_lib_tokens
        from cuppa.package_managers.package_link_libs import (
                apply_resolved_libs,
                clear_package_link_contribution,
                record_package_link_contribution,
        )

        env = self._env
        tokens = Flatten( [ libs ] )
        groups = self._resolve_lib_groups()
        libs = expand_use_lib_tokens( tokens, groups )

        includes = env.AppendUnique( SYSINCPATH = self.include_dir() )
        if depends_on:
            env.Depends( includes, depends_on )

        contrib_key = self._link_contrib_key( dependency_name )
        # Replace this package's prior contribution (defaults or earlier use_libs).
        # pkg-config ParseConfig is not reversible; keep that path append-only.
        # Public defines were applied with the headers and stay put.
        pkg_config_dir = self._resolved_pkg_config_dir()
        if not pkg_config_dir:
            clear_package_link_contribution( env, contrib_key )

        if pkg_config_dir:
            if libs:
                # Expand already ran above. If a token never matched a group and
                # there is no .pc for the leaf name, fail with a lib_groups hint
                # instead of a bare pkg-config OSError (soak: tip extract lacking
                # traveling lib_groups left ``widget_libs`` as a fake stem).
                library_prefix = self._resolved_library_prefix()
                missing_pc = []
                for lib in libs:
                    prefix = (
                            ""
                            if lib.startswith( library_prefix )
                            else library_prefix
                    )
                    pc_name = prefix + lib + ".pc"
                    pc_path = os.path.join( pkg_config_dir, pc_name )
                    if not os.path.isfile( pc_path ):
                        missing_pc.append( pc_name )
                if missing_pc:
                    # Plain prose only — ``cuppa.run`` colours ``[values]`` /
                    # ``--flags`` via ``highlight_values``. Pre-coloured text
                    # leaves CSI resets that match as ``[0m]`` and print as ``0m``.
                    hint = ""
                    if not groups:
                        hint = (
                                " Traveling cuppa-publish.json under [{}] has no "
                                "lib_groups; if these names were groups, tip "
                                "--build-cascade-dependencies should bind the "
                                "forest stage (or use --develop / republish)."
                                .format( self._package_dir )
                        )
                    raise SCons.Errors.StopError(
                            "Package [{}]: no pkg-config file(s) {} under [{}].{}"
                            .format(
                                    self._package_id,
                                    ", ".join(
                                            "[{}]".format( name )
                                            for name in missing_pc
                                    ),
                                    pkg_config_dir,
                                    hint,
                            )
                    )
                self.parse_pkg_config( libs )
        else:
            contrib = apply_resolved_libs(
                    env,
                    self._lib_dir,
                    libs,
                    library_prefix=self._resolved_library_prefix(),
                    link=self._package_link_mode(),
                    package_id=self._package_id,
            )
            record_package_link_contribution(
                    env,
                    contrib_key,
                    static=contrib["static"],
                    shared=contrib["shared"],
                    libpath=contrib["libpath"],
                    library_prefix=contrib.get( "library_prefix" ) or "",
            )

        apply_name = dependency_name or self._package
        from cuppa.package_managers.cuppa_dependency_apply import apply_transitive_use_libs
        apply_transitive_use_libs(
                env,
                self._package_dir,
                apply_name,
                self._registry,
        )


    def use_all_libs( self, depends_on=[], dependency_name=None ):
        """Link every static or shared library found under this package's ``lib/``."""
        from cuppa.package_managers.package_link_libs import (
                env_lib_naming,
                list_linkable_lib_stems,
        )

        env = self._env
        lib_prefix, lib_suffix, shlib_prefix, shlib_suffix = env_lib_naming( env )
        names = list_linkable_lib_stems(
                self._lib_dir,
                lib_prefix,
                lib_suffix,
                shlib_prefix,
                shlib_suffix,
                library_prefix=self._resolved_library_prefix(),
        )
        logger.info( "use_all_libs for package [{}] selected [{}]".format(
                as_info( self._package_id ),
                as_notice( ", ".join( names ) if names else "(none)" ),
        ) )
        self.use_libs( names, depends_on=depends_on, dependency_name=dependency_name )


    def show_libs_for( self, token ):
        """Return (and log) the concrete stems one ``use_libs`` token expands to."""
        from cuppa.package_managers.package_lib_groups import (
                report_show_libs_for,
                show_libs_for_token,
        )

        leaves = show_libs_for_token( token, self._resolve_lib_groups() )
        report_show_libs_for( self._package_id, str( token ), leaves )
        return leaves


    def show_all_libs( self ):
        """Return (and log) the full group → leaf catalogue for this package."""
        from cuppa.package_managers.package_lib_groups import (
                catalogue_lib_groups,
                report_show_all_libs,
        )
        from cuppa.package_managers.package_link_libs import (
                env_lib_naming,
                list_linkable_lib_stems,
        )

        env = self._env
        lib_prefix, lib_suffix, shlib_prefix, shlib_suffix = env_lib_naming( env )
        stems = list_linkable_lib_stems(
                self._lib_dir,
                lib_prefix,
                lib_suffix,
                shlib_prefix,
                shlib_suffix,
                library_prefix=self._resolved_library_prefix(),
        )
        catalogue = catalogue_lib_groups( self._resolve_lib_groups(), stems )
        report_show_all_libs( self._package_id, catalogue )
        return catalogue


    def use_static_libs( self, libs ):
        """Deprecated path: prefer :meth:`use_libs` (shared-aware). Kept for callers."""
        from cuppa.package_managers.package_link_libs import apply_resolved_libs

        apply_resolved_libs(
                self._env,
                self._lib_dir,
                libs,
                library_prefix=self._resolved_library_prefix(),
                link='static',
                package_id=self._package_id,
        )
