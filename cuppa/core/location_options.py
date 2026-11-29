#          Copyright Jamie Allsop 2018-2026
# Distributed under the Boost Software License, Version 1.0.
#    (See accompanying file LICENSE_1_0.txt or copy at
#          http://www.boost.org/LICENSE_1_0.txt)

#-------------------------------------------------------------------------------
#   Location Options
#-------------------------------------------------------------------------------

# Working-copy mutators that contact remotes / rewrite develop trees. Shared by
# help_spec refusals and process_location_options() combination checks.
_DEVELOP_WORKING_COPY_MUTATORS = (
        "--clone-develop",
        "--checkout-develop-branch",
        "--reset-develop-branch",
        "--update-develop",
)
_DEVELOP_MUTATOR_REFUSED = ( "--offline", "--skip-location-update" )

_LIST_FORMAT_RELATED = (
        {
                "flag": "--list-format",
                "choices": ( "text", "verbose", "json" ),
                "blurb": (
                        "Output format for this listing (and other "
                        "--list-* reports)."
                ),
        },
)


def add_location_options( add_option ):

    add_option(
            "--develop",
            dest="develop",
            action="store_true",
            topics=( "develop", "build" ),
            topic_order=10,
            help_spec={
                    "prose": (
                            "Prefer each dependency's configured local develop "
                            "path for this build."
                    ),
                    "examples": ( "--develop --offline", ),
            },
    )

    add_option(
            "--stage-develop",
            dest="stage-develop",
            action="store_true",
            topics=( "develop", ),
            topic_order=20,
            help_spec={
                    "requires": ( "--develop", ),
                    "prose": (
                            "Nest-build develop trees that have an sconstruct: "
                            "publisher-shaped package develop= paths (stage under "
                            "final/<package>/<version>/, no upload) and location "
                            "develop= Cuppa projects (normal project build). Also "
                            "nests -c/--clean into those trees. Without this flag, "
                            "package --develop only discovers an existing stage; "
                            "location --develop only swaps the path for the tip."
                    ),
                    "examples": ( "--develop --stage-develop", ),
            },
    )

    add_option(
            "--stage-develop-plan",
            dest="stage-develop-plan",
            action="store_true",
            topics=( "develop", ),
            topic_order=30,
            help_spec={
                    "requires": ( "--develop", ),
                    "prose": (
                            "Report the leaf-first order of location develop trees "
                            "that --stage-develop would nest-build, then exit "
                            "without building or cleaning. Does not require "
                            "--stage-develop."
                    ),
                    "examples": ( "--develop --stage-develop-plan", ),
            },
    )

    add_option(
            "--skip-location-update",
            dest="skip-location-update",
            action="store_true",
            topics=( "develop", ),
            topic_order=40,
            help_spec={
                    "prose": (
                            "Do not fetch, clone, or update location dependency "
                            "working copies this run; use on-disk trees as-is "
                            "(missing trees still fail). Does not block GitLab "
                            "package downloads or other network. Distinct from "
                            "--offline (no remote work)."
                    ),
                    "refused_with": _DEVELOP_WORKING_COPY_MUTATORS,
            },
    )

    add_option(
            "--location-default-branch",
            dest="location_default_branch",
            nargs=1,
            action="store",
            metavar="NAME",
            default="master",
            topics=( "develop", ),
            topic_order=50,
            help_spec={
                    "prose": (
                            "Tell cuppa what the name of the default branch is so "
                            "it can be used correctly choose between default "
                            "available branches and other branches when operating "
                            "in offline mode."
                    ),
                    "current": "master",
            },
    )

    add_option(
            "--location-base-branch",
            dest="location_base_branch",
            nargs=1,
            action="store",
            type="string",
            metavar="NAME",
            default=None,
            topics=( "develop", ),
            topic_order=60,
            help_spec={
                    "prose": (
                            "Develop home branch: where --checkout-develop-branch "
                            "creates a missing feature branch from, and where bare "
                            "--reset-develop-branch returns. Use this for a "
                            "long-running integration line that is not the "
                            "published default."
                    ),
                    "derived_default": (
                            "If not specified then --location-default-branch is used."
                    ),
            },
    )

    add_option(
            "--location-match-current-branch",
            dest="location_match_current_branch",
            action="store_true",
            topics=( "develop", ),
            topic_order=70,
            help_spec={
                    "prose": (
                            "If the current source is checked out on a particular "
                            "branch then any locations marked as \"relative\", that "
                            "is, they are specified as a location path but with an "
                            "\"@\" symbol at the end of the path, then attempt to "
                            "check those locations out on the same branch, if it "
                            "exists or the default branch otherwise."
                    ),
            },
    )

    add_option(
            "--location-explicit-default-branch",
            dest="location_explicit_default_branch",
            action="store_true",
            topics=( "develop", ),
            topic_order=80,
            help_spec={
                    "prose": (
                            "When a remote repository is specified and no "
                            "branching or tag information is specified then the "
                            "default branch will be cloned from the remote. This "
                            "information is not made explicit in the local "
                            "location folder by default. Setting this option "
                            "forces the default branch to be determined and used "
                            "explicitly where possible."
                    ),
            },
    )

    add_option(
            "--location-match-branch",
            dest="location_match_branch",
            nargs="?",
            action="store",
            metavar="NAME",
            topics=( "develop", ),
            topic_order=90,
            help_spec={
                    "prose": (
                            "For any locations that are marked as \"relative\", "
                            "that is, they are specified as a location path but "
                            "with an \"@\" symbol at the end of the path, then "
                            "attempt to check those locations out on the same "
                            "branch as specified, if it exists or the default "
                            "branch otherwise."
                    ),
            },
    )

    add_option(
            "--location-match-tag",
            dest="location_match_tag",
            nargs="?",
            action="store",
            metavar="NAME",
            topics=( "develop", ),
            topic_order=100,
            help_spec={
                    "prose": (
                            "For any locations that are marked as \"relative\", "
                            "that is, they are specified as a location path but "
                            "with an \"@\" symbol at the end of the path, then "
                            "attempt to check those locations out on the same "
                            "tag as specified, if it exists or the default "
                            "branch otherwise."
                    ),
            },
    )

    add_option(
            "--list-develop",
            dest="list_develop",
            action="store_true",
            topics=( "develop", ),
            topic_order=110,
            help_spec={
                    "prose": (
                            "Report the state of the local working copies that "
                            "--develop builds against, and exit. Shows branch, "
                            "upstream lag as of your last fetch, and uncommitted "
                            "or unpushed work. No remote is contacted. Does not "
                            "require --develop."
                    ),
                    "examples": ( "--list-develop", ),
                    "related": _LIST_FORMAT_RELATED,
            },
    )

    add_option(
            "--clone-develop",
            dest="clone_develop",
            action="store_true",
            topics=( "develop", ),
            topic_order=120,
            help_spec={
                    "prose": (
                            "Clone each configured develop path that is missing "
                            "or empty from the dependency's unexpanded git URL, "
                            "check out a branch that --list-develop will call ok, "
                            "and exit. Recurses submodules. Refuses non-empty "
                            "destinations and tag/revision pins."
                    ),
                    "examples": ( "--clone-develop", ),
                    "refused_with": _DEVELOP_MUTATOR_REFUSED,
            },
    )

    add_option(
            "--checkout-develop-branch",
            dest="checkout_develop_branch",
            action="store",
            metavar="NAME",
            topics=( "develop", ),
            topic_order=130,
            help_spec={
                    "prose": (
                            "Switch every develop git working copy to branch NAME "
                            "(create it if needed). Use NAME=current for the "
                            "consumer project's current branch. Clean copies left "
                            "on a stale feature branch move via the develop base "
                            "branch + pull first. Dirty or unpushed copies are "
                            "left alone and reported."
                    ),
                    "examples": ( "--checkout-develop-branch=current", ),
                    "refused_with": _DEVELOP_MUTATOR_REFUSED,
            },
    )

    add_option(
            "--reset-develop-branch",
            dest="reset_develop_branch",
            nargs="?",
            action="store",
            type="string",
            const="__BASE__",
            default=None,
            metavar="NAME",
            topics=( "develop", ),
            topic_order=140,
            help_spec={
                    "prose": (
                            "Return each develop git working copy to a branch, "
                            "then fetch and fast-forward where safe (same gates "
                            "as --update-develop). Bare flag or NAME=base uses "
                            "--location-base-branch (else the published default). "
                            "NAME=current uses the consumer project's branch; "
                            "NAME=default uses --location-default-branch; any "
                            "other NAME is taken literally. Does not delete "
                            "leftover feature branches."
                    ),
                    "examples": (
                            "--reset-develop-branch",
                            "--reset-develop-branch=default",
                    ),
                    "refused_with": _DEVELOP_MUTATOR_REFUSED,
            },
    )

    add_option(
            "--update-develop",
            dest="update_develop",
            action="store_true",
            topics=( "develop", ),
            topic_order=150,
            help_spec={
                    "prose": (
                            "Fetch each local working copy used by --develop and "
                            "fast-forward the ones that are clean and behind "
                            "their upstream, then exit. Reports an ACTION table "
                            "(updated / no change / left alone). Copies that are "
                            "modified, ahead, diverged, detached, or blocked by "
                            "untracked overwrite are left alone. Nothing is "
                            "stashed, reset, or switched. -n still checks remotes "
                            "when online."
                    ),
                    "examples": ( "--update-develop", ),
                    "refused_with": _DEVELOP_MUTATOR_REFUSED,
            },
    )


def process_location_options( cuppa_env ):

    cuppa_env['develop']                          = cuppa_env.get_option( 'develop' )
    cuppa_env['skip_location_update']             = bool(
            cuppa_env.get_option( 'skip-location-update' )
    )
    cuppa_env['stage_develop']                    = cuppa_env.get_option( 'stage-develop' )
    cuppa_env['stage_develop_plan']               = cuppa_env.get_option( 'stage-develop-plan' )
    if cuppa_env['stage_develop'] and not cuppa_env['develop']:
        from cuppa.colourise import as_error
        from cuppa.utility.console_errors import raise_options_error, remedy_colour
        raise_options_error(
                "--stage-develop requires --develop",
                [
                        (
                                "--stage-develop nest-builds package and "
                                "location develop trees that have an "
                                "sconstruct; that only applies with --develop",
                                as_error,
                        ),
                        (
                                "Pass --develop --stage-develop",
                                remedy_colour,
                        ),
                ],
                "Invalid option combination (--stage-develop without --develop)",
        )
    if cuppa_env['stage_develop_plan'] and not cuppa_env['develop']:
        from cuppa.colourise import as_error
        from cuppa.utility.console_errors import raise_options_error, remedy_colour
        raise_options_error(
                "--stage-develop-plan requires --develop",
                [
                        (
                                "--stage-develop-plan reports the location "
                                "develop stage order without building; that "
                                "only applies with --develop",
                                as_error,
                        ),
                        (
                                "Pass --develop --stage-develop-plan",
                                remedy_colour,
                        ),
                ],
                "Invalid option combination (--stage-develop-plan without "
                "--develop)",
        )
    cuppa_env['list_develop']                     = cuppa_env.get_option( 'list_develop' )
    cuppa_env['clone_develop']                    = cuppa_env.get_option( 'clone_develop' )
    cuppa_env['checkout_develop_branch']          = cuppa_env.get_option( 'checkout_develop_branch' )
    cuppa_env['reset_develop_branch']             = cuppa_env.get_option( 'reset_develop_branch' )
    cuppa_env['update_develop']                   = cuppa_env.get_option( 'update_develop' )

    if cuppa_env['skip_location_update']:
        conflict = None
        if cuppa_env['update_develop']:
            conflict = "--update-develop"
        elif cuppa_env['clone_develop']:
            conflict = "--clone-develop"
        elif cuppa_env['checkout_develop_branch']:
            conflict = "--checkout-develop-branch"
        elif cuppa_env['reset_develop_branch']:
            conflict = "--reset-develop-branch"
        if conflict:
            from cuppa.colourise import as_error
            from cuppa.utility.console_errors import raise_options_error, remedy_colour
            raise_options_error(
                    "--skip-location-update cannot be combined with {}".format(
                            conflict,
                    ),
                    [
                            (
                                    "--skip-location-update freezes location "
                                    "working copies this run; {} updates or "
                                    "replaces them".format( conflict ),
                                    as_error,
                            ),
                            (
                                    "Drop --skip-location-update, or drop {}"
                                    .format( conflict ),
                                    remedy_colour,
                            ),
                    ],
                    "Invalid option combination (--skip-location-update and {})"
                    .format( conflict ),
            )
    cuppa_env['location_default_branch']          = cuppa_env.get_option( 'location_default_branch' )
    cuppa_env['location_base_branch']             = cuppa_env.get_option( 'location_base_branch' )
    cuppa_env['location_match_current_branch']    = cuppa_env.get_option( 'location_match_current_branch' )
    cuppa_env['location_explicit_default_branch'] = cuppa_env.get_option( 'location_explicit_default_branch' )
    cuppa_env['location_match_branch']            = cuppa_env.get_option( 'location_match_branch' )
    cuppa_env['location_match_tag']               = cuppa_env.get_option( 'location_match_tag' )
