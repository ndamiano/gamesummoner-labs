"""Keeps the files a studio run writes readable in one go: comments are taken out of its JavaScript when it is saved, and
a text file over LIMIT bytes is named so the worker splits it."""
import shutil
import subprocess
import tempfile
from pathlib import Path

LIMIT = 32_000
TEXT = (".js", ".json", ".md", ".html", ".css", ".py", ".txt")
KEPT = ("lib/", "docs/", "assets/", ".git/")
SEEDED = ("three.module.js", "GLTFLoader.js", "BufferGeometryUtils.js", "assets.json", "package.json")
NODE = shutil.which("node")
BEFORE_REGEX = set("(,=:[!&|?{};+-*%<>~^")
WORDS_BEFORE_REGEX = ("return", "typeof", "case", "in", "of", "delete", "void", "throw", "new", "else", "do", "yield", "await")


def _regex_can_start(out):
    said = "".join(out).rstrip()
    if not said or said[-1] in BEFORE_REGEX:
        return True
    word = said[len(said.rstrip("abcdefghijklmnopqrstuvwxyz")):]
    return word in WORDS_BEFORE_REGEX and (len(said) == len(word) or not (said[-len(word) - 1].isalnum() or said[-len(word) - 1] in "_$."))


def _quoted(source, i, quote):
    j = i + 1
    while j < len(source) and source[j] != quote and source[j] != "\n":
        j += 2 if source[j] == "\\" else 1
    return j + 1


def _regex(source, i):
    j, inside = i + 1, False
    while j < len(source) and source[j] != "\n":
        if source[j] == "\\":
            j += 1
        elif source[j] == "[":
            inside = True
        elif source[j] == "]":
            inside = False
        elif source[j] == "/" and not inside:
            break
        j += 1
    return j + 1


def stripped(source):
    """JavaScript with its comments gone. Strings, template literals and regular expressions are left as written."""
    out, i, depth = [], 0, []
    while i < len(source):
        ch, two = source[i], source[i:i + 2]
        if two == "//":
            while i < len(source) and source[i] != "\n":
                i += 1
        elif two == "/*":
            end = source.find("*/", i + 2)
            end = len(source) if end < 0 else end + 2
            out.append("\n" * source.count("\n", i, end) or " ")
            i = end
        elif ch in "'\"":
            end = _quoted(source, i, ch)
            out.append(source[i:end])
            i = end
        elif ch == "`" or (ch == "}" and depth and depth[-1] == 0):
            if ch == "}":
                depth.pop()
            j = i + 1
            while j < len(source) and source[j] != "`" and source[j:j + 2] != "${":
                j += 2 if source[j] == "\\" else 1
            if source[j:j + 2] == "${":
                depth.append(0)
                j += 1
            out.append(source[i:j + 1])
            i = j + 1
        elif ch == "/" and _regex_can_start(out):
            end = _regex(source, i)
            out.append(source[i:end])
            i = end
        else:
            if depth and ch in "{}":
                depth[-1] += 1 if ch == "{" else -1
            out.append(ch)
            i += 1
    lines, kept, was = "".join(out).split("\n"), [], source.split("\n")
    for n, line in enumerate(lines):
        bare = not line.strip()
        if bare and n < len(was) and was[n].strip():
            continue
        if bare and kept and not kept[-1].strip():
            continue
        kept.append(line.rstrip())
    return "\n".join(kept).lstrip("\n")


def _parses(text):
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "check.mjs"
        path.write_text(text, encoding="utf-8")
        return subprocess.run([NODE, "--check", str(path)], capture_output=True, timeout=30).returncode == 0


def uncommented(path):
    """Rewrites a .js file without its comments and answers how many lines went. A file whose stripped form does not
    parse when the written one did is left alone."""
    source = path.read_text(encoding="utf-8", errors="replace")
    fresh = stripped(source)
    if fresh == source or (not _parses(fresh) and _parses(source)):
        return 0
    path.write_text(fresh, encoding="utf-8")
    return source.count("\n") - fresh.count("\n")


def ours(root):
    for path in sorted(root.rglob("*")):
        name = path.relative_to(root).as_posix()
        if path.is_file() and path.suffix.lower() in TEXT and not name.startswith(KEPT) and name not in SEEDED:
            yield name, path


def swept(root, since):
    """Tidies what was written at or after `since`: answers {file: comment lines removed} and {file: bytes} of the files now over LIMIT."""
    gone, big = {}, {}
    for name, path in ours(root):
        if path.stat().st_mtime < since:
            continue
        if path.suffix.lower() == ".js":
            lines = uncommented(path)
            if lines:
                gone[name] = lines
        if path.stat().st_size > LIMIT:
            big[name] = path.stat().st_size
    return gone, big


def oversized(root):
    return {name: path.stat().st_size for name, path in ours(root) if path.stat().st_size > LIMIT}
