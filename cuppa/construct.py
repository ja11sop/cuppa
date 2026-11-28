#          Copyright Jamie Allsop 2011-2022
# Distributed under the Boost Software License, Version 1.0.
#    (See accompanying file LICENSE_1_0.txt or copy at
#          http://www.boost.org/LICENSE_1_0.txt)

#-------------------------------------------------------------------------------
#   Construct
#-------------------------------------------------------------------------------

# Python Standard
import os.path
import os
import re
import fnmatch
import six
from urllib.parse import urlparse

# Scons
import SCons.Errors
import SCons.Script

# Custom
import cuppa.core.environment
import cuppa.core.base_options
import cuppa.core.storage_options
import cuppa.core.storage_actions
import cuppa.core.location_options
import cuppa.core.options
import cuppa.core.output_options
import cuppa.core.build_layout
import cuppa.core.sconscript_coupling
import cuppa.modules.registration
import cuppa.build_platform
import cuppa.output_processor
import cuppa.progress
import cuppa.recursive_glob
import cuppa.configure
import cuppa.version
import cuppa.scms
import cuppa.develop
#import cuppa.progress
#import cuppa.tree
#import cuppa.cpp.stdcpp

from cuppa.colourise import as_emphasised, as_info, as_error, as_notice, colour_items, as_info_label
from cuppa.log import set_logging_level, logger, enable_thirdparty_logging
from cuppa.utility.console_report import report_mode_banner
from cuppa.utility.entry_points import iter_entry_points

from cuppa.toolchains             import *
from cuppa.methods                import *
from cuppa.dependencies           import *
from cuppa.packages               import *
from cuppa.profiles               import *
from cuppa.variants               import *
from cuppa.project_generators     import *



class ConstructException(Exception):

    def __init__(self, value):
        self.parameter = value
    def __str__(self):
        return repr(self.parameter)



class ParseToolchainsOption(object):

    def __init__( self, supported_toolchains, available_toolchains ):
        self._supported = supported_toolchains
        self._available = available_toolchains

    def __call__(self, option, opt, value, parser):
        toolchains = set()
        requested = value.split(',')
        for toolchain in requested:
            supported = fnmatch.filter( self._supported, toolchain )

            if not supported:
                logger.warn( "Requested toolchain [{}] does not match any supported, skipping".format( as_info(toolchain) ) )
            else:
                available = fnmatch.filter( self._available, toolchain )

                if not available:
                    logger.warn( "Requested toolchain [{}] does not match any available, skipping".format( as_info(toolchain) ) )
                else:
                    toolchains.update( available )

        if not toolchains:
            raise SCons.Errors.StopError(
                "None of the requested toolchains are available"
            )

        parser.values.toolchains = list(toolchains)


#  class ParseTargetArchsOption(object):
#
#     def __init__( self, available_toolchains ):
#         self._available = available_toolchains
#
#     def __call__(self, option, opt, value, parser):
#         target_archs = set()
#         requested = value.split(',')
#         for target_arch in requested:
#             supported = fnmatch.filter( self._supported, toolchain )
#
#             if not supported:
#                 print "cuppa: requested toolchain(s) [{}] does not match any supported, skipping".format( toolchain )
#             else:
#                 available = fnmatch.filter( self._available, toolchain )
#
#                 if not available:
#                     print "cuppa: requested toolchain(s) [{}] supported does not match any available, skipping".format( toolchain )
#                 else:
#                     toolchains.update( available )
#
#         if not toolchains:
#             print "cuppa: None of the requested toolchains are available"
#
#         parser.values.toolchains = list(toolchains)



class Construct(object):

    platforms_key    = 'platforms'
    variants_key     = 'variants'
    actions_key      = 'actions'
    toolchains_key   = 'toolchains'
    dependencies_key = 'dependencies'
    packages_key     = 'packages'
    profiles_key     = 'profiles'
    methods_key      = 'methods'
    project_generators_key = 'project_generators'


    def add_platforms( self, env ):
        platforms = self.platforms_key
        env[platforms] = cuppa.build_platform.Platform.supported()


    def add_project_generators( self, env ):
        cuppa.modules.registration.add_to_env( self.project_generators_key, env )


    def add_variants( self, env ):
        variants = self.variants_key
        cuppa.modules.registration.add_to_env( variants, env, env.add_variant, env.add_action )
        cuppa.modules.registration.add_options( variants )


    def add_toolchains( self, env ):
        toolchains = self.toolchains_key
        cuppa.modules.registration.add_to_env( toolchains, env, env.add_available_toolchain, env.add_supported_toolchain )

        logger.trace( "supported toolchains are [{}]".format(
                colour_items( env["supported_toolchains"] )
        ) )
        # Full name dump is noisy on every configure; use --list-toolchains for inventory
        # and --verbosity=debug when tracing registration.
        logger.debug( "available toolchains are [{}]".format(
                colour_items( sorted( env[toolchains].keys(), reverse=True ), as_info )
        ) )

        SCons.Script.AddOption(
            '--toolchains',
            type     = 'string',
            nargs    = 1,
            action   = 'callback',
            callback = ParseToolchainsOption( env['supported_toolchains'], env[toolchains].keys() ),
            help     = 'The Toolchains you wish to build against. A comma separated list with wildcards'
                       ' may be provided. For example --toolchains=gcc*,clang37,clang36'
        )

        # TODO
        # SCons.Script.AddOption(
            # '--target-arch',
            # type     = 'string',
            # nargs    = 1,
            # action   = 'callback',
            # callback = ParseTargetArchsOption( env[toolchains] ),
            # help = 'The Target Archictectures you wish to generate executables for. You may'
                   # ' specify a number a comma separated list of architectures. You may also'
                   # ' restrict an acrhitecture to a specific toolchain by prepending it with a'
                   # ' toolchain name followed by a ":". Only valid architectures for each toolchain'
                   # ' will be built. Example --target-arch=64,vc100:amd64,x86 is valid.'
        # )



    def initialise_options( self, options, default_options, profiles, dependencies ):
        options['default_options'] = default_options or {}
        # env.AddMethod( self.get_option, "get_option" )
        cuppa.modules.registration.add_options( self.toolchains_key )
        cuppa.modules.registration.add_options( self.dependencies_key )
        cuppa.modules.registration.add_options( self.profiles_key )
        cuppa.modules.registration.add_options( self.project_generators_key )
        cuppa.modules.registration.add_options( self.methods_key )

        # Route through Cuppa's add_option so topics=/help_spec never reach
        # SCons AddOption (invalid keyword arguments). Tip-declared location /
        # package factories use add_tip_dependency_option so their topics nest
        # under ``project`` rather than ``plugins``.
        add_option = cuppa.core.options.add_option
        tip_dep_add_option = cuppa.core.options.add_tip_dependency_option

        for method_plugin in iter_entry_points( group='cuppa.method.plugins', name=None ):
            try:
                method_plugin.load().add_options( add_option )
            except AttributeError:
                pass

        if profiles:
            for profile in profiles:
                profile.add_options( add_option )

        for profile_plugin in iter_entry_points( group='cuppa.profile.plugins', name=None ):
            try:
                profile_plugin.load().add_options( add_option )
            except AttributeError:
                pass

        if dependencies:
            for dependency in dependencies:
                dependency.add_options( tip_dep_add_option )

        for dependency_plugin in iter_entry_points( group='cuppa.dependency.plugins', name=None ):
            try:
                dependency_plugin.load().add_options( tip_dep_add_option )
            except AttributeError:
                pass



    def print_construct_variables( self, env ):
        keys = {
                'raw_output',
                'scons_output',
                'standard_output',
                'minimal_output',
                'native_output',
                'terse_output',
                'offline',
                'skip_location_update',
                'ignore_duplicates',
                'working_dir',
                'launch_dir',
                'launch_offset_dir',
                'run_from_launch_dir',
                'base_path',
                'branch_root',
                'branch_dir',
                'storage_root',
                'dependencies_root',
                'downloads_root',
                'thirdparty',
                'build_root',
                'artefacts_root',
                'artifacts_root',
                'default_dependencies',
                'BUILD_WITH',
                'dependencies',
                'sconscript_dir',
                'sconscript_file',
                'build_dir',
                'offset_dir',
                'parallel',
                'show_test_output',
                'propagate_env',
                'inherit_process_env',
                'propagate_path',
                'decider'
        }

        for key in keys:
            if key in env:
                print( "cuppa: Env[%s] = %s" % ( key, env[key] ) )


    @classmethod
    def _set_verbosity_level( cls, cuppa_env, apply_quiet_heartbeat=False ):
        """Apply Cuppa logger quiet / verbosity.

        Early call (before output options): classic quiet levels so configure
        load stays quiet. After ``process_output_options``, call again with
        ``apply_quiet_heartbeat=True`` so quiet+TTY can divert INFO onto the
        heartbeat status line (including under ``--terse-output``, where the
        status line fills gaps between transcript lines).
        """
        from cuppa.utility import heartbeat as quiet_heartbeat

        cuppa_verbosity = cuppa_env.get_option( 'verbosity' )
        if cuppa_verbosity:
            quiet_heartbeat.reset()
            set_logging_level( cuppa_verbosity )
            return

        quiet_kind = None
        ## Check if -s, --quiet or --silent was passed on the command-line
        if cuppa_env.get_option( 'silent' ):
            quiet_kind = 'error'
        ## Check if -Q was passed on the command-line
        elif cuppa_env.get_option( 'no_progress' ):
            quiet_kind = 'warn'

        if not quiet_kind:
            return

        if not apply_quiet_heartbeat:
            quiet_heartbeat.reset()
            set_logging_level( quiet_kind )
            return

        # ``-c`` / ``--clean`` floods SCons ``display("Removed …")`` lines that
        # never pass ``PRINT_CMD_LINE_FUNC``. Without ``--terse-output``, a quiet
        # status row on ``/dev/tty`` shears under the launcher
        # (``|•--------|Removed …``) — force classic quiet (no heartbeat) even
        # when ``--quiet-heartbeat=pulse`` is saved. With ``--terse-output``, keep
        # the pulse: DisplayEngine folds ``Removed …`` onto the status row and
        # emits one durable count (see ``arm_scons_removed_folding``).
        heartbeat_style = cuppa_env.get( 'quiet_heartbeat' )
        terse = bool( cuppa_env.get( 'terse_output' ) )
        if cuppa_env.get_option( 'clean' ) and not terse:
            heartbeat_style = 'off'

        quiet_heartbeat.configure_quiet_console(
                quiet_kind,
                style=heartbeat_style,
                compact=terse,
        )


    @classmethod
    def _normalise_with_defaults( cls, values, default_values, name ):
        from cuppa.core.run_list_names import normalise_with_defaults
        return normalise_with_defaults( values, default_values, name )


    @staticmethod
    def _format_active_task_names( active_tasks ):
        """Colour-join sorted task names from an active variant/action dict.

        Passing the dict itself to ``colour_items`` stringifies values (e.g.
        ``Dbg object at 0x…``); callers want the keys only.
        """
        return colour_items( sorted( active_tasks.keys() ), as_info )


    def __init__( self,
                  sconstruct_path,
                  base_path                 = os.path.abspath( '.' ),
                  branch_root               = None,
                  default_options           = {},
                  default_projects          = [],
                  default_variants          = [],
                  import_dependencies       = None,
                  auto_enable_dependencies  = None,
                  import_profiles           = None,
                  auto_enable_profiles      = None,
                  # Legacy aliases (same lists as import_* / auto_enable_*):
                  dependencies              = None,
                  default_dependencies      = None,
                  profiles                  = None,
                  default_profiles          = None,
                  default_runner            = None,
                  configure_callback        = None,
                  tools                     = [] ):

        from cuppa.core.run_list_names import coalesce_aliased_run_list

        cuppa.core.base_options.set_base_options()

        cuppa_env = cuppa.core.environment.CuppaEnvironment()
        cuppa_env.add_tools( tools )

        dependencies = coalesce_aliased_run_list(
                import_dependencies,
                dependencies,
                'import_dependencies',
                'dependencies',
        )
        default_dependencies = coalesce_aliased_run_list(
                auto_enable_dependencies,
                default_dependencies,
                'auto_enable_dependencies',
                'default_dependencies',
        )
        profiles = coalesce_aliased_run_list(
                import_profiles,
                profiles,
                'import_profiles',
                'profiles',
        )
        default_profiles = coalesce_aliased_run_list(
                auto_enable_profiles,
                default_profiles,
                'auto_enable_profiles',
                'default_profiles',
        )

        dependencies, default_dependencies, dependencies_warning = self._normalise_with_defaults(
                dependencies, default_dependencies, "import_dependencies"
        )
        profiles, default_profiles, profiles_warning = self._normalise_with_defaults(
                profiles, default_profiles, "import_profiles"
        )

        cuppa_env['default_options'] = default_options or {}
        cuppa_env['configured_options'] = {}
        cuppa.core.base_options.add_base_options()
        self._set_verbosity_level( cuppa_env )
        self.initialise_options( cuppa_env, default_options, profiles, dependencies )
        self._configure = cuppa.configure.Configure( cuppa_env, callback=configure_callback )

        enable_thirdparty_logging( cuppa_env.get_option( 'enable-thirdparty-logging' ) and True or False )

        cuppa_env['sconstruct_path'] = sconstruct_path
        cuppa_env['sconstruct_dir'], cuppa_env['sconstruct_file'] = os.path.split(sconstruct_path)

        # get_option caches the first answer. Load the configuration into
        # default_options before reading the transcript, or a saved terse
        # choice never arrives and a later read cannot see it either.
        self._configure.load()
        cuppa.core.output_options.process_output_options( cuppa_env )
        # Re-apply quiet once output options are settled: quiet+TTY diverts
        # INFO onto the heartbeat status line (works with terse and normal).
        self._set_verbosity_level( cuppa_env, apply_quiet_heartbeat=True )
        # Terse clean: fold SCons ``Removed …`` into the status row + summary
        # (with or without ``-Q``; quiet path above already kept the pulse).
        if cuppa_env.get_option( 'clean' ) and cuppa_env.get( 'terse_output' ):
            try:
                from cuppa.utility.heartbeat import arm_scons_removed_folding
                arm_scons_removed_folding()
            except Exception:
                pass
        # Heal TTY autowrap if a prior cuppa left ``?7l`` on (heartbeat exit
        # without ``?7h``) — otherwise long compile lines truncate mid-flag.
        try:
            from cuppa.utility.heartbeat import restore_terminal_wrap
            restore_terminal_wrap( force=True )
        except Exception:
            pass

        cuppa_env['offline'] = cuppa_env.get_option( 'offline' )

        if cuppa_env.get_option( 'cuppa_info' ):
            list_format = cuppa_env.get_option( 'list_format', default='text' )
            if isinstance( list_format, ( list, tuple ) ):
                list_format = list_format[0] if list_format else 'text'
            cuppa.version.report_info(
                    offline=cuppa_env['offline'],
                    list_format=list_format or 'text',
            )
            raise SystemExit( 0 )

        cuppa.version.check_current_version( cuppa_env['offline'] )

        # Diverted INFO paints on /dev/tty; mode banners go through the stdout
        # pipe. Emit the banner only after any status that should precede it,
        # and never write the banner to the pipe *before* a status paint — the
        # launcher can flush the banner onto the end of ``working …``.
        logger.info( "using sconstruct file [{}]".format( as_notice( cuppa_env['sconstruct_file'] ) ) )

        if cuppa_env['offline']:
            report_mode_banner( as_info_label( "Running in OFFLINE mode" ) )

        if dependencies_warning:
            logger.warn( dependencies_warning )

        if profiles_warning:
            logger.warn( profiles_warning )

        help = cuppa_env.get_option( 'help' ) and True or False

        cuppa_env['working_dir']          = os.getcwd()
        cuppa_env['launch_dir']           = os.path.relpath( SCons.Script.GetLaunchDir(), cuppa_env['working_dir'] )
        cuppa_env['run_from_launch_dir']  = cuppa_env['launch_dir'] == "."

        cuppa_env['launch_offset_dir']    = "."

        if not cuppa_env['run_from_launch_dir']:
            levels = len( cuppa_env['launch_dir'].split( os.path.sep ) )
            cuppa_env['launch_offset_dir'] = os.path.sep.join( ['..' for i in range(levels)] )

        cuppa_env['base_path']   = os.path.normpath( os.path.expanduser( base_path ) )
        cuppa_env['branch_root'] = branch_root and os.path.normpath( os.path.expanduser( branch_root ) ) or base_path
        cuppa_env['branch_dir']  = cuppa_env['branch_root'] and os.path.relpath( cuppa_env['base_path'], cuppa_env['branch_root'] ) or None

        thirdparty = cuppa_env.get_option( 'thirdparty' )
        if thirdparty:
            thirdparty = os.path.normpath( os.path.expanduser( thirdparty ) )

        cuppa_env['thirdparty'] = thirdparty

        cuppa.core.storage_options.process_storage_options( cuppa_env )
        cuppa.core.storage_actions.process_storage_action_options( cuppa_env )
        cuppa.core.location_options.process_location_options( cuppa_env )

        if cuppa_env.get( 'skip_location_update' ) and not cuppa_env.get( 'offline' ):
            report_mode_banner(
                    as_info_label( "Running with SKIP LOCATION UPDATE" )
            )

        if not help and not self._configure.handle_conf_only():
            from cuppa.toolchains import toolchain_archive
            try:
                toolchain_archive.prepare( cuppa_env )
            except toolchain_archive.ToolchainArchiveException as error:
                raise SCons.Errors.StopError( str( error ) )

        cuppa_env['current_branch'] = ''
        cuppa_env['current_revision'] = ''
        if not help and not self._configure.handle_conf_only():

            url, repo, branch, remote, rev = cuppa.scms.scms.get_current_rev_info( cuppa_env['sconstruct_dir'] )
            cuppa_env['current_repo_path'] = urlparse( url )[2]
            if cuppa_env['current_repo_path']:
                if cuppa_env['current_repo_path'].startswith( "git@" ):
                    cuppa_env['current_repo_path'] = os.path.splitext( cuppa_env['current_repo_path'].split(":")[1] )[0]

                logger.info( "Current build is on branch [{}] at revision [{}] from remote [{}] in repo [{}] at url [{}] with path [{}]".format(
                            as_info( str(branch) ),
                            as_info( str(rev) ),
                            as_info( str(remote) ),
                            as_info( str(repo) ),
                            as_info( str(url) ),
                            as_info( cuppa_env['current_repo_path'] )
                ) )

                if cuppa_env['location_match_current_branch']:
                    logger.info( "Setting [{}] is set".format( as_info( "location_match_current_branch" ) ) )
                    if branch:
                        cuppa_env['current_branch'] = branch
                    if rev:
                        cuppa_env['current_revision'] = rev
                elif cuppa_env['location_match_branch']:
                    logger.info( "Setting [{}] is set".format( as_info( "location_match_branch" ) ) )
                    logger.info( "Build will attempt to build against repositories using the explicitly chosen branch [{}]".format(
                            as_info( str(cuppa_env['location_match_branch']) )
                    ) )
                    cuppa_env['current_branch'] = cuppa_env['location_match_branch']
                elif cuppa_env['location_match_tag']:
                    logger.info( "Setting [{}] is set".format( as_info( "location_match_tag" ) ) )
                    logger.info( "Build will attempt to build against repositories using the explicitly chosen tag [{}]".format(
                            as_info( str(cuppa_env['location_match_tag']) )
                    ) )
                    cuppa_env['current_revision'] = cuppa_env['location_match_tag']
                else:
                    cuppa_env['current_branch'] = branch and branch or ''
                    cuppa_env['current_revision'] = rev and rev or ''

        cuppa_env['default_projects']     = default_projects
        cuppa_env['default_variants']     = default_variants and set( default_variants ) or set()
        cuppa_env['default_dependencies'] = default_dependencies and default_dependencies or []
        cuppa_env['BUILD_WITH']           = cuppa_env['default_dependencies']
        cuppa_env['dependencies']         = {}
        cuppa_env['default_profiles']     = default_profiles and default_profiles or []
        cuppa_env['BUILD_PROFILE']        = cuppa_env['default_profiles']
        cuppa_env['profiles']             = {}

        test_runner = cuppa_env.get_option( 'runner', default=default_runner and default_runner or 'process' )
        cuppa_env['default_runner']  = test_runner

        cuppa_env['propagate_env']       = cuppa_env.get_option( 'propagate-env' )       and True or False
        cuppa_env['propagate_path']      = cuppa_env.get_option( 'propagate-path' )      and True or False
        cuppa_env['merge_path']          = cuppa_env.get_option( 'merge-path' )          and True or False
        cuppa_env['inherit_process_env'] = cuppa_env.get_option( 'inherit-process-env' ) and True or False
        cuppa_env['dump']                = cuppa_env.get_option( 'dump' )                and True or False
        cuppa_env['clean']               = cuppa_env.get_option( 'clean' )               and True or False
        cuppa_env['deep_clean']          = cuppa_env.get_option( 'deep-clean' )          and True or False

        self.add_variants   ( cuppa_env )
        self.add_toolchains ( cuppa_env )
        self.add_platforms  ( cuppa_env )

        cuppa_env['platform'] = cuppa.build_platform.Platform.current()

        toolchains = cuppa_env.get_option( 'toolchains' )
        cuppa_env[ 'target_architectures' ] = None

        if not help:
            # Flag owners refuse incompatible combinations here (read-only
            # get_option). Before mode banners, toolchain activation, and
            # SConscript so a bad pair does not claim a cascade mode or touch
            # location trees. Base owns --parallel=N vs --jobs; methods own
            # package/cascade flags.
            cuppa.core.base_options.check_options( cuppa_env )
            cuppa.modules.registration.check_options( "methods", cuppa_env )
            for method_plugin in iter_entry_points( group='cuppa.method.plugins', name=None ):
                try:
                    plugin = method_plugin.load()
                    check = getattr( plugin, "check_options", None )
                    if callable( check ):
                        check( cuppa_env )
                except AttributeError:
                    pass

        if not help and not self._configure.handle_conf_only():
            default_toolchain = cuppa_env['platform'].default_toolchain()

            # Empty list means --toolchains was given but nothing matched (StopError
            # is raised in ParseToolchainsOption); never fall back to the default.
            if toolchains is not None and len( toolchains ) == 0:
                raise SCons.Errors.StopError(
                    "None of the requested toolchains are available"
                )

            if not toolchains:
                archived = cuppa_env.get( 'toolchain_archive_names' )
                if archived:
                    toolchains = [ cuppa_env[self.toolchains_key][name] for name in archived ]
                else:
                    toolchains = [ cuppa_env[self.toolchains_key][default_toolchain] ]
            else:
                toolchains = [ cuppa_env[self.toolchains_key][t] for t in toolchains ]

            cuppa_env['active_toolchains'] = toolchains

            from cuppa.toolchains import toolchain_archive
            toolchain_archive.install_reuse_reminder( cuppa_env )

            def add_profile( name, profile ):
                cuppa_env['profiles'][name] = profile

            def add_dependency( name, dependency ):
                cuppa_env['dependencies'][name] = dependency

            cuppa.modules.registration.get_options( "methods", cuppa_env )

            if not help and not self._configure.handle_conf_only():
                cuppa_env[self.project_generators_key] = {}
                cuppa.modules.registration.add_to_env( "dependencies",       cuppa_env, add_dependency )
                cuppa.modules.registration.add_to_env( "profiles",           cuppa_env, add_profile )
                cuppa.modules.registration.add_to_env( "methods",            cuppa_env )
                cuppa.modules.registration.add_to_env( "project_generators", cuppa_env )

                for method_plugin in iter_entry_points( group='cuppa.method.plugins', name=None ):
                    method_plugin.load().add_to_env( cuppa_env )

                for profile_plugin in iter_entry_points( group='cuppa.profile.plugins', name=None ):
                    profile_plugin.load().add_to_env( cuppa_env )

                if profiles:
                    for profile in profiles:
                        profile.add_to_env( cuppa_env, add_profile )

                logger.trace( "available profiles are [{}]".format(
                        colour_items( sorted( cuppa_env["profiles"].keys() ) )
                ) )

                logger.info( "default profiles are [{}]".format(
                        colour_items( sorted( cuppa_env["default_profiles"] ), as_info )
                ) )

                for dependency_plugin in iter_entry_points( group='cuppa.dependency.plugins', name=None ):
                    dependency_plugin.load().add_to_env( cuppa_env, add_dependency )

                # Names registered from the sconstruct's dependencies=[…] (not auto-scanned
                # built-ins). Used with default_dependencies for --remove-dependencies.
                declared_dependencies = []

                def add_declared_dependency( name, dependency ):
                    add_dependency( name, dependency )
                    if name not in declared_dependencies:
                        declared_dependencies.append( name )

                if dependencies:
                    for dependency in dependencies:
                        dependency.add_to_env( cuppa_env, add_declared_dependency )

                cuppa_env['declared_dependencies'] = declared_dependencies

                logger.trace( "available dependencies are [{}]".format(
                        colour_items( sorted( cuppa_env["dependencies"].keys() ) )
                ) )

                logger.info( "default dependencies are [{}]".format(
                        colour_items( sorted( cuppa_env["default_dependencies"] ), as_info )
                ) )


            # TODO - default_profile

            if cuppa_env['dump']:
                report_mode_banner( as_info_label( "Running in DUMP mode, no building will be attempted" ) )
                cuppa_env.dump()

            # Unqualified stem notices belong to dependency-management commands
            # (list / remove / purge / wipe); those flush their own wipe hints.
            # Ordinary builds only prefer the canonical folder — no console spam.
            # registered, and none of them builds. Several may be combined (e.g. clone then
            # update); each runs in turn and the worst exit status wins.
            develop_actions = []
            if cuppa_env['clone_develop']:
                develop_actions.append( (
                        "CLONE DEVELOP",
                        cuppa.develop.clone_develop,
                ) )
            if cuppa_env.get( 'checkout_develop_branch' ):
                develop_actions.append( (
                        "CHECKOUT DEVELOP BRANCH",
                        cuppa.develop.checkout_develop_branch,
                ) )
            if cuppa_env.get( 'reset_develop_branch' ) is not None:
                develop_actions.append( (
                        "RESET DEVELOP BRANCH",
                        cuppa.develop.reset_develop_branch,
                ) )
            if cuppa_env['update_develop']:
                develop_actions.append( (
                        "UPDATE DEVELOP",
                        cuppa.develop.update_develop,
                ) )
            if cuppa_env['list_develop'] and not develop_actions:
                develop_actions.append( (
                        "LIST DEVELOP",
                        cuppa.develop.list_develop,
                ) )
            if cuppa_env.get( 'stage_develop_plan' ):
                from cuppa.package_managers import package_cascade
                develop_actions.append( (
                        "STAGE DEVELOP PLAN",
                        package_cascade.finish_stage_develop_plan,
                ) )

            if develop_actions:
                exit_status = 0
                for label, action in develop_actions:
                    report_mode_banner( as_info_label(
                            "Running in {} mode, no building will be attempted".format( label )
                    ) )
                    result = action( cuppa_env )
                    if result:
                        exit_status = result
                SCons.Script.Exit( exit_status )

            from cuppa.package_managers import package_cascade
            # Companions alone (e.g. --cascade-plan without --cascade) are
            # refused by check_options above; only claim a mode when cascade
            # itself is enabled.
            if package_cascade.cascade_enabled( cuppa_env ):
                if package_cascade.cascade_plan_enabled( cuppa_env ):
                    report_mode_banner( "{} — report only; no clone, build, or publish".format(
                            as_info_label( "Running in PACKAGE BUILD: CASCADE PLAN mode" )
                    ) )
                elif package_cascade.cascade_collect_enabled( cuppa_env ):
                    report_mode_banner( "{} — resolve and clone publisher trees; no build or publish".format(
                            as_info_label( "Running in PACKAGE BUILD: CASCADE COLLECT mode" )
                    ) )
                elif (
                        package_cascade.cascade_update_enabled( cuppa_env )
                        and package_cascade.cascade_stop_before_build( cuppa_env )
                ):
                    report_mode_banner( "{} — fetch/fast-forward publisher trees; no build or publish".format(
                            as_info_label( "Running in PACKAGE BUILD: CASCADE UPDATE mode" )
                    ) )

            cuppa.develop.warn_unused_develop_overrides( cuppa_env )

            if cuppa.core.storage_actions.wants_storage_action( cuppa_env ):
                SCons.Script.Exit(
                        cuppa.core.storage_actions.run( self, cuppa_env )
                )

            from cuppa.utility.parallelism import (
                    effective_cpu_count,
                    parse_parallel_option,
                    resolve_parallel_job_count,
            )
            try:
                parallel_request = parse_parallel_option(
                        cuppa_env.get_option( 'parallel' )
                )
            except ValueError as exc:
                raise SCons.Errors.StopError( str( exc ) )

            num_jobs = cuppa_env.get_option( 'num_jobs' )
            try:
                job_count, parallel_mode = resolve_parallel_job_count(
                        parallel_request, num_jobs,
                )
            except ValueError as exc:
                # --parallel=N vs --jobs is refused earlier by
                # base_options.check_options; keep a belt for other errors.
                message = str( exc )
                if "do not combine --parallel=" in message:
                    cuppa.core.base_options.check_options( cuppa_env )
                raise SCons.Errors.StopError( message )

            parallel = parallel_request.enabled
            if parallel and job_count != int( num_jobs ):
                SCons.Script.SetOption( 'num_jobs', job_count )
            if (
                    parallel
                    and parallel_request.jobs is not None
                    and job_count > effective_cpu_count()
            ):
                logger.warn(
                        "--parallel={} exceeds affinity-aware CPU count [{}]; "
                        "honouring the requested count (SCons may oversubscribe)".format(
                                as_info( str( job_count ) ),
                                as_info( str( effective_cpu_count() ) ),
                        )
                )
            cuppa_env['job_count'] = job_count
            cuppa_env['parallel']  = parallel
            if job_count > 1:
                logger.info( "Running in {} with option [{}] set {} as [{}]".format(
                        as_emphasised("parallel mode"),
                        as_info( "jobs" ),
                        as_emphasised(parallel_mode),
                        as_info( str( SCons.Script.GetOption( 'num_jobs') ) )
                ) )

        if not help and self._configure.handle_conf_only():
            self._configure.save()

        if not help and not self._configure.handle_conf_only():
            self.build( cuppa_env )
            from cuppa.cpp.profiles_report_collector import ProfilesDiagnosticCollector
            # Parse-time fallback flush only; non-profile Exit runs at sconstruct_end.
            ProfilesDiagnosticCollector.finalize_inventory_session()

        if self._configure.handle_conf_only():
            # Promote any quiet+TTY diverted INFO (e.g. storage legacy advisories)
            # before the conf-only banners so nothing trails after Exit under -Q.
            from cuppa.utility.heartbeat import finish_at_exit
            finish_at_exit()
            report_mode_banner( as_info_label(
                    "Running in CONFIGURE mode, no building will be attempted"
            ) )
            show_global = self._configure.showing_global_conf()
            if show_global:
                self._emit_conf_equivalent_block(
                        "cuppa: With the global configuration (~/.cuppaconfig) "
                        "executing 'cuppa -D' would be equivalent to:",
                        self._configure.global_configured_options(),
                )
            if self._configure.showing_conf() or not show_global:
                self._emit_conf_equivalent_block(
                        "cuppa: With the current configuration executing "
                        "'cuppa -D' would be equivalent to:",
                        cuppa_env['configured_options'],
                )
            # Same report channel as the CONFIGURE banner so -Q cannot reorder
            # buffered stdout prints relative to write_report trees.
            from cuppa.utility.console_report import write_report_lines
            write_report_lines( [ "cuppa: Nothing to be done. Exiting." ] )
            SCons.Script.Exit()


    def _emit_conf_equivalent_block( self, intro, settings ):
        """Equivalent ``cuppa -D`` line plus optional latest-pin tree, in order.

        One ``write_report_lines`` call so under ``-Q`` the mapping tree cannot
        flush ahead of a still-buffered ``print`` of the equivalent line.
        """
        from cuppa.package_managers.gitlab_latest import (
                format_registry_latest_report_lines,
        )
        from cuppa.utility.console_report import write_report_lines
        lines = [
                intro,
                "",
                "cuppa -D {}".format( self._command_line_from_settings( settings ) ),
        ]
        tree = format_registry_latest_report_lines( settings )
        if tree:
            # tree starts/ends with blank lines (judgement-tree chrome).
            lines.extend( tree )
        else:
            lines.append( "" )
        write_report_lines( lines )


    def _command_line_from_settings( self, settings ):
        from cuppa.package_managers.gitlab_latest import is_registry_latest_label_key
        commands = []
        for key, value in six.iteritems(settings):
            if is_registry_latest_label_key( key ):
                continue
            command = as_emphasised( "--" + key )
            if value != True and value != False:
                if not isinstance( value, list ):
                    command += "=" + as_info( str(value) )
                else:
                    command += "=" + as_info( ",".join( value ) )
            commands.append( command )
        commands.sort()
        return " ".join( commands )


    def get_active_actions( self, cuppa_env, current_variant, active_variants, active_actions ):
        available_variants = cuppa_env[ self.variants_key ]
        available_actions  = cuppa_env[ self.actions_key ]
        specified_actions  = {}

        for key, action in available_actions.items():
            if cuppa_env.get_option( action.name() ) or action.name() in active_actions:
                specified_actions[ action.name() ] = action

        if not specified_actions:
            if active_variants:
                for variant_name in active_variants:
                    if variant_name in available_actions.keys():
                        specified_actions[ variant_name ] = available_actions[ variant_name ]

        active_actions = {}

        for key, action in specified_actions.items():
            if key not in available_variants:
                active_actions[ key ] = action
            elif key == current_variant.name():
                active_actions[ key ] = action

        logger.debug( "Specifying active_actions of [{}] for variant [{}]".format( colour_items( specified_actions, as_info ), current_variant.name() ) )

        return active_actions


    def propagate_env_variables( self, env, variant, target_arch, propagate_environment, propagate_path, merge_path ):

        def get_paths_from( environment, variable='PATH' ):
            return variable in environment and environment[variable].split(os.pathsep) or []

        # Always propagate PKG_CONFIG_PATH as this will be needed to discover packages on
        # the system
        pkg_config_paths = get_paths_from( os.environ, variable='PKG_CONFIG_PATH' )
        if pkg_config_paths:
            env['ENV']['PKG_CONFIG_PATH'] = pkg_config_paths
            logger.debug( "propagating PKG_CONFIG_PATH for [{}:{}] to all subprocesses: [{}]".format(
                    variant.name(),
                    target_arch,
                    colour_items( pkg_config_paths ) )
            )

        if propagate_environment or propagate_path or merge_path:

            def merge_paths( default_paths, env_paths ):
                path_set = set( default_paths + env_paths )
                def record_path( path ):
                    path_set.discard(path)
                    return path
                return [ record_path(p) for p in default_paths + env_paths if p in path_set ]

            default_paths = get_paths_from( env['ENV'] )
            env_paths = get_paths_from( os.environ )
            if propagate_environment:
                env['ENV'] = os.environ.copy()
                logger.debug( "propagating environment for [{}:{}] to all subprocesses: [{}]".format(
                        variant.name(),
                        target_arch,
                        as_notice( str(env['ENV']) ) )
                )
            if propagate_path and not propagate_environment:
                env['ENV']['PATH'] = env_paths
                logger.debug( "propagating PATH for [{}:{}] to all subprocesses: [{}]".format(
                        variant.name(),
                        target_arch,
                        colour_items( env_paths ) )
                )
            elif merge_path:
                merged_paths = merge_paths( default_paths, env_paths )
                env['ENV']['PATH'] = os.pathsep.join( merged_paths )
                logger.debug( "merging PATH for [{}:{}] to all subprocesses: [{}]".format(
                        variant.name(),
                        target_arch,
                        colour_items( merged_paths ) )
                )


    def create_build_envs( self, toolchain, cuppa_env ):

        variants = cuppa_env[ self.variants_key ]
        actions  = cuppa_env[ self.actions_key ]

        target_architectures = cuppa_env[ 'target_architectures' ]

        if not target_architectures:
            target_architectures = [ None ]

        def get_active_from_options( tasks ):
            active_tasks = {}
            for key, task in tasks.items():
                if cuppa_env.get_option( task.name() ):
                    active_tasks[ task.name() ] = task
            return active_tasks

        active_variants = get_active_from_options( variants )
        active_actions  = get_active_from_options( actions )
        cli_variants = bool( active_variants )

        def get_active_from_defaults( default_tasks, tasks ):
            active_tasks = {}
            for task in default_tasks:
                if task in tasks.keys():
                    active_tasks[ task ] = tasks[ task ]
            return active_tasks

        # Variant selection is independent of actions (--test, --benchmark, …).
        # Project default_variants win over toolchain defaults when no CLI variant
        # flags are set (including when only an action such as --test is active).
        if not active_variants:
            defaults = cuppa_env['default_variants'] or toolchain.default_variants()
            active_variants = get_active_from_defaults( defaults, variants )
            names = self._format_active_task_names( active_variants )
            if cuppa_env['default_variants']:
                logger.info( "Default build variants of [{}] being used.".format( names ) )
            else:
                logger.info( "No active variants specified so toolchain defaults of [{}] being used.".format( names ) )

        # Auto-fill actions from defaults only when neither variants nor actions
        # were selected on the CLI (preserves --dbg-only behaviour).
        if not active_actions and not cli_variants:
            defaults = cuppa_env['default_variants'] or toolchain.default_variants()
            active_actions = get_active_from_defaults( defaults, actions )
            if active_actions:
                logger.info( "Default build actions of [{}] being used.".format(
                        self._format_active_task_names( active_actions )
                ) )

        logger.debug( "Using active_variants = [{}]".format(
                self._format_active_task_names( active_variants )
        ) )
        logger.debug( "Using active_actions = [{}]".format(
                self._format_active_task_names( active_actions )
        ) )

        build_envs = []

        for key, variant in active_variants.items():

            for target_arch in target_architectures:

                env, target_arch = toolchain.make_env( cuppa_env, variant, target_arch )

                if env:

                    abi = cuppa.core.build_layout.sanitise_abi( toolchain.abi( env ) )

                    self.propagate_env_variables(
                            env,
                            variant,
                            target_arch,
                            cuppa_env['propagate_env'],
                            cuppa_env['propagate_path'],
                            cuppa_env['merge_path']
                    )

                    build_envs.append( {
                        'variant': key,
                        'target_arch': target_arch,
                        'abi': abi,
                        'raw_abi': toolchain.abi( env ),
                        'env': env } )

                    if not cuppa.core.output_options.skips_spawn_processor( cuppa_env ):
                        cuppa.output_processor.Processor.install( env )
                        if cuppa_env.get( 'native_output' ):
                            env['native_output'] = True
                            flags = []
                            if hasattr( toolchain, 'native_output_flags' ):
                                flags = list( toolchain.native_output_flags( env ) or [] )
                            if flags:
                                env.AppendUnique( CCFLAGS = flags )
                        if 'terse_output' in cuppa_env and cuppa_env['terse_output']:
                            env['PRINT_CMD_LINE_FUNC'] = cuppa.progress.terse_print_cmd_line
                            env['terse_output'] = True
                            env['terse_output_show_actions'] = bool(
                                    'terse_output_show_actions' in cuppa_env
                                    and cuppa_env['terse_output_show_actions']
                            )
                            env['show_test_cases'] = bool(
                                    'show_test_cases' in cuppa_env
                                    and cuppa_env['show_test_cases']
                            )
                        else:
                            # Quiet+TTY: clear Working before SCons echoes each
                            # tool command (SPAWN itself uses suppress_output).
                            try:
                                from cuppa.utility.heartbeat import diverting
                                if diverting():
                                    env['PRINT_CMD_LINE_FUNC'] = (
                                            cuppa.progress.heartbeat_print_cmd_line
                                    )
                            except Exception:
                                pass

                    env['toolchain']       = toolchain
                    env['variant']         = variant
                    env['target_arch']     = target_arch
                    env['abi']             = cuppa.core.build_layout.sanitise_abi( toolchain.abi( env ) )
                    env['raw_abi']         = toolchain.abi( env )
                    env['variant_actions'] = self.get_active_actions( cuppa_env, variant, active_variants, active_actions )

                    # Baseline cuppa_env is not a Construction Environment; cascade
                    # skip/re-fetch still need the tip's package-identity toolchain /
                    # arch/abi (same values tip BuildWith used). Record facts, do not invent.
                    package_name_fn = getattr( toolchain, "package_name", None )
                    if callable( package_name_fn ):
                        cuppa_env['tip_package_toolchain'] = package_name_fn()
                    cuppa_env['tip_package_arch'] = env['target_arch']
                    cuppa_env['tip_package_abi'] = env['abi']

        return build_envs


    def get_sub_sconscripts( self, path, exclude_dirs ):
        file_regex = re.compile( r'([^.]+[.])?sconscript$', re.IGNORECASE )
        discard_if_subdir_contains_regex = re.compile( r'(SC|Sc|sc)onstruct' )

        def up_dir( path ):
            element = next( e for e in path.split(os.path.sep) if e )
            return element == ".."

        exclude_dirs = [ re.escape(d) for d in exclude_dirs if d and not os.path.isabs(d) and not up_dir(d) ]

        # An empty alternation matches every folder, which would discard the whole tree. Nothing
        # to exclude is now the common case, because the dependencies root is outside the project
        # by default and absolute paths are already skipped above.
        exclude_dirs_regex = exclude_dirs and re.compile( "|".join( exclude_dirs ), re.IGNORECASE ) or None

        return cuppa.recursive_glob.glob(
                path,
                file_regex,
                exclude_dirs_pattern= exclude_dirs_regex,
                discard_pattern=discard_if_subdir_contains_regex
        )


#    def on_progress( self, progress, sconscript, variant, env, target, source ):
#        if progress == 'begin':
#            self.on_sconscript_begin( env, sconscript )
#        elif progress == 'started':
#            self.on_variant_started( env, sconscript, target, source )
#        elif progress == 'finished':
#            self.on_variant_finished( sconscript, target, source )
#        elif progress == 'end':
#            self.on_sconscript_end( sconscript )
#        elif progress =='sconstruct_end':
#            self.on_sconstruct_end( env )
#
#    def on_sconscript_begin( self, env, sconscript ):
#        pass
#
#    def on_variant_started( self, env, sconscript, target, source ):
#        pass
#
#    def on_variant_finished( self, sconscript, root_node, source ):
#        pass
#        #cuppa.tree.print_tree( root_node )
#
#    def on_sconscript_end( self, sconscript ):
#        pass
#
#    def on_sconstruct_end( self, env ):
#        pass


    def build( self, cuppa_env ):
        # Before SCons installs its own SIGINT handler. The first Ctrl-C stops
        # new tasks and signals in-flight children (incl. cmake/ninja delegates)
        # to stop, then waits for those actions to exit cleanly.
        from cuppa.utility.build_children import install_graceful_interrupt
        install_graceful_interrupt()

#        cuppa.progress.NotifyProgress.register_callback( None, self.on_progress )

        cuppa_env['empty_env'] = cuppa_env.create_env()
        if cuppa_env['terse_output']:
            cuppa.progress.reset_progress_ledger()
            cuppa.progress.enable_terse_build_summary()
            cuppa.progress.install_terse_progress_hooks()
            cuppa.progress.install_terse_interrupt_filter()
            cuppa_env['empty_env']['terse_output'] = True
            cuppa_env['empty_env']['PRINT_CMD_LINE_FUNC'] = cuppa.progress.terse_print_cmd_line
            cuppa_env['empty_env']['sconstruct_file'] = cuppa_env.get( 'sconstruct_file' ) or "sconstruct"
            cuppa_env['empty_env']['sconstruct_dir'] = cuppa_env.get( 'sconstruct_dir' ) or ""
            cuppa_env['empty_env']['base_path'] = cuppa_env.get( 'base_path' ) or ""
        else:
            try:
                from cuppa.utility.heartbeat import diverting
                if diverting():
                    cuppa_env['empty_env']['PRINT_CMD_LINE_FUNC'] = (
                            cuppa.progress.heartbeat_print_cmd_line
                    )
            except Exception:
                pass
        projects   = cuppa_env.get_option( 'projects' )
        toolchains = cuppa_env['active_toolchains']

        if not projects:
            projects = cuppa_env['default_projects']

            if not projects or not cuppa_env['run_from_launch_dir']:
                sub_sconscripts = self.get_sub_sconscripts(
                        cuppa_env['launch_dir'],
                        [ cuppa_env['build_root'], cuppa_env['artifacts_root'], cuppa_env['dependencies_root'] ]
                )
                if sub_sconscripts:
                    projects = sub_sconscripts
                    logger.info( "Using sub-sconscripts [{}]".format( colour_items( projects ) ) )
            elif projects:
                logger.info( "Using default_projects [{}]".format( colour_items( projects ) ) )

        if projects:

            sconscripts = []

            for project in projects:

                if(     not os.path.exists( project )
                    and not cuppa_env['run_from_launch_dir']
                    and not os.path.isabs( project ) ):

                    path = os.path.join( cuppa_env['launch_dir'], project )

                    if os.path.exists( path ):
                        if os.path.isdir( path ):
                            sub_sconscripts = self.get_sub_sconscripts(
                                project,
                                [ cuppa_env['build_root'], cuppa_env['artifacts_root'], cuppa_env['dependencies_root'] ]
                            )
                            if sub_sconscripts:
                                logger.info( "Reading project folder [{}] and using sub-sconscripts [{}]".format(
                                        project, colour_items( sub_sconscripts )
                                ) )
                                sconscripts.extend( sub_sconscripts )
                        else:
                            sconscripts.append( path )

                elif os.path.exists( project ) and os.path.isdir( project ):
                    sub_sconscripts = self.get_sub_sconscripts(
                            project,
                            [ cuppa_env['build_root'], cuppa_env['artifacts_root'], cuppa_env['dependencies_root'] ]
                    )
                    if sub_sconscripts:
                        logger.info( "Reading project folder [{}] and using sub-sconscripts [{}]".format(
                                project, colour_items( sub_sconscripts )
                        ) )
                        sconscripts.extend( sub_sconscripts )
                else:
                    sconscripts.append( project )

            cuppa.core.sconscript_coupling.clear_session_shared()
            cuppa.core.sconscript_coupling.clear_invoked_sconscripts()
            cuppa.core.sconscript_coupling.install_sconscript_dedupe_wrapper()
            search_root = cuppa_env.get( 'sconstruct_dir' ) or cuppa_env.get( 'launch_dir' )
            cuppa.core.sconscript_coupling.set_dedupe_project_root( search_root )
            widen = not bool( cuppa_env.get_option( 'strict_sconscript_exports' ) )
            try:
                sconscripts = cuppa.core.sconscript_coupling.order_sconscripts(
                        sconscripts,
                        search_root=search_root,
                        widen=widen,
                )
            except SCons.Errors.StopError:
                raise
            except Exception as exc:
                raise SCons.Errors.StopError(
                        "cuppa: failed while ordering sconscripts for Export/Import: {}".format( exc )
                )

            from cuppa.package_managers import package_cascade
            # Soak: refuse --cascade + -n before the tip resolve walk when the
            # companion would nest (plan/collect/update-stop still allow -n).
            package_cascade.refuse_cascade_nest_under_no_exec( cuppa_env )
            # Nest location --stage-develop before tip BuildWith so N of M is
            # known and nests are not interleaved with construction.
            package_cascade.run_location_stage_develop( cuppa_env )
            # Nest --build-cascade-dependencies forest stages before tip
            # BuildWith so tip binds final/<pkg>/<ver>/ like develop stages
            # (not extracts). See cascade-build-deps-tip-consume.
            package_cascade.run_build_cascade_stages( cuppa_env )

            for toolchain in toolchains:
                build_envs = self.create_build_envs( toolchain, cuppa_env )
                for build_env in build_envs:
                    for sconscript in sconscripts:
                        decider = cuppa_env.get_option( 'decider' )
                        if decider:
                            build_env['env'].Decider( decider )
                        self.call_project_sconscript_files( toolchain, build_env['variant'], build_env['target_arch'], build_env['abi'], build_env['env'], sconscript )

            # Close resolve after every active toolchain has had a chance to
            # BuildWith (package stems are per tool_variant). Closing on the
            # first tip cell left later collects after ``[ready]``.
            if cuppa_env.get( 'terse_output' ):
                cuppa.progress.write_terse_resolve_ready( cuppa_env )

            if cuppa_env['dump']:
                print( "cuppa: Performing dump only, so no builds will be attempted." )
                print( "cuppa: Nothing to be done. Exiting." )
                SCons.Script.Exit()

            # Selective --refresh-downloads=LIST: refuse unknown names once every
            # project-used GitLab package has had a chance to construct.
            from cuppa.package_managers.gitlab import audit_refresh_downloads
            audit_refresh_downloads( cuppa_env )

            # Cascade after resolve ``[ready]``: deferred tip publisher (if any)
            # or consume-only factories. Plan / begin / nests / end stay outside
            # the prepare→ready span.
            from cuppa.package_managers import package_cascade
            package_cascade.maybe_run_tip_cascade( cuppa_env )
            if package_cascade.cascade_stop_before_build( cuppa_env ):
                SCons.Script.Exit( package_cascade.finish_cascade_stop( cuppa_env ) )

        else:
            logger.warn( "No projects to build. Nothing to be done" )


    def call_project_sconscript_files( self, toolchain, variant, target_arch, abi, sconscript_env, project ):

        sconscript_file = project

        if os.path.exists( sconscript_file ) and os.path.isfile( sconscript_file ):

            logger.debug( "project exists and added to build [{}] using [{},{},{}]".format(
                    as_notice( sconscript_file ),
                    as_notice( toolchain.name() ),
                    as_notice( variant ),
                    as_notice( target_arch )
            ) )

            path_without_ext = os.path.splitext( sconscript_file )[0]

            sconstruct_offset_path, sconscript_name = os.path.split( sconscript_file )

            name = os.path.splitext( sconscript_name )[0]
            sconscript_env['sconscript_name_id'] = name
            if name.lower() == "sconscript":
                sconscript_env['sconscript_name_id'] = ""
                path_without_ext = sconstruct_offset_path
                name = path_without_ext

            sconscript_env['sconscript_file'] = sconscript_file

            build_root = sconscript_env['build_root']
            artifacts_root = sconscript_env['artifacts_root']
            artefacts_root = sconscript_env.get( 'artefacts_root', artifacts_root )
            working_folder = 'working'

            sconscript_env = sconscript_env.Clone()
            sconscript_env['sconscript_env'] = sconscript_env

            sconscript_env['sconscript_build_dir'] = path_without_ext
            sconscript_env['sconscript_toolchain_build_dir'] = os.path.join( path_without_ext, toolchain.name() )
            sconscript_env['sconscript_dir'] = os.path.join( sconscript_env['base_path'], sconstruct_offset_path )
            sconscript_env['abs_sconscript_dir'] = os.path.abspath( sconscript_env['sconscript_dir'] )
            sconscript_env['tool_arch_abi_dir'] = os.path.join( toolchain.name(), target_arch, abi )
            sconscript_env['tool_variant_dir'] = cuppa.core.build_layout.tool_variant_dir(
                    toolchain.name(), variant, target_arch, abi
            )
            invoke_scope = cuppa.core.sconscript_coupling.shared_export_scope( sconscript_env )
            if cuppa.core.sconscript_coupling.was_sconscript_invoked(
                    sconscript_file, scope=invoke_scope
            ):
                logger.info(
                        "Skipping sconscript [{}] — already invoked "
                        "(nested SConscript or prior discovery) for [{}]".format(
                                as_notice( sconscript_file ),
                                as_notice( invoke_scope ),
                        )
                )
                return
            sconscript_env['package_tool_variant_dir'] = os.path.join( toolchain.package_name(), variant, target_arch, abi )
            sconscript_env['tool_variant_working_dir'] = os.path.join( sconscript_env['tool_variant_dir'], working_folder )

            build_base_path = os.path.join( path_without_ext, sconscript_env['tool_variant_dir'] )

            def flatten_dir( directory, join_char="_" ):
                return join_char.join( os.path.normpath( directory ).split( os.path.sep ) )

            sconscript_env['build_base_path']  = build_base_path
            sconscript_env['flat_build_base']  = flatten_dir( build_base_path )

            sconscript_env['tool_variant_build_dir']  = os.path.join( build_root, sconscript_env['tool_variant_dir'], working_folder )
            sconscript_env['build_dir']               = os.path.normpath( os.path.join( build_root, build_base_path, working_folder, '' ) )
            sconscript_env['abs_build_dir']           = os.path.abspath( sconscript_env['build_dir'] )
            sconscript_env['build_tool_variant_dir']  = os.path.normpath( os.path.join( build_root, sconscript_env['tool_variant_dir'], working_folder, '' ) )
            sconscript_env['offset_dir']              = sconstruct_offset_path
            sconscript_env['offset_tool_variant_dir'] = os.path.join( sconscript_env['offset_dir'], sconscript_env['tool_variant_dir'] )
            sconscript_env['tool_variant_dir_offset'] = os.path.normpath( os.path.join( sconscript_env['tool_variant_dir'], sconscript_env['offset_dir'] ) )
            sconscript_env['flat_tool_variant_dir_offset'] = os.path.normpath( os.path.join( flatten_dir( sconscript_env['tool_variant_dir'] ), sconscript_env['offset_dir'] ) )
            sconscript_env['final_dir']               = '..' + os.path.sep + 'final' + os.path.sep
            sconscript_env['active_toolchain']        = toolchain

            def abs_final_dir( abs_build_dir, final_dir ):
                return os.path.isabs( final_dir ) and final_dir or os.path.normpath( os.path.join( abs_build_dir, final_dir ) )

            sconscript_env['abs_final_dir']  = abs_final_dir( sconscript_env['abs_build_dir'], sconscript_env['final_dir'] )

            sconscript_env.AppendUnique( INCPATH = [
                    sconscript_env['offset_dir']
            ] )

            cuppa.core.environment.EnvironmentMethods.add_progress_tracking( sconscript_env )
            cuppa.progress.enable_terse_python_actions( sconscript_env )
            cuppa.core.sconscript_coupling.install_methods( sconscript_env )

            cuppa.progress.NotifyProgress.notify_sconscript_env_ready( sconscript_env )

            sconscript_exports = {
                'env'                     : sconscript_env,
                'sconscript_env'          : sconscript_env,
                'build_root'              : build_root,
                'artefacts_root'          : artefacts_root,
                'abs_artefacts_root'      : sconscript_env.get(
                    'abs_artefacts_root',
                    sconscript_env['abs_artifacts_root'],
                ),
                'artifacts_root'          : artifacts_root,
                'abs_artifacts_root'      : sconscript_env['abs_artifacts_root'],
                'build_dir'               : sconscript_env['build_dir'],
                'abs_build_dir'           : sconscript_env['abs_build_dir'],
                'final_dir'               : sconscript_env['final_dir'],
                'abs_final_dir'           : sconscript_env['abs_final_dir'],
                'common_variant_final_dir': '../../../common/final/',
                'common_project_final_dir': build_root + '/common/final/',
                'project'                 : name,
            }

            self._configure.configure( sconscript_exports['env'] )

            cuppa.modules.registration.init_env_for_variant( "methods", sconscript_exports )

            if sconscript_env['dump']:
                logger.info( "{} {}".format( as_info_label( "Dumping ENV for"), as_info( sconscript_exports['build_dir'] ) ) )
                dump = sconscript_env.Dump()
                logger.info( "\n" + dump + "\n" )
            else:
                cuppa.core.sconscript_coupling.push_invoke_scope( invoke_scope )
                try:
                    SCons.Script.SConscript(
                        [ sconscript_file ],
                        variant_dir = sconscript_exports['build_dir'],
                        duplicate   = 0,
                        exports     = sconscript_exports
                    )
                    cuppa.core.sconscript_coupling.mark_sconscript_invoked(
                            sconscript_file, scope=invoke_scope
                    )
                finally:
                    cuppa.core.sconscript_coupling.pop_invoke_scope()

        else:
            logger.error( "Skipping non-existent project [{}] using [{},{},{}]".format(
                    as_error( sconscript_file ),
                    as_error( toolchain.name() ),
                    as_error( variant ),
                    as_error( target_arch )
            ) )


def register_tip_dependency_options_for_help( **kwargs ):
    """Register tip ``dependencies=`` / plugin CLI options for structured help.

    ``cuppa.run`` exits for the topic index / ``project`` before
    :class:`Construct` runs, so tip location/package factories would otherwise
    never call ``add_options``. Mirror the Construct registration path lightly
    (no configure, no build).
    """
    from cuppa.core.run_list_names import coalesce_aliased_run_list

    tip_dep_add_option = cuppa.core.options.add_tip_dependency_option
    dependencies = coalesce_aliased_run_list(
            kwargs.get( "import_dependencies" ),
            kwargs.get( "dependencies" ),
            "import_dependencies",
            "dependencies",
    )
    if dependencies:
        for dependency in dependencies:
            try:
                dependency.add_options( tip_dep_add_option )
            except AttributeError:
                pass

    for dependency_plugin in iter_entry_points(
            group="cuppa.dependency.plugins", name=None
    ):
        try:
            dependency_plugin.load().add_options( tip_dep_add_option )
        except AttributeError:
            pass


def run( *args, **kwargs ):
    # Tip ``cuppa.add_option`` calls in the SConstruct above have already run.
    # Structured help that needs those flags (bare ``cuppa help`` index /
    # ``--help-topic=project``) exits here before Construct starts a build —
    # but tip ``dependencies=`` options are registered inside Construct, so
    # register them here first for an honest index nest under ``project``.
    import sys
    from cuppa.core import help_topics
    request = help_topics.parse_help_argv( sys.argv[1:] )
    if (
            request is not None
            and help_topics.help_needs_sconstruct( request[0], request[1] )
    ):
        help_topics.ensure_cuppa_option_catalog()
        register_tip_dependency_options_for_help( **kwargs )
        help_topics.note_tip_help_context()
        # Re-parse after tip deps register: ``cuppa help fmtlib_fmt`` starts as
        # an unknown bare-word "option", then becomes a known tip topic.
        request = help_topics.parse_help_argv( sys.argv[1:] ) or request
        raise SystemExit(
                help_topics.render_help_request( request[0], request[1] )
        )
    Construct( *args, **kwargs )

