"""Plan a directory-index migration; apply only to a disposable checkout."""
import argparse
import json
import posixpath
import re
import shutil
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit, urlunsplit

ATTR = re.compile(r"(\s(?:href|src|poster|action)\s*=\s*)([\x22\x27])([^\x22\x27]*?)\2", re.I)
TAG = re.compile(r"<!--.*?-->|<(?:script|style)\b[^>]*>.*?</(?:script|style)\s*>|<[A-Za-z](?:[^>\x22\x27]|\x22[^\x22]*\x22|\x27[^\x27]*\x27)*>", re.I | re.S)

def html_files(root):
    for path in sorted(root.rglob("*.html")):
        rel = path.relative_to(root)
        if any(part.startswith(".") for part in rel.parts):
            continue
        if any((root.joinpath(*rel.parts[:i])).is_symlink() for i in range(1, len(rel.parts) + 1)):
            raise ValueError(f"Symlink in site path: {rel}")
        yield path

def plan(root):
    moves = []
    for src in html_files(root):
        if src.name.lower() == "index.html":
            continue
        dst = src.with_name(src.stem) / "index.html"
        moves.append({"source": src.relative_to(root).as_posix(), "target": dst.relative_to(root).as_posix(),
                      "collision": dst.exists() or dst.is_symlink() or dst.parent.is_symlink() or (dst.parent.exists() and not dst.parent.is_dir())})
    claimed = {}
    for row in moves:
        key = row["target"].casefold()
        if key in claimed:
            row["collision"] = claimed[key]["collision"] = True
        claimed[key] = row
    return moves

def rewrite_links(text, moved, source):
    old_dir = posixpath.dirname(source) or "."
    new_dir = posixpath.dirname(moved.get(source, source)) or "."
    if re.search(r"<base\b", text, re.I):
        raise ValueError(f"Review base href before migration: {source}")
    def replace(m):
        raw = m.group(3)
        parts = urlsplit(raw)
        if parts.scheme or parts.netloc or not parts.path or parts.path.startswith("/"):
            return m.group(0)
        key = posixpath.normpath(posixpath.join(old_dir, unquote(parts.path)))
        if key == ".." or key.startswith("../"):
            return m.group(0)
        directory = key in moved or parts.path.endswith("/")
        target = posixpath.dirname(moved[key]) if key in moved else key
        if target == key and old_dir == new_dir:
            return m.group(0)
        rel = posixpath.relpath(target or ".", new_dir)
        new = urlunsplit(("", "", quote(rel, safe="/"), parts.query, parts.fragment))
        if directory:
            new = urlunsplit(("", "", quote(rel, safe="/") + "/", parts.query, parts.fragment))
        return m.group(1) + m.group(2) + new + m.group(2)
    return TAG.sub(lambda tag: ATTR.sub(replace, tag.group()) if not tag.group().startswith("<!--") and not re.match(r"<(?:script|style)\b", tag.group(), re.I) else tag.group(), text)

def apply(root, moves):
    if any(row["collision"] for row in moves):
        raise ValueError("Refusing migration: destination collision")
    moved = {row["source"]: row["target"] for row in moves}
    edits = []
    for file in html_files(root):
        rel = file.relative_to(root).as_posix()
        old = file.read_text(encoding="utf-8")
        new = rewrite_links(old, moved, rel)
        if old != new:
            edits.append((file, new))
    for file, new in edits:
        file.write_text(new, encoding="utf-8")
    for src, dst in moved.items():
        target = root / dst
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as output, (root / src).open("rb") as source:
            shutil.copyfileobj(source, output)
        (root / src).unlink()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if not args.root.is_dir():
        parser.error("Site directory not found")
    try:
        moves = plan(args.root)
        if args.apply:
            apply(args.root, moves)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps({"mode": "apply" if args.apply else "dry-run", "moves": moves}, indent=2))
