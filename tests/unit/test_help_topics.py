#          Copyright Jamie Allsop 2026-2026
# Distributed under the Boost Software License, Version 1.0.
#    (See accompanying file LICENSE_1_0.txt or copy at
#          http://www.boost.org/LICENSE_1_0.txt)

"""Structured ``cuppa help`` / ``--help-topic=`` (no project tree)."""

import io
import re

import pytest

from cuppa.core import help_topics
from cuppa.output_processor import strip_ansi


pytestmark = pytest.mark.unit


@pytest.fixture( autouse=True )
def _reset_help_catalog():
    help_topics.reset_help_catalog_state()
    yield
    help_topics.reset_help_catalog_state()


def test_parse_help_subcommand_index():
    assert help_topics.parse_help_argv( [ "help" ] ) == ( "index", None )


def test_parse_help_subcommand_topic():
    assert help_topics.parse_help_argv( [ "help", "configure" ] ) == ( "topic", "configure" )


def test_parse_help_subcommand_option():
    assert help_topics.parse_help_argv( [ "help", "--offline" ] ) == ( "option", "--offline" )


def test_parse_help_topic_flag():
    assert help_topics.parse_help_argv( [ "--help-topic=output" ] ) == ( "topic", "output" )
    assert help_topics.parse_help_argv( [ "--dbg", "--help-topic", "storage" ] ) == (
            "topic", "storage",
    )


def test_parse_ignores_bare_scons_help():
    assert help_topics.parse_help_argv( [ "--help" ] ) is None
    assert help_topics.parse_help_argv( [ "-h" ] ) is None
    assert help_topics.parse_help_argv( [ "-D", "--dbg" ] ) is None


def test_format_configure_topic_includes_show_conf():
    text = strip_ansi( help_topics.format_topic_help( "configure" ) )
    assert "--show-conf" in text
    assert "--show-global-conf" in text
    assert "dest=" not in text
    assert "help:" in text.lower()


def test_format_option_help_related_twins():
    text = strip_ansi( help_topics.format_option_help( "--save-conf" ) )
    assert "--save-conf" in text
    assert "Related" in text
    assert "--save-global-conf" in text


def test_render_unknown_option_exits_2():
    out = io.StringIO()
    code = help_topics.render_help_request( "option", "--not-a-real-cuppa-flag", out=out )
    assert code == 2
    plain = out.getvalue().lower()
    assert "unknown topic or flag [" in plain
    assert "did you mean" in plain or "topic index" in plain


def test_fuzzy_resolves_unique_topic_typo():
    assert help_topics.resolve_help_token( "configur" ) == ( "topic", "configure" )
    assert help_topics.resolve_help_token( "developp" ) == ( "topic", "develop" )
    # Prefix of a unique topic wins even when many *develop* / *conf* flags hit.
    assert help_topics.resolve_help_token( "devel" ) == ( "topic", "develop" )
    assert help_topics.resolve_help_token( "conf" ) == ( "topic", "configure" )
    assert help_topics.resolve_help_token( "cascad" ) == ( "topic", "cascade" )
    out = io.StringIO()
    code = help_topics.render_help_request( "option", "configur", out=out )
    assert code == 0
    plain = strip_ansi( out.getvalue() )
    assert "configure" in plain
    assert "--show-conf" in plain or "--save-conf" in plain


def test_fuzzy_suggestions_when_ambiguous_or_unknown():
    topics, flags = help_topics._ranked_help_suggestion_groups( "dep" )
    assert "dependencies" in topics
    assert "project-dependencies" in topics
    out = io.StringIO()
    code = help_topics.render_help_request(
            "option", "--save-confffff", out=out
    )
    assert code == 2
    plain = strip_ansi( out.getvalue() )
    assert "unknown topic or flag [" in plain
    assert "Did you mean" in plain
    assert "flags" in plain
    assert "--save-conf" in plain or "--save-global-conf" in plain


def test_fuzzy_unknown_groups_topics_and_flags():
    # Ambiguous multi-topic needle keeps the grouped Did you mean chrome.
    out = io.StringIO()
    code = help_topics.render_help_request( "option", "dep", out=out )
    assert code == 2
    plain = strip_ansi( out.getvalue() )
    assert "unknown topic or flag [dep]" in plain
    assert "Did you mean" in plain
    assert "topics" in plain
    assert "flags" in plain
    assert "dependencies" in plain
    assert "project-dependencies" in plain
    mean_at = plain.index( "Did you mean" )
    topics_at = plain.index( "topics", mean_at )
    flags_at = plain.index( "flags", mean_at )
    assert mean_at < topics_at < flags_at


def test_fuzzy_flag_ranking_prefers_bare_prefix():
    _topics, flags = help_topics._ranked_help_suggestion_groups( "devel" )
    assert flags
    assert flags[0] == "--develop"


def test_pager_flags_ignored_when_parsing_help_token():
    assert help_topics.parse_help_argv( [ "help", "--pager" ] ) == (
            "index",
            None,
    )
    assert help_topics.parse_help_argv( [ "help", "output", "--pager" ] ) == (
            "topic",
            "output",
    )
    assert help_topics.parse_help_argv(
            [ "--help-topic=build", "--no-pager" ]
    ) == ( "topic", "build" )
    assert help_topics.help_pager_enabled( [] ) is False
    assert help_topics.help_pager_enabled( [ "help", "build", "--pager" ] )
    assert help_topics.help_pager_enabled(
            [ "help", "build", "--pager", "--no-pager" ]
    ) is False


def test_write_help_report_lines_skips_pager_for_capture_stream():
    out = io.StringIO()
    help_topics.write_help_report_lines(
            [ "alpha", "beta" ],
            out=out,
            argv=[ "help", "build" ],
    )
    assert out.getvalue() == "alpha\nbeta\n"


def test_topic_index_lists_bootstrap_topics():
    # Early catalog (no tip context): project node omitted.
    help_topics.reset_help_catalog_state()
    text = strip_ansi( help_topics.format_topic_index() )
    assert "build" in text
    assert "scons" in text
    assert "configure" in text
    assert "storage" in text
    assert "develop" in text
    assert "output" in text
    assert "dependencies" in text
    assert "boost" in text
    assert "packages" in text
    assert "cascade" in text
    assert "toolchains" in text
    assert "cxx-modules" in text
    assert "cxx-profiles" in text
    assert "reports" in text
    assert "core" in text
    assert "plugins" in text
    assert "all" in text
    assert "project (" not in text
    assert "cuppa help {TOPIC|FLAG}" in text
    assert "cuppa --help-topic={TOPIC|FLAG}" in text
    assert "example: cuppa help output" in text
    assert "example: cuppa help --terse-output" in text
    assert "example: cuppa --help-topic=--terse-output" in text
    assert "Bare --help / -h after -D is still SCons' flat dump." in text
    assert "short form" not in text
    assert "develop (" in text
    assert "dependencies (" in text
    assert "boost (" in text
    assert "packages (" in text
    assert "cascade (" in text
    assert "toolchains (" in text
    assert "cxx-modules (" in text
    assert "cxx-profiles (" in text
    assert "reports (" in text
    assert "core (" in text
    assert "plugins (" in text
    assert "all (" in text
    # Nested macros: all → core / plugins (project only after tip load).
    all_at = text.index( "all (" )
    core_at = text.index( "core (" )
    plugins_at = text.index( "plugins (" )
    assert all_at < core_at < plugins_at
    assert text.index( "build (" ) > core_at
    assert text.index( "boost (" ) > plugins_at

    help_topics.note_tip_help_context()
    with_project = strip_ansi( help_topics.format_topic_index() )
    assert "project (" in with_project
    assert with_project.index( "plugins (" ) < with_project.index( "project (" )
    help_topics.reset_help_catalog_state()


def test_all_topic_excludes_tip_project_flags( monkeypatch ):
    help_topics.reset_help_catalog_state()
    from cuppa.core import options as cuppa_options
    cuppa_options.reset_tip_local_options()
    monkeypatch.setattr( cuppa_options.SCons.Script, "AddOption", lambda *a, **k: None )
    help_topics.ensure_cuppa_option_catalog()
    cuppa_options.add_tip_option(
            "--acme-all-probe",
            dest="acme_all_probe",
            action="store_true",
            help="Should not appear under all.",
    )
    plain_all = strip_ansi( help_topics.format_topic_help( "all" ) )
    assert "--show-conf" in plain_all
    assert "--boost-latest" in plain_all or "--toolchains" in plain_all
    assert "--acme-all-probe" not in plain_all
    plain_project = strip_ansi( help_topics.format_topic_help( "project" ) )
    assert "--acme-all-probe" in plain_project
    assert not help_topics.help_needs_sconstruct( "topic", "all" )
    assert help_topics.parse_help_argv( [ "help", "all" ] ) == ( "topic", "all" )
    cuppa_options.reset_tip_local_options()
    help_topics.reset_help_catalog_state()


def test_core_topic_excludes_dependency_modules_and_tip( monkeypatch ):
    help_topics.reset_help_catalog_state()
    from cuppa.core import options as cuppa_options
    cuppa_options.reset_tip_local_options()
    monkeypatch.setattr( cuppa_options.SCons.Script, "AddOption", lambda *a, **k: None )
    help_topics.ensure_cuppa_option_catalog()
    cuppa_options.add_tip_option(
            "--acme-core-probe",
            dest="acme_core_probe",
            action="store_true",
            help="Should not appear under core.",
    )
    plain_core = strip_ansi( help_topics.format_topic_help( "core" ) )
    assert "--show-conf" in plain_core
    assert "--toolchains" in plain_core
    assert "--package-gitlab-os-override" in plain_core
    assert "--publish-package" in plain_core
    assert "--boost-latest" not in plain_core
    assert "--boost-home" not in plain_core
    assert "--quince-develop" not in plain_core
    assert "--acme-core-probe" not in plain_core
    plain_all = strip_ansi( help_topics.format_topic_help( "all" ) )
    assert "--boost-latest" in plain_all
    assert "--quince-develop" in plain_all
    assert not help_topics.help_needs_sconstruct( "topic", "core" )
    assert help_topics.parse_help_argv( [ "help", "core" ] ) == ( "topic", "core" )
    cuppa_options.reset_tip_local_options()
    help_topics.reset_help_catalog_state()


def test_location_dependency_auto_topic( monkeypatch ):
    help_topics.reset_help_catalog_state()
    from cuppa.core import options as cuppa_options
    monkeypatch.setattr( cuppa_options.SCons.Script, "AddOption", lambda *a, **k: None )
    help_topics.ensure_cuppa_option_catalog()
    order = help_topics.effective_topic_order()
    assert "quince" in order
    assert "quince-postgresql" in order
    assert "plugins" in order
    # Auto topics sit with boost under plugins (after core families).
    assert order.index( "packages" ) < order.index( "boost" ) < order.index( "quince" )
    assert order.index( "quince" ) < order.index( "plugins" )
    plain = strip_ansi( help_topics.format_topic_help( "quince" ) )
    assert "--quince-develop" in plain
    assert "--quince-location" in plain
    assert help_topics.parse_help_argv( [ "help", "quince" ] ) == ( "topic", "quince" )
    assert help_topics.parse_help_argv(
            [ "--help-topic=quince-postgresql" ]
    ) == ( "topic", "quince-postgresql" )
    index = strip_ansi( help_topics.format_topic_index() )
    assert "quince (" in index
    assert "Location dependency flags" in index
    help_topics.reset_help_catalog_state()


def test_plugins_topic_unions_plugin_flags( monkeypatch ):
    help_topics.reset_help_catalog_state()
    from cuppa.core import options as cuppa_options
    monkeypatch.setattr( cuppa_options.SCons.Script, "AddOption", lambda *a, **k: None )
    help_topics.ensure_cuppa_option_catalog()
    plain = strip_ansi( help_topics.format_topic_help( "plugins" ) )
    assert "--boost-latest" in plain
    assert "--quince-develop" in plain
    assert "--toolchains" not in plain
    assert "--show-conf" not in plain
    assert help_topics.parse_help_argv( [ "help", "plugins" ] ) == (
            "topic", "plugins"
    )
    assert not help_topics.help_needs_sconstruct( "topic", "plugins" )
    # Index uses flag count for plugins, same as core / all.
    flag_count = len( help_topics._primary_records_for_topic( "plugins" ) )
    index = strip_ansi( help_topics.format_topic_index() )
    assert "plugins ({})".format( flag_count ) in index
    assert flag_count > len( help_topics.plugin_topic_ids() )
    help_topics.reset_help_catalog_state()


def test_argv_wants_scons_flat_help_and_trailer():
    assert help_topics.argv_wants_scons_flat_help( [ "-h" ] )
    assert help_topics.argv_wants_scons_flat_help( [ "-D", "--help" ] )
    assert not help_topics.argv_wants_scons_flat_help( [ "--help-topic=" ] )
    assert not help_topics.argv_wants_scons_flat_help( [ "--help-topic=output" ] )
    assert not help_topics.argv_wants_scons_flat_help( [ "help" ] )
    plain = strip_ansi( help_topics.format_scons_help_discoverability_trailer() )
    assert plain.lstrip().startswith( "help:" )
    assert "cuppa help or cuppa help {TOPIC|FLAG}" in plain
    assert "grouped Cuppa topics" in plain
    assert "cuppa --help-topic=" not in plain


def test_help_needs_sconstruct_and_argv_rewrite( tmp_path, monkeypatch ):
    assert help_topics.help_needs_sconstruct( "topic", "project" )
    assert help_topics.help_needs_sconstruct( "topic", "project-local" )
    assert help_topics.help_needs_sconstruct( "topic", "project-dependencies" )
    assert not help_topics.help_needs_sconstruct( "topic", "build" )
    assert not help_topics.help_needs_sconstruct( "topic", "core" )
    assert not help_topics.help_needs_sconstruct( "topic", "plugins" )
    assert not help_topics.help_needs_sconstruct( "topic", "all" )
    monkeypatch.chdir( tmp_path )
    assert not help_topics.sconstruct_reachable()
    assert not help_topics.help_needs_sconstruct( "index", None )
    assert not help_topics.help_needs_sconstruct( "option", "fmtlib_fmt" )
    ( tmp_path / "sconstruct" ).write_text( "", encoding="utf-8" )
    assert help_topics.sconstruct_reachable()
    assert help_topics.help_needs_sconstruct( "index", None )
    # Bare tip-dep names parse as options until the SConstruct loads.
    assert help_topics.help_needs_sconstruct( "option", "fmtlib_fmt" )
    assert not help_topics.help_needs_sconstruct( "option", "--terse-output" )
    rewritten = help_topics.argv_for_sconstruct_help(
            [ "help", "project" ],
            ( "topic", "project" ),
    )
    assert rewritten[0] == "-D"
    assert "--help-topic=project" in rewritten
    assert "help" not in rewritten
    assert rewritten.count( "project" ) == 0
    rewritten_flag = help_topics.argv_for_sconstruct_help(
            [ "--dbg", "--help-topic=project" ],
            ( "topic", "project" ),
    )
    assert "-D" in rewritten_flag
    assert "--help-topic=project" in rewritten_flag
    assert "--dbg" in rewritten_flag
    rewritten_index = help_topics.argv_for_sconstruct_help(
            [ "help" ],
            ( "index", None ),
    )
    assert rewritten_index[0] == "-D"
    assert "--help-topic=" in rewritten_index
    assert "help" not in rewritten_index


def test_index_shows_project_count_after_tip_context( monkeypatch ):
    help_topics.reset_help_catalog_state()
    from cuppa.core import options as cuppa_options
    cuppa_options.reset_tip_local_options()
    monkeypatch.setattr( cuppa_options.SCons.Script, "AddOption", lambda *a, **k: None )
    help_topics.ensure_cuppa_option_catalog()
    early = strip_ansi( help_topics.format_topic_index() )
    assert "project (" not in early
    cuppa_options.add_tip_option(
            "--acme-index-probe",
            dest="acme_index_probe",
            action="store_true",
            help="Tip flag for index count.",
    )
    help_topics.note_tip_help_context()
    text = strip_ansi( help_topics.format_topic_index() )
    assert "project (1)" in text
    assert "project-local (1)" in text
    assert "project-dependencies" not in text
    assert text.index( "all (" ) < text.index( "project (1)" )
    assert text.index( "project (1)" ) < text.index( "project-local (1)" )
    cuppa_options.reset_tip_local_options()
    help_topics.reset_help_catalog_state()


def test_tip_dependency_topics_nest_under_project( monkeypatch ):
    help_topics.reset_help_catalog_state()
    from cuppa.core import options as cuppa_options
    from cuppa.build_with_location import location_dependency
    from cuppa.build_with_package import (
            _reset_registered_package_options_for_tests,
            package_dependency,
    )

    monkeypatch.setattr( cuppa_options.SCons.Script, "AddOption", lambda *a, **k: None )
    help_topics.ensure_cuppa_option_catalog()
    _reset_registered_package_options_for_tests()

    Moo = location_dependency( "moo" )
    Moo.add_options( cuppa_options.add_tip_dependency_option )
    Fmt = package_dependency(
            "fmtlib_fmt",
            package_manager="gitlab",
            registry="https://gitlab.example/api/v4",
            package="fmt",
            version="1.0.0",
    )
    Fmt.add_options( cuppa_options.add_tip_dependency_option )

    assert "moo" in help_topics.tip_dependency_topic_ids()
    assert "fmtlib_fmt" in help_topics.tip_dependency_topic_ids()
    assert "moo" not in help_topics.plugin_topic_ids()
    assert "fmtlib_fmt" not in help_topics.plugin_topic_ids()
    assert "quince" in help_topics.plugin_topic_ids()

    plain_plugins = strip_ansi( help_topics.format_topic_help( "plugins" ) )
    assert "--moo-develop" not in plain_plugins
    assert "--fmtlib_fmt-gitlab-version" not in plain_plugins
    assert "--quince-develop" in plain_plugins

    plain_moo = strip_ansi( help_topics.format_topic_help( "moo" ) )
    assert "--moo-develop" in plain_moo
    assert help_topics._topic_blurb( "moo" ) == "Location dependency flags"
    assert help_topics._topic_blurb( "fmtlib_fmt" ) == (
            "GitLab package dependency flags"
    )

    help_topics.note_tip_help_context()
    index = strip_ansi( help_topics.format_topic_index() )
    assert "project (" in index
    assert "project-dependencies (" in index
    assert "project-local (" not in index  # no tip cuppa.add_option in this case
    project_at = index.index( "project (" )
    deps_at = index.index( "project-dependencies (" )
    assert deps_at > project_at
    assert index.index( "moo (" ) > deps_at
    assert index.index( "fmtlib_fmt (" ) > deps_at
    # Tip deps nest under project-dependencies, not under plugins.
    plugins_at = index.index( "plugins (" )
    assert plugins_at < project_at
    assert "Location dependency flags" in index
    assert "GitLab package dependency flags" in index
    plain_project = strip_ansi( help_topics.format_topic_help( "project" ) )
    assert "--moo-develop" in plain_project
    assert "--fmtlib_fmt-gitlab-version" in plain_project
    plain_deps = strip_ansi(
            help_topics.format_topic_help( "project-dependencies" )
    )
    assert "--moo-develop" in plain_deps
    assert "--fmtlib_fmt-gitlab-version" in plain_deps
    assert help_topics.help_needs_sconstruct( "topic", "project-dependencies" )
    help_topics.reset_help_catalog_state()
    _reset_registered_package_options_for_tests()


def test_run_registers_tip_deps_before_help_exit( monkeypatch ):
    """Index help must see dependencies= factories (Construct never starts)."""
    from cuppa import construct
    from cuppa.core import options as cuppa_options
    from cuppa.build_with_location import location_dependency
    from cuppa.build_with_package import (
            _reset_registered_package_options_for_tests,
            package_dependency,
    )

    help_topics.reset_help_catalog_state()
    cuppa_options.reset_tip_local_options()
    _reset_registered_package_options_for_tests()
    monkeypatch.setattr( cuppa_options.SCons.Script, "AddOption", lambda *a, **k: None )

    Moo = location_dependency( "moo" )
    Fmt = package_dependency(
            "fmtlib_fmt",
            package_manager="gitlab",
            registry="https://gitlab.example/api/v4",
            package="fmt",
            version="1.0.0",
    )

    help_topics.ensure_cuppa_option_catalog()
    construct.register_tip_dependency_options_for_help(
            dependencies=( Moo, Fmt ),
    )
    help_topics.note_tip_help_context()
    assert "moo" in help_topics.tip_dependency_topic_ids()
    assert "fmtlib_fmt" in help_topics.tip_dependency_topic_ids()
    index = strip_ansi( help_topics.format_topic_index() )
    assert "moo (" in index
    assert "fmtlib_fmt (" in index
    assert index.index( "project (" ) < index.index( "moo (" )

    # Full run() path: register then exit before Construct.
    help_topics.reset_help_catalog_state()
    cuppa_options.reset_tip_local_options()
    _reset_registered_package_options_for_tests()
    monkeypatch.setattr( cuppa_options.SCons.Script, "AddOption", lambda *a, **k: None )
    import sys
    monkeypatch.setattr( sys, "argv", [ "cuppa", "--help-topic=" ] )
    monkeypatch.setattr(
            help_topics,
            "help_needs_sconstruct",
            lambda kind, payload: kind == "index",
    )
    captured = {}

    def fake_render( kind, payload, out=None, width=78 ):
        captured[ "kind" ] = kind
        captured[ "topics" ] = help_topics.tip_dependency_topic_ids()
        return 0

    monkeypatch.setattr( help_topics, "render_help_request", fake_render )
    with pytest.raises( SystemExit ) as caught:
        construct.run(
                "sconstruct",
                dependencies=( Moo, Fmt ),
        )
    assert caught.value.code == 0
    assert captured[ "kind" ] == "index"
    assert "moo" in captured[ "topics" ]
    assert "fmtlib_fmt" in captured[ "topics" ]
    help_topics.reset_help_catalog_state()
    _reset_registered_package_options_for_tests()


def test_dependency_option_metavars_are_semantic( monkeypatch ):
    from cuppa.core import options as cuppa_options
    from cuppa.build_with_location import location_dependency
    from cuppa.build_with_package import (
            _reset_registered_package_options_for_tests,
            package_dependency,
    )

    help_topics.reset_help_catalog_state()
    _reset_registered_package_options_for_tests()
    monkeypatch.setattr( cuppa_options.SCons.Script, "AddOption", lambda *a, **k: None )
    Fmt = package_dependency(
            "fmtlib_fmt",
            package_manager="gitlab",
            registry="https://gitlab.example/api/v4",
            package="fmt",
            version="1.0.0",
    )
    Fmt.add_options( cuppa_options.add_tip_dependency_option )
    Moo = location_dependency( "moo" )
    Moo.add_options( cuppa_options.add_tip_dependency_option )
    plain = strip_ansi( help_topics.format_topic_help( "fmtlib_fmt" ) )
    assert "--fmtlib_fmt-gitlab-version=VERSION" in plain
    assert "--fmtlib_fmt-gitlab-registry=REGISTRY_URL" in plain
    assert "--fmtlib_fmt-package-manager=PACKAGE_MANAGER" in plain
    assert "FMTLIB_FMT_GITLAB_VERSION" not in plain
    plain_moo = strip_ansi( help_topics.format_topic_help( "moo" ) )
    assert "--moo-location=LOCATION" in plain_moo
    assert "--moo-linktype=LINKTYPE" in plain_moo
    help_topics.reset_help_catalog_state()
    _reset_registered_package_options_for_tests()


def test_run_resolves_bare_tip_dep_name_to_topic( monkeypatch ):
    """``cuppa help fmtlib_fmt`` must become a topic after tip deps register."""
    from cuppa import construct
    from cuppa.core import options as cuppa_options
    from cuppa.build_with_package import (
            _reset_registered_package_options_for_tests,
            package_dependency,
    )

    help_topics.reset_help_catalog_state()
    cuppa_options.reset_tip_local_options()
    _reset_registered_package_options_for_tests()
    monkeypatch.setattr( cuppa_options.SCons.Script, "AddOption", lambda *a, **k: None )
    import sys
    monkeypatch.setattr( sys, "argv", [ "cuppa", "help", "fmtlib_fmt" ] )
    monkeypatch.setattr(
            help_topics,
            "help_needs_sconstruct",
            lambda kind, payload: True,
    )
    Fmt = package_dependency(
            "fmtlib_fmt",
            package_manager="gitlab",
            registry="https://gitlab.example/api/v4",
            package="fmt",
            version="1.0.0",
    )
    # Rewrite the way __main__ does for a bare-word "option" request.
    rewritten = help_topics.argv_for_sconstruct_help(
            [ "help", "fmtlib_fmt" ],
            ( "option", "fmtlib_fmt" ),
    )
    monkeypatch.setattr( sys, "argv", [ "cuppa" ] + rewritten )
    captured = {}

    def fake_render( kind, payload, out=None, width=78 ):
        captured[ "kind" ] = kind
        captured[ "payload" ] = payload
        return 0

    monkeypatch.setattr( help_topics, "render_help_request", fake_render )
    with pytest.raises( SystemExit ) as caught:
        construct.run( "sconstruct", dependencies=( Fmt, ) )
    assert caught.value.code == 0
    assert captured[ "kind" ] == "topic"
    assert captured[ "payload" ] == "fmtlib_fmt"
    help_topics.reset_help_catalog_state()
    _reset_registered_package_options_for_tests()


def test_project_topic_empty_guidance_and_tip_membership( monkeypatch ):
    help_topics.reset_help_catalog_state()
    empty = strip_ansi( help_topics.format_topic_help( "project" ) )
    assert "No tip options registered in this project" in empty
    assert "cuppa.add_option" in empty
    assert "help_spec=" in empty
    assert "project-local" in empty

    from cuppa.core import options as cuppa_options
    cuppa_options.reset_tip_local_options()
    monkeypatch.setattr( cuppa_options.SCons.Script, "AddOption", lambda *a, **k: None )
    # Keep the ensure_catalog latch + Cuppa catalog; append tip flags on top.
    cuppa_options.add_tip_option(
            "--acme-feature",
            dest="acme_feature",
            action="store_true",
            help="Enable the Acme widget path.",
    )
    cuppa_options.add_tip_option(
            "--acme-stage",
            dest="acme_stage",
            action="store_true",
            topics=( "build", ),
            help_spec={
                    "requires": ( "--acme-feature", ),
                    "prose": "Stage Acme artefacts.",
                    "examples": ( "--acme-feature --acme-stage", ),
            },
    )
    catalog = cuppa_options.option_catalog()
    assert catalog[ "acme_feature" ][ "topics" ] == ( "project-local", )
    assert catalog[ "acme_feature" ][ "tip_local" ] is True
    assert "project-local" in catalog[ "acme_stage" ][ "topics" ]
    assert "build" in catalog[ "acme_stage" ][ "topics" ]
    plain = strip_ansi( help_topics.format_topic_help( "project" ) )
    assert "--acme-feature" in plain
    assert "Enable the Acme widget path." in plain
    assert "--acme-stage" in plain
    assert "requires: --acme-feature" in plain
    plain_local = strip_ansi( help_topics.format_topic_help( "project-local" ) )
    assert "--acme-feature" in plain_local
    assert "--acme-stage" in plain_local
    assert help_topics.help_needs_sconstruct( "topic", "project-local" )
    cuppa_options.reset_tip_local_options()
    help_topics.reset_help_catalog_state()


def test_develop_topic_requires_refused_and_current():
    plain = strip_ansi( help_topics.format_topic_help( "develop" ) )
    assert "--develop" in plain
    assert "--stage-develop" in plain
    assert "requires: --develop" in plain
    assert "--list-develop" in plain
    assert "related:" in plain
    assert "--list-format={text|verbose|json}" in plain
    assert "refused with: --offline or --skip-location-update" in plain
    assert "refused with: --clone-develop or --checkout-develop-branch or" in plain
    assert "--reset-develop-branch or --update-develop" in plain
    assert "--location-default-branch=NAME (current master)" in plain
    assert "If not specified then --location-default-branch is used" in plain
    assert "example: --develop --stage-develop" in plain
    assert "example: --checkout-develop-branch=current" in plain
    assert "example: --reset-develop-branch" in plain


def test_develop_topic_comes_from_colocated_help_spec():
    """Develop membership and structure live on location_options, not central maps."""
    help_topics.reset_help_catalog_state()
    help_topics.ensure_cuppa_option_catalog()
    from cuppa.core import options as cuppa_options
    record = cuppa_options.option_catalog()[ "stage-develop" ]
    assert "develop" in record[ "topics" ]
    assert record[ "help_spec" ][ "requires" ] == ( "--develop", )
    assert "stage-develop" not in help_topics._OPTION_STRUCTURE
    assert "develop" not in help_topics._TOPIC_DESTS


def test_output_topic_comes_from_colocated_help_spec():
    help_topics.reset_help_catalog_state()
    help_topics.ensure_cuppa_option_catalog()
    from cuppa.core import options as cuppa_options
    record = cuppa_options.option_catalog()[ "terse_output" ]
    assert "output" in record[ "topics" ]
    assert "--raw-output" in record[ "help_spec" ][ "refused_with" ]
    assert "terse_output" not in help_topics._OPTION_STRUCTURE
    assert "quiet_heartbeat" not in help_topics._CHOICE_HELP
    assert "output" not in help_topics._TOPIC_DESTS
    # Hyphenated dests were previously missing from the central dest list.
    plain = strip_ansi( help_topics.format_topic_help( "output" ) )
    assert "--show-test-output" in plain
    assert "--suppress-process-output" in plain
    index = strip_ansi( help_topics.format_topic_index() )
    assert "output (" in index
    assert "-Q" in plain


def test_configure_topic_comes_from_colocated_help_spec():
    help_topics.reset_help_catalog_state()
    help_topics.ensure_cuppa_option_catalog()
    from cuppa.core import options as cuppa_options
    record = cuppa_options.option_catalog()[ "remove_settings" ]
    assert "configure" in record[ "topics" ]
    assert record[ "help_spec" ][ "examples" ]
    assert "configure" not in help_topics._TOPIC_DESTS
    assert help_topics._OPTION_STRUCTURE == {}
    plain = strip_ansi( help_topics.format_topic_help( "configure" ) )
    assert "example: --remove-settings=terse-output,native-output" in plain
    assert "example: --use-conf=_cuppa/configure.conf" in plain


def test_storage_topic_comes_from_colocated_help_spec():
    help_topics.reset_help_catalog_state()
    help_topics.ensure_cuppa_option_catalog()
    from cuppa.core import options as cuppa_options
    record = cuppa_options.option_catalog()[ "list_format" ]
    assert "storage" in record[ "topics" ]
    assert "develop" in record[ "topics" ]
    assert record[ "help_spec" ][ "choice_help" ]
    assert help_topics._TOPIC_DESTS == {}
    assert help_topics._CHOICE_HELP == {}
    assert help_topics._CURRENT_VALUE == {}
    plain = strip_ansi( help_topics.format_topic_help( "storage" ) )
    assert "requires: -c/--clean" in plain
    assert "--list-format={text|verbose|json}" in plain


def test_cxx_modules_profiles_and_reports_topics():
    help_topics.reset_help_catalog_state()
    help_topics.ensure_cuppa_option_catalog()
    from cuppa.core import options as cuppa_options
    catalog = cuppa_options.option_catalog()
    assert "cxx-modules" in catalog[ "cxx_modules" ][ "topics" ]
    assert "cxx-modules" in catalog[ "stdcpp" ][ "topics" ]
    assert "cxx-profiles" in catalog[ "stdcpp" ][ "topics" ]
    assert "cxx-modules" in catalog[ "clang-stdlib" ][ "topics" ]
    assert "cxx-profiles" in catalog[ "cxx_profiles" ][ "topics" ]
    assert "reports" in catalog[ "cxx_profiles_report" ][ "topics" ]
    assert "reports" in catalog[ "reports_link_style" ][ "topics" ]
    assert "cxx-profiles" in catalog[ "cxx_error_limit" ][ "topics" ]
    plain_mod = strip_ansi( help_topics.format_topic_help( "cxx-modules" ) )
    assert "--cxx-modules" in plain_mod
    assert "--stdcpp={" in plain_mod
    assert "--clang-stdlib={" in plain_mod
    assert "Deprecated alias --modules" in plain_mod
    plain_prof = strip_ansi( help_topics.format_topic_help( "cxx-profiles" ) )
    assert "--cxx-profiles" in plain_prof
    assert "--cxx-profiles-enforce=LIST" in plain_prof
    assert "--cxx-profiles-report" in plain_prof
    assert "--cxx-error-limit=N" in plain_prof
    plain_rep = strip_ansi( help_topics.format_topic_help( "reports" ) )
    assert "--reports-link-style={" in plain_rep
    assert "--reports-remote-provider-hints" in plain_rep
    assert "--no-reports-remote-provider-hints (alt spelling)" in plain_rep
    plain_out = strip_ansi( help_topics.format_topic_help( "output" ) )
    assert "--verbosity={" in plain_out
    assert "--propagate-env" in plain_out
    assert "--decider={" in plain_out


def test_toolchains_topic_comes_from_colocated_help_spec():
    help_topics.reset_help_catalog_state()
    help_topics.ensure_cuppa_option_catalog()
    from cuppa.core import options as cuppa_options
    catalog = cuppa_options.option_catalog()
    assert "toolchains" in catalog[ "toolchains" ][ "topics" ]
    assert "build" in catalog[ "toolchains" ][ "topics" ]
    assert "toolchains" in catalog[ "list_toolchains" ][ "topics" ]
    assert "toolchains" in catalog[ "stdcpp" ][ "topics" ]
    assert "build" in catalog[ "stdcpp" ][ "topics" ]
    plain = strip_ansi( help_topics.format_topic_help( "toolchains" ) )
    assert "--toolchains=LIST" in plain
    assert "--list-toolchains" in plain
    assert "--toolchain-archive=URL_OR_PATH" in plain
    assert "--clang-root=PATH" in plain
    assert "--gcc-root=PATH" in plain
    assert "--toolchain-identity={full|major}" in plain
    assert "--clang-stdlib={libstdc++|libc++}" in plain
    assert "--stdcpp={" in plain
    plain_build = strip_ansi( help_topics.format_topic_help( "build" ) )
    assert "--toolchains=LIST" in plain_build
    assert "--stdcpp={" in plain_build


def test_packages_and_cascade_topics_come_from_colocated_help_spec():
    help_topics.reset_help_catalog_state()
    help_topics.ensure_cuppa_option_catalog()
    from cuppa.core import options as cuppa_options
    catalog = cuppa_options.option_catalog()
    publish = catalog[ "publish-package" ]
    assert "packages" in publish[ "topics" ]
    cascade = catalog[ "cascade" ]
    assert "cascade" in cascade[ "topics" ]
    assert cascade[ "deprecated_flags" ] == ( "--build-and-publish-dependencies", )
    assert "packages" in catalog[ "package_gitlab_os_override" ][ "topics" ]
    plain_pkg = strip_ansi( help_topics.format_topic_help( "packages" ) )
    assert "--publish-package" in plain_pkg
    assert "--stage-package" in plain_pkg
    assert "--amend-package-manifest" in plain_pkg
    assert "--package-gitlab-os-override=OS_ID" in plain_pkg
    assert "--package-gitlab-identity-fallback={on|off}" in plain_pkg
    plain_cas = strip_ansi( help_topics.format_topic_help( "cascade" ) )
    assert "--cascade" in plain_cas
    assert "Deprecated alias --build-and-publish-dependencies" in plain_cas
    assert "--publish-cascade-dependencies" in plain_cas
    assert "--list-publishers" in plain_cas
    assert "--publisher-root=PATH" in plain_cas
    assert "requires: --cascade" in plain_cas
    # Nest companions refuse -n; --cascade itself must not blanket-refuse it
    # (plan / collect / consume / update allow dry-run). Prose wraps across
    # tree lines, so match the pieces rather than one contiguous sentence.
    assert "Nest companions" in plain_cas
    assert "refuse -n/--no-exec" in plain_cas
    pub_head = "├── --publish-cascade-dependencies"
    build_head = "├── --build-cascade-dependencies"
    assert pub_head in plain_cas
    pub_cas = plain_cas[
            plain_cas.find( pub_head ) : plain_cas.find( build_head )
    ]
    assert "refused with:" in pub_cas
    assert "-n" in pub_cas and "--no-exec" in pub_cas
    cascade_block = plain_cas[
            plain_cas.find( "├── --cascade\n" )
            : plain_cas.find( "Deprecated alias --build-and-publish" )
    ]
    assert "refused with:" not in cascade_block


def test_boost_topic_comes_from_colocated_help_spec():
    help_topics.reset_help_catalog_state()
    help_topics.ensure_cuppa_option_catalog()
    from cuppa.core import options as cuppa_options
    catalog = cuppa_options.option_catalog()
    latest = catalog[ "boost-latest" ]
    assert "boost" in latest[ "topics" ]
    assert latest[ "help_spec" ][ "related" ]
    version = catalog[ "boost-version" ]
    assert version[ "metavar" ] == "VERSION"
    alias = catalog[ "boost-patch-boost-test" ]
    assert "Deprecated alias for --boost-patched" in alias[ "help_spec" ][ "prose" ]
    plain = strip_ansi( help_topics.format_topic_help( "boost" ) )
    assert "--boost-latest" in plain
    assert "--boost-version=VERSION" in plain
    assert "--boost-home=PATH" in plain
    assert "--boost-location=PATH" in plain
    assert "--boost-build-always" in plain
    assert "--boost-verbose-build" in plain
    assert "--boost-verbose-config" in plain
    assert "--boost-patched" in plain
    assert "Deprecated alias --boost-patch-boost-test" in plain
    assert "example: --boost-version=1.86.0" in plain
    index = strip_ansi( help_topics.format_topic_index() )
    assert "boost (" in index


def test_dependencies_topic_comes_from_colocated_help_spec():
    help_topics.reset_help_catalog_state()
    help_topics.ensure_cuppa_option_catalog()
    from cuppa.core import options as cuppa_options
    catalog = cuppa_options.option_catalog()
    listing = catalog[ "list_dependencies" ]
    assert "dependencies" in listing[ "topics" ]
    assert listing[ "help_spec" ][ "examples" ]
    scope = catalog[ "list_scope" ]
    assert scope[ "help_spec" ][ "choice_help" ]
    assert "dependencies" in catalog[ "list_format" ][ "topics" ]
    alias = catalog[ "list_dependencies_scope" ]
    assert "Deprecated alias for --list-scope" in alias[ "help_spec" ][ "prose" ]
    plain = strip_ansi( help_topics.format_topic_help( "dependencies" ) )
    assert "--list-dependencies" in plain
    assert "--list-downloads" in plain
    assert "--list-scope={all|resolve|referenced|unreferenced|compact}" in plain
    assert "--list-location={storage|publishers|develop|active}" in plain
    assert "--remove-dependencies=DEPENDENCY_LIST" in plain
    assert "--force-wipe-dependencies=TOKEN_LIST" in plain
    assert "--refresh-downloads{=NAMES}" in plain
    assert "refused with: --offline" in plain
    assert "refused with: --purge-dependencies or --purge-all-dependencies" in plain
    assert "example: --remove-dependencies=boost,fmt" in plain
    assert "example: --force-wipe-dependencies=[source]boost/1.8*" in plain
    assert "Deprecated alias --list-dependencies-scope" in plain
    index = strip_ansi( help_topics.format_topic_index() )
    assert "dependencies (" in index


def test_build_and_scons_topics_and_output_multihome():
    help_topics.reset_help_catalog_state()
    plain_build = strip_ansi( help_topics.format_topic_help( "build" ) )
    assert "--dbg" in plain_build
    assert "--test" in plain_build
    assert "--parallel" in plain_build
    assert "-c/--clean" in plain_build
    assert "-n/--no-exec" in plain_build
    assert "-j/--jobs" in plain_build

    plain_scons = strip_ansi( help_topics.format_topic_help( "scons" ) )
    assert "-D" in plain_scons
    assert "-Q" in plain_scons
    assert "-s/--silent" in plain_scons
    assert "example: -s" not in plain_scons
    assert "example: -n" not in plain_scons
    assert "example: -Q" not in plain_scons

    plain_output = strip_ansi( help_topics.format_topic_help( "output" ) )
    assert "-Q" in plain_output
    assert "-s/--silent" in plain_output

    option_q = strip_ansi( help_topics.format_option_help( "-Q" ) )
    assert "-Q" in option_q
    assert "Suppress SCons" in option_q or "reading/building" in option_q

    from cuppa.core import options as cuppa_options
    silent = cuppa_options.option_catalog()[ "scons_silent" ]
    assert "output" in silent[ "topics" ]
    assert "scons" in silent[ "topics" ]
    assert silent.get( "origin" ) == "scons"
    assert help_topics._display_flag_spellings( silent ) == "-s/--silent"


def test_storage_folds_aliases_and_shows_current_values():
    plain = strip_ansi( help_topics.format_topic_help( "storage" ) )
    assert "--build-root=DESTINATION_PATH (current _build)" in plain
    assert "--artefacts-root=DESTINATION_PATH (current _artefacts)" in plain
    assert "--artifacts-root=DESTINATION_PATH (alt spelling)" in plain
    assert "Deprecated alias --download-root" in plain
    assert "Deprecated alias --cache-root" in plain
    # Fixed defaults: no "If not specified" for build-root.
    assert "If not specified then _build" not in plain
    # Derived values keep the clause.
    assert "If not specified then <storage-root>/dependencies is used" in plain
    assert "If not specified then <storage-root>/downloads is used" in plain
    assert "relative to the SConstruct root" in plain

    index = strip_ansi( help_topics.format_topic_index() )
    assert "storage (11)" in index


def test_list_format_choice_tree():
    plain = strip_ansi( help_topics.format_topic_help( "storage" ) )
    assert "--list-format={text|verbose|json}" in plain
    assert "overview:" in plain
    assert "text (default)" in plain
    assert "related:" in plain
    assert "--list-scope={all|resolve|referenced|unreferenced|compact}" in plain
    assert "--list-location" in plain
    assert "Section filtering for dependency and download listings." in plain
    assert "Working-copy LOCATION overlay for --list-dependencies." in plain
    # Old single-paragraph related prose is gone.
    assert "Section filtering for dependency and download listings is" not in plain


def test_list_available_reports_related_list_format_and_order():
    plain = strip_ansi( help_topics.format_topic_help( "storage" ) )
    reports_at = plain.find( "--list-available-reports" )
    format_overview_at = plain.find( "overview: Output format for --list-*" )
    assert reports_at != -1 and format_overview_at != -1
    assert reports_at < format_overview_at
    reports_block = plain[ reports_at : format_overview_at ]
    assert "related:" in reports_block
    assert "--list-format={text|verbose|json}" in reports_block
    assert "Output format for this listing" in reports_block


def test_deep_clean_mentions_short_clean_flag():
    plain = strip_ansi( help_topics.format_option_help( "--deep-clean" ) )
    assert "requires: -c/--clean" in plain
    assert "-c" in plain
    assert "--clean" in plain
    assert "project build" in plain
    assert "products only" in plain
    assert "'b2 --clean'" in plain
    assert "'cmake --build --target" in plain
    assert "--purge-dependencies" in plain
    assert "--wipe-dependencies" in plain


def test_derived_path_placeholder_keeps_tail_coloured():
    from cuppa.colourise import colouriser
    colouriser.enable()
    try:
        painted = help_topics._colour_help_prose(
                "If not specified then <storage-root>/dependencies is used"
        )
        plain = strip_ansi( painted )
        assert "<storage-root>/dependencies" in plain
        # Info colour wraps the full placeholder+tail as one span.
        assert "\x1b[" in painted
        assert painted.index( "<storage-root>/dependencies" ) > painted.index( "\x1b[" )
    finally:
        colouriser.use_colour = False


def test_overview_label_plain_and_list_star_token():
    from cuppa.colourise import colouriser
    colouriser.enable()
    try:
        painted = help_topics._paint_overview_leaf(
                "overview: Output format for --list-* options"
        )
        plain = strip_ansi( painted )
        assert plain.startswith( "overview: " )
        assert "--list-*" in plain
        # Label is plain; token colour starts at --list-*.
        assert painted.startswith( "overview: " )
        assert painted.index( "--list-*" ) > painted.index( "\x1b[" )
    finally:
        colouriser.use_colour = False


def test_related_heading_muted_flags_muted_bold():
    from cuppa.colourise import as_subdued, colouriser
    colouriser.enable()
    try:
        lines = []
        help_topics._append_related_tree(
                lines,
                ( { "flag": "--list-scope", "blurb": "Section filtering." }, ),
                "└── ",
                "    ",
                width=78,
        )
        heading = next( line for line in lines if "related:" in strip_ansi( line ) )
        assert as_subdued( "related:" ) in heading
        assert help_topics._as_muted_bold( "related:" ) not in heading

        styled = help_topics._styled_related_flag(
                "--list-scope",
                ( "all", "resolve" ),
        )
        assert strip_ansi( styled ) == "--list-scope={all|resolve}"
        assert styled.startswith( help_topics._as_muted_bold( "--list-scope" ) )

        blurb = help_topics._paint_muted_with_bold_flags(
                "overlay for --list-dependencies."
        )
        assert strip_ansi( blurb ) == "overlay for --list-dependencies."
        assert help_topics._as_muted_bold( "--list-dependencies" ) in blurb
    finally:
        colouriser.use_colour = False


def test_quoted_external_commands_are_muted():
    from cuppa.colourise import as_info, as_subdued, colouriser
    colouriser.enable()
    try:
        painted = help_topics._colour_help_prose(
                "ensure Boost.Build 'b2 --clean' runs"
        )
        assert as_subdued( "'b2 --clean'" ) in painted
        # Quoted --clean must not also be painted as a Cuppa info flag.
        assert as_info( "--clean" ) not in painted
    finally:
        colouriser.use_colour = False


def test_output_requires_and_refused_leaves():
    plain = strip_ansi( help_topics.format_topic_help( "output" ) )
    assert "requires: --terse-output" in plain
    assert "Prints the raw SCons action after each status line" in plain
    assert "Print a line for every test case executed within a test binary" in plain
    assert "refused with: --raw-output or --scons-output" in plain
    assert "refused with: --terse-output" in plain
    # Spawn backends refuse processor consumers (and the reverse).
    backend_refused = (
            "refused with: --minimal-output or --terse-output or --native-output"
    )
    # Match topic heads (tree stem), not prose mentions of --scons-output.
    head = re.compile( r"(?m)^[│\s]*[├└]── --(raw-output|scons-output)\b" )
    heads = { match.group( 1 ): match.start() for match in head.finditer( plain ) }
    standard_at = plain.find( "--standard-output" )
    raw_block = plain[ heads[ "raw-output" ] : heads[ "scons-output" ] ]
    scons_block = plain[ heads[ "scons-output" ] : standard_at ]
    assert backend_refused in scons_block
    assert backend_refused in raw_block
    assert "Do not combine with" not in scons_block
    # Constraint leaves are separate — not buried only in a long prose blob.
    show_actions = plain[
            plain.find( "--terse-output-show-actions" )
            : plain.find( "--show-test-cases" )
    ]
    assert show_actions.index( "requires:" ) < show_actions.index( "Prints the raw" )


def test_quiet_heartbeat_choice_union():
    plain = strip_ansi( help_topics.format_topic_help( "output" ) )
    assert "--quiet-heartbeat={pulse|spinner|off}" in plain
    assert "pulse (default)" in plain
    assert "STYLE" not in plain.split( "--quiet-heartbeat", 1 )[1][ :80 ]


def test_optional_value_flag_braces_and_skips_redundant_examples():
    help_topics.reset_help_catalog_state()
    plain = strip_ansi( help_topics.format_option_help( "--parallel" ) )
    heads = [
            line for line in plain.splitlines()
            if "--parallel" in line and (
                    "├──" in line or "└──" in line
            ) and "example:" not in line
    ]
    assert heads
    assert any( "{=N}" in line for line in heads )
    assert not any(
            line.rstrip().endswith( "--parallel=N" ) for line in heads
    )
    assert "example: --parallel=4" in plain
    # Bare-flag-only example leaves are omitted.
    assert "example: --parallel" not in plain.replace(
            "example: --parallel=4", ""
    )


def test_choice_help_blurbs_for_enums():
    plain_out = strip_ansi( help_topics.format_topic_help( "output" ) )
    assert "Normal Cuppa status messages." in plain_out
    assert "Checksum when the timestamp differs" in plain_out
    plain_build = strip_ansi( help_topics.format_topic_help( "build" ) )
    assert "Newest Cuppa-known dialect the selected compiler accepts." in plain_build
    assert "refuses --jobs / -j" in plain_build or "The =N form refuses" in plain_build
    plain_scons = strip_ansi( help_topics.format_topic_help( "scons" ) )
    assert "refused with: --parallel=N" in plain_scons
    plain_rep = strip_ansi( help_topics.format_option_help( "--reports-link-style" ) )
    assert "GitLab blob URLs" in plain_rep
    assert "mixed project" in plain_rep
    assert "dependency trees" in plain_rep


def test_configure_metavars_and_example_leaves():
    plain = strip_ansi( help_topics.format_topic_help( "configure" ) )
    assert "--use-conf=CONFIGURATION_PATH" in plain
    assert "--remove-settings=FLAG_LIST" in plain
    assert "--remove-global-settings=FLAG_LIST" in plain
    assert "USE_CONF" not in plain
    assert "REMOVE_SETTINGS" not in plain
    assert "KEY_LIST" not in plain
    assert "comma-separated list of CLI names" in plain
    assert "matching how --save-conf records them" in plain
    assert "terse_output" in plain
    assert "also work" in plain
    assert "example: --remove-settings=terse-output,native-output" in plain
    assert "example: --use-conf=_cuppa/configure.conf" in plain


def test_help_cache_root_redirects_to_downloads():
    plain = strip_ansi( help_topics.format_option_help( "--cache-root" ) )
    assert "--downloads-root" in plain
    assert "Deprecated alias --cache-root" in plain


def test_colour_latch_restored_after_render():
    from cuppa.colourise import colouriser
    colouriser.use_colour = False
    out = io.StringIO()
    help_topics.render_help_request( "index", None, out=out )
    assert colouriser.use_colour is False


def test_highlight_values_colours_short_flags():
    from cuppa.colourise import as_info, colouriser
    from cuppa.utility import storage
    colouriser.enable()
    try:
        painted = storage.highlight_values( "Specify with -c / --clean", as_info )
        assert "-c" in strip_ansi( painted )
        # Short and long flags both receive colour spans when colour is on.
        assert painted.count( "\x1b[" ) >= 2
    finally:
        colouriser.use_colour = False
