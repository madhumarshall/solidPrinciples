from __future__ import annotations


def source(value: str) -> str:
    lines = value.splitlines()
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    indent = len(lines[0]) - len(lines[0].lstrip()) if lines else 0
    normalized = [
        line[indent:] if len(line) >= indent else line.lstrip()
        for line in lines
    ]
    return "\n".join(normalized).rstrip() + "\n"
