#          Copyright Jamie Allsop 2026-2026
# Distributed under the Boost Software License, Version 1.0.
#    (See accompanying file LICENSE_1_0.txt or copy at
#          http://www.boost.org/LICENSE_1_0.txt)

import sys
import textwrap
from pathlib import Path

import pytest

from cuppa.modules import registration


pytestmark = pytest.mark.unit


def _write( path: Path, body: str ) -> None:
    path.parent.mkdir( parents=True, exist_ok=True )
    path.write_text( textwrap.dedent( body ).lstrip( "\n" ), encoding="utf-8" )


def _purge_modules( *prefixes: str ) -> None:
    for name in list( sys.modules ):
        if any( name == p or name.startswith( p + "." ) for p in prefixes ):
            sys.modules.pop( name, None )


def test_get_module_list_finds_modules_skips_underscore(tmp_path):
    pkg = tmp_path / "synth_pkg"
    pkg.mkdir()
    (pkg / "a.py").write_text("class A: pass\n", encoding="utf-8")
    (pkg / "_skip.py").write_text("class Skip: pass\n", encoding="utf-8")
    (pkg / "~backup.py").write_text("class Backup: pass\n", encoding="utf-8")
    nested = pkg / "nested"
    nested.mkdir()
    (nested / "b.py").write_text("class B: pass\n", encoding="utf-8")

    modules = registration.get_module_list(str(pkg / "a.py"))
    assert "a" in modules
    assert "_skip" not in modules
    assert "~backup" not in modules
    # nested package dirs are listed by listdir but only *.py files match
    assert "nested" not in modules
    assert "b" not in modules

    qualified = registration.get_module_list(str(pkg / "a.py"), base="synth_pkg")
    assert "synth_pkg.a" in qualified


def test_try_load_module_sets_pathname_for_cached_module():
    """Already-imported packages must still expose ``__file__`` for child walks.

    On Python < 3.12, ``imp.find_module`` returns the package *directory*.
    Registration must normalise that to ``__file__`` (``.../__init__.py``) so
    ``dirname(pathname)`` is the package itself — not its parent.
    """
    import cuppa.dependencies as deps

    module, pathname = registration.try_load_module(
            "cuppa", "dependencies", registration.__package( "cuppa" )
    )
    assert module is deps
    assert pathname
    assert pathname.endswith( "dependencies/__init__.py" ) or pathname.endswith(
            "dependencies\\__init__.py"
    )


def test_try_load_module_package_pathname_is_init_not_directory():
    """Fresh package loads also report ``__init__.py``, never the bare directory."""
    import cuppa.variants as variants

    module, pathname = registration.try_load_module(
            "cuppa", "variants", registration.__package( "cuppa" )
    )
    assert module is variants
    assert pathname
    path = Path( pathname )
    assert path.is_file()
    assert path.name == "__init__.py"
    assert path.parent.name == "variants"


def test_dependencies_add_options_registers_boost_without_recursion():
    from cuppa.core import options as cuppa_options

    cuppa_options.reset_option_catalog()
    registration.add_options( "dependencies" )
    catalog = cuppa_options.option_catalog()
    assert "boost-latest" in catalog
    assert "boost" in catalog[ "boost-latest" ][ "topics" ]
    cuppa_options.reset_option_catalog()


def test_add_options_registers_across_all_packages_with_all():
    """``variants`` / ``methods`` / ``dependencies`` all use ``__all__`` walks."""
    from cuppa.core import options as cuppa_options

    cuppa_options.reset_option_catalog()
    for package in ( "variants", "methods", "dependencies" ):
        registration.add_options( package )
    catalog = cuppa_options.option_catalog()
    assert "dbg" in catalog
    assert "boost-latest" in catalog
    assert "stdcpp" in catalog
    assert "publish-package" in catalog
    cuppa_options.reset_option_catalog()


def test_try_load_module_invokes_add_options(tmp_path):
    pkg = tmp_path / "opt_pkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "with_options.py").write_text(
        "class Plugin:\n"
        "    @classmethod\n"
        "    def add_options(cls, add_option):\n"
        "        add_option('--plugin-flag')\n",
        encoding="utf-8",
    )

    module, pathname = registration.try_load_module(None, "with_options", str(pkg))
    assert module is not None
    assert pathname is not None

    recorded = []

    def add_option(flag):
        recorded.append(flag)

    registration.__call_classmethod_for_classes_in_module(
        None, "with_options", str(pkg), "add_options", add_option
    )
    assert recorded == ["--plugin-flag"]
    sys.modules.pop("with_options", None)


def _make_all_package( root: Path, package_name: str ) -> Path:
    """Build ``package_name`` with ``__all__`` listing leaf modules + a nested pkg.

    Layout mirrors ``cuppa.dependencies``: parent ``__all__`` from get_module_list,
    leaf modules register options, nested package must *not* be walked as a child.
    """
    pkg = root / package_name
    _write(
            pkg / "__init__.py",
            """
            import cuppa.modules.registration as _reg
            __all__ = _reg.get_module_list( __file__ )
            """,
    )
    _write(
            pkg / "leaf_a.py",
            """
            class LeafA:
                @classmethod
                def add_options(cls, add_option):
                    add_option('--leaf-a')
            """,
    )
    _write(
            pkg / "leaf_b.py",
            """
            class LeafB:
                @classmethod
                def add_options(cls, add_option):
                    add_option('--leaf-b')
            """,
    )
    nested = pkg / "nested"
    _write(
            nested / "__init__.py",
            """
            class NestedShouldNotRun:
                @classmethod
                def add_options(cls, add_option):
                    add_option('--nested-leaked')
            """,
    )
    # Leaf that imports the nested package — previously caused recursion when
    # registration walked every imported submodule attribute.
    _write(
            pkg / "leaf_imports_nested.py",
            f"""
            from {package_name} import nested  # noqa: F401

            class LeafImportsNested:
                @classmethod
                def add_options(cls, add_option):
                    add_option('--leaf-imports-nested')
            """,
    )
    return pkg


def test_all_package_walk_registers_leaves_skips_nested(tmp_path, monkeypatch):
    """``__all__`` children register; nested package dirs are not walked."""
    package_name = "reg_all_pkg"
    pkg = _make_all_package( tmp_path, package_name )
    monkeypatch.syspath_prepend( str( tmp_path ) )
    _purge_modules( package_name )

    recorded = []

    def add_option( flag, **_kwargs ):
        recorded.append( flag )

    registration.__call_classmethod_for_classes_in_module(
            None, package_name, str( tmp_path ), "add_options", add_option
    )

    assert sorted( recorded ) == [
            "--leaf-a",
            "--leaf-b",
            "--leaf-imports-nested",
    ]
    assert "--nested-leaked" not in recorded

    # Pathname contract: package load yields __init__.py even when already cached.
    module, pathname = registration.try_load_module(
            None, package_name, str( tmp_path )
    )
    assert module is not None
    assert Path( pathname ).resolve() == ( pkg / "__init__.py" ).resolve()
    _purge_modules( package_name )


def test_all_package_walk_works_when_pathname_is_package_directory(
        tmp_path, monkeypatch
):
    """Regression: ``imp``-style directory pathnames must still find ``__all__`` children.

    Before the 3.10 fix, ``dirname(package_dir)`` pointed at the parent of the
    package, so child modules were never loaded and option catalogs stayed empty.
    """
    package_name = "reg_imp_dir_pkg"
    pkg = _make_all_package( tmp_path, package_name )
    monkeypatch.syspath_prepend( str( tmp_path ) )
    _purge_modules( package_name )

    import importlib

    package_module = importlib.import_module( package_name )
    real_try_load = registration.try_load_module

    def try_load_returning_directory( package, name, path ):
        module, pathname = real_try_load( package, name, path )
        if name == package_name:
            # Simulate unfixed ``imp.find_module`` package result.
            return module, str( pkg )
        return module, pathname

    monkeypatch.setattr(
            registration, "try_load_module", try_load_returning_directory
    )

    recorded = []

    def add_option( flag, **_kwargs ):
        recorded.append( flag )

    registration.__call_classmethod_for_classes_in_module(
            None, package_name, str( tmp_path ), "add_options", add_option
    )

    assert "--leaf-a" in recorded
    assert "--leaf-b" in recorded
    assert "--leaf-imports-nested" in recorded
    assert "--nested-leaked" not in recorded
    assert package_module is sys.modules[ package_name ]
    _purge_modules( package_name )


def test_no_all_package_walks_only_direct_submodule_attributes(tmp_path, monkeypatch):
    """Without ``__all__``, only same-package submodule attrs are walked."""
    package_name = "reg_no_all_pkg"
    pkg = tmp_path / package_name
    _write( pkg / "__init__.py", "" )
    _write(
            pkg / "direct.py",
            """
            class Direct:
                @classmethod
                def add_options(cls, add_option):
                    add_option('--direct')
            """,
    )
    nested = pkg / "nested"
    _write(
            nested / "__init__.py",
            """
            class Nested:
                @classmethod
                def add_options(cls, add_option):
                    add_option('--nested')
            """,
    )
    # Import direct + nested + an unrelated stdlib module onto the package.
    _write(
            pkg / "__init__.py",
            f"""
            from {package_name} import direct as direct
            from {package_name} import nested as nested
            import json as json  # unrelated — must be ignored
            """,
    )

    monkeypatch.syspath_prepend( str( tmp_path ) )
    _purge_modules( package_name )

    recorded = []

    def add_option( flag, **_kwargs ):
        recorded.append( flag )

    registration.__call_classmethod_for_classes_in_module(
            None, package_name, str( tmp_path ), "add_options", add_option
    )

    assert recorded == ["--direct"]
    assert "--nested" not in recorded
    _purge_modules( package_name )
