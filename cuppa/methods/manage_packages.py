
#          Copyright Jamie Allsop 2024-2026
# Distributed under the Boost Software License, Version 1.0.
#    (See accompanying file LICENSE_1_0.txt or copy at
#          http://www.boost.org/LICENSE_1_0.txt)

#-------------------------------------------------------------------------------
#   ManagePackagesMethods
#-------------------------------------------------------------------------------

# cuppa imports
import cuppa.progress

from cuppa.package_managers.package_amend import (
        OPTION_NAME as AMEND_PACKAGE_MANIFEST_OPTION,
        CASCADE_OPTION_NAME as AMEND_CASCADE_MANIFESTS_OPTION,
        amend_package_manifest_enabled,
)


def publish_package_sources( publisher, built_package, env=None ):
    """Sources that must invalidate ``--publish-package`` after a retar / restage.

    The ``.packaged`` stamp is often an empty ``Touch`` file. With SCons
    ``MD5-timestamp``, retouching it does not change content, so publish would
    skip even when ``package_archive()`` was rewritten. Depend on the archive
    (or other payload) as well when the publisher exposes one.
    """
    from SCons.Script import Flatten

    sources = list( Flatten( [ built_package ] ) )
    archive = publisher_package_archive_node( publisher, env )
    if archive is not None:
        sources.append( archive )
    return sources


def publisher_package_archive_node( publisher, env=None ):
    """Return the publisher archive File/path, or ``None`` when unset."""
    archive_fn = getattr( publisher, "package_archive", None )
    if not callable( archive_fn ):
        return None
    archive = archive_fn()
    if archive is None:
        return None
    if env is not None:
        file_fn = getattr( env, "File", None )
        if callable( file_fn ):
            return file_fn( archive )
    return archive


def declare_package_archive_side_effect( env, built_package, publisher ):
    """Tell SCons the archive is produced with the ``.packaged`` stamp.

    ``build_package`` / ``amend_package`` write the ``.tar.gz`` / ``.zip`` as a
    side effect. Listing that archive as a ``.published`` source (for MD5
    invalidation) without ``SideEffect`` lets ``-j`` demand the file before
    packaging finishes — ``Source not found``.
    """
    archive = publisher_package_archive_node( publisher, env )
    if archive is None:
        return
    side_effect = getattr( env, "SideEffect", None )
    if not callable( side_effect ):
        return
    side_effect( archive, built_package )


class PublishPackageMethod(object):

    @classmethod
    def check_options( cls, env ):
        """Refuse incompatible package publish / cascade flags before SConscript.

        Owns the flags introduced in :meth:`add_options` (stage/publish and the
        cascade companion matrix). Construct discovers this via
        ``registration.check_options``; ``__call__`` also invokes it so unit
        tests and any late entry still refuse. Cascade details live in
        ``package_cascade.check_cascade_options``.
        """
        publish = bool( env.get_option( 'publish-package' ) )
        stage = bool( env.get_option( 'stage-package' ) )
        if stage and publish:
            from cuppa.colourise import as_error
            from cuppa.utility.console_errors import (
                    raise_options_error,
                    remedy_colour,
            )
            raise_options_error(
                    "--stage-package and --publish-package cannot be combined",
                    [
                            (
                                    "--stage-package builds the package archive "
                                    "without uploading; --publish-package uploads "
                                    "it to the registry",
                                    as_error,
                            ),
                            (
                                    "Choose one: --stage-package for a local "
                                    "archive, or --publish-package to upload",
                                    remedy_colour,
                            ),
                    ],
                    "Invalid option combination "
                    "(--stage-package and --publish-package)",
            )

        from cuppa.package_managers import package_cascade
        package_cascade.check_cascade_options( env )


    def __call__( self, env, source, publisher=None ):

        self.check_options( env )

        package = env.File( publisher.package() )
        if amend_package_manifest_enabled( env ):
            amend_fn = getattr( publisher, 'amend_package', None )
            if not callable( amend_fn ):
                import SCons.Errors
                raise SCons.Errors.StopError(
                        "--{} requires a publisher that implements "
                        "amend_package (GitLab). Conan publishers do not "
                        "support metadata-only amend."
                        .format( AMEND_PACKAGE_MANIFEST_OPTION )
                )
            # Do not depend on library / CMake install sources — metadata only.
            built_package = env.Command( package, [], amend_fn )
            # Empty sources would leave an existing .packaged stamp "up to date"
            # and skip amend entirely (cascade soak: nests finish in ~2s with
            # no retar). Always rebuild when amend is requested.
            always = getattr( env, 'AlwaysBuild', None )
            if callable( always ):
                always( built_package )
        else:
            built_package = env.Command(
                    package,
                    [ source, publisher.sources() ],
                    publisher.build_package,
            )
        cuppa.progress.label_terse_action( built_package, "package" )
        declare_package_archive_side_effect( env, built_package, publisher )
        target = built_package

        if env['clean']:
            env.Clean( built_package, publisher.clean_targets() )

        publish = env.get_option( 'publish-package' ) and True or False

        if publish:
            package_published = env.File( publisher.package_published() )
            published_package = env.Command(
                    package_published,
                    publish_package_sources( publisher, built_package, env=env ),
                    publisher.publish_package,
            )
            cuppa.progress.label_terse_action( published_package, "publish" )
            target = published_package
            if env.get_option( 'force' ):
                always = getattr( env, 'AlwaysBuild', None )
                if callable( always ):
                    always( built_package )
                    always( published_package )

        cuppa.progress.NotifyProgress.add( env, target )
        return target


    @classmethod
    def add_to_env( cls, cuppa_env ):
        cuppa_env.add_method( "PublishPackage", cls() )


    @classmethod
    def add_options( cls, add_option ):
        add_option(
                "--publish-package",
                dest="publish-package",
                action="store_true",
                topics=( "packages", ),
                topic_order=10,
                help_spec={
                        "prose": (
                                "Publish a package declared through "
                                "env.PublishPackage(...). With --cascade, "
                                "nested publisher sessions refuse "
                                "-n/--no-exec."
                        ),
                        "refused_with": ( "--stage-package", ),
                },
        )
        add_option(
                "--stage-package",
                dest="stage-package",
                action="store_true",
                topics=( "packages", ),
                topic_order=20,
                help_spec={
                        "prose": (
                                "Build and stage this package's archive under "
                                "final/ without uploading. Used by nested "
                                "--stage-develop sessions."
                        ),
                        "refused_with": ( "--publish-package", ),
                },
        )
        add_option(
                "--amend-package-manifest",
                dest=AMEND_PACKAGE_MANIFEST_OPTION,
                action="store_true",
                topics=( "packages", ),
                topic_order=30,
                help_spec={
                        "prose": (
                                "Rewrite cuppa-publish.json from the publisher "
                                "kwargs, retar the package archive, and skip "
                                "DownloadExtract / CMake (and RemoveEmptyDirs). "
                                "Prefer an existing final/<package>/<version>/ "
                                "stage; otherwise extract a local archive or "
                                "download it from the registry first. Removes "
                                "any legacy cuppa-dependency.json twin. Pair "
                                "with --publish-package to upload. Tip-only — "
                                "does not enable cascade DAG amend (use "
                                "--amend-cascade-manifests). Does not restage "
                                "binaries from source_include_dir / "
                                "source_lib_dir."
                        ),
                        "related": (
                                {
                                        "flag": "--publish-package",
                                        "blurb": "Upload after amending.",
                                },
                                {
                                        "flag": "--amend-cascade-manifests",
                                        "blurb": (
                                                "Cascade DAG amend across "
                                                "publisher nests."
                                        ),
                                },
                        ),
                },
        )
        add_option(
                "--amend-cascade-manifests",
                dest=AMEND_CASCADE_MANIFESTS_OPTION,
                action="store_true",
                topics=( "cascade", ),
                topic_order=40,
                help_spec={
                        "requires": ( "--cascade", ),
                        "prose": (
                                "With --cascade and a nest companion, rewrite "
                                "traveling metadata in each publisher nest "
                                "without a full rebuild: nests receive "
                                "--amend-package-manifest (build-deps nests "
                                "also get --stage-package, no upload; publish "
                                "companions amend and upload). Tip-only "
                                "--amend-package-manifest stays "
                                "single-publisher and does not imply this."
                        ),
                },
        )
        add_option(
                "--cascade",
                dest="cascade",
                action="store_true",
                topics=( "cascade", ),
                topic_order=10,
                help_spec={
                        "prose": (
                                "Enable package-dependency cascade (resolve "
                                "publisher trees / nest sessions). Pair with a "
                                "companion: --publish-package (nested publish + "
                                "tip upload), --publish-cascade-dependencies "
                                "(nested publish, tip build only), "
                                "--build-cascade-dependencies (nested build, "
                                "no registry upload, tip build only), "
                                "--consume-cascade-dependencies (bind existing "
                                "forest stages, no nest), --cascade-plan, "
                                "--collect-cascade, or --update-publishers. "
                                "Optional --amend-cascade-manifests makes nests "
                                "metadata-amend instead of full-building. Nest "
                                "companions refuse -n/--no-exec; "
                                "--cascade-plan, --collect-cascade, "
                                "--consume-cascade-dependencies, and "
                                "--update-publishers (without a nest action) "
                                "allow it. Nested publishes that are already "
                                "current in the registry are skipped unless "
                                "--force is set."
                        ),
                },
        )
        add_option(
                "--build-and-publish-dependencies",
                dest="cascade",
                action="store_true",
                topics=( "cascade", ),
                topic_order=11,
                help_spec={
                        "prose": "Deprecated alias for --cascade.",
                },
        )
        add_option(
                "--force",
                dest="force",
                action="store_true",
                topics=( "cascade", ),
                topic_order=50,
                help_spec={
                        "prose": (
                                "With --cascade, rebuild and upload every "
                                "resolved dependency even when the tip's "
                                "consume archive already matches the registry. "
                                "Also forces nested PublishPackage targets to "
                                "rebuild."
                        ),
                        "requires": ( "--cascade", ),
                },
        )
        add_option(
                "--publish-cascade-dependencies",
                dest="publish-cascade-dependencies",
                action="store_true",
                topics=( "cascade", ),
                topic_order=60,
                help_spec={
                        "requires": ( "--cascade", ),
                        "prose": (
                                "Build and --publish-package each resolved "
                                "GitLab package dependency (leaf-first), "
                                "refresh tip consume caches, then continue "
                                "with the tip build only — do not upload the "
                                "tip. Works for consume-only tips and "
                                "publisher tips."
                        ),
                        "refused_with": (
                                "--publish-package",
                                "--build-cascade-dependencies",
                                "--consume-cascade-dependencies",
                                "-n",
                                "--no-exec",
                        ),
                },
        )
        add_option(
                "--build-cascade-dependencies",
                dest="build-cascade-dependencies",
                action="store_true",
                topics=( "cascade", ),
                topic_order=70,
                help_spec={
                        "requires": ( "--cascade", ),
                        "prose": (
                                "Build each resolved GitLab package dependency "
                                "(leaf-first) without registry upload, then "
                                "continue with the tip build only. Nested "
                                "sessions do not pass --publish-package. Works "
                                "for consume-only tips and publisher tips."
                        ),
                        "refused_with": (
                                "--publish-package",
                                "--publish-cascade-dependencies",
                                "--consume-cascade-dependencies",
                                "-n",
                                "--no-exec",
                        ),
                },
        )
        add_option(
                "--consume-cascade-dependencies",
                dest="consume-cascade-dependencies",
                action="store_true",
                topics=( "cascade", ),
                topic_order=80,
                help_spec={
                        "requires": ( "--cascade", ),
                        "prose": (
                                "Bind each tip GitLab dependency to an "
                                "existing publisher-root "
                                "final/<package>/<version>/ stage (same "
                                "toolchain rules as "
                                "--build-cascade-dependencies) and continue "
                                "with the tip build only. Does not nest and "
                                "does not fall back to a registry extract. A "
                                "missing or wrong-toolchain stage is an error "
                                "— run --build-cascade-dependencies (or "
                                "--amend-cascade-manifests) first. --develop "
                                "still wins."
                        ),
                        "refused_with": (
                                "--publish-package",
                                "--publish-cascade-dependencies",
                                "--build-cascade-dependencies",
                                "--amend-cascade-manifests",
                        ),
                },
        )
        add_option(
                "--cascade-plan",
                dest="cascade-plan",
                action="store_true",
                topics=( "cascade", ),
                topic_order=90,
                help_spec={
                        "requires": ( "--cascade", ),
                        "prose": (
                                "Report the resolved cascade publish order and "
                                "each dependency's publisher tree, then stop "
                                "without cloning, building, publishing, or "
                                "uploading anything. --publish-package is not "
                                "needed because nothing is published."
                        ),
                },
        )
        add_option(
                "--collect-cascade",
                dest="collect-cascade",
                action="store_true",
                topics=( "cascade", ),
                topic_order=100,
                help_spec={
                        "requires": ( "--cascade", ),
                        "prose": (
                                "Resolve the cascade graph and clone missing "
                                "publisher trees (with --clone-publishers) into "
                                "the publishers forest, reusing trees that "
                                "already exist, then stop without building or "
                                "publishing. --publish-package is not needed. "
                                "Not the same as --publish-package -n."
                        ),
                },
        )
        add_option(
                "--update-publishers",
                dest="update-publishers",
                action="store_true",
                topics=( "cascade", ),
                topic_order=110,
                help_spec={
                        "requires": ( "--cascade", ),
                        "prose": (
                                "Fetch and fast-forward publisher working "
                                "trees the cascade would use (same "
                                "clean/behind gates as --update-develop). "
                                "Skips --develop trees. Alone or with "
                                "--collect-cascade it stops before "
                                "build/upload; with --publish-package or "
                                "--publish-cascade-dependencies it updates "
                                "then runs the nested publish. Live update "
                                "refuses --offline; -n still checks remotes "
                                "when online. Reports an ACTION table "
                                "(updated / no change / left alone; dry-run: "
                                "would update / leave alone)."
                        ),
                        "refused_with": ( "--cascade-plan", "--offline", ),
                },
        )
        add_option(
                "--publisher-root",
                dest="publisher-root",
                type="string",
                nargs=1,
                metavar="PATH",
                topics=( "cascade", ),
                topic_order=120,
                help_spec={
                        "prose": (
                                "Root directory of a publisher forest used to "
                                "resolve package dependencies when "
                                "package_source is omitted or is a git URL. "
                                "With --clone-publishers this is also where a "
                                "missing tree is cloned to."
                        ),
                        "derived_default": (
                                "If not specified then "
                                "<storage-root>/publishers is used"
                        ),
                },
        )
        add_option(
                "--publish-modified",
                dest="publish-modified",
                action="store_true",
                topics=( "cascade", ),
                topic_order=130,
                help_spec={
                        "prose": (
                                "Allow a cascade publish from a publisher tree "
                                "that holds work only this machine has "
                                "(uncommitted changes, unpushed commits, or a "
                                "branch with no upstream) — whether that tree "
                                "is a --develop copy, a --publisher-root "
                                "forest entry, or a --clone-publishers clone. "
                                "Cascade refuses by default, because the "
                                "registry version could not be rebuilt from "
                                "history."
                        ),
                },
        )
        add_option(
                "--clone-publishers",
                dest="clone-publishers",
                action="store_true",
                topics=( "cascade", ),
                topic_order=140,
                help_spec={
                        "prose": (
                                "Let cascade clone a publisher tree it cannot "
                                "find locally from its package_source URL, "
                                "which may be pinned as url@branch, url@tag, "
                                "or url@revision. Cascade then runs a build in "
                                "that tree (unless --collect-cascade or "
                                "--cascade-plan), so this is opt-in; "
                                "--cascade-plan reports every URL and "
                                "destination first, and --collect-cascade "
                                "performs the clones without building. Clones "
                                "land under --publisher-root when set, "
                                "otherwise in <storage-root>/publishers. "
                                "Existing trees are reused as they stand and "
                                "never switched or overwritten."
                        ),
                        "refused_with": ( "--offline", ),
                },
        )
        add_option(
                "--cascade-variants",
                dest="cascade-variants",
                action="store_true",
                topics=( "cascade", ),
                topic_order=150,
                help_spec={
                        "requires": ( "--cascade", ),
                        "prose": (
                                "Nested package publish/build/stage sessions "
                                "forward the tip's build variants (--rel, "
                                "--dbg, --cov) instead of defaulting nest "
                                "sessions to --rel. Tip --dbg already consumes "
                                "rel package extracts; this flag is only "
                                "needed when nest package stems should match "
                                "the tip variants. Location --stage-develop "
                                "project nests always keep tip variants."
                        ),
                },
        )




class InstallPackageMethod(object):

    def __call__( self, env, package_installer=None ):

        package_include_dir = env.Dir( package_installer.include_dir() )

        extracted_package = env.Command( package_include_dir, [], package_installer )
        cuppa.progress.label_terse_action( extracted_package, "install" )

        env.Clean( extracted_package, package_installer.package_dir() )
        env.Clean( extracted_package, package_installer.download_target() )

        env.AppendUnique( SYSINCPATH = package_include_dir )

        cuppa.progress.NotifyProgress.add( env, extracted_package )
        return extracted_package


    @classmethod
    def add_to_env( cls, cuppa_env ):
        cuppa_env.add_method( "InstallPackage", cls() )



# Example for boost

# from cuppa.dependencies.boost.library_dependencies import add_dependent_libraries
#
# boost_libraries = add_dependent_libraries( 1.86, "static", [
#     'log_setup',
#     'log',
#     'system',
#     'program_options',
#     'unit_test_framework',
# ] )
#
# from cuppa.package_managers.gitlab import GitlabPackageInstaller
#
# installer = GitlabPackageInstaller(
#         env,
#         registry = 'https://your.domain/api/v4/projects/group%2Fregistry',
#         package  = 'boost',
#         version  = "1.86",
#         variant  = "rel"
# )
#
# extracted_package = env.InstallPackage( installer )
#
# env.AppendUnique( STATICLIBS = installer.static_libs( env, "boost_", boost_libraries ) )
