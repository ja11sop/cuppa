#          Copyright Jamie Allsop 2026-2026
# Distributed under the Boost Software License, Version 1.0.
#    (See accompanying file LICENSE_1_0.txt or copy at
#          http://www.boost.org/LICENSE_1_0.txt)

"""Curated SCons built-in flags for structured ``--help-topic=`` / ``cuppa help``.

SCons owns these options; Cuppa does not ``AddOption`` them. This module
registers catalog-only help (``register_help_option``) so they appear under
topic ``scons`` and can multi-home into Cuppa topics (``build``, ``output``).
Prose follows Antora ``cli/building.adoc`` / ``cli/output-and-environment.adoc``.
"""

from cuppa.core.options import register_help_option


def register_scons_help_options():
    """Idempotent catalog registration for curated SCons flags."""
    register_help_option(
            "-D",
            dest="scons_D",
            topics=( "scons", ),
            topic_order=10,
            help_spec={
                    "prose": (
                            "Search upward for SConstruct; build all top-level "
                            "default targets. The normal Cuppa invocation from "
                            "anywhere below a project."
                    ),
            },
    )
    register_help_option(
            "-u", "--up",
            dest="scons_up",
            topics=( "scons", ),
            topic_order=20,
            help_spec={
                    "prose": (
                            "Search upward; build targets at or below the "
                            "current directory. Narrow a large project by where "
                            "you invoke the command."
                    ),
            },
    )
    register_help_option(
            "-U",
            dest="scons_U",
            topics=( "scons", ),
            topic_order=30,
            help_spec={
                    "prose": (
                            "Search upward; build default targets from the "
                            "local SConscript. Use local defaults instead of "
                            "every top-level default."
                    ),
            },
    )
    register_help_option(
            "-c", "--clean",
            dest="scons_clean",
            topics=( "scons", "build" ),
            topic_order=40,
            help_spec={
                    "prose": (
                            "Remove targets known to the selected graph "
                            "(objects, BMIs, and other targets). Unlike "
                            "--remove-builds, it does not remove a whole "
                            "selected build subtree."
                    ),
                    "related": (
                            {
                                    "flag": "--deep-clean",
                                    "blurb": (
                                            "With -c/--clean, also clean "
                                            "out-of-tree / native-tool products "
                                            "for the current selection."
                                    ),
                            },
                    ),
                    "examples": ( "--clean --deep-clean", ),
            },
    )
    register_help_option(
            "-n", "--no-exec",
            dest="scons_no_exec",
            topics=( "scons", "build" ),
            topic_order=50,
            help_spec={
                    "prose": (
                            "Print actions without executing them. Also "
                            "previews Cuppa build removal and dependency "
                            "maintenance actions."
                    ),
            },
    )
    register_help_option(
            "-j", "--jobs",
            dest="scons_jobs",
            metavar="N",
            takes_value=True,
            topics=( "scons", "build" ),
            topic_order=60,
            help_spec={
                    "prose": (
                            "Execute up to N jobs concurrently (SCons-native "
                            "job count without Cuppa affinity). Prefer "
                            "--parallel=N when you want affinity plus an "
                            "explicit job count in one flag. Bare "
                            "--parallel --jobs=N keeps affinity and sets -j."
                    ),
                    # Value-shaped refuse: only --parallel=N conflicts.
                    "refused_with": ( "--parallel=N", ),
                    "related": (
                            {
                                    "flag": "--parallel",
                                    "blurb": (
                                            "Cuppa affinity-aware parallel "
                                            "builds; --parallel=N sets the job "
                                            "count under that mask."
                                    ),
                            },
                    ),
            },
    )
    register_help_option(
            "-k", "--keep-going",
            dest="scons_keep_going",
            topics=( "scons", "build" ),
            topic_order=70,
            help_spec={
                    "prose": (
                            "Continue independent targets after a target fails. "
                            "Useful for gathering failures without treating a "
                            "failed action as successful."
                    ),
            },
    )
    register_help_option(
            "-Q",
            dest="scons_Q",
            topics=( "scons", "output" ),
            topic_order=80,
            help_spec={
                    "prose": (
                            "Suppress SCons reading/building progress and Cuppa "
                            "multi-line info logs. Keep commands, warnings, and "
                            "console reports. On a TTY, a subdued one-line "
                            "status shows the latest info so configure does not "
                            "look hung."
                    ),
            },
    )
    register_help_option(
            "-s", "--silent",
            dest="scons_silent",
            topics=( "scons", "output" ),
            topic_order=90,
            help_spec={
                    "prose": (
                            "Suppress command lines as well as SCons progress. "
                            "Use only when native commands are unnecessary; it "
                            "hides more than -Q."
                    ),
            },
    )
