from pathlib import Path
import re


_INCLUDE = re.compile(r'{%\s*include\s+["\']([^"\']+)["\']\s*%}')


def read_v2_template(root: Path, relative: str = "templates/v2/today.html") -> str:
    base = (root / "templates/v2").resolve()
    entry = (root / relative).resolve()
    pending = [entry]
    visited = set()
    sources = []

    while pending:
        current = pending.pop()
        if current in visited:
            continue
        if base not in current.parents:
            raise ValueError("Template include escapes V2 template directory")
        visited.add(current)
        source = current.read_text(encoding="utf-8")
        sources.append(source)
        for match in _INCLUDE.finditer(source):
            partial = (current.parent / match.group(1)).resolve()
            if base not in partial.parents:
                raise ValueError("Template include escapes V2 template directory")
            pending.append(partial)

    return _INCLUDE.sub("", "\n".join(sources))


def read_v2_styles(root: Path) -> str:
    css_dir = root / "static/v2/css"
    return "\n".join((css_dir / name).read_text(encoding="utf-8") for name in (
        "base.css", "today.css", "today_overrides.css", "shopping.css", "family_finance.css", "english.css"
    ))
