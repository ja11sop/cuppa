#          Copyright Jamie Allsop 2026-2026
# Distributed under the Boost Software License, Version 1.0.
#    (See accompanying file LICENSE_1_0.txt or copy at
#          http://www.boost.org/LICENSE_1_0.txt)

"""Tip-local ``cuppa.add_option`` bookkeeping (no live SCons AddOption)."""

import pytest

from cuppa.core import options as cuppa_options


pytestmark = pytest.mark.unit


def test_tip_local_option_flags_track_takes_value( monkeypatch ):
    cuppa_options.reset_tip_local_options()
    recorded = []

    def _fake_add_option( *args, **kwargs ):
        recorded.append( ( args, kwargs ) )

    monkeypatch.setattr( cuppa_options.SCons.Script, "AddOption", _fake_add_option )

    cuppa_options.add_tip_option(
            "--tip-local-flag",
            dest="tip_local_flag",
            action="store_true",
            help="tip helper",
    )
    cuppa_options.add_tip_option(
            "--tip-local-value",
            dest="tip_local_value",
            type="string",
            nargs=1,
            action="store",
            help="tip value",
    )
    # Cuppa-owned path must not pollute tip-local set.
    cuppa_options.add_option(
            "--offline",
            dest="offline",
            action="store_true",
            help="cuppa owned",
    )

    assert "--tip-local-flag" in cuppa_options.tip_local_option_flags()
    assert "--tip-local-value" in cuppa_options.tip_local_option_flags()
    assert "--offline" not in cuppa_options.tip_local_option_flags()
    assert "--tip-local-value" in cuppa_options.tip_local_option_takes_value()
    assert "--tip-local-flag" not in cuppa_options.tip_local_option_takes_value()
    assert len( recorded ) == 3
    cuppa_options.reset_tip_local_options()


def test_add_option_stores_help_spec_and_synthesizes_flat_help( monkeypatch ):
    cuppa_options.reset_option_catalog()
    seen = []

    def _fake_add_option( *args, **kwargs ):
        seen.append( ( args, dict( kwargs ) ) )

    monkeypatch.setattr( cuppa_options.SCons.Script, "AddOption", _fake_add_option )
    cuppa_options.add_option(
            "--stage-develop",
            dest="stage-develop",
            action="store_true",
            topics=( "develop", ),
            topic_order=20,
            help_spec={
                    "requires": ( "--develop", ),
                    "prose": "Nest-build develop trees.",
                    "examples": ( "--develop --stage-develop", ),
            },
    )
    assert len( seen ) == 1
    _args, kwargs = seen[0]
    assert "topics" not in kwargs
    assert "help_spec" not in kwargs
    assert "topic_order" not in kwargs
    assert "Requires --develop" in kwargs[ "help" ]
    assert "Nest-build develop trees." in kwargs[ "help" ]
    record = cuppa_options.option_catalog()[ "stage-develop" ]
    assert record[ "topics" ] == ( "develop", )
    assert record[ "topic_order" ] == 20
    assert record[ "help_spec" ][ "requires" ] == ( "--develop", )
    cuppa_options.reset_option_catalog()


def test_tip_option_defaults_to_project_local_topic( monkeypatch ):
    cuppa_options.reset_option_catalog()
    cuppa_options.reset_tip_local_options()
    monkeypatch.setattr( cuppa_options.SCons.Script, "AddOption", lambda *a, **k: None )
    cuppa_options.add_tip_option(
            "--tip-only",
            dest="tip_only",
            action="store_true",
            help="tip",
    )
    record = cuppa_options.option_catalog()[ "tip_only" ]
    assert record[ "topics" ] == ( "project-local", )
    assert record[ "tip_local" ] is True
    cuppa_options.reset_option_catalog()
    cuppa_options.reset_tip_local_options()


def test_same_dest_deprecated_alias_merges_without_replacing_canonical( monkeypatch ):
    cuppa_options.reset_option_catalog()
    seen = []

    def _fake_add_option( *args, **kwargs ):
        seen.append( args )

    monkeypatch.setattr( cuppa_options.SCons.Script, "AddOption", _fake_add_option )
    cuppa_options.add_option(
            "--cascade",
            dest="cascade",
            action="store_true",
            topics=( "cascade", ),
            topic_order=10,
            help_spec={ "prose": "Enable package-dependency cascade." },
    )
    cuppa_options.add_option(
            "--build-and-publish-dependencies",
            dest="cascade",
            action="store_true",
            topics=( "cascade", ),
            help_spec={
                    "prose": "Deprecated alias for --cascade.",
            },
    )
    assert len( seen ) == 2
    record = cuppa_options.option_catalog()[ "cascade" ]
    assert record[ "flags" ] == ( "--cascade", )
    assert record[ "deprecated_flags" ] == ( "--build-and-publish-dependencies", )
    assert "Enable package-dependency cascade" in record[ "help_spec" ][ "prose" ]
    # Re-registering the same spellings must not call AddOption again.
    cuppa_options.add_option(
            "--cascade",
            dest="cascade",
            action="store_true",
            topics=( "cascade", ),
            help_spec={ "prose": "Enable package-dependency cascade." },
    )
    assert len( seen ) == 2
    cuppa_options.reset_option_catalog()


def test_resolve_conf_setting_key_accepts_flag_and_file_forms( monkeypatch ):
    cuppa_options.reset_option_catalog()
    monkeypatch.setattr( cuppa_options.SCons.Script, "AddOption", lambda *a, **k: None )
    cuppa_options.add_option(
            "--terse-output", dest="terse_output", action="store_true", help="terse"
    )
    cuppa_options.add_option(
            "--show-test-output",
            dest="show-test-output",
            action="store_true",
            help="tests",
    )

    resolve = cuppa_options.resolve_conf_setting_key
    assert resolve( "terse-output" ) == "terse_output"
    assert resolve( "--terse-output" ) == "terse_output"
    assert resolve( "terse_output" ) == "terse_output"
    assert resolve( "show-test-output" ) == "show-test-output"
    assert resolve( "show_test_output" ) == "show-test-output"
    assert resolve(
            "legacy_only", known_keys={"legacy_only": True}
    ) == "legacy_only"
    cuppa_options.reset_option_catalog()
