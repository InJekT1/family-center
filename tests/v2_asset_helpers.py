from pathlib import Path
import re


_INCLUDE = re.compile(r'{%\s*include\s+["\']([^"\']+)["\']\s*%}')


def read_v2_template(root: Path, relative: str = "templates/v2/today.html") -> str:
    base = (root / "templates/v2").resolve()

    def expand_file(path: Path) -> str:
        resolved = path.resolve()
        if base not in resolved.parents and resolved != base:
            raise ValueError("Template include escapes V2 template directory")
        source = resolved.read_text(encoding="utf-8")

        def expand(match):
            partial = (resolved.parent / match.group(1)).resolve()
            if base not in partial.parents:
                raise ValueError("Template include escapes V2 template directory")
            return expand_file(partial)

        return _INCLUDE.sub(expand, source)

    return expand_file(root / relative)


def read_v2_styles(root: Path) -> str:
    return "\n".join((css_dir / name).read_text(encoding="utf-8") for name in (
    return "\\n".join((css_dir / name).read_text(encoding="utf-8") for name in (
        "base.css", "today.css", "shopping.css", "family_finance.css", "english.css"
    ))
