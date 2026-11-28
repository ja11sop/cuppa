
#          Copyright Jamie Allsop 2019-2024
# Distributed under the Boost Software License, Version 1.0.
#    (See accompanying file LICENSE_1_0.txt or copy at
#          http://www.boost.org/LICENSE_1_0.txt)

import sys
import threading
import platform
import subprocess
import re
import os
import six
import psutil
from cuppa.core.profiles_inventory_cli import inject_inventory_ignore_errors
from cuppa.utility.python2to3 import as_str, as_byte_str, Exception


class LineConsumer(object):

    _empty_str = as_byte_str("")

    def __init__( self, call_readline, processor=None ):
        self.call_readline = call_readline
        self.processor = processor

    def __call__( self ):
        for line in iter( self.call_readline, self._empty_str ):
            line = _decode_child_line( line )
            if line:
                if self.processor:
                    line = self.processor( line )
                if line:
                    _write_transcript( line )


class MaskSecrets(object):

    def __init__( self ):
        secret_regex = re.compile( r'.*TOKEN.*' )
        self.secrets = {}
        for key, val in six.iteritems(os.environ):
            if re.match( secret_regex, key ):
                value = as_str( val )
                # An empty value would make str.replace insert the key between every
                # character of the line. Unset variables are simply absent from os.environ.
                if value:
                    self.secrets[value] = key

    def mask( self, message ):
        for secret, mask in six.iteritems(self.secrets):
            message = message.replace( secret, mask )
        return message


# VT100: erase status-row debris before echoing a child pipe line. The SCons
# child paints sticky ``[....]`` on ``/dev/tty`` (WRAP_OFF); durable transcript
# often still rides this pipe. Without a leading clear, the echo appends onto
# the live caption (``…concepts.o   3/8 · [pass]…``) and truncates mid-token.
_ERASE_EOL = '\x1b[K'
_WRAP_ON = '\x1b[?7h'


def _launcher_echo_payload( line ):
    """One TTY write: optional status-row erase + the child line.

    Erase and content must be a single ``write``. A separate erase write leaves
    a window where the SCons child can repaint sticky ``[....]`` on
    ``/dev/tty`` (WRAP_OFF) before this process echoes; the following content
    then appends onto that caption and ``\\n`` commits a truncated sticky row
    into scrollback instead of overwriting it.
    """
    try:
        if sys.stdout.isatty() and not line.startswith( '\r' ):
            return '\r' + _ERASE_EOL + _WRAP_ON + line
    except Exception:
        pass
    return line


def _write_transcript( line ):
    """Copy one child line to this process.

    The child speaks UTF-8. This console may still be cp1252. A glyph it
    cannot encode must not end the transcript or kill the build.

    When this console is a TTY, erase the current row in the same write as the
    echoed line so a quiet/terse heartbeat caption on the same device cannot
    glue onto the echo.

    Always flush. Piped consumers (``| cat``, CI job logs) block-buffer
    stdout; without a flush the durable transcript sits invisible until the
    process exits — the same starvation ``CUPPA_STDOUT_IS_TTY=0`` is meant to
    fix in the SCons child.
    """
    payload = _launcher_echo_payload( line )
    try:
        sys.stdout.write( payload )
        try:
            sys.stdout.flush()
        except Exception:
            pass
        return
    except UnicodeEncodeError:
        pass
    encoding = getattr( sys.stdout, "encoding", None ) or "ascii"
    try:
        safe = payload.encode( encoding, errors="replace" ).decode( encoding, errors="replace" )
    except LookupError:
        safe = payload.encode( "ascii", errors="replace" ).decode( "ascii" )
    sys.stdout.write( safe )
    try:
        sys.stdout.flush()
    except Exception:
        pass


def _decode_child_line( line ):
    """Decode one pipe line. A bad byte must not end the transcript.

    The SCons child is asked for UTF-8. A tool can still write a legacy
    byte straight to the pipe. Replacing that byte keeps the rest of the
    line, including a terse ``[ok]``.
    """
    if isinstance( line, bytes ):
        return line.decode( "utf-8", errors="replace" )
    return as_str( line )


def restrict_cpus():
    process = psutil.Process()
    core_count = psutil.cpu_count()
    with process.oneshot():
        if core_count <= 2:
            process.cpu_affinity( list(range(core_count)) )
        elif core_count <=4:
            process.cpu_affinity( list(range(core_count-1)) )
        elif core_count <=16:
            process.cpu_affinity( list(range(core_count-2)) )
        elif core_count <=32:
            process.cpu_affinity( list(range(core_count-3)) )
        else:
            process.cpu_affinity( list(range(core_count-4)) )


def _abort_scons( process ):
    """Stop the inner SCons process. Used when Ctrl-C is pressed again."""
    if not process:
        return
    try:
        if process.poll() is not None:
            return
    except Exception:
        pass
    try:
        process.kill()
    except Exception:
        pass


def run_scons( args_list ):

    masker = MaskSecrets()
    #print "The following tokens will be masked in output {}".format( str( sorted( six.itervalues(masker.secrets) ) ) )

    process = None
    stderr_thread = None

    try:
        args_list = inject_inventory_ignore_errors( args_list )
        # --cuppa-mode is a session marker for the inner SCons process (not persisted).
        # Token masking of this process's stdout/stderr is the pipe below, not that flag.
        args_list = ['scons'] + args_list + ['--cuppa-mode']

        from cuppa.utility.parallelism import argv_requests_parallel
        if argv_requests_parallel( args_list ):
            restrict_cpus()

        stdout_processor = masker.mask
        stderr_processor = masker.mask

        kwargs = {}
        kwargs['stdout']    = subprocess.PIPE
        kwargs['stderr']    = subprocess.PIPE
        kwargs['close_fds'] = platform.system() == "Windows" and False or True

        use_shell = False
        # Copy so the child's UTF-8 stdio does not stick to this process.
        # A Windows pipe would otherwise encode the terse middle dot as
        # cp1252, and the reader, which expects UTF-8, would stop there.
        propagated_env = os.environ.copy()
        propagated_env["PYTHONIOENCODING"] = "utf-8"
        # Child stdout is a pipe; without this Python may block-buffer durable
        # lines and CI logs look hung until the process exits (cascade nests
        # already set the same). Explicit flushes cover Cuppa writers; this
        # hardens anything that still uses print / unflushed stdout.
        propagated_env.setdefault( "PYTHONUNBUFFERED", "1" )
        # Glyphs follow the console the wrapper is writing to. The child's
        # own stdout is the UTF-8 pipe, which would otherwise look capable
        # of box drawing that this console cannot print.
        console_encoding = getattr( sys.stdout, "encoding", None )
        if console_encoding:
            propagated_env["CUPPA_CONSOLE_ENCODING"] = console_encoding
        # Inner SCons opens /dev/tty for the quiet heartbeat / owned durable
        # lines. Preserve outermost ``CUPPA_STDOUT_IS_TTY`` through nested cuppa
        # (cascade); see ``terminal.resolve_cuppa_stdout_is_tty``.
        from cuppa.utility.terminal import (
                progress_tty_popen_kwargs,
                resolve_cuppa_stdout_is_tty,
        )
        try:
            outer_tty = bool( sys.stdout.isatty() )
        except Exception:
            outer_tty = False
        propagated_env["CUPPA_STDOUT_IS_TTY"] = resolve_cuppa_stdout_is_tty(
                environ=propagated_env,
                stdout_is_tty=outer_tty,
        )
        # Keep an open progress tty fd into the SCons child (and onward into
        # cascade nests via pass_fds). Path-only CUPPA_PROGRESS_TTY is not
        # enough after start_new_session loses the controlling terminal.
        try:
            tty_kwargs, propagated_env = progress_tty_popen_kwargs(
                    propagated_env
            )
            if tty_kwargs:
                kwargs.update( tty_kwargs )
                # pass_fds forces close_fds=True; drop the explicit flag so
                # Popen does not see conflicting kwargs on older Pythons.
                kwargs.pop( 'close_fds', None )
        except Exception:
            pass

        process = subprocess.Popen(
            use_shell and " ".join(args_list) or args_list,
            **dict( kwargs, shell=use_shell, env=propagated_env )
        )

        stderr_consumer = LineConsumer( process.stderr.readline, stderr_processor )
        stdout_consumer = LineConsumer( process.stdout.readline, stdout_processor )

        stderr_thread = threading.Thread( target=stderr_consumer )
        stderr_thread.start()
        # The first Ctrl-C is delivered to this process and to SCons. SCons
        # stops scheduling new tasks; the inner handler signals remembered
        # children (delegates included) to stop and waits for that drain.
        # Keep reading so the pipe is not stuck full. A second Ctrl-C hard-
        # stops stubborn children; a third stops SCons outright.
        interrupts = 0
        while True:
            try:
                stdout_consumer()
                break
            except KeyboardInterrupt:
                interrupts += 1
                if interrupts >= 3:
                    _abort_scons( process )
                    break
        stderr_thread.join()

        process.wait()
        return process.returncode

    except Exception:
        if process:
            try:
                process.kill()
            except Exception:
                pass
            try:
                process.wait()
            except Exception:
                pass
            code = process.returncode
            if stderr_thread:
                stderr_thread.join()
            return code if code is not None else 1
        if stderr_thread:
            stderr_thread.join()
        return 1

    except KeyboardInterrupt:
        _abort_scons( process )
        if process:
            try:
                process.wait()
            except Exception:
                pass
        if stderr_thread:
            stderr_thread.join()
        return process.returncode if process else 1

    return 1


def main():
    from cuppa.version import (
            argv_list_format,
            argv_offline,
            argv_wants_info,
            report_info,
    )
    from cuppa.core.help_topics import (
            argv_for_sconstruct_help,
            argv_wants_scons_flat_help,
            help_needs_sconstruct,
            parse_help_argv,
            render_help_request,
            write_scons_help_discoverability_trailer,
    )
    args = sys.argv[1:]
    if argv_wants_info( args ):
        report_info(
                offline=argv_offline( args ),
                list_format=argv_list_format( args ),
        )
        sys.exit( 0 )
    help_request = parse_help_argv( args )
    if help_request is not None:
        kind, payload = help_request
        # Index and ``project`` need tip cuppa.add_option registrations from
        # the SConstruct — fall through into SCons with -D; construct.run
        # exits after rendering once those flags exist. Index only falls
        # through when an SConstruct is reachable.
        if help_needs_sconstruct( kind, payload ):
            args = argv_for_sconstruct_help( args, help_request )
            sys.argv = [ sys.argv[0] ] + args
            sys.exit( run_scons( args ) )
        sys.exit( render_help_request( kind, payload ) )
    code = run_scons( args )
    # Piggyback on SCons' flat dump: coloured pointer to structured help.
    if argv_wants_scons_flat_help( args ):
        write_scons_help_discoverability_trailer()
    sys.exit( code )


if __name__ == "__main__":
    main()
