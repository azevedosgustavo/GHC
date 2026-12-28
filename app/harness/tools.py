"""Tool registry and execution of workspace reads and approved commands."""
import json
import os
import subprocess
import sys
import tempfile

from .sysTranslations import prompt

MAX_BYTES = 200 * 1024
COMMAND_TIMEOUT = 120
_REGISTRY = {}


def tool(name, description, parameters, mutating=False):
    def deco(fn):
        _REGISTRY[name] = {"fn": fn, "mutating": mutating, "schema": {
            "type": "function",
            "function": {"name": name, "description": description, "parameters": parameters}}}
        return fn
    return deco


class ToolError(Exception):
    pass


class OutsideWorkspace(ToolError):
    pass


def resolve(root, path):
    full = os.path.normcase(os.path.realpath(os.path.join(root, path)))
    r = os.path.normcase(os.path.realpath(root))
    if full != r and not full.startswith(r + os.sep):
        raise OutsideWorkspace(prompt("tool_outside_workspace", path=path))
    return os.path.realpath(os.path.join(root, path))


@tool("read_file", "Read workspace text only. Line numbers start at 1.",
      {"type": "object", "properties": {
          "path": {"type": "string"},
          "start_line": {"type": "integer", "description": "First line (default 1)"},
          "end_line": {"type": "integer", "description": "Last line (inclusive)"}},
       "required": ["path"]})
def read_file(root, path, start_line=1, end_line=None):
    full = resolve(root, path)
    if not os.path.isfile(full):
        raise ToolError(prompt("tool_file_not_found", path=path))
    with open(full, "rb") as f:
        data = f.read(MAX_BYTES + 1)
    truncated = len(data) > MAX_BYTES
    lines = data[:MAX_BYTES].decode("utf-8", "replace").splitlines()
    start = max(1, int(start_line or 1))
    end = int(end_line) if end_line else len(lines)
    out = "\n".join("%d: %s" % (i, l) for i, l in enumerate(lines[start - 1:end], start))
    return out + (prompt("tool_truncated_bytes", bytes=MAX_BYTES) if truncated else "")


@tool("list_dir", "List workspace entries only. Directories end in /.",
      {"type": "object", "properties": {"path": {"type": "string"}}})
def list_dir(root, path="."):
    full = resolve(root, path or ".")
    if not os.path.isdir(full):
        raise ToolError(prompt("tool_dir_not_found", path=path))
    return "\n".join(n + ("/" if os.path.isdir(os.path.join(full, n)) else "")
                     for n in sorted(os.listdir(full)))


def _decode_output(data):
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("oem" if sys.platform == "win32" else "utf-8", "replace")


def python_executable():
    if getattr(sys, "frozen", False):
        executable = os.path.join(os.path.dirname(sys.executable), "python-runtime", "python.exe")
        if not os.path.isfile(executable):
            raise ToolError(prompt("tool_python_not_found", path=executable))
        return executable
    return sys.executable


def _run_process(root, argv, input_data=None, env=None):
    if sys.platform != "win32":
        raise ToolError(prompt("tool_windows_only"))
    with tempfile.TemporaryFile() as output:
        try:
            options = {"input": input_data} if input_data is not None else {"stdin": subprocess.DEVNULL}
            result = subprocess.run(argv, cwd=root, env=env, stdout=output,
                                    stderr=subprocess.STDOUT, timeout=COMMAND_TIMEOUT,
                                    creationflags=0x08000000, **options)
        except subprocess.TimeoutExpired:
            raise ToolError(prompt("tool_timeout", seconds=COMMAND_TIMEOUT))
        output.seek(0)
        data = output.read(MAX_BYTES + 1)
    text = _decode_output(data[:MAX_BYTES])
    if len(data) > MAX_BYTES:
        text += prompt("tool_output_truncated", bytes=MAX_BYTES)
    return prompt("tool_exit_code", code=result.returncode, text=text)


def _run_command(root, executable, arguments, command):
    if not isinstance(command, str) or not command.strip():
        raise ToolError(prompt("tool_empty_command"))
    return _run_process(root, [executable] + arguments + [command])


def _python_env():
    env = os.environ.copy()
    if getattr(sys, "frozen", False):
        env["PYTHONHOME"] = os.path.join(os.path.dirname(sys.executable), "python-runtime")
    else:
        env.pop("PYTHONHOME", None)
    env.pop("PYTHONPATH", None)
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


@tool("run_python", "Run Python code, including requested file creation, with user privileges and no sandbox.",
      {"type": "object", "properties": {"code": {"type": "string"}}, "required": ["code"]},
      mutating=True)
def run_python(root, code):
    if not isinstance(code, str) or not code.strip():
        raise ToolError(prompt("tool_empty_python"))
    return _run_process(root, [python_executable(), "-u", "-"], code.encode("utf-8"), _python_env())


@tool("run_python_script", "Run a Python file with GHC's runtime, without a sandbox.",
      {"type": "object", "properties": {
          "path": {"type": "string"}, "args": {"type": "array", "items": {"type": "string"}}},
       "required": ["path"]}, mutating=True)
def run_python_script(root, path, args=None):
    if not isinstance(path, str) or not path.strip():
        raise ToolError(prompt("tool_empty_script_path"))
    if args is None:
        args = []
    if not isinstance(args, list) or not all(isinstance(item, str) for item in args):
        raise ToolError(prompt("tool_invalid_script_args"))
    full = os.path.abspath(os.path.join(root, path))
    if not os.path.isfile(full):
        raise ToolError(prompt("tool_script_not_found", path=full))
    return _run_process(root, [python_executable(), "-u", full] + args, env=_python_env())


COMMAND_PARAMS = {"type": "object", "properties": {"command": {"type": "string"}},
                  "required": ["command"]}


@tool("run_cmd", "Run a Windows CMD command with user privileges.",
      COMMAND_PARAMS, mutating=True)
def run_cmd(root, command):
    return _run_command(root, os.environ.get("COMSPEC", "cmd.exe"), ["/d", "/s", "/c"], command)


@tool("run_powershell", "Run a Windows PowerShell command with user privileges.",
      COMMAND_PARAMS, mutating=True)
def run_powershell(root, command):
    return _run_command(root, "powershell.exe", ["-NoProfile", "-NonInteractive", "-Command"], command)


def schemas(allow_mutating=False):
    return [t["schema"] for t in _REGISTRY.values() if allow_mutating or not t["mutating"]]


def is_mutating(name):
    return name in _REGISTRY and _REGISTRY[name]["mutating"]


def execute(root, name, arguments, allow_mutating=False, raise_outside=False):
    """Return text, optionally signaling a workspace denial to the chat loop."""
    if name not in _REGISTRY:
        return prompt("tool_unknown", name=name)
    if is_mutating(name) and not allow_mutating:
        return prompt("tool_blocked")
    try:
        args = json.loads(arguments) if arguments else {}
        if not isinstance(args, dict):
            raise ToolError(prompt("tool_invalid_args"))
        return _REGISTRY[name]["fn"](root, **args) or prompt("tool_empty_output")
    except OutsideWorkspace as e:
        if raise_outside:
            raise
        return prompt("tool_error", error=e)
    except (ToolError, TypeError, ValueError, OSError) as e:
        return prompt("tool_error", error=e)
