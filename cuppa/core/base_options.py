#          Copyright Jamie Allsop 2011-2019
# Distributed under the Boost Software License, Version 1.0.
#    (See accompanying file LICENSE_1_0.txt or copy at
#          http://www.boost.org/LICENSE_1_0.txt)

#-------------------------------------------------------------------------------
#   Base Options
#-------------------------------------------------------------------------------

# Python Standard
# None

# Scons
import SCons.Errors
import SCons.Script

# Custom
import cuppa.core.options
import cuppa.core.output_options
import cuppa.core.storage_options
import cuppa.core.storage_actions
import cuppa.core.location_options



SCons.Script.Decider( 'MD5-timestamp' )


def set_base_options():
    SCons.Script.SetOption( 'warn', 'no-duplicate-environment' )


def check_options( env ):
    """Refuse incompatible base CLI flags (read-only ``get_option``).

    Owns ``--parallel=N`` vs ``--jobs`` / ``-j`` registered in
    :func:`add_base_options`, and ``--deep-clean`` without ``-c``.
    Construct calls this beside method ``check_options`` before mode
    banners / SConscript. Job-count application still happens later in
    construct; this only refuses.
    """
    from cuppa.core.deep_clean import check_deep_clean_options
    from cuppa.colourise import as_error
    from cuppa.utility.console_errors import raise_options_error, remedy_colour
    from cuppa.utility.parallelism import (
            parse_parallel_option,
            resolve_parallel_job_count,
    )

    check_deep_clean_options( env )

    try:
        parallel_request = parse_parallel_option( env.get_option( 'parallel' ) )
    except ValueError as exc:
        raise SCons.Errors.StopError( str( exc ) )

    num_jobs = env.get_option( 'num_jobs' )
    try:
        resolve_parallel_job_count( parallel_request, num_jobs )
    except ValueError as exc:
        message = str( exc )
        if "do not combine --parallel=" not in message:
            raise SCons.Errors.StopError( message )
        parallel_n = parallel_request.jobs
        jobs_n = int( num_jobs )
        raise_options_error(
                "--parallel={} cannot be combined with --jobs / -j"
                .format( parallel_n ),
                [
                        (
                                "--parallel={} sets both affinity and the job "
                                "count; --jobs={} / -j sets the count alone"
                                .format( parallel_n, jobs_n ),
                                as_error,
                        ),
                        (
                                "Pass --parallel={} alone, or --parallel "
                                "--jobs={}".format( parallel_n, jobs_n ),
                                remedy_colour,
                        ),
                ],
                "Invalid option combination (--parallel={} and --jobs={} / -j)"
                .format( parallel_n, jobs_n ),
        )


def add_base_options():

    add_option = cuppa.core.options.add_option

    add_option(
            "--cuppa-mode",
            dest="cuppa-mode",
            action="store_true",
            topics=( "output", ),
            topic_order=200,
            help_spec={
                    "prose": (
                            "Marker that this SCons process was launched by "
                            "the cuppa wrapper (appended automatically). Does "
                            "not install the wrapper's stdout intercept; "
                            "prefer the cuppa entry point when secrets may "
                            "appear in build output."
                    ),
            },
    )

    cuppa.core.output_options.add_output_options( add_option )

    add_option(
            "--offline",
            dest="offline",
            action="store_true",
            topics=( "build", "develop" ),
            topic_order=200,
            help_spec={
                    "prose": (
                            "Skip the PyPI version check and remote location "
                            "updates. Useful for running builds on firewalled "
                            "machines."
                    ),
            },
    )

    add_option(
            "--info",
            dest="cuppa_info",
            action="store_true",
            topics=( "output", "build" ),
            topic_order=5,
            help_spec={
                    "prose": (
                            "Print the installed cuppa version and exit "
                            "without loading the project sconstruct or "
                            "running a build. Prefer the cuppa entry point "
                            "(works without -D). Use --list-format=json for "
                            "machine-readable output; --offline skips the "
                            "PyPI latest-version probe. Text mode also "
                            "points at cuppa help for structured topic help."
                    ),
            },
    )

    add_option(
            "--projects",
            type="string",
            nargs=1,
            action="callback",
            callback=cuppa.core.options.list_parser( "projects" ),
            topics=( "build", ),
            topic_order=110,
            help_spec={
                    "prose": "Alias for --scripts.",
            },
    )

    add_option(
            "--scripts",
            type="string",
            nargs=1,
            action="callback",
            callback=cuppa.core.options.list_parser( "projects" ),
            metavar="LIST",
            topics=( "build", ),
            topic_order=100,
            help_spec={
                    "prose": (
                            "Limit graph construction to the named, "
                            "comma-separated sconscripts. Product Import / "
                            "ImportShared may still widen the set to pull "
                            "required exporters (unless "
                            "--strict-sconscript-exports)."
                    ),
            },
    )

    add_option(
            "--strict-sconscript-exports",
            dest="strict_sconscript_exports",
            action="store_true",
            topics=( "build", ),
            topic_order=120,
            help_spec={
                    "prose": (
                            "Do not widen the sconscript set to satisfy "
                            "Export/Import (or ExportShared/ImportShared). "
                            "Imports must be satisfied by the scripts already "
                            "selected via discovery or --scripts."
                    ),
            },
    )

    add_option(
            "--thirdparty",
            type="string",
            nargs=1,
            action="store",
            dest="thirdparty",
            metavar="DIR",
            topics=( "build", ),
            topic_order=140,
            help_spec={
                    "prose": "Third-party directory used by dependency layouts.",
            },
    )

    add_option(
            "--runner",
            type="string",
            nargs=1,
            action="store",
            dest="runner",
            metavar="NAME",
            topics=( "output", "build" ),
            topic_order=150,
            help_spec={
                    "prose": (
                            "Test runner for executing tests. The default is "
                            "the process test runner."
                    ),
            },
    )

    add_option(
            "--dump",
            dest="dump",
            action="store_true",
            topics=( "output", ),
            topic_order=160,
            help_spec={
                    "prose": "Dump the default construction environment and exit.",
            },
    )

    add_option(
            "--parallel",
            dest="parallel",
            nargs="?",
            type="string",
            action="store",
            const="auto",
            default=None,
            metavar="N",
            topics=( "build", ),
            topic_order=130,
            help_spec={
                    "prose": (
                            "Enable parallel builds with Cuppa CPU affinity "
                            "(leaves cores free for the OS on larger hosts). "
                            "Bare --parallel chooses -j from the "
                            "affinity-aware CPU count. Pass --parallel=N to "
                            "keep that same affinity mask and set the job "
                            "count to N only (short form of --parallel "
                            "--jobs=N; N may oversubscribe). The =N form "
                            "refuses --jobs / -j; bare --parallel --jobs=N "
                            "keeps affinity and sets the job count. With "
                            "--terse-output, Cuppa skips the up-to-date "
                            "is_up_to_date lookahead when num_jobs > 1 so "
                            "large C++ graphs do not spuriously rebuild."
                    ),
                    # No refused_with here: only --parallel=N conflicts with
                    # --jobs; listing --jobs would mis-state bare --parallel.
                    "related": (
                            {
                                    "flag": "--jobs",
                                    "blurb": (
                                            "SCons-native job count without "
                                            "Cuppa affinity (use with bare "
                                            "--parallel, not --parallel=N)."
                                    ),
                            },
                    ),
                    "examples": ( "--parallel", "--parallel=4" ),
            },
    )

    verbosity_choices = ( "trace", "debug", "exception", "info", "warn", "error" )

    add_option(
            "--verbosity",
            dest="verbosity",
            choices=verbosity_choices,
            nargs=1,
            action="store",
            topics=( "output", ),
            topic_order=170,
            help_spec={
                    "overview": (
                            "Cuppa logger threshold. Overrides the level -Q "
                            "or -s would set and disables the quiet heartbeat."
                    ),
                    "choice_help": (
                            (
                                    "trace",
                                    None,
                                    "Most detailed Cuppa logger output.",
                            ),
                            (
                                    "debug",
                                    None,
                                    "Debug diagnostics for selection and "
                                    "configuration.",
                            ),
                            (
                                    "exception",
                                    None,
                                    "Extra detail when an exception occurs "
                                    "while reading the project.",
                            ),
                            (
                                    "info",
                                    "default",
                                    "Normal Cuppa status messages.",
                            ),
                            (
                                    "warn",
                                    None,
                                    "Warnings and above.",
                            ),
                            (
                                    "error",
                                    None,
                                    "Errors only.",
                            ),
                    ),
            },
    )

    add_option(
            "--enable-thirdparty-logging",
            dest="enable-thirdparty-logging",
            action="store_true",
            topics=( "output", ),
            topic_order=180,
            help_spec={
                    "prose": (
                            "Enable log messages from third-party modules "
                            "Cuppa uses (for example pip)."
                    ),
            },
    )

    add_option(
            "--propagate-env",
            dest="propagate-env",
            action="store_true",
            topics=( "output", ),
            topic_order=190,
            help_spec={
                    "prose": (
                            "Propagate the current environment including PATH "
                            "to all sub-processes when building."
                    ),
            },
    )

    add_option(
            "--propagate-path",
            dest="propagate-path",
            action="store_true",
            topics=( "output", ),
            topic_order=191,
            help_spec={
                    "prose": (
                            "Propagate the current environment PATH (only) to "
                            "all sub-processes when building."
                    ),
            },
    )

    add_option(
            "--merge-path",
            dest="merge-path",
            action="store_true",
            topics=( "output", ),
            topic_order=192,
            help_spec={
                    "prose": (
                            "Merge the current environment PATH (only) into "
                            "all sub-processes when building."
                    ),
            },
    )

    add_option(
            "--inherit-process-env",
            dest="inherit-process-env",
            action="store_true",
            topics=( "output", ),
            topic_order=193,
            help_spec={
                    "prose": (
                            "When running tests or env.Run shell commands, "
                            "merge the current process environment into each "
                            "child at spawn time (env['ENV'] wins on "
                            "clashes). Prefer export_for_subprocess or "
                            "returning a dict from Run callables."
                    ),
            },
    )

    add_option(
            "--use-shell",
            dest="use-shell",
            action="store_true",
            topics=( "output", ),
            topic_order=194,
            help_spec={
                    "prose": (
                            "Run all subprocess calls with shell=True."
                    ),
            },
    )

#    add_option( '--b2',     dest='b2', action='store_true',
#                            help='Execute boost.build by calling b2 or bjam' )

#    add_option( '--b2-path', type='string', nargs=1, action='store',
#                            dest='b2_path',
#                            help='Specify a path to bjam or b2' )

    decider_choices = (
            "timestamp-newer",
            "timestamp-match",
            "MD5",
            "MD5-timestamp",
    )

    add_option(
            "--decider",
            dest="decider",
            choices=decider_choices,
            nargs=1,
            action="store",
            topics=( "output", "build" ),
            topic_order=195,
            help_spec={
                    "overview": (
                            "SCons decider for whether a dependency has "
                            "changed. See the SCons manual for details."
                    ),
                    "choice_help": (
                            (
                                    "timestamp-newer",
                                    None,
                                    "Rebuild when a source timestamp is "
                                    "newer than the target.",
                            ),
                            (
                                    "timestamp-match",
                                    None,
                                    "Rebuild when source and target "
                                    "timestamps differ.",
                            ),
                            (
                                    "MD5",
                                    None,
                                    "Content checksum on every decide.",
                            ),
                            (
                                    "MD5-timestamp",
                                    "default",
                                    "Checksum when the timestamp differs "
                                    "(usual Cuppa choice).",
                            ),
                    ),
            },
    )

    cuppa.core.storage_options.add_storage_options( add_option )

    cuppa.core.storage_actions.add_storage_action_options( add_option )

    cuppa.core.location_options.add_location_options( add_option )

    from cuppa.core.deep_clean import add_deep_clean_option
    add_deep_clean_option( add_option )
