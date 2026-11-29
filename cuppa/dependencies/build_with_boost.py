
#          Copyright Jamie Allsop 2011-2020
# Distributed under the Boost Software License, Version 1.0.
#    (See accompanying file LICENSE_1_0.txt or copy at
#          http://www.boost.org/LICENSE_1_0.txt)

#-------------------------------------------------------------------------------
#   Boost
#-------------------------------------------------------------------------------
import os
import threading

# Cuppa Imports
from cuppa.colourise import as_notice
from cuppa.log       import logger

# Boost Imports
from cuppa.dependencies.boost.version_and_location  import boost_location_id, get_boost_location, get_boost_version
from cuppa.dependencies.boost.boost_exception       import BoostException
from cuppa.dependencies.boost.patch_boost           import patched_boost_test
from cuppa.dependencies.boost.boost_library_methods import BoostStaticLibraryMethod, BoostSharedLibraryMethod



class Boost(object):

    _name = 'boost'
    _cached_boost_locations = {}
    _location_lock = threading.Lock()

    @classmethod
    def add_options( cls, add_option ):
        add_option(
                "--boost-latest",
                dest="boost-latest",
                action="store_true",
                topics=( "boost", ),
                topic_order=10,
                help_spec={
                        "prose": (
                                "Override a pinned --boost-version= or force a "
                                "fresh boost.org check when online (skips "
                                "stored boost_latest_version). Unpinned Boost "
                                "(default_dependencies boost with no version) "
                                "already resolves latest on use — stored "
                                "value, then online check, then compiled-in "
                                "default. Does not apply with --boost-home or "
                                "--boost-location."
                        ),
                        "related": (
                                {
                                        "flag": "--boost-version",
                                        "blurb": "Pin a specific Boost release.",
                                },
                        ),
                },
        )

        add_option(
                "--boost-version",
                dest="boost-version",
                type="string",
                nargs=1,
                action="store",
                metavar="VERSION",
                topics=( "boost", ),
                topic_order=20,
                help_spec={
                        "prose": (
                                "Boost version to build against. When set, "
                                "Cuppa does not scrape boost.org or update "
                                "boost_latest_version unless --boost-latest "
                                "also overrides the pin."
                        ),
                        "examples": ( "--boost-version=1.86.0", ),
                        "related": (
                                {
                                        "flag": "--boost-latest",
                                        "blurb": (
                                                "Override this pin or force a "
                                                "fresh latest check."
                                        ),
                                },
                        ),
                },
        )

        add_option(
                "--boost-home",
                dest="boost-home",
                type="string",
                nargs=1,
                action="store",
                metavar="PATH",
                topics=( "boost", ),
                topic_order=30,
                help_spec={
                        "prose": (
                                "Use an existing Boost source tree at PATH "
                                "instead of downloading an extract."
                        ),
                        "related": (
                                {
                                        "flag": "--boost-location",
                                        "blurb": (
                                                "Alternate location override "
                                                "for the Boost source tree."
                                        ),
                                },
                        ),
                },
        )

        add_option(
                "--boost-location",
                dest="boost-location",
                type="string",
                nargs=1,
                action="store",
                metavar="PATH",
                topics=( "boost", ),
                topic_order=40,
                help_spec={
                        "prose": (
                                "Override the Boost source location (same role "
                                "as --boost-home for pinning an on-disk tree)."
                        ),
                        "related": (
                                {
                                        "flag": "--boost-home",
                                        "blurb": (
                                                "Use an existing Boost source "
                                                "tree at PATH."
                                        ),
                                },
                        ),
                },
        )

        add_option(
                "--boost-build-always",
                dest="boost-build-always",
                action="store_true",
                topics=( "boost", ),
                topic_order=50,
                help_spec={
                        "prose": (
                                "Re-run Boost.Build whenever a Boost library "
                                "is requested (for example when you are "
                                "patching the source tree)."
                        ),
                },
        )

        add_option(
                "--boost-verbose-build",
                dest="boost-verbose-build",
                action="store_true",
                topics=( "boost", ),
                topic_order=60,
                help_spec={
                        "prose": "Show Boost.Build command-line output.",
                },
        )

        add_option(
                "--boost-verbose-config",
                dest="boost-verbose-config",
                action="store_true",
                topics=( "boost", ),
                topic_order=70,
                help_spec={
                        "prose": "Show Boost.Build configuration output.",
                },
        )

        add_option(
                "--boost-patched",
                dest="boost-patched",
                action="store_true",
                topics=( "boost", ),
                topic_order=80,
                help_spec={
                        "prose": (
                                "Use the patched Boost source tree (patched/ "
                                "instead of clean/ under the extract). Affects "
                                "build, --remove-dependencies, and "
                                "--purge-dependencies selection."
                        ),
                },
        )

        add_option(
                "--boost-patch-boost-test",
                dest="boost-patch-boost-test",
                action="store_true",
                topics=( "boost", ),
                topic_order=90,
                help_spec={
                        "prose": "Deprecated alias for --boost-patched.",
                },
        )



    @classmethod
    def add_to_env( cls, cuppa_env, add_dependency ):
        add_dependency( cls._name, cls.create )



    @classmethod
    def create( cls, env ):

        boost_id = boost_location_id( env )

        with cls._location_lock:
            if boost_id not in cls._cached_boost_locations:
                logger.debug( "Adding boost [{}] to env".format( as_notice( str(boost_id) ) ) )
                cls._cached_boost_locations[ boost_id ] = get_boost_location( env, boost_id[0], boost_id[1], boost_id[2], boost_id[3] )
            location = cls._cached_boost_locations[ boost_id ]

        boost = None
        try:
            boost = cls( env, env[ 'platform' ], location )
        except BoostException as e:
            logger.error( "Could not create boost dependency - {}".format(e) )
            return None

        if not boost:
            logger.error( "Could not create boost dependency" )
            return None

        build_always   = env.get_option( 'boost-build-always' )
        verbose_build  = env.get_option( 'boost-verbose-build' )
        verbose_config = env.get_option( 'boost-verbose-config' )

        env.AddMethod(
                BoostStaticLibraryMethod(
                        add_dependents=False,
                        build_always=build_always,
                        verbose_build=verbose_build,
                        verbose_config=verbose_config),
                "BoostStaticLibrary"
        )
        env.AddMethod(
                BoostSharedLibraryMethod(
                        add_dependents=False,
                        build_always=build_always,
                        verbose_build=verbose_build,
                        verbose_config=verbose_config),
                "BoostSharedLibrary"
        )
        env.AddMethod(
                BoostStaticLibraryMethod(
                        add_dependents=False,
                        build_always=build_always,
                        verbose_build=verbose_build,
                        verbose_config=verbose_config),
                "BoostStaticLib"
        )
        env.AddMethod(
                BoostSharedLibraryMethod(
                        add_dependents=False,
                        build_always=build_always,
                        verbose_build=verbose_build,
                        verbose_config=verbose_config),
                "BoostSharedLib"
        )
        env.AddMethod(
                 BoostStaticLibraryMethod(
                        add_dependents=True,
                        build_always=build_always,
                        verbose_build=verbose_build,
                        verbose_config=verbose_config),
                "BoostStaticLibs"
        )
        env.AddMethod(
                BoostSharedLibraryMethod(
                        add_dependents=True,
                        build_always=build_always,
                        verbose_build=verbose_build,
                        verbose_config=verbose_config),
                "BoostSharedLibs"
        )
        return boost


    def __init__( self, cuppa_env, platform, location ):

        self._env = cuppa_env
        self._location = location
        self.values = {}
        self.values['home'] = self._location.local()

        self._patched_test = patched_boost_test( self.values['home'] )

        self.values['full_version'], self.values['version'], self.values['numeric_version'] = get_boost_version( self.values['home'] )

        self.values['revisions'] = self._location.revisions()

        self.values['include']  = [ self.values['home'] ]
        self.values['lib_base'] = os.path.join( self.values['home'], 'build' )
        self.values['location'] = self.values['home']
        if self.values['numeric_version'] > 1.39:
            self.values['library_mt_tag'] = ''
        else:
            # TODO - nonsense code - need to fix
            self.values['library_mt_tag'] = '-' + platform['toolchain_tag'] + '-mt'

        self.values['defines'] = [
            'BOOST_PARAMETER_MAX_ARITY=20',
            'BOOST_DATE_TIME_POSIX_TIME_STD_CONFIG',
            'BOOST_BIND_GLOBAL_PLACEHOLDERS',
        ]

        if self._patched_test:
            self.values['defines'].append( 'BOOST_TEST_USE_QUALIFIED_COMMANDLINE_ARGUMENTS' )


    @classmethod
    def name( cls ):
        return cls._name

    def version( self ):
        return self.values['version']

    def repository( self ):
        return self._location.repository()

    def branch( self ):
        return self._location.branch()

    def revisions( self ):
        return self._location.revisions()

    def local( self ):
        return self._location.local()

    def location( self ):
        return self._location

    def local_sub_path( self, *paths ):
        return os.path.join( self._location.local(), *paths )

    def local_abs_path( self, *paths ):
        return os.path.abspath( os.path.join( self._location.local(), *paths ) )

    def includes( self ):
        return []

    def sys_includes( self ):
        return self.values['include']


    def __call__( self, env, toolchain, variant ):
        env.AppendUnique( SYSINCPATH = self.values['include'] )
        env.AppendUnique( CPPDEFINES = self.values['defines'] )


    def storage_paths( self ):
        """Delegate to the Boost Location (optional storage protocol)."""
        location = getattr( self, '_location', None )
        if location is None:
            return None
        method = getattr( location, 'storage_paths', None )
        return method() if method else None


    def storage_qualifier( self ):
        return self.values.get( 'full_version' ) or self.values.get( 'version' )


    def _extract_root( self ):
        """Top-level archive folder under dependencies_root (parent of clean/patched)."""
        location = getattr( self, '_location', None )
        if location is None:
            return None
        base = getattr( location, 'base_local', None )
        if callable( base ):
            return base()
        return getattr( location, '_base_local_directory', None )


    def storage_clean( self, env, selection ):
        """Return selection-scoped b2 stage / build-dir products under the Boost extract.

        Leaves headers and the b2 binary in place. Returns ``None`` only when Boost
        has no local tree to reason about; otherwise a dict with:

        - ``extract`` — archive root left in place
        - ``targets`` — list of ``{paths, label, tool_variant}`` for reporting and removal
        - ``paths`` — flat absolute paths (compat / union of all target paths)

        Stage dirs are cuppa toolchain/variant/arch scoped (``build.<abi> [gcc153/debug/x86_64]``).
        Under ``bin.<abi>``, Boost.Build only distinguishes the major toolset family, so clean
        removes ``gcc-15`` / ``gcc-15.*`` (reported as ``bin.<abi> [gcc-15*/debug]``) — not the
        whole ``bin.<abi>`` tree and not a cuppa minor such as ``gcc153``.
        """
        from cuppa.dependencies.boost.library_naming import (
            b2_build_dir_toolset_token,
            b2_toolset_family_label,
            directory_from_abi_flag,
            find_b2_build_dir_products,
            stage_directory,
            variant_name,
        )

        home = self.local()
        extract = self._extract_root()
        if not home:
            return None

        toolchain = selection.get( 'toolchain' ) or env.get( 'toolchain' )
        if toolchain is None:
            return { 'paths': [], 'targets': [], 'extract': extract }

        variant_key = selection.get( 'variant' )
        if variant_key is None:
            variant_obj = env.get( 'variant' )
            if hasattr( variant_obj, 'name' ):
                variant_key = variant_obj.name()
            else:
                variant_key = variant_obj
        boost_variant = variant_name( str( variant_key ) )

        target_arch = selection.get( 'target_arch' ) or env.get( 'target_arch' )
        abi_flag = None
        if hasattr( toolchain, 'abi_flag' ):
            try:
                abi_flag = toolchain.abi_flag( env )
            except Exception:
                abi_flag = None

        targets = []
        paths = []

        stage_rel = stage_directory( toolchain, boost_variant, target_arch, abi_flag )
        stage = os.path.join( home, stage_rel )
        if os.path.isdir( stage ):
            stage_abs = os.path.abspath( stage )
            paths.append( stage_abs )
            # Cuppa-precise stage layout: fold under build.<abi> with an exact scope tag.
            abi_dir = directory_from_abi_flag( abi_flag )
            stage_root_name = 'build.' + ( abi_dir if abi_dir else '' )
            try:
                stage_root_label = os.path.relpath(
                        os.path.join( home, stage_root_name ), extract or home
                ).replace( '\\', '/' )
            except ValueError:
                stage_root_label = stage_root_name
            stage_scope = '{}/{}/{}'.format(
                    toolchain.name() if toolchain is not None else 'toolchain',
                    boost_variant,
                    target_arch or 'arch',
            )
            targets.append( {
                'paths': [ stage_abs ],
                'label': stage_root_label,
                'tool_variant': stage_scope,
            } )

        abi_dir = directory_from_abi_flag( abi_flag )
        bin_name = 'bin.' + ( abi_dir if abi_dir else '' )
        bin_dir = os.path.join( home, bin_name )
        if os.path.isdir( bin_dir ):
            token = b2_build_dir_toolset_token( toolchain )
            bin_products = find_b2_build_dir_products( bin_dir, token, boost_variant )
            if bin_products:
                paths.extend( bin_products )
                try:
                    bin_label = os.path.relpath( os.path.abspath( bin_dir ), extract or home )
                except ValueError:
                    bin_label = bin_name
                # Honest b2 family scope (major toolset ± patch), not cuppa minor.
                bin_scope = b2_toolset_family_label( token, boost_variant )
                targets.append( {
                    'paths': list( bin_products ),
                    'label': bin_label.replace( '\\', '/' ),
                    'tool_variant': bin_scope,
                } )

        return { 'paths': paths, 'targets': targets, 'extract': extract }


    def use_libs( self, libs, depends_on=[] ):
        """Append static Boost libraries for ``libs`` (same role as ``boost_package.use_libs``).

        Intended for ``env.BuildWith('boost').use_libs([...])`` so a project can switch
        between source Boost and a registry ``boost_package`` without changing call shape.
        Builds (or reuses) libraries via ``env.BoostStaticLibs`` and appends them to
        ``STATICLIBS`` (allowing repeats so dependents can follow libraries that need
        them). Optional ``depends_on`` is passed to ``env.Depends`` on those library
        nodes. Returns the library nodes.
        """
        from SCons.Script import Flatten

        env = self._env
        libs = Flatten( [ libs ] )
        libraries = env.BoostStaticLibs( libs )
        # Toolchain append policy (gcc/clang → Append so dependents may repeat).
        from cuppa.toolchains.link_append import append_static_libs
        append_static_libs( env, libraries )
        if depends_on:
            env.Depends( libraries, Flatten( [ depends_on ] ) )
        return libraries


    def numeric_version( self ):
        return self.values['numeric_version']


    def full_version( self ):
        return self.values['full_version']


    def lib( self, library ):
        return 'boost_' + library + self.values['library_mt_tag']


    def patched_test( self ):
        return self._patched_test


    def defines( self ):
        return self.values['defines']
