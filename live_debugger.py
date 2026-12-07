from __future__ import annotations

import contextlib
import io
import linecache
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any, Callable

EventCallback = Callable[[dict[str, Any]], None]


def safe(value: Any, limit: int = 100) -> str:
    try:
        rendered = repr(value)
    except Exception:
        rendered = f"<{type(value).__name__}>"
    return rendered if len(rendered) <= limit else rendered[:limit] + "..."


def locals_snapshot(frame: Any) -> dict[str, str]:
    values = {}
    for name, value in frame.f_locals.items():
        if name.startswith("__") or callable(value) or isinstance(value, type):
            continue
        values[name] = safe(value)
        if len(values) >= 16:
            break
    return values


def stack_names(frame: Any) -> list[str]:
    values = []
    while frame and len(values) < 10:
        values.append(f"{frame.f_code.co_name}() @ line {frame.f_lineno}")
        frame = frame.f_back
    return list(reversed(values))


def run_python(source: str, callback: EventCallback | None = None) -> dict[str, Any]:
    events = []
    hits: dict[tuple[str, int], int] = {}
    output = io.StringIO()
    console = sys.stdout
    with tempfile.TemporaryDirectory(prefix="dp-python-live-") as temporary:
        path = Path(temporary) / "pattern.py"
        path.write_text(source, encoding="utf-8")

        def trace(frame: Any, event: str, argument: Any) -> Any:
            if frame.f_code.co_filename != str(path):
                return trace
            if len(events) >= 1200 or event not in {"call", "line", "return"}:
                return trace
            key = (frame.f_code.co_name, frame.f_lineno)
            hits[key] = hits.get(key, 0) + 1
            item = {
                "step": len(events) + 1,
                "kind": "loop" if event == "line" and hits[key] > 1 else event,
                "function": frame.f_code.co_name,
                "line": frame.f_lineno,
                "source": linecache.getline(str(path), frame.f_lineno).strip(),
                "locals": locals_snapshot(frame),
                "stack": stack_names(frame),
            }
            if event == "return":
                item["return"] = safe(argument)
            events.append(item)
            if callback:
                with contextlib.redirect_stdout(console):
                    callback(item)
            return trace

        old = sys.gettrace()
        sys.settrace(trace)
        try:
            namespace = {"__name__": "__main__", "__file__": str(path)}
            compiled = compile(source, str(path), "exec")
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                exec(compiled, namespace, namespace)
        except Exception as exc:
            return {
                "ok": False, "language": "python", "tool": "sys.settrace",
                "events": events, "output": output.getvalue(),
                "error": f"{type(exc).__name__}: {exc}",
            }
        finally:
            sys.settrace(old)
    return {
        "ok": True, "language": "python", "tool": "sys.settrace",
        "events": events, "output": output.getvalue(), "error": "",
    }


def java_lines(folder: Path) -> list[tuple[str, int]]:
    javap = shutil.which("javap")
    if not javap:
        return []
    points: set[tuple[str, int]] = set()
    for class_file in folder.glob("*.class"):
        name = class_file.stem
        result = subprocess.run(
            [javap, "-classpath", str(folder), "-c", "-l", "-p", name],
            capture_output=True, text=True, timeout=20, check=False,
        )
        for line in re.findall(r"line\s+(\d+):", result.stdout):
            points.add((name, int(line)))
    return sorted(points)


def parse_jdb(output: str, source: str) -> list[dict[str, Any]]:
    events = []
    lines = source.splitlines()
    for block in re.split(r"(?=Breakpoint hit:)", output):
        match = re.search(
            r"\b([A-Za-z0-9_$]+)\.([A-Za-z0-9_$<>]+)\([^)]*\),\s*line=(\d+)",
            block,
        )
        if not match:
            continue
        _, function, line_number = match.groups()
        line_number = int(line_number)
        local_lines = re.findall(r"(\w+)\s*=\s*([^\n\r]+)", block)
        events.append({
            "step": len(events) + 1,
            "kind": "line",
            "function": function,
            "line": line_number,
            "source": lines[line_number - 1].strip() if 1 <= line_number <= len(lines) else "",
            "locals": {name: value.strip() for name, value in local_lines[-12:]},
            "stack": [line.strip() for line in re.findall(r"\[\d+\]\s+[^\n]+", block)][:6],
        })
    return events


def run_java(source: str, callback: EventCallback | None = None) -> dict[str, Any]:
    javac, java, jdb = shutil.which("javac"), shutil.which("java"), shutil.which("jdb")
    if not javac or not java:
        return {
            "ok": False, "language": "java", "tool": "javac/jdb",
            "events": [], "output": "", "error": "JDK java/javac is not available.",
        }
    with tempfile.TemporaryDirectory(prefix="dp-java-live-") as temporary:
        folder = Path(temporary)
        source_path = folder / "Main.java"
        source_path.write_text(source, encoding="utf-8")
        compile_result = subprocess.run(
            [javac, "-g", str(source_path)], capture_output=True,
            text=True, timeout=30, check=False,
        )
        if compile_result.returncode:
            return {
                "ok": False, "language": "java", "tool": "javac/jdb",
                "events": [], "output": compile_result.stdout,
                "error": compile_result.stderr,
            }
        if not jdb:
            run_result = subprocess.run(
                [java, "-cp", str(folder), "Main"], capture_output=True,
                text=True, timeout=15, check=False,
            )
            return {
                "ok": run_result.returncode == 0, "language": "java",
                "tool": "java runtime (jdb unavailable)",
                "events": [{
                    "step": 1, "kind": "runtime", "function": "main",
                    "line": 0, "source": "Program executed without line debugging.",
                    "locals": {}, "stack": [],
                }],
                "output": run_result.stdout, "error": run_result.stderr,
            }

        process = subprocess.Popen(
            [jdb, "-classpath", str(folder), "Main"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, bufsize=0,
        )
        assert process.stdin and process.stdout
        chars: queue.Queue[str] = queue.Queue()

        def reader() -> None:
            while True:
                char = process.stdout.read(1)
                if not char:
                    break
                chars.put(char)

        thread = threading.Thread(target=reader, daemon=True)
        thread.start()
        transcript = []
        import time

        def prompt(command: str | None = None, timeout: float = 10.0) -> str:
            if command:
                process.stdin.write(command + "\n")
                process.stdin.flush()
            result = []
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                try:
                    char = chars.get(timeout=0.1)
                except queue.Empty:
                    if process.poll() is not None and chars.empty():
                        break
                    continue
                result.append(char)
                current = "".join(result)
                if re.search(r"(?:main\[\d+\]|>)\s*$", current) or "The application exited" in current:
                    break
            text = "".join(result)
            transcript.append(text)
            return text

        def wait_breakpoint(timeout: float = 30.0) -> str:
            result = []
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                try:
                    result.append(chars.get(timeout=0.1))
                except queue.Empty:
                    if process.poll() is not None and chars.empty():
                        break
                    continue
                current = "".join(result)
                if "Breakpoint hit:" in current or "The application exited" in current:
                    break
            text = "".join(result)
            transcript.append(text)
            return text

        prompt()
        for class_name, line in java_lines(folder):
            prompt(f"stop at {class_name}:{line}", timeout=5)
        prompt("run", timeout=5)
        current = wait_breakpoint()
        streamed = 0
        while "The application exited" not in current and streamed < 240 and process.poll() is None:
            where = prompt("where", timeout=5)
            locals_output = prompt("locals", timeout=5)
            parsed = parse_jdb(current + where + locals_output, source)
            for event in parsed:
                event["step"] = streamed + 1
                streamed += 1
                if callback:
                    callback(event)
            process.stdin.write("cont\n")
            process.stdin.flush()
            current = wait_breakpoint(timeout=20)
        try:
            process.stdin.write("exit\n")
            process.stdin.flush()
        except OSError:
            pass
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.terminate()
            process.wait(timeout=5)
        process.stdin.close()
        process.stdout.close()
        thread.join(timeout=2)
        output = "".join(transcript)
        events = parse_jdb(output, source)
        program_output = "\n".join(
            line.strip()
            for line in re.findall(r"main\[\d+\][ \t]*>[ \t]*([^\n\r]*)", output)
            if line.strip()
        )
        return {
            "ok": bool(events) or "The application exited" in output,
            "language": "java", "tool": "jdb", "events": events,
            "output": output, "program_output": program_output,
            "error": "" if events else "JDB did not reach an executable breakpoint.",
        }
