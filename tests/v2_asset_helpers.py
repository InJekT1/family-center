from pathlib import Path
import re


_INCLUDE = re.compile(r'{%\s*include\s+["\']([^"\']+)["\']\s*%}')


def read_v2_template(root: Path, relative: str = "templates/v2/today.html") -> str:
    path = root / relative
    source = path.read_text(encoding="utf-8")
    if path.name != "today.html":
        return source
    base = path.parent

    def expand(match):
        partial = (base / match.group(1)).resolve()
        if base.resolve() not in partial.parents:
            raise ValueError("Template include escapes V2 template directory")
        return read_v2_template(root, str(partial.relative_to(root)))

    previous = None
    while previous != source:
        previous = source
        source = _INCLUDE.sub(expand, source)
    return source


def read_v2_styles(root: Path) -> str:
    css_dir = root / "static/v2/css"
    return "\\n".join((css_dir / name).read_text(encoding="utf-8") for name in (
        "base.css", "today.css", "shopping.css", "family_finance.css", "english.css"
    ))
