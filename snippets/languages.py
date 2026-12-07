from __future__ import annotations

from snippets.java_catalog import JAVA_EXAMPLES
from snippets.python_catalog import PYTHON_EXAMPLES

LANGUAGE_LABELS = {"java": "Java", "python": "Python"}
LANGUAGE_EXAMPLES = {"java": JAVA_EXAMPLES, "python": PYTHON_EXAMPLES}


def example(language: str, principle_id: str, variant: str) -> str:
    try:
        return LANGUAGE_EXAMPLES[language][principle_id][variant]
    except KeyError as exc:
        raise ValueError(
            f"No {language} {variant} example for {principle_id!r}"
        ) from exc
