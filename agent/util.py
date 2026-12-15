# imports
from pathlib import Path

# constants
# types
# helpers


def load_kb(kb_dir: Path) -> str:
    parts = []
    for path in sorted(kb_dir.glob("*.md")):
        if path.is_file() and not path.is_symlink():
            parts.append(f'<document name="{path.name}">\n{path.read_text()}\n</document>')
    return "<knowledge_base>\n" + "\n".join(parts) + "\n</knowledge_base>"
