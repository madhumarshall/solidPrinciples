#!/usr/bin/env python3
"""Manual Java/Python SOLID principles explorer with bad/good examples and live tracing."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from catalog import CatalogError, SolidCatalog
from latest_updates import check_latest_updates, format_latest_updates
from live_debugger import run_java, run_python
from snippets.languages import LANGUAGE_EXAMPLES, LANGUAGE_LABELS, example

BACK = "__back__"
EXIT = "__exit__"
USE_COLOR = bool(
    sys.stdout.isatty() and "NO_COLOR" not in os.environ
    and os.environ.get("TERM") != "dumb"
)
COLORS = {
    "reset": "\033[0m", "bold": "\033[1m", "dim": "\033[2m",
    "cyan": "\033[96m", "blue": "\033[94m", "green": "\033[92m",
    "yellow": "\033[93m", "red": "\033[91m", "magenta": "\033[95m",
}


def paint(text: str, *styles: str) -> str:
    if not USE_COLOR:
        return text
    return "".join(COLORS.get(style, "") for style in styles) + text + COLORS["reset"]


def heading(title: str) -> None:
    rule = "=" * min(92, max(52, len(title) + 8))
    print("\n" + paint(rule, "cyan", "dim"))
    print(paint(title, "cyan", "bold"))
    print(paint(rule, "cyan", "dim"))


def menu(title: str, choices: list[tuple[str, Any]], *, back: bool = True) -> Any:
    heading(title)
    for index, (label, _) in enumerate(choices, 1):
        print(f"{paint(str(index), 'green', 'bold')}. {label}")
    if back:
        print(f"{paint('B', 'yellow', 'bold')}. Back")
    print(f"{paint('0', 'red', 'bold')}. Exit")
    while True:
        try:
            selected = input(paint("Select: ", "bold")).strip()
        except (EOFError, KeyboardInterrupt):
            return EXIT
        if selected == "0":
            return EXIT
        if back and selected.lower() in {"b", "back"}:
            return BACK
        if selected.isdigit() and 1 <= int(selected) <= len(choices):
            return choices[int(selected) - 1][1]
        print(paint("Enter a listed number, B, or 0.", "yellow"))


def numbered(source: str) -> str:
    return "\n".join(
        f"{number:>4} | {line}"
        for number, line in enumerate(source.splitlines(), 1)
    )


def copy_to_clipboard(text: str) -> tuple[bool, str]:
    if os.name == "nt" and shutil.which("powershell.exe"):
        completed = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", "$input | Set-Clipboard"],
            input=text, text=True, capture_output=True, check=False,
        )
        if completed.returncode == 0:
            return True, "Windows clipboard"
    for executable, arguments in (
        (shutil.which("pbcopy"), []),
        (shutil.which("wl-copy"), []),
        (shutil.which("xclip"), ["-selection", "clipboard"]),
    ):
        if executable:
            completed = subprocess.run(
                [executable, *arguments],
                input=text, text=True, capture_output=True, check=False,
            )
            if completed.returncode == 0:
                return True, executable
    cache = (
        Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        if os.name == "nt"
        else Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
    )
    path = cache / "solid-principles" / "last-snippet.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return False, f"Clipboard tool unavailable; saved to {path}"


class SolidPrinciplesApp:
    def __init__(self) -> None:
        self.catalog = SolidCatalog()
        for language in LANGUAGE_LABELS:
            self.catalog.validate_keys(set(LANGUAGE_EXAMPLES[language]))
            for principle in self.catalog.principles:
                if set(LANGUAGE_EXAMPLES[language][principle["id"]]) != {"bad", "good"}:
                    raise CatalogError(
                        f"{language}/{principle['id']} must contain bad and good examples."
                    )

    def fundamentals(self, principle: dict[str, Any]) -> None:
        heading(f"{principle['short']} - {principle['name']}")
        print(paint("Definition", "magenta", "bold") + f": {principle['definition']}")
        print(paint("What goes wrong", "red", "bold") + f": {principle['problem']}")
        print(paint("Warning signs", "yellow", "bold") + f": {principle['smell']}")
        print(paint("How to apply it", "cyan", "bold") + f": {principle['flow']}")
        print(paint("Refactor", "cyan", "bold") + f": {principle['refactor']}")
        print(paint("Use cases", "green", "bold") + ":")
        for use_case in principle["useCases"]:
            print("  - " + use_case)
        print(paint("Benefits", "green", "bold") + ":")
        for benefit in principle["benefits"]:
            print("  - " + benefit)
        print(paint("Tradeoffs / avoid dogma", "yellow", "bold") + ":")
        for tradeoff in principle["tradeoffs"]:
            print("  - " + tradeoff)

    def show_example(
        self,
        principle: dict[str, Any],
        language: str,
        variant: str,
        save_to: Path | None = None,
    ) -> str:
        source = example(language, principle["id"], variant)
        label = "BAD / violates principle" if variant == "bad" else "GOOD / refactored"
        heading(f"{principle['short']} - {label} - {LANGUAGE_LABELS[language]}")
        self.fundamentals(principle)
        print(paint("\nCOMPLETE PROGRAM", "cyan", "bold"))
        print(numbered(source))
        if save_to:
            save_to.parent.mkdir(parents=True, exist_ok=True)
            save_to.write_text(source, encoding="utf-8")
            print(paint(f"\nSaved to: {save_to}", "green"))
        return source

    def show_live_event(self, event: dict[str, Any]) -> None:
        if USE_COLOR and sys.stdout.isatty():
            sys.stdout.write("\033[2J\033[H")
        heading(f"Live step {event['step']}: {event['kind'].upper()}")
        print(paint("Function", "cyan", "bold") + f": {event.get('function', '')}")
        print(paint("Line", "cyan", "bold") + f": {event.get('line', '')}")
        print(paint("Source", "magenta", "bold") + f": {event.get('source', '')}")
        print(paint("Call stack", "blue", "bold") + ":")
        for frame in event.get("stack", []):
            print("  " + frame)
        print(paint("Locals / responsibility state", "green", "bold") + ":")
        values = event.get("locals", {})
        if not values:
            print("  (none visible)")
        for key, value in values.items():
            print(f"  {key:<20} = {value}")

    def live(
        self,
        principle: dict[str, Any],
        language: str,
        variant: str,
        *,
        delay: float,
        manual: bool,
        raw: bool = False,
    ) -> dict[str, Any]:
        source = example(language, principle["id"], variant)
        auto, visible = not manual, True

        def callback(event: dict[str, Any]) -> None:
            nonlocal auto, visible
            if not visible:
                return
            self.show_live_event(event)
            if not auto:
                try:
                    choice = input(
                        paint("Enter=next  A=auto  0=hide remaining: ", "bold")
                    ).strip().lower()
                except (EOFError, KeyboardInterrupt):
                    choice = "a"
                if choice == "a":
                    auto = True
                elif choice == "0":
                    visible = False
            elif delay:
                time.sleep(delay)

        heading(
            f"Live {LANGUAGE_LABELS[language]} {principle['short']} "
            f"- {'bad design' if variant == 'bad' else 'refactored design'}"
        )
        print(f"Watch the change in responsibility/dependency behavior at each line.")
        result = run_python(source, callback) if language == "python" else run_java(source, callback)
        heading("Live execution result")
        print(paint("Success", "green" if result.get("ok") else "red", "bold")
              + f": {result.get('ok', False)}")
        print(paint("Tool", "cyan", "bold") + f": {result.get('tool', '')}")
        if result.get("program_output"):
            print(paint("\nPROGRAM OUTPUT", "green", "bold"))
            print(result["program_output"])
        elif result.get("output") and (language == "python" or raw or not result.get("ok")):
            print(paint("\nPROGRAM / DEBUGGER OUTPUT", "green", "bold"))
            print(result["output"])
        if result.get("error"):
            print(paint("\nTOOL DIAGNOSTIC", "red", "bold"))
            print(result["error"])
        return result

    def pause(self) -> str:
        try:
            selected = input(paint("\nEnter=continue  B=back  0=exit: ", "bold")).strip()
        except (EOFError, KeyboardInterrupt):
            return EXIT
        if selected == "0":
            return EXIT
        return BACK

    def principle_menu(self, principle: dict[str, Any], language: str) -> str:
        while True:
            selected = menu(
                f"{principle['short']} - {principle['name']} [{LANGUAGE_LABELS[language]}]",
                [
                    ("Understand the principle", "fundamentals"),
                    ("View BAD design example", "bad"),
                    ("View GOOD/refactored example", "good"),
                    ("Copy BAD example", "copy_bad"),
                    ("Copy GOOD example", "copy_good"),
                    ("Live execute BAD design", "live_bad"),
                    ("Live execute GOOD/refactored design", "live_good"),
                ],
            )
            if selected == BACK or selected == EXIT:
                return str(selected)
            if selected == "fundamentals":
                self.fundamentals(principle)
                if self.pause() == EXIT:
                    return EXIT
            elif selected in {"bad", "good"}:
                self.show_example(principle, language, str(selected))
                if self.pause() == EXIT:
                    return EXIT
            elif str(selected).startswith("copy_"):
                variant = str(selected).split("_", 1)[1]
                source = example(language, principle["id"], variant)
                copied, destination = copy_to_clipboard(source)
                print(
                    paint("Copied", "green", "bold") + f": {variant} {principle['short']} "
                    f"{LANGUAGE_LABELS[language]} -> {destination}"
                    if copied else paint(destination, "yellow")
                )
                if self.pause() == EXIT:
                    return EXIT
            else:
                variant = "bad" if selected == "live_bad" else "good"
                speed = menu(
                    "Live instruction speed",
                    [
                        ("One line at a time - press Enter", "manual"),
                        ("Slow - 0.8 seconds per instruction", 0.8),
                        ("Medium - 0.35 seconds per instruction", 0.35),
                        ("Fast - no delay", 0.0),
                    ],
                )
                if speed == EXIT:
                    return EXIT
                if speed == BACK:
                    continue
                self.live(
                    principle, language, variant,
                    delay=0.0 if speed == "manual" else float(speed),
                    manual=speed == "manual",
                )
                if self.pause() == EXIT:
                    return EXIT

    def language_menu(self, language: str) -> str:
        while True:
            principle = menu(
                f"{LANGUAGE_LABELS[language]} SOLID Principles",
                [
                    (f"{item['short']} - {item['name']}", item)
                    for item in self.catalog.principles
                ],
            )
            if principle == BACK or principle == EXIT:
                return str(principle)
            result = self.principle_menu(principle, language)
            if result == EXIT:
                return EXIT

    def run(self) -> int:
        while True:
            language = menu(
                "SOLID Principles",
                [
                    ("Latest Updates - official docs and release notes", "latest"),
                    ("Java bad/good examples", "java"),
                    ("Python bad/good examples", "python"),
                ],
                back=False,
            )
            if language == EXIT:
                return 0
            if language == "latest":
                print(format_latest_updates(check_latest_updates()))
                input("\nEnter to return to the menu: ")
                continue
            if self.language_menu(str(language)) == EXIT:
                return 0

    def list_principles(self, language: str) -> None:
        heading(f"{LANGUAGE_LABELS[language]} SOLID programs")
        for item in self.catalog.principles:
            print(f"{item['short']:<4} {item['name']:<38} bad + good {LANGUAGE_LABELS[language]}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--language", choices=sorted(LANGUAGE_LABELS), default="java")
    parser.add_argument("--principle", choices=["srp", "ocp", "lsp", "isp", "dip"])
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--variant", choices=["bad", "good"], default="good")
    parser.add_argument("--show-program", action="store_true")
    parser.add_argument("--copy-program", action="store_true")
    parser.add_argument("--save-program", type=Path)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--live-delay", type=float, default=0.75)
    parser.add_argument("--live-manual", action="store_true")
    parser.add_argument("--raw-debug", action="store_true")
    parser.add_argument("--doctor", action="store_true")
    parser.add_argument("--latest", action="store_true",
                        help="Check a bounded set of official updates with cache fallback.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        app = SolidPrinciplesApp()
    except CatalogError as exc:
        print(paint(f"Catalog error: {exc}", "red"), file=sys.stderr)
        return 2
    if args.doctor:
        print(json.dumps({
            "python": sys.version.split()[0],
            "java": shutil.which("java"),
            "javac": shutil.which("javac"),
            "jdb": shutil.which("jdb"),
            "principles": len(app.catalog.principles),
            "languages": sorted(LANGUAGE_LABELS),
        }, indent=2))
        return 0
    if args.latest:
        print(format_latest_updates(check_latest_updates()))
        return 0
    if args.list:
        app.list_principles(args.language)
        return 0
    if args.principle:
        principle = app.catalog.by_id[args.principle]
        if args.copy_program:
            copied, destination = copy_to_clipboard(
                example(args.language, principle["id"], args.variant)
            )
            print(destination if copied else destination)
            return 0 if copied else 1
        if args.show_program or args.save_program:
            app.show_example(
                principle, args.language, args.variant, args.save_program
            )
            return 0
        if args.live:
            result = app.live(
                principle, args.language, args.variant,
                delay=max(0.0, args.live_delay),
                manual=args.live_manual,
                raw=args.raw_debug,
            )
            return 0 if result.get("ok") else 3
    if args.show_program or args.copy_program or args.save_program or args.live:
        print(paint("Direct program actions require --principle.", "red"), file=sys.stderr)
        return 2
    return app.run()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nGoodbye.")
        raise SystemExit(130)
