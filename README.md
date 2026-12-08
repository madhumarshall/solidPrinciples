# SOLID Principles Learning

A terminal and browser Java/Python explorer for all five SOLID principles. Each principle includes fundamentals, violation symptoms, refactoring guidance, use cases, tradeoffs, and complete BAD and GOOD programs.

## Start

```powershell
python C:\Agents\solidPrinciples\runManually.py
```

Git Bash:

```bash
python /c/Agents/solidPrinciples/runManually.py
```

Ubuntu/WSL:

```bash
python3 /mnt/c/Agents/solidPrinciples/runManually.py
cd /mnt/c/Agents/solidPrinciples
./runManually.py
./runManuallyUi.sh
# Permission-safe fallback:
bash ./runManuallyUi.sh
```

Run the local browser UI (examples are displayed and are not executed):

```powershell
python runManuallyUi.py
```

Git Bash/WSL:

```bash
./runManuallyUi.sh
# or explicitly:
python3 runManuallyUi.py
```

Open `http://127.0.0.1:8000/`. Search/filter every principle, view all Java/Python BAD and GOOD examples, copy code, navigate Back/Home, or quit the server. Use `--host` and `--port` to change the endpoint.

## Latest Updates

Choose **Latest Updates** in the terminal or browser, or run:

```bash
python runManually.py --latest
```

The dependency-free checker is bounded to Python What's New, Oracle Java SE
language documentation, and Microsoft's architectural-principles guide. It
records the UTC checked-at time and clearly labels online, cached fallback, or
local fallback results. Each result explains verified changes, relevance to
SOLID, and what to learn next; it does not invent release or feature claims.

## Menu

1. Choose Java or Python.
2. Choose SRP, OCP, LSP, ISP, or DIP.
3. Choose:
   - Understand the principle
   - View BAD design
   - View GOOD/refactored design
   - Copy BAD or GOOD program
   - Live execute BAD or GOOD with paced line tracing

Every menu provides Back and Exit.

## The principles

- **SRP:** one reason to change.
- **OCP:** extend behavior without editing stable clients.
- **LSP:** subtypes must honor base contracts.
- **ISP:** clients should not depend on unused methods.
- **DIP:** high-level policy depends on abstractions.

Each BAD example is intentionally small and still executable. The GOOD example demonstrates the actual dependency/responsibility change, rather than only adding an interface.

## Direct commands

```bash
python runManually.py --list --language java
python runManually.py --language python --principle srp --variant bad --show-program
python runManually.py --language java --principle dip --variant good --copy-program
python runManually.py --language python --principle lsp --variant bad --live --live-delay 0.8
python runManually.py --language java --principle ocp --variant good --live --live-manual
```

Save a program:

```bash
python runManually.py --language java --principle srp --variant good --save-program C:\temp\SrpGood.java
```

## Clipboard

Clipboard copy uses PowerShell on Windows and `pbcopy`, `wl-copy`, or `xclip` on Unix-like systems. If no clipboard utility is available, the source is saved under the current user's cache directory and that path is printed.

## Live tracing

- Python uses `sys.settrace`.
- Java uses `javac` + `jdb`.
- Traces display function, line, source, call stack, locals, and paced output.
- Manual mode waits for Enter after every line.

## Requirements

- Python 3.10+.
- Java/JDK only for Java examples and JDB tracing.
- No pip/npm packages.

## Doctor and tests

```bash
python runManually.py --doctor
python -m unittest discover -s tests -v
```

## Modular layout

- `runManually.py`: menus, copy/save/live actions.
- `runManuallyUi.py`: dependency-free local HTTP server and browser UI.
- `runManuallyUi.sh`: executable Unix entry point that invokes Python.
- `catalog.py`: catalog validation.
- `data/principles.json`: all explanations and learning metadata.
- `snippets/java_catalog.py`: Java bad/good examples.
- `snippets/python_catalog.py`: Python bad/good examples.
- `snippets/languages.py`: language routing.
- `live_debugger.py`: Python/JDB tracing.
- `tests/test_app.py`: compile/runtime/menu/copy and local HTTP UI tests.
