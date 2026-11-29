
#          Copyright Jamie Allsop 2011-2024
# Distributed under the Boost Software License, Version 1.0.
#    (See accompanying file LICENSE_1_0.txt or copy at
#          http://www.boost.org/LICENSE_1_0.txt)

#-------------------------------------------------------------------------------
#   Registraion
#-------------------------------------------------------------------------------

import traceback

from cuppa.log import logger
from cuppa.colourise import as_notice, as_info


def get_module_list( path, base=None ):
    from os import listdir
    from re import match
    from os.path import dirname
    paths = listdir( dirname( path ) )

    def unique( seq ):
        seen = set()
        seen_add = seen.add
        return [ x for x in seq if x not in seen and not seen_add(x) ]

    return unique( [ base and '.'.join( [ base, f.replace('.py','') ] ) or f.replace('.py','') for f in paths for f in paths if match( r"[^_.~].*\.py$", f ) ] )


def add_to_env( module_name, env, *args ):
    __call_classmethod_for_classes_in_module( 'cuppa', module_name, __package('cuppa'), "add_to_env", env, *args )


def add_options( module_name ):
    # Route through Cuppa's wrapper so ``topics=`` / ``help_spec`` land in the
    # structured-help catalog (SCons still receives AddOption underneath).
    from cuppa.core import options as cuppa_options
    __call_classmethod_for_classes_in_module(
            'cuppa', module_name, __package('cuppa'), "add_options",
            cuppa_options.add_option,
    )


def get_options( module_name, env ):
    __call_classmethod_for_classes_in_module( 'cuppa', module_name, __package('cuppa'), "get_options", env )


def check_options( module_name, env ):
    """Ask modules whether the current CLI options are tenable.

    Optional classmethod beside ``add_options`` / ``get_options``. Implementations
    should only *read* ``env.get_option`` (no AddOption / argv rewrite) and raise
    an Options Error / ``StopError`` when flags they introduced are incompatible.
    Construct calls this after options are settled and before SConscript work.
    """
    __call_classmethod_for_classes_in_module(
            'cuppa', module_name, __package('cuppa'), "check_options", env,
    )


def init_env_for_variant( module_name, sconscript_exports ):
    __call_classmethod_for_classes_in_module( 'cuppa', module_name, __package('cuppa'), "init_env_for_variant", sconscript_exports )


#-------------------------------------------------------------------------------

import inspect
import sys
import logging


def try_load_module( package, name, path ):
    module = None
    pathname = None

    try:
        import imp
        try:
            filehandle, pathname, description = imp.find_module( name, path and [ path ] or None )
            try:
                try:
                    qualified_name = package and package + "." + name or name
                    module = sys.modules[ qualified_name ]
                except KeyError:
                    try:
                        module = imp.load_module( name, filehandle, pathname, description )
                        # print( "Load module [{}] from [{}]".format( str(module), str(pathname) ) )
                    except ImportError:
                        pass
            finally:
                if filehandle:
                    filehandle.close()
            # ``imp.find_module`` returns the package *directory* for packages;
            # callers (and ``dirname`` for child walks) expect ``__file__`` /
            # ``__init__.py`` the way importlib does on 3.12+.
            if module is not None:
                mod_file = getattr( module, "__file__", None )
                if mod_file:
                    pathname = mod_file
        except ImportError:
            pass

    except ImportError:
        import importlib
        try:
            qualified_name = package and package + "." + name or name
            module = sys.modules[ qualified_name ]
            # Already imported — still need ``__file__`` so callers can walk
            # sibling modules under the package directory (``__all__`` children).
            pathname = getattr( module, "__file__", None )
        except KeyError:
            spec = importlib.machinery.PathFinder.find_spec( name, path and [ path ] or None )
            if spec is not None:
                #try:
                module = importlib.util.module_from_spec( spec )
                # we shouldn't do this but review to be clear why
                # -> sys.modules[spec.name] = module
                spec.loader.exec_module( module )
                pathname = spec.origin
                #except ModuleNotFoundError:
                #    pass

    return module, pathname


def __package( name ):
    package = None

    try:
        import imp
        try:
            filehandle, pathname, description = imp.find_module( name, None )
            try:
                try:
                    sys.modules[ name ]
                except KeyError:
                    imp.load_module( name, filehandle, pathname, description )
                package = pathname
            finally:
                if filehandle:
                    filehandle.close()
        except ImportError:
            pass

    except ImportError:
        import importlib.util
        # ``imp`` is gone on modern Python; prefer the package search path so
        # ``add_options("variants")`` still finds ``cuppa.variants.*``.
        spec = importlib.util.find_spec( name )
        if spec is not None:
            locations = list( spec.submodule_search_locations or [] )
            if locations:
                package = locations[0]
            elif spec.origin:
                package = spec.origin

    return package


def __call_classmethod_for_classes_in_module( package, name, path, method, *args, **kwargs ):

    module, pathname = try_load_module( package, name, path )
    if module:
        from os.path import dirname, isdir
        # Packages like ``cuppa.variants`` / ``cuppa.dependencies`` expose
        # children via ``__all__`` / ``get_module_list`` without importing them
        # as attributes. Prefer that list so nested packages (e.g.
        # ``cuppa.dependencies.boost``) are not walked as option modules —
        # leaf modules often import them, which previously caused recursion.
        parent_package = package + "." + name if package else name
        # File pathnames → parent dir; package-dir pathnames (legacy ``imp``)
        # are already the child search root.
        if not pathname:
            child_path = path
        elif isdir( pathname ):
            child_path = pathname
        else:
            child_path = dirname( pathname )

        for member_name in dir( module ):
            member = getattr( module, member_name )
            if not inspect.isclass( member ):
                continue
            try:
                function = getattr( member, method )
                if callable( function ):
                    try:
                        function( *args, **kwargs )
                    except Exception as error:
                        if logger.isEnabledFor( logging.EXCEPTION ):
                            logger.error( "[{}] in [{}] failed with error [{}]".format( as_info(str(method)), as_notice(str(member)), as_info(str(error)) ) )
                            traceback.print_exc()
                        raise error
            except AttributeError:
                pass

        declared = [
                child_name for child_name in ( getattr( module, "__all__", () ) or () )
                if isinstance( child_name, str ) and not child_name.startswith( "_" )
        ]
        if declared:
            for child_name in declared:
                __call_classmethod_for_classes_in_module(
                        parent_package, child_name, child_path, method, *args, **kwargs
                )
            return

        # No ``__all__``: only walk direct submodule attributes that live under
        # this package path (ignore unrelated imports).
        if not getattr( module, "__path__", None ):
            return
        for member_name in dir( module ):
            member = getattr( module, member_name )
            if not inspect.ismodule( member ):
                continue
            member_file = getattr( member, "__file__", "" ) or ""
            if child_path and member_file and child_path not in member_file:
                continue
            member_package = getattr( member, "__package__", "" ) or ""
            if member_package != parent_package:
                # Nested packages (``parent.child.grandchild``) stay out.
                continue
            __call_classmethod_for_classes_in_module(
                    parent_package, member_name, child_path, method, *args, **kwargs
            )

#-------------------------------------------------------------------------------
