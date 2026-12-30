# -*- coding: utf-8 -*-
"""Lean 4 helpers for CryptoMath: static source audit and real Lean/Lake checks.

Two different things live here, and the difference matters:

* ``build_lean_audit`` is a *static* scan of Lean source text.  It uses regular
  expressions and line scans only; it never invokes Lean and never checks a
  proof.  It flags proof gaps (``sorry``/``admit``), trusted/escape tokens
  (``axiom``, ``constant``, ``unsafe``, ``native_decide``, ``#eval``,
  ``run_cmd``), counts declarations, lists ``#print axioms`` targets, and
  checks block-comment balance.  Because it is text-based, other audit checks may match words
  inside comments or strings, and a clean audit is not evidence that a file
  compiles.
* ``build_lean_check`` runs a real Lean 4 / Lake command from a toolchain that
  is already installed on the user's machine (modes ``lean``,
  ``lake-env-lean``, ``lake-build``).  In file modes, exit code 0 means Lean
  accepted the file; in ``lake-build`` it means the project build succeeded
  (the given file is not individually checked).  Either way there may still
  be ``sorry``/``admit`` warnings or extra axioms; pair it with the audit and
  with ``#print axioms <theorem>``.

No auto-install: this module never downloads or installs Lean, elan, Lake,
Mathlib, or any other toolchain component.  It only discovers binaries the
user already has (explicit argument, environment variables
``CRYPTOMATH_LEAN_BIN``/``LEAN_BIN`` and ``CRYPTOMATH_LAKE_BIN``/``LAKE_BIN``,
``PATH``, and ``~/.elan/bin``) and reports a clear error when none is found.

Trust boundary: Lean elaboration can execute code (``#eval``, custom
elaborators, ``run_cmd``, ...).  Only check trusted Lean files.  Commands are
started directly from an argv list with ``shell=False`` and a hard wall-clock
timeout, and the whole process tree is terminated when the timeout expires.
This module never invokes a shell: ``cmd.exe`` is never called and
``.cmd``/``.bat`` wrappers are rejected with an error.  For tests and local
wrappers, a ``.py`` file passed as ``lean_bin``/``lake_bin`` is run as
``[sys.executable, script, ...]``; real ``.exe``/POSIX binaries run directly.
Environment-variable values are never echoed in missing-toolchain errors.
"""
from __future__ import annotations

import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from typing import Any, Dict, List, Optional, Tuple


AUDIT_MAX_FILE_BYTES = 1_000_000
AUDIT_MAX_SOURCE_CHARS = 200_000
FINDINGS_CAP = 40
SNIPPET_CHARS = 160
CHECK_OUTPUT_CAP = 20_000
TIMEOUT_MIN = 5
TIMEOUT_MAX = 120
DEFAULT_TIMEOUT_SEC = 30
VERSION_TIMEOUT_SEC = 10
MAX_BIN_ARG_CHARS = 500

DECL_KINDS: Tuple[str, ...] = (
    "theorem", "lemma", "def", "abbrev", "structure", "inductive", "class",
    "instance", "example", "opaque", "axiom", "constant",
)
PROOF_TOKENS: Tuple[str, ...] = ("sorry", "admit")
TRUSTED_TOKENS: Tuple[str, ...] = (
    "axiom", "constant", "unsafe", "native_decide", "#eval", "run_cmd",
)
TOKEN_ORDER: Tuple[str, ...] = PROOF_TOKENS + TRUSTED_TOKENS

LEAN_MODES: Tuple[str, ...] = ("lean", "lake-env-lean", "lake-build")
LEAN_ENV_NAMES: Tuple[str, ...] = ("CRYPTOMATH_LEAN_BIN", "LEAN_BIN")
LAKE_ENV_NAMES: Tuple[str, ...] = ("CRYPTOMATH_LAKE_BIN", "LAKE_BIN")
BATCH_SUFFIXES: Tuple[str, ...] = (".cmd", ".bat")
TASKKILL_TIMEOUT_SEC = 5
KILL_WAIT_SEC = 0.25


def _token_pattern(tag: str) -> "re.Pattern[str]":
    # ``\b#eval\b`` cannot match at the start of a line because ``#`` is not a
    # word character, so #eval gets an explicit left-hand guard instead.
    if tag == "#eval":
        return re.compile(r"(?<![A-Za-z0-9_'])#eval\b")
    return re.compile(r"\b" + re.escape(tag) + r"\b")


TOKEN_PATTERNS: List[Tuple[str, "re.Pattern[str]"]] = [
    (tag, _token_pattern(tag)) for tag in TOKEN_ORDER
]

# Line-start declaration: any mix of attributes (``@[...]``) and modifiers,
# then one declaration keyword.  Comments/strings are not special-cased (this
# is a static scan), and a block-comment line that starts with a keyword will
# be counted as a declaration.
_DECL_RE = re.compile(
    r"^[ \t]*(?:@\[[^\]]*\][ \t]*|"
    r"(?:private|protected|noncomputable|partial|unsafe)\b[ \t]*)*"
    r"(theorem|lemma|def|abbrev|structure|inductive|class|instance|example|"
    r"opaque|axiom|constant)\b"
)
_PRINT_AXIOMS_RE = re.compile(r"#print\s+axioms\s+([A-Za-z0-9_.']+)")


_GAP_SCAN_RE = re.compile(
    r'--[^\r\n]*|/-|r(?P<hashes>#+)".*?"(?P=hashes)|"(?:\\.|[^"\\])*"',
    re.DOTALL,
)
_BLOCK_DELIMITER_RE = re.compile(r"/-|-/")


def _mask_gap_scan_literals(text: str) -> str:
    """Mask comments and strings while preserving positions and line breaks."""
    pieces: List[str] = []
    offset = 0
    while True:
        match = _GAP_SCAN_RE.search(text, offset)
        if match is None:
            pieces.append(text[offset:])
            return "".join(pieces)
        pieces.append(text[offset:match.start()])
        end = match.end()
        if match.group() == "/-":
            depth = 1
            for delimiter in _BLOCK_DELIMITER_RE.finditer(text, end):
                depth += 1 if delimiter.group() == "/-" else -1
                if depth == 0:
                    end = delimiter.end()
                    break
            else:
                end = len(text)
        pieces.append(re.sub(r"\S", " ", text[match.start():end]))
        offset = end


# ---------------------------------------------------------------------------
# Static audit
# ---------------------------------------------------------------------------

def build_lean_audit(args: Dict[str, Any]) -> str:
    """Statically audit Lean 4 source (one of ``file`` or ``source``).

    Raises ``ValueError`` for invalid arguments.  This is a regex/line scan,
    not a proof checker, and it does not invoke Lean or any other process.
    """
    if not isinstance(args, dict):
        raise ValueError("Arguments must be an object with 'file' or 'source'.")
    file_value = args.get("file")
    source_value = args.get("source")
    if file_value is not None and source_value is not None:
        raise ValueError("Provide exactly one of 'file' or 'source', not both.")
    if file_value is None and source_value is None:
        raise ValueError("Provide exactly one of 'file' or 'source'.")

    if file_value is not None:
        if not isinstance(file_value, str):
            raise ValueError("'file' must be a string path to a .lean file.")
        if not file_value.strip():
            raise ValueError("'file' must not be empty.")
        resolved = os.path.abspath(file_value)
        if not os.path.exists(resolved):
            raise ValueError("Lean file not found: " + resolved)
        if not os.path.isfile(resolved):
            raise ValueError("Path is not a regular file: " + resolved)
        if os.path.splitext(resolved)[1].lower() != ".lean":
            raise ValueError("Lean file must have a .lean extension: " + resolved)
        try:
            size = os.path.getsize(resolved)
        except OSError as exc:
            raise ValueError("Could not stat Lean file " + resolved + ": " + str(exc))
        if size > AUDIT_MAX_FILE_BYTES:
            raise ValueError(
                "Lean file is too large (" + str(size) + " bytes); the audit limit is "
                + str(AUDIT_MAX_FILE_BYTES) + " bytes."
            )
        try:
            with open(resolved, "rb") as handle:
                raw = handle.read()
        except OSError as exc:
            raise ValueError("Could not read Lean file " + resolved + ": " + str(exc))
        byte_count = len(raw)
        # utf-8-sig keeps a leading BOM out of the first line; the full raw
        # byte count above is still what gets reported.
        text = raw.decode("utf-8-sig", errors="replace")
        display_name = os.path.basename(resolved)
        source_display = resolved
    else:
        if not isinstance(source_value, str):
            raise ValueError("'source' must be a string of Lean source.")
        if len(source_value) > AUDIT_MAX_SOURCE_CHARS:
            raise ValueError(
                "Lean source is too long (" + str(len(source_value))
                + " characters); the audit limit is " + str(AUDIT_MAX_SOURCE_CHARS)
                + " characters."
            )
        text = source_value
        byte_count = len(source_value.encode("utf-8", errors="replace"))
        display_name = "<inline source>"
        source_display = "<inline source>"

    lines = text.splitlines()
    gap_scan_lines = _mask_gap_scan_literals(text).splitlines()

    counts: Dict[str, int] = {tag: 0 for tag in TOKEN_ORDER}
    decl_counts: Dict[str, int] = {kind: 0 for kind in DECL_KINDS}
    all_findings: List[Tuple[int, str, str]] = []

    for line_no, line in enumerate(lines, 1):
        snippet = line.strip()[:SNIPPET_CHARS]
        for tag, pattern in TOKEN_PATTERNS:
            scan_line = gap_scan_lines[line_no - 1] if tag in PROOF_TOKENS else line
            occurrences = len(pattern.findall(scan_line))
            if occurrences:
                counts[tag] += occurrences
                for _ in range(occurrences):
                    all_findings.append((line_no, tag, snippet))
        match = _DECL_RE.match(line)
        if match:
            decl_counts[match.group(1)] += 1

    targets: List[str] = []
    seen_targets = set()
    for match in _PRINT_AXIOMS_RE.finditer(text):
        target = match.group(1)
        if target not in seen_targets:
            seen_targets.add(target)
            targets.append(target)

    open_comments = text.count("/-")
    close_comments = text.count("-/")
    if open_comments == close_comments:
        balance_line = "- block-comment balance: ok (open=%d, close=%d)" % (
            open_comments, close_comments,)
    else:
        balance_line = "- block-comment balance: UNBALANCED (open=%d, close=%d)" % (
            open_comments, close_comments,)

    decl_line = "- declarations: " + ", ".join(
        kind + "=" + str(decl_counts[kind]) for kind in DECL_KINDS
    )
    gap_line = "- proof-gap tokens: sorry=%d, admit=%d" % (counts["sorry"], counts["admit"])
    trusted_line = "- trusted/escape tokens: " + ", ".join(
        tag + "=" + str(counts[tag]) for tag in TRUSTED_TOKENS
    )
    targets_line = "- #print axioms targets: " + (", ".join(targets) if targets else "(none)")

    out: List[str] = [
        "# Lean 4 static audit — " + display_name,
        "",
        "- source: " + source_display,
        "- lines: %d; bytes: %d" % (len(lines), byte_count),
        decl_line,
        gap_line,
        trusted_line,
        balance_line,
        targets_line,
        "",
        "## Verdict",
    ]
    if counts["sorry"] + counts["admit"] > 0:
        out.append(
            "- PROOF GAPS FOUND: sorry/admit tokens are present; the file is NOT fully proved."
        )
    else:
        out.append("- No sorry/admit tokens found (static scan only).")
    trusted_hits = [
        tag + "=" + str(counts[tag]) for tag in TRUSTED_TOKENS if counts[tag] > 0
    ]
    if trusted_hits:
        out.append(
            "- Trusted/escape tokens found: " + ", ".join(trusted_hits)
            + "; review each before calling anything verified."
        )
    else:
        out.append(
            "- No axiom/constant/unsafe/native_decide/#eval/run_cmd tokens found."
        )
    out.append(
        "- Static scan only: this does not compile the file. Other audit checks may match words inside comments or strings. "
        "Use `lean_check` for actual Lean/Lake verification; include `#print axioms <theorem>` and inspect its output."
    )
    out.extend(["", "## Findings (file:line)"])
    if not all_findings:
        out.append("- No flagged tokens found.")
    else:
        for line_no, tag, snippet in all_findings[:FINDINGS_CAP]:
            out.append("- L%d: [%s] %s" % (line_no, tag, snippet))
        remaining = len(all_findings) - FINDINGS_CAP
        if remaining > 0:
            out.append("- ... and %d more flagged occurrence(s)" % remaining)
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Real Lean / Lake check
# ---------------------------------------------------------------------------

def _bin_argument(args: Dict[str, Any], key: str) -> Optional[str]:
    value = args.get(key)
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("'" + key + "' must be a string path or command name.")
    value = value.strip()
    if not value:
        raise ValueError("'" + key + "' must not be empty.")
    if len(value) > MAX_BIN_ARG_CHARS:
        raise ValueError(
            "'" + key + "' must be at most " + str(MAX_BIN_ARG_CHARS) + " characters."
        )
    return value



def _resolve_executable(value: str) -> Optional[str]:
    """Resolve a command name via PATH first, else an existing file path."""
    if not value:
        return None
    found = shutil.which(value)
    if found:
        return os.path.abspath(found)
    if os.path.isfile(value):
        return os.path.abspath(value)
    return None


def _env_value(name: str) -> Optional[str]:
    value = os.environ.get(name)
    if value is None:
        return None
    value = value.strip()
    return value or None


def _missing_lean_message(source_name: Optional[str]) -> str:
    if source_name:
        detail = (
            ": " + source_name + " is set but did not resolve to an existing executable."
        )
    else:
        detail = ": no `lean` executable was found on PATH or in ~/.elan/bin."
    return (
        "Lean toolchain not found" + detail
        + " Install Lean 4 (for example with elan) and make sure `lean` is on PATH, "
        "or set CRYPTOMATH_LEAN_BIN to the full path of the lean executable. "
        "The plugin never installs Lean, elan, Mathlib, or any toolchain component."
    )


def _missing_lake_message(source_name: Optional[str]) -> str:
    if source_name:
        detail = (
            ": " + source_name + " is set but did not resolve to an existing executable."
        )
    else:
        detail = (
            ": no `lake` executable was found (next to a resolvable lean, on PATH, "
            "or in ~/.elan/bin)."
        )
    return (
        "Lake toolchain not found" + detail
        + " Install Lean 4 (which includes Lake; for example with elan) and make sure "
        "`lake` is on PATH, or set CRYPTOMATH_LAKE_BIN to the full path of the lake executable. "
        "The plugin never installs Lean, elan, Lake, Mathlib, or any toolchain component."
    )


def _batch_wrapper_message(tool: str, arg_name: str, env_names: Tuple[str, ...]) -> str:
    return (
        tool + " resolved to a .cmd/.bat batch wrapper, which is not supported: this plugin "
        "never invokes cmd.exe. Point " + arg_name + " (or " + " / ".join(env_names)
        + ") to the real " + tool + ".exe supplied by the Lean toolchain instead of a "
        ".cmd/.bat shim."
    )


def _reject_batch_wrapper(
    tool: str, executable: str, arg_name: str, env_names: Tuple[str, ...]
) -> str:
    if os.path.splitext(executable)[1].lower() in BATCH_SUFFIXES:
        raise ValueError(_batch_wrapper_message(tool, arg_name, env_names))
    return executable


def _discover_lean(explicit: Optional[str]) -> str:
    if explicit:
        found = _resolve_executable(explicit)
        if found:
            return _reject_batch_wrapper("lean", found, "lean_bin", LEAN_ENV_NAMES)
        raise ValueError(_missing_lean_message("lean_bin"))
    for env_name in LEAN_ENV_NAMES:
        value = _env_value(env_name)
        if value:
            found = _resolve_executable(value)
            if found:
                return _reject_batch_wrapper("lean", found, "lean_bin", LEAN_ENV_NAMES)
            raise ValueError(_missing_lean_message(env_name))
    found = shutil.which("lean")
    if found:
        return _reject_batch_wrapper(
            "lean", os.path.abspath(found), "lean_bin", LEAN_ENV_NAMES
        )
    home = os.path.expanduser("~")
    names = ("lean", "lean.exe") if os.name == "nt" else ("lean",)
    for name in names:
        candidate = os.path.join(home, ".elan", "bin", name)
        if os.path.isfile(candidate):
            return _reject_batch_wrapper(
                "lean", os.path.abspath(candidate), "lean_bin", LEAN_ENV_NAMES
            )
    raise ValueError(_missing_lean_message(None))


def _lean_hint_executable(explicit: Optional[str]) -> Optional[str]:
    """Best-effort lean path used only to look for a sibling lake; never raises."""
    candidates: List[str] = []
    if explicit:
        candidates.append(explicit)
    for env_name in LEAN_ENV_NAMES:
        value = _env_value(env_name)
        if value:
            candidates.append(value)
    for value in candidates:
        try:
            found = _resolve_executable(value)
        except OSError:
            found = None
        if found:
            return found
    return None


def _discover_lake(explicit: Optional[str], lean_hint: Optional[str]) -> str:
    if explicit:
        found = _resolve_executable(explicit)
        if found:
            return _reject_batch_wrapper("lake", found, "lake_bin", LAKE_ENV_NAMES)
        raise ValueError(_missing_lake_message("lake_bin"))
    for env_name in LAKE_ENV_NAMES:
        value = _env_value(env_name)
        if value:
            found = _resolve_executable(value)
            if found:
                return _reject_batch_wrapper("lake", found, "lake_bin", LAKE_ENV_NAMES)
            raise ValueError(_missing_lake_message(env_name))
    names = ("lake", "lake.exe") if os.name == "nt" else ("lake",)
    hint = _lean_hint_executable(lean_hint)
    if hint:
        lean_dir = os.path.dirname(hint)
        for name in names:
            candidate = os.path.join(lean_dir, name)
            if os.path.isfile(candidate):
                return _reject_batch_wrapper(
                    "lake", os.path.abspath(candidate), "lake_bin", LAKE_ENV_NAMES
                )
    found = shutil.which("lake")
    if found:
        return _reject_batch_wrapper(
            "lake", os.path.abspath(found), "lake_bin", LAKE_ENV_NAMES
        )
    home = os.path.expanduser("~")
    for name in names:
        candidate = os.path.join(home, ".elan", "bin", name)
        if os.path.isfile(candidate):
            return _reject_batch_wrapper(
                "lake", os.path.abspath(candidate), "lake_bin", LAKE_ENV_NAMES
            )
    raise ValueError(_missing_lake_message(None))


def _exec_argv(executable: str, arguments: List[str]) -> List[str]:
    """Build the argv used to launch ``executable`` with ``arguments``.

    ``.py`` wrappers (used by tests and local wrappers) run under this Python
    interpreter; everything else is launched directly.  ``.cmd``/``.bat`` files
    are rejected during discovery and never reach this function.
    """
    if os.path.splitext(executable)[1].lower() == ".py":
        return [sys.executable, executable] + list(arguments)
    return [executable] + list(arguments)


def _display_command(argv: List[str]) -> str:
    parts: List[str] = []
    for item in argv:
        if item == "" or any(ch.isspace() for ch in item) or '"' in item:
            parts.append('"' + item.replace('"', '\\"') + '"')
        else:
            parts.append(item)
    return " ".join(parts)


def _terminate_process_tree(proc: "subprocess.Popen[str]") -> None:
    """Kill the process and its descendants; best effort, never raises."""
    if os.name == "nt":
        system_root = os.environ.get("SystemRoot", r"C:\Windows")
        taskkill = os.path.join(system_root, "System32", "taskkill.exe")
        if not os.path.isfile(taskkill):
            taskkill = shutil.which("taskkill") or "taskkill"
        try:
            subprocess.run(
                [taskkill, "/F", "/T", "/PID", str(proc.pid)],
                shell=False,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=TASKKILL_TIMEOUT_SEC,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired, ValueError):
            pass
        try:
            proc.kill()
        except OSError:
            pass
        return
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except (OSError, ValueError):
        pass
    try:
        proc.kill()
    except OSError:
        pass


def _run_process(argv: List[str], cwd: Optional[str], timeout_sec: int) -> "subprocess.CompletedProcess[str]":
    """Run without pipes so descendants cannot delay timeout cleanup."""
    popen_kwargs: Dict[str, Any] = {
        "cwd": cwd,
        "shell": False,
        "stdin": subprocess.DEVNULL,
    }
    if os.name == "nt":
        popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        popen_kwargs["start_new_session"] = True

    with tempfile.TemporaryFile(mode="w+t", encoding="utf-8", errors="replace") as stdout:
        with tempfile.TemporaryFile(mode="w+t", encoding="utf-8", errors="replace") as stderr:
            proc = subprocess.Popen(argv, stdout=stdout, stderr=stderr, **popen_kwargs)
            try:
                proc.wait(timeout=timeout_sec)
            except subprocess.TimeoutExpired:
                _terminate_process_tree(proc)
                try:
                    proc.wait(timeout=KILL_WAIT_SEC)
                except subprocess.TimeoutExpired:
                    pass
                raise
            stdout.seek(0)
            stderr.seek(0)
            return subprocess.CompletedProcess(argv, proc.returncode, stdout.read(), stderr.read())


def _probe_version(executable: str, cwd: str) -> Optional[str]:
    """Best-effort first non-empty line of ``<tool> --version`` (10 s)."""
    try:
        proc = _run_process(_exec_argv(executable, ["--version"]), cwd, VERSION_TIMEOUT_SEC)
    except (subprocess.TimeoutExpired, OSError):
        return None
    text = (proc.stdout or "") + "\n" + (proc.stderr or "")
    for line in text.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped[:300]
    return None


def build_lean_check(args: Dict[str, Any]) -> str:
    """Run a real Lean 4 / Lake check with an already-installed toolchain.

    Modes: ``lean`` runs ``lean <file>`` in the file's directory;
    ``lake-env-lean`` runs ``lake env lean <file>`` in ``project_root``;
    ``lake-build`` runs ``lake build`` in ``project_root``.  Raises
    ``ValueError`` for invalid input, a missing toolchain, or a timeout.
    Nothing is installed, no shell or ``cmd.exe`` is used, ``.cmd``/``.bat``
    wrappers are rejected, and a ``.py`` wrapper is run with this Python
    interpreter.  Lake modes resolve Lake independently of Lean.
    """
    if not isinstance(args, dict):
        raise ValueError("Arguments must be an object.")
    file_value = args.get("file")
    if not isinstance(file_value, str) or not file_value.strip():
        raise ValueError("'file' is required and must be a string path to an existing .lean file.")
    file_path = os.path.abspath(file_value)
    if not os.path.exists(file_path):
        raise ValueError("Lean file not found: " + file_path)
    if not os.path.isfile(file_path):
        raise ValueError("Path is not a regular file: " + file_path)
    if os.path.splitext(file_path)[1].lower() != ".lean":
        raise ValueError("Lean file must have a .lean extension: " + file_path)

    mode = args.get("mode", "lean")
    if mode is None:
        mode = "lean"
    if not isinstance(mode, str) or mode not in LEAN_MODES:
        raise ValueError(
            "'mode' must be one of: lean, lake-env-lean, lake-build (got " + repr(mode) + ")."
        )

    timeout_sec = args.get("timeout_sec", DEFAULT_TIMEOUT_SEC)
    if timeout_sec is None:
        timeout_sec = DEFAULT_TIMEOUT_SEC
    if isinstance(timeout_sec, bool) or not isinstance(timeout_sec, int):
        raise ValueError("'timeout_sec' must be an integer between 5 and 120 seconds.")
    if timeout_sec < TIMEOUT_MIN or timeout_sec > TIMEOUT_MAX:
        raise ValueError(
            "'timeout_sec' must be between " + str(TIMEOUT_MIN) + " and "
            + str(TIMEOUT_MAX) + " seconds (got " + str(timeout_sec) + ")."
        )

    lean_arg = _bin_argument(args, "lean_bin")
    lake_arg = _bin_argument(args, "lake_bin")

    project_root: Optional[str] = None
    if mode in ("lake-env-lean", "lake-build"):
        project_value = args.get("project_root")
        if not isinstance(project_value, str) or not project_value.strip():
            raise ValueError(
                "'project_root' is required for mode '" + mode
                + "' and must be the Lake project root directory."
            )
        project_root = os.path.abspath(project_value)
        if not os.path.isdir(project_root):
            raise ValueError("Lake project_root is not a directory: " + project_root)
        has_lakefile = (
            os.path.isfile(os.path.join(project_root, "lakefile.lean"))
            or os.path.isfile(os.path.join(project_root, "lakefile.toml"))
        )
        if not has_lakefile:
            raise ValueError(
                "Lake project_root must contain lakefile.lean or lakefile.toml: " + project_root
            )

    if mode == "lean":
        lean_exe = _discover_lean(lean_arg)
        cwd = os.path.dirname(file_path) or os.getcwd()
        base_argv = [lean_exe, file_path]
        probe_exe = lean_exe
    else:
        if project_root is None:
            raise ValueError(
                "'project_root' is required for mode '" + mode
                + "' and must be the Lake project root directory."
            )
        lake_exe = _discover_lake(lake_arg, lean_arg)
        cwd = project_root
        if mode == "lake-env-lean":
            base_argv = [lake_exe, "env", "lean", file_path]
        else:
            base_argv = [lake_exe, "build"]
        probe_exe = lake_exe

    version = _probe_version(probe_exe, cwd) or "(version unavailable)"
    run_argv = _exec_argv(base_argv[0], base_argv[1:])

    started = time.monotonic()
    try:
        proc = _run_process(run_argv, cwd, timeout_sec)
    except subprocess.TimeoutExpired:
        raise ValueError("Lean check timed out after " + str(timeout_sec) + "s")
    except OSError as exc:
        raise ValueError("Could not start the Lean command: " + str(exc))
    duration_sec = time.monotonic() - started

    exit_code = proc.returncode if proc.returncode is not None else -1
    if exit_code == 0:
        status = "PASS (Lean exited 0)"
    else:
        status = "FAIL (Lean exited with code " + str(exit_code) + ")"

    stdout = proc.stdout or ""
    stderr = proc.stderr or ""
    combined = stdout
    if stderr.strip():
        combined = combined + "\n--- stderr ---\n" + stderr
    combined = combined.strip()
    if not combined:
        combined = "(no output)"
    elif len(combined) > CHECK_OUTPUT_CAP:
        # The cap includes the truncation note itself.
        note = "\n... [output truncated at " + str(CHECK_OUTPUT_CAP) + " characters]"
        combined = combined[:CHECK_OUTPUT_CAP - len(note)] + note

    # Never let output containing backtick runs close the Markdown fence early.
    fence_length = 3
    for run in re.findall(r"`+", combined):
        fence_length = max(fence_length, len(run) + 1)
    fence = "`" * fence_length

    out: List[str] = [
        "# Lean 4 check — " + os.path.basename(file_path),
        "",
        "- mode: " + mode,
        "- command: `" + _display_command(run_argv) + "`",
        "- working directory: " + cwd,
        "- toolchain: " + version,
        "- exit code: " + str(exit_code),
        "- status: " + status,
        "- duration_sec: %.2f" % duration_sec,
        "",
        "## Output",
        "",
        fence + "text",
        combined,
        fence,
        "",
        "## Notes",
    ]
    if mode == "lake-build":
        out.append(
            "- Exit code 0 means `lake build` succeeded for the project; this mode does not "
            "individually check the given .lean file. Targets may still contain `sorry`/`admit` "
            "warnings or extra axioms: run `lean_audit` on relevant files and inspect `#print axioms` output."
        )
    else:
        out.append(
            "- Exit code 0 means Lean accepted the file, but it may still contain `sorry`/`admit` "
            "warnings or extra axioms. Run `lean_audit` and include `#print axioms <theorem>` in "
            "the file; check the output for `sorryAx`, `Lean.ofReduceBool`, or custom axioms."
        )
    out.append(
        "- Lean elaboration can execute code (`#eval`, custom elaborators, `run_cmd`); run only "
        "trusted Lean files and projects. The runner uses a timeout and never installs Lean."
    )
    return "\n".join(out)
