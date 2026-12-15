"""Unit tests for scripts/build.py, frontmatter, HTML postprocessing, feeds, and sitemap."""

from __future__ import annotations

import ast
import importlib.util
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock
from urllib.parse import unquote

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_build_module():
    spec = importlib.util.spec_from_file_location("site_build", REPO_ROOT / "scripts" / "build.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


build = _load_build_module()

ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}
SITEMAP_NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}


class SlugifyTests(unittest.TestCase):
    def test_slugify_normalizes_ascii_and_punctuation(self) -> None:
        cases = {
            "math": "math",
            "web development": "web-development",
            "Machine Learning": "machine-learning",
            "foo_bar/baz!": "foo-bar-baz",
            "  --Rust & Zig--  ": "rust-zig",
            "C++20": "c-20",
            "zero-knowledge_proofs": "zero-knowledge-proofs",
            "---": "",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(build.slugify(raw), expected)

    def test_template_slugify_aligned(self) -> None:
        tpl = (REPO_ROOT / "lib" / "template.typ").read_text(encoding="utf-8")
        self.assertIn(
            '#let slugify(s) = lower(s).replace(regex("[^a-z0-9]+"), "-").trim("-")',
            tpl,
        )


_SINGLE_BQ_PREFIX_RE = re.compile(r"^[ ]{0,3}>[ ]?")
_FENCE_OPEN_RE = re.compile(r"^(?:(`{3,})[^`]*|(~{3,}).*)$")
_FOOTNOTE_DEF_START_RE = re.compile(r"^\[\^[^\]]+\]:")
_LIST_MARKER_RE = re.compile(r"^([-*+]|\d+[.)])([ \t]+)")
# Scan inline non-prose constructs in a single left-to-right pass so delimiters
# inside one construct (e.g. an unmatched backtick in an HTML comment, or `<!--`
# inside inline code) cannot pair across boundaries and consume visible prose.
_INLINE_NON_PROSE_RE = re.compile(
    r"<!--.*?-->"
    r"|(?<!`)(`+)(?!`)(?:(?!\n\n)(?!\1).)+?(?<!`)\1(?!`)"
    r"|(?<!\\)\$\$.*?(?<!\\)\$\$"
    r"|(?<!\\)\$(?!\s)(?:(?!\n\n)[^$\\]|\\.)+(?<!\s)\$(?!\d)"
    r"|<[^\s<>@]+@[^\s<>@]+>"
    r"|</?[A-Za-z][A-Za-z0-9-]*(?:\s[^<>]*?)?/?>",
    re.DOTALL,
)
_MD_LINK_RE = re.compile(
    r"!?\[([^\]]*)\]\((?:<[^>\n]+>|(?:[^()\s]|\([^()\s]*\))+)"
    r"(?:\s+(?:\"[^\"]*\"|'[^']*'))?\)"
)
_REF_LINK_DEF_RE = re.compile(r"(?m)^[ \t]{0,3}\[(?!\^)[^\]]+\]:[ \t]*\S+.*$")
_FOOTNOTE_MARKER_RE = re.compile(r"\[\^[^\]]+\]:?")
_URL_RE = re.compile(r"(?<!@\{)(?:https?://|mailto:)[^\s<>)\]]+")

# Pandoc citation keys (markdown-raw_attribute -> typst):
# - Braced keys: @{key}, [@{key}], [-@{key}]
# - Unbraced keys: start with [A-Za-z0-9_], may contain internal :.#$%&-+?<>~/,
#   and cannot end with punctuation (so trailing ".", ",", ":", etc. stay prose).
_CITE_KEY_PART = (
    r"(?:\{([^{}\s,]+)\}|([A-Za-z0-9_](?:[A-Za-z0-9_:.#$%&\-+?<>~/]*[A-Za-z0-9_])?))"
)
_CITE_BRACKET_RE = re.compile(r"\[((?:(?!\n\n)[^\[\]])*)\]")
_CITE_BRACKET_KEY_RE = re.compile(rf"(?<![\\@A-Za-z0-9_./:-])-?@{_CITE_KEY_PART}")
_CITE_NARRATIVE_KEY_RE = re.compile(rf"(?<![\\@A-Za-z0-9_./:-])@{_CITE_KEY_PART}")
_BIB_ENTRY_RE = re.compile(
    r"^[ \t]*@(?!comment\b|preamble\b|string\b)[A-Za-z][A-Za-z0-9_-]*[ \t]*[{(]\s*([^,\s{}()]+)\s*,",
    re.MULTILINE | re.IGNORECASE,
)
_INLINE_CODE_OR_COMMENT_RE = re.compile(
    r"<!--.*?-->|(?<!`)(`+)(?!`)(?:(?!\n\n)(?!\1).)+?(?<!`)\1(?!`)",
    re.DOTALL,
)
_LOCAL_IMAGE_MD_TARGET_RE = re.compile(
    r"!?\[[^\]]*\]\(\s*<?(/images/[^\s)\"'<>?#]+|/pp\.jpg)(?:[?#][^\s)\"'<>]*)?>?"
    r"(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)"
)
_LOCAL_IMAGE_REF_DEF_RE = re.compile(
    r"(?m)^[ \t]{0,3}\[(?!\^)[^\]]+\]:[ \t]*<?(/images/[^\s<>?#]+|/pp\.jpg)(?:[?#][^\s<>]*)?>?"
)
_LOCAL_IMAGE_HTML_SRC_RE = re.compile(
    r"<img\b[^>]*\bsrc\s*=\s*(?:\"(/images/[^\"?#]+|/pp\.jpg)(?:[?#][^\"]*)?\""
    r"|'(/images/[^'?#]+|/pp\.jpg)(?:[?#][^']*)?')",
    re.IGNORECASE,
)
_LOCAL_IMAGE_EXTRA_RE = re.compile(r"(/images/[^\s)\"'<>?#]+)")


def _advance_col(col: int, text: str) -> int:
    """Advance a column offset across leading spaces/tabs (4-space tab stops)."""
    for ch in text:
        if ch == " ":
            col += 1
        elif ch == "\t":
            col += 4 - (col % 4)
        else:
            break
    return col


def _strip_leading_cols(line: str, max_cols: int) -> tuple[str, int]:
    """Remove up to `max_cols` columns of leading spaces/tabs, returning `(rest, cols)`."""
    col = 0
    idx = 0
    while idx < len(line) and col < max_cols:
        ch = line[idx]
        if ch == " ":
            col += 1
            idx += 1
        elif ch == "\t":
            step = 4 - (col % 4)
            if col + step > max_cols:
                remaining = col + step - max_cols
                return (" " * remaining) + line[idx + 1 :], max_cols
            col += step
            idx += 1
        else:
            break
    return line[idx:], col


def _peel_bq_prefixes(line: str, max_depth: int | None = None) -> tuple[str, int]:
    """Strip leading CommonMark blockquote markers (`^[ ]{0,3}>[ ]?`), returning `(rest, depth)`."""
    depth = 0
    while max_depth is None or depth < max_depth:
        m = _SINGLE_BQ_PREFIX_RE.match(line)
        if m is None:
            break
        line = line[m.end() :]
        depth += 1
    return line, depth


def _peel_containers(
    raw_line: str, containers: tuple[tuple[str, int], ...]
) -> tuple[str, bool]:
    """Peel a saved sequence of `('bq', depth)` / `('indent', cols)` container prefixes."""
    rest = raw_line
    for kind, amount in containers:
        if kind == "bq":
            rest, got = _peel_bq_prefixes(rest, max_depth=amount)
            if got < amount:
                return rest, False
        else:
            if not rest.strip():
                return "", True
            rest, got = _strip_leading_cols(rest, amount)
            if got < amount:
                return rest, False
    return rest, True


def _strip_code_blocks(markdown_body: str) -> str:
    """Remove fenced/indented code blocks and multi-line HTML comment blocks."""
    out: list[str] = []
    fence: tuple[str, int, tuple[tuple[str, int], ...]] | None = None
    html_comment_containers: tuple[tuple[str, int], ...] | None = None
    in_indented_code = False
    prev_blank = True
    container_indent: int | None = None

    for raw_line in markdown_body.splitlines():
        if fence is not None:
            fchar, flen, fence_containers = fence
            candidate, matched = _peel_containers(raw_line, fence_containers)
            if matched:
                closing_indent = _advance_col(0, candidate)
                stripped_line = candidate.strip()
                if (
                    closing_indent <= 3
                    and len(stripped_line) >= flen
                    and set(stripped_line) == {fchar}
                ):
                    fence = None
                    prev_blank = False
                out.append("")
                continue
            # Enclosing blockquote or list container ended, implicitly closing the fence.
            fence = None
            in_indented_code = False

        if html_comment_containers is not None:
            candidate, matched = _peel_containers(raw_line, html_comment_containers)
            if matched:
                end_idx = candidate.find("-->")
                if end_idx == -1:
                    out.append("")
                    continue
                html_comment_containers = None
                remainder = candidate[end_idx + 3 :]
                if not remainder.strip():
                    prev_blank = False
                    out.append("")
                    continue
                raw_line = remainder
            else:
                html_comment_containers = None
                in_indented_code = False

        containers: list[tuple[str, int]] = []
        line, top_bq = _peel_bq_prefixes(raw_line)
        if top_bq:
            containers.append(("bq", top_bq))

        if not line.strip():
            in_indented_code = False
            prev_blank = True
            out.append("")
            continue

        indent = _advance_col(0, line)
        content = line.lstrip(" \t")

        code_threshold = 4 if container_indent is None else container_indent + 4
        if (in_indented_code or prev_blank) and indent >= code_threshold:
            in_indented_code = True
            prev_blank = False
            out.append("")
            continue

        was_indented_code = in_indented_code
        in_indented_code = False

        # Handle a blockquote nested inside an active list/footnote continuation
        # (e.g. `    > ```julia` or `    >     @code` after `1.  > ...`).
        if container_indent is not None and indent >= container_indent:
            after_cont, got_cols = _strip_leading_cols(line, container_indent)
            if got_cols == container_indent:
                after_bq, nested_bq = _peel_bq_prefixes(after_cont)
                if nested_bq:
                    containers.append(("indent", container_indent))
                    containers.append(("bq", nested_bq))
                    if not after_bq.strip():
                        prev_blank = True
                        out.append("")
                        continue
                    bq_indent = _advance_col(0, after_bq)
                    if (was_indented_code or prev_blank) and bq_indent >= 4:
                        in_indented_code = True
                        prev_blank = False
                        out.append("")
                        continue
                    line = after_bq
                    indent = bq_indent
                    content = after_bq.lstrip(" \t")

        # Peel container prefixes (footnote definitions and list markers) before
        # checking for HTML comments or fenced code blocks starting on the same line.
        inner = content
        if indent == 0 and (fn_match := _FOOTNOTE_DEF_START_RE.match(inner)) is not None:
            container_indent = 4
            containers.append(("indent", 4))
            inner = inner[fn_match.end() :].lstrip(" \t")
            inner, nested_bq = _peel_bq_prefixes(inner)
            if nested_bq:
                containers.append(("bq", nested_bq))
        elif _LIST_MARKER_RE.match(inner) is not None:
            col = indent
            segment_start = 0
            started_indented_code = False
            while (list_match := _LIST_MARKER_RE.match(inner)) is not None:
                marker_end = col + len(list_match.group(1))
                after_ws = _advance_col(marker_end, list_match.group(2))
                ws_width = after_ws - marker_end
                inner = inner[list_match.end() :]
                if ws_width >= 5:
                    # CommonMark §5.2: >= 5 spaces after a list marker starts an
                    # indented code block on the list item's first line.
                    container_indent = marker_end + 1
                    started_indented_code = True
                    break
                container_indent = after_ws
                containers.append(("indent", after_ws - segment_start))
                segment_start = after_ws
                col = after_ws
                inner, nested_bq = _peel_bq_prefixes(inner)
                if nested_bq:
                    containers.append(("bq", nested_bq))
                    col = 0
                    segment_start = 0
            if started_indented_code:
                in_indented_code = True
                prev_blank = False
                out.append("")
                continue
        elif indent == 0:
            container_indent = None
        elif container_indent is not None:
            if indent < container_indent:
                container_indent = indent
            containers.append(("indent", container_indent))

        if inner.startswith("<!--") and "-->" not in inner[4:]:
            html_comment_containers = tuple(containers)
            prev_blank = False
            out.append("")
            continue

        fence_match = _FENCE_OPEN_RE.match(inner)
        if fence_match is not None:
            marker = fence_match.group(1) or fence_match.group(2)
            fence = (marker[0], len(marker), tuple(containers))
            prev_blank = False
            out.append("")
            continue

        prev_blank = False
        out.append(line)

    return "\n".join(out)


def _extract_citation_keys(markdown_body: str) -> set[str]:
    stripped = _strip_code_blocks(markdown_body)
    stripped = _INLINE_NON_PROSE_RE.sub(" ", stripped)
    while True:
        updated = _MD_LINK_RE.sub(lambda m: f" {m.group(1)} ", stripped)
        if updated == stripped:
            break
        stripped = updated
    stripped = _REF_LINK_DEF_RE.sub(" ", stripped)
    stripped = _FOOTNOTE_MARKER_RE.sub(" ", stripped)
    stripped = _URL_RE.sub(" ", stripped)

    keys: set[str] = set()
    for bracket in _CITE_BRACKET_RE.finditer(stripped):
        for match in _CITE_BRACKET_KEY_RE.finditer(bracket.group(1)):
            keys.add(match.group(1) or match.group(2))
    for match in _CITE_NARRATIVE_KEY_RE.finditer(stripped):
        keys.add(match.group(1) or match.group(2))
    return keys


def _extract_local_image_refs(markdown_body: str) -> set[str]:
    """Return referenced local static image paths (`/images/...` or `/pp.jpg`) outside code/comments."""
    stripped = _strip_code_blocks(markdown_body)
    stripped = _INLINE_CODE_OR_COMMENT_RE.sub(" ", stripped)
    refs: set[str] = set()
    for match in _LOCAL_IMAGE_MD_TARGET_RE.finditer(stripped):
        refs.add(unquote(match.group(1)))
    for match in _LOCAL_IMAGE_REF_DEF_RE.finditer(stripped):
        refs.add(unquote(match.group(1)))
    for match in _LOCAL_IMAGE_HTML_SRC_RE.finditer(stripped):
        refs.add(unquote(match.group(1) or match.group(2)))
    return refs


def _validate_static_images(
    posts_dir: Path,
    pages_dir: Path,
    static_dir: Path,
    extra_paths: list[Path] | None = None,
) -> list[str]:
    """Verify every file in `static/images/` is referenced and every local image ref exists."""
    errors: list[str] = []
    images_dir = static_dir / "images"
    disk_images: set[str] = set()
    if images_dir.is_dir():
        for img_path in sorted(images_dir.rglob("*")):
            if img_path.is_file():
                disk_images.add("/" + img_path.relative_to(static_dir).as_posix())

    referenced: set[str] = set()
    for path in sorted(posts_dir.glob("*.md")) + sorted(pages_dir.glob("*.md")):
        _, body = build.parse_frontmatter(path.read_text(encoding="utf-8"), str(path))
        for ref in sorted(_extract_local_image_refs(body)):
            referenced.add(ref)
            target = static_dir / ref.lstrip("/")
            if not target.is_file():
                errors.append(
                    f"{path.name}: references missing static image '{ref}' "
                    f"(expected static{ref})"
                )

    for extra in extra_paths or []:
        if extra.is_file():
            for match in _LOCAL_IMAGE_EXTRA_RE.finditer(extra.read_text(encoding="utf-8")):
                referenced.add(unquote(match.group(1)))

    unused = sorted(disk_images - referenced)
    if unused:
        errors.append(
            "static/images/ has unreferenced files — remove them or reference them in a post/page: "
            + ", ".join(f"static{p}" for p in unused)
        )
    return errors


def _validate_site_content(posts_dir: Path, pages_dir: Path, bib_path: Path) -> list[str]:
    """Validate structural frontmatter and BibTeX invariants across posts and pages."""
    errors: list[str] = []
    post_paths = sorted(posts_dir.glob("*.md"))
    page_paths = sorted(pages_dir.glob("*.md"))

    if not post_paths:
        errors.append(f"{posts_dir}: expected at least one post")
    page_stems = {p.stem for p in page_paths}
    for required in ("404", "about", "contact"):
        if required not in page_stems:
            errors.append(f"{pages_dir}: missing required standalone page '{required}.md'")

    bib_keys = set(_BIB_ENTRY_RE.findall(bib_path.read_text(encoding="utf-8")))
    cited_bib_keys: set[str] = set()

    for path in post_paths:
        fm, body = build.parse_frontmatter(path.read_text(encoding="utf-8"), str(path))
        if not isinstance(fm.get("title"), str) or not fm["title"].strip():
            errors.append(f"{path.name}: missing non-empty string 'title'")
        date_val = fm.get("date")
        if not isinstance(date_val, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date_val):
            errors.append(f"{path.name}: invalid ISO 'date' ({date_val!r})")
        if "updated" in fm:
            upd = fm["updated"]
            if not isinstance(upd, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", upd):
                errors.append(f"{path.name}: invalid ISO 'updated' ({upd!r})")
            elif isinstance(date_val, str) and upd < date_val:
                errors.append(f"{path.name}: 'updated' ({upd}) predates 'date' ({date_val})")
        if not isinstance(fm.get("author"), str) or not fm["author"].strip():
            errors.append(f"{path.name}: missing non-empty string 'author'")
        if not isinstance(fm.get("description"), str) or not fm["description"].strip():
            errors.append(f"{path.name}: missing non-empty string 'description'")
        tags = fm.get("tags")
        if not isinstance(tags, list) or len(tags) == 0:
            errors.append(f"{path.name}: 'tags' must be a non-empty list")
        else:
            for tag in tags:
                if not isinstance(tag, str) or not build.slugify(tag):
                    errors.append(f"{path.name}: invalid tag {tag!r}")
        for bool_key in ("bib", "no-toc", "published"):
            if bool_key in fm and not isinstance(fm[bool_key], bool):
                errors.append(f"{path.name}: '{bool_key}' must be a boolean")
        if "toc-depth" in fm and (
            not isinstance(fm["toc-depth"], int)
            or isinstance(fm["toc-depth"], bool)
            or fm["toc-depth"] < 1
        ):
            errors.append(f"{path.name}: 'toc-depth' must be a positive integer")
        if not body.strip():
            errors.append(f"{path.name}: empty body")
        rt = build.estimate_reading_time(body)
        if not (1 <= rt <= 60):
            errors.append(f"{path.name}: unexpected reading time {rt} min")

        cites = _extract_citation_keys(body)
        if fm.get("bib") is True:
            if not cites:
                errors.append(f"{path.name}: sets 'bib: true' but cites no BibTeX entries")
            missing = sorted(cites - bib_keys)
            if missing:
                errors.append(
                    f"{path.name}: cites keys missing from bib/bibliography.bib: {', '.join(missing)}"
                )
            cited_bib_keys |= cites & bib_keys
        else:
            stray_bib_cites = sorted(cites & bib_keys)
            if stray_bib_cites:
                errors.append(
                    f"{path.name}: cites BibTeX keys ({', '.join(stray_bib_cites)}) "
                    "without setting 'bib: true' in frontmatter"
                )

    unused_bib_keys = sorted(bib_keys - cited_bib_keys)
    if unused_bib_keys:
        errors.append(
            "bib/bibliography.bib has unreferenced entries — remove them or cite them in a post "
            f"with 'bib: true': {', '.join(unused_bib_keys)}"
        )

    for path in page_paths:
        fm, body = build.parse_frontmatter(path.read_text(encoding="utf-8"), str(path))
        if not isinstance(fm.get("title"), str) or not fm["title"].strip():
            errors.append(f"{path.name}: missing non-empty string 'title'")
        if not isinstance(fm.get("description"), str) or not fm["description"].strip():
            errors.append(f"{path.name}: missing non-empty string 'description'")
        if not body.strip():
            errors.append(f"{path.name}: empty body")

    return errors


def _is_repo_content_dir(node: ast.AST) -> str | None:
    if (
        isinstance(node, ast.BinOp)
        and isinstance(node.op, ast.Div)
        and isinstance(node.left, ast.Name)
        and node.left.id == "REPO_ROOT"
        and isinstance(node.right, ast.Constant)
        and node.right.value in ("posts", "pages")
    ):
        return str(node.right.value)
    return None


def _is_repo_content_file(node: ast.AST) -> tuple[str, str] | None:
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        content_dir = _is_repo_content_dir(node.left)
        if (
            content_dir is not None
            and isinstance(node.right, ast.Constant)
            and isinstance(node.right.value, str)
        ):
            return content_dir, node.right.value
        if (
            isinstance(node.left, ast.Name)
            and node.left.id == "REPO_ROOT"
            and isinstance(node.right, ast.Constant)
            and isinstance(node.right.value, str)
        ):
            for prefix in ("posts/", "pages/"):
                if node.right.value.startswith(prefix) and len(node.right.value) > len(prefix):
                    return prefix[:-1], node.right.value[len(prefix) :]
    return None


def _references_live_content(node: ast.AST) -> bool:
    return any(_is_repo_content_dir(child) is not None for child in ast.walk(node))


def _collect_synthetic_post_stems(func_node: ast.AST) -> set[str]:
    """Collect post stems explicitly created as synthetic fixtures inside a function."""
    stems: set[str] = set()
    for node in ast.walk(func_node):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr in ("write_text", "write_bytes")
            and isinstance(node.func.value, ast.BinOp)
            and isinstance(node.func.value.op, ast.Div)
            and _is_repo_content_dir(node.func.value.left) is None
            and isinstance(node.func.value.right, ast.Constant)
            and isinstance(node.func.value.right.value, str)
            and node.func.value.right.value.endswith(".md")
        ):
            stems.add(node.func.value.right.value.removesuffix(".md"))
        elif isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values, strict=True):
                if (
                    isinstance(key, ast.Constant)
                    and key.value == "slug"
                    and isinstance(value, ast.Constant)
                    and isinstance(value.value, str)
                ):
                    stems.add(value.value)
    return stems


def _find_content_coupled_test_literals(test_source: str, post_stems: set[str]) -> list[str]:
    """Flag tests pinned to specific live posts or pages so content edits cannot break CI."""
    tree = ast.parse(test_source)
    errors: list[str] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp):
            live_file = _is_repo_content_file(node)
            if live_file is not None:
                content_dir, filename = live_file
                errors.append(
                    f"tests/test_build.py:{node.lineno}: targets live file "
                    f"REPO_ROOT / {content_dir!r} / {filename!r} "
                    "— use synthetic fixtures for file-specific tests so content edits never break CI"
                )

    funcs: list[ast.FunctionDef | ast.AsyncFunctionDef] = []
    for stmt in tree.body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            funcs.append(stmt)
        elif isinstance(stmt, ast.ClassDef):
            for item in stmt.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    funcs.append(item)

    live_func_names: set[str] = {fn.name for fn in funcs if _references_live_content(fn)}
    changed = True
    while changed:
        changed = False
        for fn in funcs:
            if fn.name in live_func_names:
                continue
            for child in ast.walk(fn):
                if isinstance(child, ast.Call):
                    callee = (
                        child.func.id
                        if isinstance(child.func, ast.Name)
                        else child.func.attr
                        if isinstance(child.func, ast.Attribute)
                        else None
                    )
                    if callee in live_func_names:
                        live_func_names.add(fn.name)
                        changed = True
                        break

    live_funcs = [fn for fn in funcs if fn.name in live_func_names]
    referenced_globals: set[str] = {
        child.id
        for fn in live_funcs
        for child in ast.walk(fn)
        if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Load)
    }

    def _scan_stems(scope: ast.AST, excluded_stems: set[str]) -> None:
        check_stems = sorted(post_stems - excluded_stems)
        if not check_stems:
            return
        for node in ast.walk(scope):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                val = node.value
                for stem in check_stems:
                    if stem in val:
                        errors.append(
                            f"tests/test_build.py:{node.lineno}: hardcoded live post slug {stem!r} "
                            "— use synthetic fixtures for behavior tests and structural invariants "
                            "for real posts so content edits never break CI"
                        )

    for fn in live_funcs:
        _scan_stems(fn, _collect_synthetic_post_stems(fn))

    for stmt in tree.body:
        if isinstance(stmt, ast.Assign):
            targets = {t.id for t in stmt.targets if isinstance(t, ast.Name)}
            if targets & referenced_globals:
                _scan_stems(stmt.value, set())
        elif (
            isinstance(stmt, ast.AnnAssign)
            and isinstance(stmt.target, ast.Name)
            and stmt.target.id in referenced_globals
            and stmt.value is not None
        ):
            _scan_stems(stmt.value, set())

    return errors


class FrontmatterParserTests(unittest.TestCase):
    def test_all_real_posts_and_pages_satisfy_invariants(self) -> None:
        errors = _validate_site_content(
            REPO_ROOT / "posts",
            REPO_ROOT / "pages",
            REPO_ROOT / "bib" / "bibliography.bib",
        )
        self.assertEqual(errors, [], "\n".join(errors))

    def test_static_images_referenced_and_valid(self) -> None:
        extra_paths = sorted((REPO_ROOT / "lib").glob("*.typ")) + sorted(
            (REPO_ROOT / "static" / "css").glob("*.css")
        )
        errors = _validate_static_images(
            REPO_ROOT / "posts",
            REPO_ROOT / "pages",
            REPO_ROOT / "static",
            extra_paths=extra_paths,
        )
        self.assertEqual(errors, [], "\n".join(errors))

    def test_content_tests_decoupled_from_live_posts_and_pages(self) -> None:
        post_stems = {p.stem for p in (REPO_ROOT / "posts").glob("*.md")}
        test_source = Path(__file__).read_text(encoding="utf-8")
        coupled = _find_content_coupled_test_literals(test_source, post_stems)
        self.assertEqual(coupled, [], "\n".join(coupled))

        # Adding a future post and rewriting pages/about.md must keep all invariants green.
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            shutil.copytree(REPO_ROOT / "posts", tmp / "posts")
            shutil.copytree(REPO_ROOT / "pages", tmp / "pages")
            shutil.copyfile(REPO_ROOT / "bib" / "bibliography.bib", tmp / "bibliography.bib")

            (tmp / "posts" / "2099-01-01-future-post.md").write_text(
                "---\n"
                "title: Future Post\n"
                "date: 2099-01-01\n"
                "updated: 2099-02-01\n"
                "author: Jose Storopoli\n"
                "description: A future essay.\n"
                "tags: [gardening]\n"
                "no-toc: true\n"
                "published: true\n"
                "---\n"
                "Fresh content.\n",
                encoding="utf-8",
            )
            (tmp / "pages" / "about.md").write_text(
                "---\n"
                "title: About\n"
                "description: Updated bio.\n"
                "---\n"
                "Completely rewritten bio without previous links or sections.\n",
                encoding="utf-8",
            )

            errors = _validate_site_content(tmp / "posts", tmp / "pages", tmp / "bibliography.bib")
            self.assertEqual(errors, [], "\n".join(errors))
            posts = build.collect_posts(sorted((tmp / "posts").glob("*.md")))
            pages = build.collect_pages(sorted((tmp / "pages").glob("*.md")))
            sitemap = build.generate_sitemap(posts, pages)
            self.assertIn("<lastmod>2099-02-01</lastmod>", sitemap)

    def test_content_coupling_guard_distinguishes_synthetic_fixtures(self) -> None:
        test_source = Path(__file__).read_text(encoding="utf-8")
        # A future live post whose slug collides with a synthetic fixture must not trip the guard.
        colliding_stems = {
            "2026-01-04-alpha",
            "2025-01-01-alpha",
            "2026-01-04-gamma",
            "2026-01-04-sample",
            "2099-01-01-future-post",
        }
        self.assertEqual(
            _find_content_coupled_test_literals(test_source, colliding_stems),
            [],
        )

        # Actual live-content coupling (direct file paths or hardcoded slugs in live-content tests)
        # must still be caught.
        bad_direct = (
            "def test_bad():\n"
            '    return (REPO_ROOT / "posts" / "2026-01-04-alpha.md").read_text()\n'
        )
        self.assertTrue(_find_content_coupled_test_literals(bad_direct, {"2026-01-04-alpha"}))

        bad_live_slug = (
            "def test_bad_slug():\n"
            '    posts = list((REPO_ROOT / "posts").glob("*.md"))\n'
            '    assert posts[0].stem == "2026-01-04-alpha"\n'
        )
        self.assertTrue(_find_content_coupled_test_literals(bad_live_slug, {"2026-01-04-alpha"}))

        bad_global_slug = (
            'EXPECTED = ["2026-01-04-alpha"]\n'
            "def test_bad_global():\n"
            '    return [p.stem for p in (REPO_ROOT / "posts").glob("*.md")] == EXPECTED\n'
        )
        self.assertTrue(_find_content_coupled_test_literals(bad_global_slug, {"2026-01-04-alpha"}))

        bad_helper_slug = (
            "def _load_real():\n"
            '    return list((REPO_ROOT / "posts").glob("*.md"))\n'
            "def test_bad_helper():\n"
            '    assert _load_real()[0].stem == "2026-01-04-alpha"\n'
        )
        self.assertTrue(_find_content_coupled_test_literals(bad_helper_slug, {"2026-01-04-alpha"}))

    def test_crlf_bom_and_extra_thematic_breaks(self) -> None:
        doc = (
            "\ufeff---\r\n"
            'title: "Hello: world"\r\n'
            "date: 2025-01-02\r\n"
            "updated: 2025-03-04\r\n"
            "bib: true # inline comment\r\n"
            "no-toc: false\r\n"
            "toc-depth: 2\r\n"
            "tags:\r\n"
            "  - math\r\n"
            '  - "web development"\r\n'
            "  - 'it''s fine'\r\n"
            "---\r\n"
            "First paragraph\r\n"
            "\r\n"
            "---\r\n"
            "\r\n"
            "Second paragraph\r\n"
        )
        fm, body = build.parse_frontmatter(doc, "crlf.md")
        self.assertEqual(fm["title"], "Hello: world")
        self.assertEqual(fm["date"], "2025-01-02")
        self.assertEqual(fm["updated"], "2025-03-04")
        self.assertIs(fm["bib"], True)
        self.assertIs(fm["no-toc"], False)
        self.assertEqual(fm["toc-depth"], 2)
        self.assertEqual(fm["tags"], ["math", "web development", "it's fine"])
        self.assertIn("First paragraph", body)
        self.assertIn("Second paragraph", body)

    def test_inline_list_with_quotes_commas_and_empty(self) -> None:
        doc = (
            "---\n"
            'tags: ["a, b", \'c, d\', plain]\n'
            "empty: []\n"
            "nullable: null\n"
            'sharp: "C# guide" # trailing comment\n'
            "---\n"
            "body\n"
        )
        fm, _ = build.parse_frontmatter(doc)
        self.assertEqual(fm["tags"], ["a, b", "c, d", "plain"])
        self.assertEqual(fm["empty"], [])
        self.assertIsNone(fm["nullable"])
        self.assertEqual(fm["sharp"], "C# guide")

    def test_invalid_frontmatter_and_dates_raise(self) -> None:
        with self.assertRaises(ValueError):
            build.parse_frontmatter("no frontmatter here")
        with self.assertRaises(ValueError):
            build.parse_frontmatter("---\ntitle: Unclosed\n")
        with self.assertRaises(ValueError):
            build.parse_frontmatter("---\ndate: 2024-02-31\n---\nbody\n")

    def test_collect_posts_sorts_newest_first(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            posts_dir = Path(tmpdir)
            (posts_dir / "2025-01-01-alpha.md").write_text(
                "---\ntitle: Alpha\ndate: 2025-01-01\ntags: [math]\npublished: true\n---\nAlpha body.\n",
                encoding="utf-8",
            )
            (posts_dir / "2025-01-01-beta.md").write_text(
                "---\ntitle: Beta\ndate: 2025-01-01\ntags: [math]\npublished: true\n---\nBeta body.\n",
                encoding="utf-8",
            )
            (posts_dir / "2026-01-04-gamma.md").write_text(
                "---\ntitle: Gamma\ndate: 2026-01-04\nupdated: 2026-11-25\ntags: [rust]\npublished: true\n---\nGamma body.\n",
                encoding="utf-8",
            )
            synthetic = build.collect_posts(sorted(posts_dir.glob("*.md")))
            self.assertEqual(
                [p["slug"] for p in synthetic],
                ["2026-01-04-gamma", "2025-01-01-beta", "2025-01-01-alpha"],
            )
            self.assertEqual(synthetic[0]["updated"], "2026-11-25")
            self.assertGreaterEqual(synthetic[0]["reading_time"], 1)

        real_posts = build.collect_posts(sorted((REPO_ROOT / "posts").glob("*.md")))
        keys = [(p["date"], p["slug"]) for p in real_posts]
        self.assertEqual(keys, sorted(keys, reverse=True))
        self.assertTrue(all(p["published"] is True for p in real_posts))

    def test_collect_posts_filters_by_published_flag(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            posts_dir = Path(tmpdir)
            (posts_dir / "2026-01-01-published.md").write_text(
                "---\ntitle: Published\ndate: 2026-01-01\ntags: [math]\npublished: true\n---\nBody.\n",
                encoding="utf-8",
            )
            (posts_dir / "2026-01-02-explicit-draft.md").write_text(
                "---\ntitle: Explicit Draft\ndate: 2026-01-02\ntags: [math]\npublished: false\n---\nBody.\n",
                encoding="utf-8",
            )
            (posts_dir / "2026-01-03-default-draft.md").write_text(
                "---\ntitle: Default Draft\ndate: 2026-01-03\ntags: [math]\n---\nBody.\n",
                encoding="utf-8",
            )

            all_paths = sorted(posts_dir.glob("*.md"))
            published = build.collect_posts(all_paths)
            self.assertEqual([p["slug"] for p in published], ["2026-01-01-published"])
            self.assertTrue(published[0]["published"])

            everyone = build.collect_posts(all_paths, include_unpublished=True)
            self.assertEqual(
                [(p["slug"], p["published"]) for p in everyone],
                [
                    ("2026-01-03-default-draft", False),
                    ("2026-01-02-explicit-draft", False),
                    ("2026-01-01-published", True),
                ],
            )

            for bad_val in ('"true"', "1", "null", ""):
                with self.subTest(bad_val=bad_val):
                    bad_path = posts_dir / "2026-01-04-bad-published.md"
                    bad_path.write_text(
                        f"---\ntitle: Bad\ndate: 2026-01-04\ntags: [math]\npublished: {bad_val}\n---\nBody.\n",
                        encoding="utf-8",
                    )
                    with self.assertRaises(build.BuildError) as ctx:
                        build.collect_posts([bad_path])
                    self.assertIn("'published' must be a boolean", str(ctx.exception))
                    bad_path.unlink()


class CitationExtractionTests(unittest.TestCase):
    def test_extracts_supported_pandoc_citation_forms(self) -> None:
        cases = {
            "parenthetical": ("See [@alpha2024].", {"alpha2024"}),
            "parenthetical_locator_and_prefix": (
                "Result [see @alpha2024, pp. 10-12].",
                {"alpha2024"},
            ),
            "parenthetical_multiple": (
                "Prior work [@alpha2024; @beta-2025, ch. 1].",
                {"alpha2024", "beta-2025"},
            ),
            "parenthetical_multiline": (
                "Prior work [see @alpha2024,\np. 4; also -@beta-2025].",
                {"alpha2024", "beta-2025"},
            ),
            "suppress_author": ("Author argues this [-@alpha2024].", {"alpha2024"}),
            "suppress_author_prefix_and_locator": (
                "Author argues [see -@alpha2024, p. 42].",
                {"alpha2024"},
            ),
            "mixed_normal_and_suppress_author": (
                "Compare [@alpha2024; -@beta-2025] and [-@gamma:2026;-@delta.2027].",
                {"alpha2024", "beta-2025", "gamma:2026", "delta.2027"},
            ),
            "narrative_start_of_line": ("@alpha2024 argued this point.", {"alpha2024"}),
            "narrative_mid_sentence_and_locator": (
                "As @alpha2024 [p. 33] showed, @beta-2025 agrees.",
                {"alpha2024", "beta-2025"},
            ),
            "narrative_with_punctuation_and_delimiters": (
                'See (@alpha2024), "@beta-2025", *@gamma:2026*, @delta.2027: and @epsilon_2028\'s work.',
                {"alpha2024", "beta-2025", "gamma:2026", "delta.2027", "epsilon_2028"},
            ),
            "braced_keys": (
                "Forms [@{alpha2024}], [-@{beta-2025}], and @{gamma:2026}.",
                {"alpha2024", "beta-2025", "gamma:2026"},
            ),
            "footnote_definition": (
                "[^note]: Based on @alpha2024 and [-@beta-2025].",
                {"alpha2024", "beta-2025"},
            ),
            "indented_footnote_and_list_continuations": (
                (
                    "[^note]:\n"
                    "    First paragraph.\n"
                    "\n"
                    "    Second paragraph citing @alpha2024 and [-@beta-2025].\n"
                    "\n"
                    "- List item\n"
                    "\n"
                    "  Continuation citing @gamma:2026.\n"
                    "\n"
                    "Lazy continuation\n"
                    "    citing @delta.2027.\n"
                ),
                {"alpha2024", "beta-2025", "gamma:2026", "delta.2027"},
            ),
            "html_comment_with_unmatched_backtick": (
                "<!-- An unfinished ` example -->\n\nSee [@alpha2024] and `code`.",
                {"alpha2024"},
            ),
            "inline_comment_with_unmatched_backtick": (
                "Text <!-- unfinished ` --> and @alpha2024 with `code`.",
                {"alpha2024"},
            ),
            "multiline_comment_with_fence_and_backtick": (
                (
                    "<!--\n"
                    "```julia\n"
                    "unclosed ` comment\n"
                    "-->\n"
                    "\n"
                    "See [-@alpha2024] and `code`.\n"
                ),
                {"alpha2024"},
            ),
            "inline_code_with_comment_and_math_delimiters": (
                "Use `<!--` and `$` before [@alpha2024], then `-->` and $x$.",
                {"alpha2024"},
            ),
            "list_item_starting_with_fenced_code": (
                (
                    "-   ```julia\n"
                    "    @model function demo()\n"
                    "    end\n"
                    "    ```\n"
                    "\n"
                    "See [@alpha2024].\n"
                ),
                {"alpha2024"},
            ),
            "ordered_and_nested_list_starting_with_fenced_code": (
                (
                    "1.  ```python\n"
                    "    @decorator\n"
                    "    def f(): pass\n"
                    "    ```\n"
                    "\n"
                    "- - ~~~toml\n"
                    "    @ignored\n"
                    "    ~~~\n"
                    "\n"
                    "[^fn]: ```julia\n"
                    "    @fn_code\n"
                    "    ```\n"
                    "\n"
                    "See [-@alpha2024] and @beta-2025.\n"
                ),
                {"alpha2024", "beta-2025"},
            ),
            "list_item_first_line_indented_code_and_comment": (
                (
                    "-     @indented_on_list_first_line\n"
                    "      @still_indented\n"
                    "\n"
                    "-   <!--\n"
                    "    @commented_in_list\n"
                    "    -->\n"
                    "\n"
                    "See [@alpha2024].\n"
                ),
                {"alpha2024"},
            ),
            "list_contained_blockquote_fenced_code": (
                (
                    "1.  > ```julia\n"
                    "    > @model function demo()\n"
                    "    > end\n"
                    "    > ```\n"
                    "\n"
                    "See [@alpha2024].\n"
                ),
                {"alpha2024"},
            ),
            "nested_blockquote_and_list_fenced_and_comment_containers": (
                (
                    "> -   ```julia\n"
                    ">     @model_in_quoted_list\n"
                    ">     ```\n"
                    "\n"
                    "> 1.  > ```python\n"
                    ">     > @decorator\n"
                    ">     > ```\n"
                    "\n"
                    "1.  > <!--\n"
                    "    > @commented_in_quoted_list\n"
                    "    > -->\n"
                    "\n"
                    "> ```julia\n"
                    "> @unclosed_fence_in_quote\n"
                    "\n"
                    "See [@alpha2024] and [-@beta-2025].\n"
                ),
                {"alpha2024", "beta-2025"},
            ),
        }
        for name, (body, expected) in cases.items():
            with self.subTest(case=name):
                self.assertEqual(_extract_citation_keys(body), expected)

    def test_ignores_non_citation_at_signs(self) -> None:
        body = (
            "Escaped \\@alpha2024, [\\@beta-2025], and [\\-@gamma:2026].\n"
            "Email user@example.com, [user@example.com], <user@example.com>,\n"
            "and [contact](mailto:user@example.com).\n"
            "URLs https://example.com/@alpha2024, <https://example.com/@beta-2025>,\n"
            "[profile](https://example.com/@gamma:2026), and ![img](/img/@delta.png).\n"
            "[ref]: https://example.com/@epsilon_2028\n"
            "Inline code `@alpha2024`, `[-@beta-2025]`, `` `@gamma:2026` ``.\n"
            "<!-- @alpha2024 [-@beta-2025] -->\n"
            '<a href="https://example.com/@alpha2024">link</a>\n'
            "Inline math $@alpha2024$ and display math:\n"
            "$$\n@beta-2025\n$$\n"
            "Word-attached foo-@alpha2024, [foo-@beta-2025], [--@gamma:2026],\n"
            "bare -@delta.2027 outside brackets, @@epsilon_2028, and footnote [^@note].\n"
            "```julia\n"
            "@model function demo()\n"
            "[-@alpha2024]\n"
            "```\n"
            "   ~~~toml\n"
            '   remote = "git@github.com:org/repo"\n'
            "   @beta-2025\n"
            "   ~~~\n"
            "\n"
            "    @model function indented_spaces()\n"
            "        x = [-@alpha2024]\n"
            "    end\n"
            "\n"
            "\t@macro_tab_indented\n"
            "\n"
            "> Quoted code:\n"
            ">\n"
            ">     @quoted_indented\n"
            "\n"
            "[^fn]:\n"
            "    Footnote prose.\n"
            "\n"
            "        @indented_code_in_footnote\n"
            "\n"
            "- List item\n"
            "\n"
            "      @indented_code_in_list\n"
        )
        self.assertEqual(_extract_citation_keys(body), set())

    def test_validate_site_content_accepts_suppress_author_and_narrative_citations(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            posts_dir = tmp / "posts"
            pages_dir = tmp / "pages"
            posts_dir.mkdir()
            pages_dir.mkdir()

            for page_name in ("404", "about", "contact"):
                (pages_dir / f"{page_name}.md").write_text(
                    f'---\ntitle: "Page {page_name}"\ndescription: Page {page_name}.\n---\nBody.\n',
                    encoding="utf-8",
                )

            bib_path = tmp / "bibliography.bib"
            bib_path.write_text(
                "@article{alpha2024,\n  title = {Alpha},\n}\n"
                "@book{beta-2025,\n  title = {Beta},\n}\n"
                "@misc{gamma:2026,\n  title = {Gamma},\n}\n"
                "@misc{delta.2027,\n  title = {Delta},\n}\n",
                encoding="utf-8",
            )

            (posts_dir / "2026-01-01-suppress-author.md").write_text(
                "---\n"
                "title: Suppress Author Only\n"
                "date: 2026-01-01\n"
                "author: Test Author\n"
                "description: Uses suppress-author syntax.\n"
                "tags: [testing]\n"
                "bib: true\n"
                "---\n"
                "The author proved this earlier [-@alpha2024, p. 7].\n",
                encoding="utf-8",
            )
            (posts_dir / "2026-01-02-narrative.md").write_text(
                "---\n"
                "title: Narrative Only\n"
                "date: 2026-01-02\n"
                "author: Test Author\n"
                "description: Uses narrative and braced syntax.\n"
                "tags: [testing]\n"
                "bib: true\n"
                "---\n"
                "@beta-2025 [p. 12] introduced the idea, and @{gamma:2026} extended it [-@{delta.2027}].\n",
                encoding="utf-8",
            )

            errors = _validate_site_content(posts_dir, pages_dir, bib_path)
            self.assertEqual(errors, [], "\n".join(errors))

    def test_validate_site_content_catches_missing_and_stray_suppress_or_narrative_citations(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            posts_dir = tmp / "posts"
            pages_dir = tmp / "pages"
            posts_dir.mkdir()
            pages_dir.mkdir()

            for page_name in ("404", "about", "contact"):
                (pages_dir / f"{page_name}.md").write_text(
                    f'---\ntitle: "Page {page_name}"\ndescription: Page {page_name}.\n---\nBody.\n',
                    encoding="utf-8",
                )

            bib_path = tmp / "bibliography.bib"
            bib_path.write_text(
                "@article{alpha2024,\n  title = {Alpha},\n}\n"
                "@book{beta-2025,\n  title = {Beta},\n}\n",
                encoding="utf-8",
            )

            (posts_dir / "2026-01-01-missing-bib-keys.md").write_text(
                "---\n"
                "title: Missing Keys\n"
                "date: 2026-01-01\n"
                "author: Test Author\n"
                "description: Cites unknown keys.\n"
                "tags: [testing]\n"
                "bib: true\n"
                "---\n"
                "See [-@ghost2026] and @phantom2027.\n",
                encoding="utf-8",
            )
            (posts_dir / "2026-01-02-stray-without-bib.md").write_text(
                "---\n"
                "title: Stray Citations\n"
                "date: 2026-01-02\n"
                "author: Test Author\n"
                "description: Forgot bib true.\n"
                "tags: [testing]\n"
                "---\n"
                "As @alpha2024 noted [-@beta-2025].\n",
                encoding="utf-8",
            )

            errors = _validate_site_content(posts_dir, pages_dir, bib_path)
            joined = "\n".join(errors)
            self.assertIn("ghost2026", joined)
            self.assertIn("phantom2027", joined)
            self.assertIn("without setting 'bib: true'", joined)
            self.assertIn("alpha2024", joined)
            self.assertIn("beta-2025", joined)
            self.assertIn("unreferenced entries", joined)

    def test_validate_site_content_ignores_code_and_escaped_at_in_bib_post(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            posts_dir = tmp / "posts"
            pages_dir = tmp / "pages"
            posts_dir.mkdir()
            pages_dir.mkdir()

            for page_name in ("404", "about", "contact"):
                (pages_dir / f"{page_name}.md").write_text(
                    f'---\ntitle: "Page {page_name}"\ndescription: Page {page_name}.\n---\nBody.\n',
                    encoding="utf-8",
                )

            bib_path = tmp / "bibliography.bib"
            bib_path.write_text("@article{alpha2024,\n  title = {Alpha},\n}\n", encoding="utf-8")

            (posts_dir / "2026-01-01-no-real-cites.md").write_text(
                "---\n"
                "title: No Real Citations\n"
                "date: 2026-01-01\n"
                "author: Test Author\n"
                "description: Only escaped, code, and URL at-signs.\n"
                "tags: [testing]\n"
                "bib: true\n"
                "---\n"
                "See \\@alpha2024, `[-@alpha2024]`, and https://example.com/@alpha2024.\n"
                "\n"
                "    @model function demo()\n"
                "        return @alpha2024\n"
                "    end\n",
                encoding="utf-8",
            )

            errors = _validate_site_content(posts_dir, pages_dir, bib_path)
            joined = "\n".join(errors)
            self.assertIn("cites no BibTeX entries", joined)
            self.assertIn("unreferenced entries", joined)
            self.assertNotIn("model", joined)

    def test_validate_site_content_ignores_indented_code_in_valid_bib_post(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            posts_dir = tmp / "posts"
            pages_dir = tmp / "pages"
            posts_dir.mkdir()
            pages_dir.mkdir()

            for page_name in ("404", "about", "contact"):
                (pages_dir / f"{page_name}.md").write_text(
                    f'---\ntitle: "Page {page_name}"\ndescription: Page {page_name}.\n---\nBody.\n',
                    encoding="utf-8",
                )

            bib_path = tmp / "bibliography.bib"
            bib_path.write_text("@article{alpha2024,\n  title = {Alpha},\n}\n", encoding="utf-8")

            (posts_dir / "2026-01-01-bib-with-indented-code.md").write_text(
                "---\n"
                "title: Bib Post With Indented Code\n"
                "date: 2026-01-01\n"
                "author: Test Author\n"
                "description: Cites entry and includes indented code block.\n"
                "tags: [testing]\n"
                "bib: true\n"
                "---\n"
                "As shown earlier [-@alpha2024], consider:\n"
                "\n"
                "    @model function demo()\n"
                "        x ~ Normal(0, 1)\n"
                "    end\n",
                encoding="utf-8",
            )

            errors = _validate_site_content(posts_dir, pages_dir, bib_path)
            self.assertEqual(errors, [], "\n".join(errors))

    def test_validate_site_content_accepts_bibtex_whitespace_and_directives(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            posts_dir = tmp / "posts"
            pages_dir = tmp / "pages"
            posts_dir.mkdir()
            pages_dir.mkdir()

            for page_name in ("404", "about", "contact"):
                (pages_dir / f"{page_name}.md").write_text(
                    f'---\ntitle: "Page {page_name}"\ndescription: Page {page_name}.\n---\nBody.\n',
                    encoding="utf-8",
                )

            bib_path = tmp / "bibliography.bib"
            bib_path.write_text(
                "@comment{ignored note, with comma}\n"
                '@preamble{"ignored preamble, with comma"}\n'
                '@string{press = "Test Press, Inc."}\n'
                "@article{\n"
                "  alpha2024,\n"
                "  title = {Alpha},\n"
                "}\n"
                "@book { beta-2025 ,\n"
                "  title = {Beta},\n"
                "}\n"
                "@MISC(\n"
                "  gamma:2026\n"
                "  ,\n"
                "  title = {Gamma},\n"
                ")\n",
                encoding="utf-8",
            )

            (posts_dir / "2026-01-01-bib-formatting.md").write_text(
                "---\n"
                "title: Bib Formatting\n"
                "date: 2026-01-01\n"
                "author: Test Author\n"
                "description: Cites entries formatted with varied BibTeX whitespace.\n"
                "tags: [testing]\n"
                "bib: true\n"
                "---\n"
                "See [@alpha2024], [-@beta-2025], and @gamma:2026.\n",
                encoding="utf-8",
            )

            errors = _validate_site_content(posts_dir, pages_dir, bib_path)
            self.assertEqual(errors, [], "\n".join(errors))


class StaticImageHygieneTests(unittest.TestCase):
    def test_accepts_referenced_images_including_unpublished_posts(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            posts_dir = tmp / "posts"
            pages_dir = tmp / "pages"
            static_dir = tmp / "static"
            (static_dir / "images" / "sub").mkdir(parents=True)
            posts_dir.mkdir()
            pages_dir.mkdir()

            (static_dir / "pp.jpg").write_bytes(b"jpg")
            (static_dir / "images" / "hero.png").write_bytes(b"png")
            (static_dir / "images" / "sub" / "diagram.svg").write_text("<svg/>", encoding="utf-8")

            (pages_dir / "about.md").write_text(
                '---\ntitle: About\ndescription: About.\n---\n<img src="/pp.jpg" alt="Me" />\n',
                encoding="utf-8",
            )
            (posts_dir / "2026-01-01-pub.md").write_text(
                "---\ntitle: Pub\ndate: 2026-01-01\ntags: [t]\npublished: true\n---\n"
                "[![Hero](/images/hero.png)](https://example.com)\n",
                encoding="utf-8",
            )
            (posts_dir / "2026-01-02-draft.md").write_text(
                "---\ntitle: Draft\ndate: 2026-01-02\ntags: [t]\npublished: false\n---\n"
                "![Diagram](/images/sub/diagram.svg)\n",
                encoding="utf-8",
            )

            errors = _validate_static_images(posts_dir, pages_dir, static_dir)
            self.assertEqual(errors, [], "\n".join(errors))

    def test_catches_unreferenced_and_missing_images_ignoring_code_and_comments(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            posts_dir = tmp / "posts"
            pages_dir = tmp / "pages"
            static_dir = tmp / "static"
            (static_dir / "images").mkdir(parents=True)
            posts_dir.mkdir()
            pages_dir.mkdir()

            (static_dir / "images" / "orphan.png").write_bytes(b"png")
            (static_dir / "images" / "commented-only.png").write_bytes(b"png")

            (posts_dir / "2026-01-01-draft.md").write_text(
                "---\ntitle: Draft\ndate: 2026-01-01\ntags: [t]\npublished: false\n---\n"
                "![Missing](/images/missing.svg)\n"
                "<!-- ![Commented](/images/commented-only.png) -->\n"
                "Inline `![Example](/images/code-only.png)`\n"
                "```md\n"
                "![Fence](/images/fence-only.png)\n"
                "```\n",
                encoding="utf-8",
            )

            errors = _validate_static_images(posts_dir, pages_dir, static_dir)
            joined = "\n".join(errors)
            self.assertIn("2026-01-01-draft.md", joined)
            self.assertIn("/images/missing.svg", joined)
            self.assertIn("static/images/orphan.png", joined)
            self.assertIn("static/images/commented-only.png", joined)
            self.assertNotIn("code-only.png", joined)
            self.assertNotIn("fence-only.png", joined)


SAMPLE_TYPST_POST_HTML = """<!DOCTYPE html>
<html>
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Jose Storopoli, PhD - Sample Post</title>
    <meta name="description" content="Sample description.">
  </head>
  <body>
    <header class="post-header"><nav><a href="/">Home</a></nav></header>
    <main>
      <article>
        <h1>Sample Post</h1>
        <div class="post-meta">
          <time datetime="2026-01-04">2026-01-04</time>
          <span class="post-updated">updated <time datetime="2026-11-25">2026-11-25</time></span>
          <span class="reading-time">5 min read</span>
        </div>
        <details id="table-of-contents" class="toc">
          <summary>Contents</summary>
          <nav><ol><li><a href="#intro">Intro</a></li></ol></nav>
        </details>
        <section>
          <h2 id="intro">Intro</h2>
          <p>See <a href="/posts/other.html">other</a> and <a href="#fn1" role="doc-noteref">1</a>.</p>
          <p>Inline math: <math><mi>x</mi></math>.</p>
          <math display="block"><msup><mi>a</mi><mn>2</mn></msup></math>
          <h3 id="code-sample">Code</h3>
          <pre><code data-lang="rust"><span style="color: #d73948">let</span> <span style="color: #4b69c6">html</span> = <span style="color: #198810">"&lt;a href=\"/do-not-rewrite\"&gt;&lt;span style=\"color: #123456\"&gt;x&lt;/span&gt;&lt;/a&gt;"</span>;</code></pre>
          <pre><code>plain block without lang</code></pre>
          <table><thead><tr><th><math><mi>b</mi></math></th><th><math><msup><mi>b</mi><mn>1</mn></msup><mo>mod</mo><mn>7</mn></math></th></tr></thead><tbody><tr><td>2</td><td>2</td></tr></tbody></table>
          <figure><img src="/images/demo.png" alt="Demo" loading="lazy"><figcaption>Demo</figcaption></figure>
          <figure><img src="/images/second.svg" alt="Second" loading="lazy"><figcaption>Second</figcaption></figure>
          <h4 id="sub">Sub</h4>
          <h2>No ID heading</h2>
          <h5 id="eyebrow">Eyebrow</h5>
        </section>
      </article>
      <nav class="post-nav" aria-label="Post navigation">
        <div class="post-nav-prev"><a href="/posts/older.html" rel="prev"><span class="post-nav-label">← Previous</span><span class="post-nav-title">Older Post</span></a></div>
      </nav>
    </main>
    <footer>Footer</footer>
    <section role="doc-endnotes">
      <ol>
        <li id="fn1"><p>Note with <a href="/about.html">about link</a> and <span style="color: #74747c">// comment</span>.</p></li>
      </ol>
    </section>
  </body>
</html>
"""


class HtmlPostprocessorTests(unittest.TestCase):
    def test_postprocess_full_post(self) -> None:
        meta = build.PageMeta(
            title="Sample Post",
            description="Sample description.",
            canonical_url="https://storopoli.com/posts/sample.html",
            og_type="article",
            published_time="2026-01-04",
            modified_time="2026-11-25",
            add_heading_anchors=True,
        )
        image_manifest = {
            "/images/demo.png": {"width": 800, "height": 600, "webp": "/images/demo.webp"},
            "/images/second.svg": {"width": 400, "height": 300},
        }
        out = build.postprocess_html(
            SAMPLE_TYPST_POST_HTML, "/css/site.deadbeef.css", meta, image_manifest
        )

        # Head tags injected without duplicating <meta name="description">
        self.assertEqual(out.count('name="description"'), 1)
        self.assertIn('<link rel="stylesheet" href="/css/site.deadbeef.css">', out)
        self.assertIn('<link rel="canonical" href="https://storopoli.com/posts/sample.html">', out)
        self.assertIn('<meta property="og:site_name" content="Jose Storopoli, PhD">', out)
        self.assertIn('<meta property="og:title" content="Sample Post">', out)
        self.assertIn('<meta property="og:description" content="Sample description.">', out)
        self.assertIn('<meta property="og:url" content="https://storopoli.com/posts/sample.html">', out)
        self.assertIn('<meta property="og:type" content="article">', out)
        self.assertIn('<meta property="article:published_time" content="2026-01-04">', out)
        self.assertIn('<meta property="article:modified_time" content="2026-11-25">', out)
        self.assertIn('<meta name="twitter:card" content="summary">', out)
        self.assertIn('<meta name="twitter:title" content="Sample Post">', out)
        self.assertIn('<meta name="twitter:description" content="Sample description.">', out)

        # Endnotes relocated inside <article>, before <nav class="post-nav"> and <footer>
        endnotes_pos = out.index('<section role="doc-endnotes">')
        article_close_pos = out.index("</article>")
        nav_pos = out.index('<nav class="post-nav"')
        footer_pos = out.index("<footer>")
        self.assertLess(endnotes_pos, article_close_pos)
        self.assertLess(article_close_pos, nav_pos)
        self.assertLess(nav_pos, footer_pos)

        # Block math wrapped; inline math untouched
        self.assertIn('<div class="math-block"><math display="block">', out)
        self.assertIn("</math></div>", out)
        self.assertIn("Inline math: <math><mi>x</mi></math>.", out)

        # Syntax highlight tokens mapped (including inside endnotes) without tripping on code text
        self.assertIn('<span class="tok-red">let</span>', out)
        self.assertIn('<span class="tok-blue">html</span>', out)
        self.assertIn('<span class="tok-green">"&lt;a href=', out)
        self.assertIn('<span class="tok-gray">// comment</span>', out)

        # Language-tagged <pre><code data-lang="..."> wrapped in .code-block + .code-lang;
        # untagged <pre><code> left unwrapped.
        self.assertIn(
            '<div class="code-block"><div class="code-lang">rust</div><pre><code data-lang="rust">',
            out,
        )
        self.assertIn("</code></pre></div>", out)
        self.assertIn("<pre><code>plain block without lang</code></pre>", out)
        self.assertEqual(out.count('class="code-block"'), 1)

        # Tables inside <main> wrapped in .table-wrap
        self.assertIn(
            '<div class="table-wrap"><table><thead><tr><th><math><mi>b</mi></math></th>',
            out,
        )
        self.assertIn("</tbody></table></div>", out)

        # Section anchors injected on h2-h4 with id, NOT on h2 without id or h5
        self.assertIn(
            '<h2 id="intro">Intro<a class="heading-anchor" href="#intro" '
            'aria-label="Link to this section">#</a></h2>',
            out,
        )
        self.assertIn(
            '<h3 id="code-sample">Code<a class="heading-anchor" href="#code-sample" '
            'aria-label="Link to this section">#</a></h3>',
            out,
        )
        self.assertIn(
            '<h4 id="sub">Sub<a class="heading-anchor" href="#sub" '
            'aria-label="Link to this section">#</a></h4>',
            out,
        )
        self.assertIn("<h2>No ID heading</h2>", out)
        self.assertIn('<h5 id="eyebrow">Eyebrow</h5>', out)

        # Image enhancement: first image gets fetchpriority="high" (no loading="lazy")
        # and WebP <picture> wrapper; second keeps loading="lazy" and gets dimensions.
        self.assertIn(
            '<picture><source srcset="/images/demo.webp" type="image/webp">'
            '<img src="/images/demo.png" alt="Demo" fetchpriority="high" '
            'width="800" height="600" decoding="async"></picture>',
            out,
        )
        self.assertIn(
            '<img src="/images/second.svg" alt="Second" loading="lazy" '
            'width="400" height="300" decoding="async">',
            out,
        )

    def test_postprocess_injects_description_when_missing_and_noindex_on_404(self) -> None:
        raw = "<!DOCTYPE html><html><head><title>404</title></head><body><main><h1>404</h1></main></body></html>"
        meta = build.PageMeta(
            title="Page Not Found",
            description="Missing page.",
            canonical_url="https://storopoli.com/404.html",
            og_type="website",
            noindex=True,
            add_heading_anchors=False,
        )
        out = build.postprocess_html(raw, "/css/site.12345678.css", meta)
        self.assertIn('<meta name="description" content="Missing page.">', out)
        self.assertIn('<meta name="robots" content="noindex">', out)

    def test_postprocess_endnotes_fallback_to_main_without_article(self) -> None:
        raw = (
            "<!DOCTYPE html><html><head><title>About</title></head><body>"
            "<main><p>Hi</p></main><footer>Foot</footer>"
            '<section role="doc-endnotes"><ol><li>Note</li></ol></section>'
            "</body></html>"
        )
        meta = build.PageMeta(
            title="About",
            description="About page.",
            canonical_url="https://storopoli.com/about.html",
        )
        out = build.postprocess_html(raw, "/css/site.12345678.css", meta)
        self.assertLess(out.index('<section role="doc-endnotes">'), out.index("</main>"))

    def test_postprocess_fails_on_unmapped_highlight_color(self) -> None:
        raw = (
            "<!DOCTYPE html><html><head><title>T</title></head><body>"
            '<main><pre><code><span style="color: #abcdef">tok</span></code></pre></main>'
            "</body></html>"
        )
        meta = build.PageMeta(title="T", description="D", canonical_url="https://storopoli.com/t.html")
        with self.assertRaises(build.BuildError) as ctx:
            build.postprocess_html(raw, "/css/site.css", meta)
        self.assertIn("#abcdef", str(ctx.exception))

    def test_postprocess_fails_without_head(self) -> None:
        meta = build.PageMeta(title="T", description="D", canonical_url="https://storopoli.com/t.html")
        with self.assertRaises(build.BuildError):
            build.postprocess_html("<html><body><main></main></body></html>", "/css/site.css", meta)

    def test_postprocess_reuses_head_description_when_meta_description_omitted(self) -> None:
        raw = (
            "<!DOCTYPE html><html><head><title>Tag</title>"
            '<meta name="description" content="All posts tagged &quot;math&quot; &amp; logic.">'
            "</head><body><main><h1>math</h1></main></body></html>"
        )
        meta = build.PageMeta(
            title='Posts tagged "math"',
            description=None,
            canonical_url="https://storopoli.com/tags/math.html",
        )
        out = build.postprocess_html(raw, "/css/site.12345678.css", meta)
        self.assertEqual(out.count('name="description"'), 1)
        expected = "All posts tagged &quot;math&quot; &amp; logic."
        self.assertIn(f'<meta property="og:description" content="{expected}">', out)
        self.assertIn(f'<meta name="twitter:description" content="{expected}">', out)

    def test_postprocess_fails_when_head_and_meta_descriptions_disagree(self) -> None:
        raw = (
            "<!DOCTYPE html><html><head><title>Home</title>"
            '<meta name="description" content="New description.">'
            "</head><body><main></main></body></html>"
        )
        meta = build.PageMeta(
            title="Home",
            description="Stale duplicated description.",
            canonical_url="https://storopoli.com/",
        )
        with self.assertRaises(build.BuildError) as ctx:
            build.postprocess_html(raw, "/css/site.css", meta)
        self.assertIn("New description.", str(ctx.exception))
        self.assertIn("Stale duplicated description.", str(ctx.exception))

    def test_postprocess_fails_when_description_missing_from_head_and_meta(self) -> None:
        raw = "<!DOCTYPE html><html><head><title>T</title></head><body><main></main></body></html>"
        meta = build.PageMeta(title="T", description=None, canonical_url="https://storopoli.com/t.html")
        with self.assertRaises(build.BuildError) as ctx:
            build.postprocess_html(raw, "/css/site.css", meta)
        self.assertIn("missing page description", str(ctx.exception))

    def test_listing_descriptions_owned_solely_by_listing_template(self) -> None:
        for attr in ("INDEX_DESCRIPTION", "ARCHIVE_DESCRIPTION", "TAG_DESCRIPTION_TEMPLATE"):
            self.assertFalse(
                hasattr(build, attr),
                f"scripts/build.py must not duplicate listing description constant {attr}; "
                "keep lib/listing.typ as the single source of truth",
            )
        listing_typ = (REPO_ROOT / "lib" / "listing.typ").read_text(encoding="utf-8")
        self.assertIn("#set document(title: site-title + \" - \" + title, description: description)", listing_typ)

    def test_postprocess_code_block_and_table_wrap_edge_cases(self) -> None:
        raw = (
            "<!DOCTYPE html><html><head><title>T</title></head><body><main>"
            '<pre>\n  <code data-lang="c++ &amp; rust">x</code></pre>'
            '<pre><code data-lang="   ">blank lang</code></pre>'
            "<pre>raw pre text</pre>"
            "<table><tbody><tr><td><table><tr><td>nested</td></tr></table></td></tr></tbody></table>"
            "</main></body></html>"
        )
        meta = build.PageMeta(title="T", description="D", canonical_url="https://storopoli.com/t.html")
        out = build.postprocess_html(raw, "/css/site.css", meta)

        self.assertIn(
            '<div class="code-block"><div class="code-lang">c++ &amp; rust</div>'
            '<pre>\n  <code data-lang="c++ &amp; rust">x</code></pre></div>',
            out,
        )
        self.assertIn('<pre><code data-lang="   ">blank lang</code></pre>', out)
        self.assertIn("<pre>raw pre text</pre>", out)
        self.assertEqual(out.count('class="code-block"'), 1)
        # Nested table must only be wrapped once on the outermost <table>
        self.assertEqual(out.count('class="table-wrap"'), 1)
        self.assertIn(
            '<div class="table-wrap"><table><tbody><tr><td><table><tr><td>nested</td></tr></table></td></tr></tbody></table></div>',
            out,
        )

    def test_extract_feed_content_unwraps_wrappers_preserving_inner_divs(self) -> None:
        page_html = (
            "<!DOCTYPE html><html><head></head><body><main><article>"
            "<h1>Title</h1>"
            '<div class="code-block"><div class="code-lang">rust</div>'
            '<pre><code data-lang="rust"><span class="tok-red">fn</span> main() {}</code></pre></div>'
            '<div class="table-wrap"><table><tbody><tr><td><div class="cell">ok</div></td></tr></tbody></table></div>'
            '<div class="embed-container"><iframe src="https://example.com"></iframe></div>'
            "</article></main></body></html>"
        )
        content = build.extract_feed_content(page_html)
        assert content is not None
        self.assertNotIn("code-block", content)
        self.assertNotIn("code-lang", content)
        self.assertNotIn("table-wrap", content)
        self.assertIn('<pre><code data-lang="rust"><span style="color: #af3029">fn</span> main() {}</code></pre>', content)
        self.assertIn('<table><tbody><tr><td><div class="cell">ok</div></td></tr></tbody></table>', content)
        self.assertIn('<div class="embed-container"><iframe src="https://example.com"></iframe></div>', content)

    def test_all_token_classes_match_feed_colors_and_css(self) -> None:
        css = (REPO_ROOT / "static" / "css" / "site.css").read_text(encoding="utf-8")
        for tok_cls in set(build.TOKEN_CLASSES.values()):
            self.assertIn(tok_cls, build.FEED_TOKEN_COLORS)
            light_hex = build.FEED_TOKEN_COLORS[tok_cls]
            self.assertRegex(
                css,
                rf"\.{re.escape(tok_cls)}\s*\{{\s*color:\s*(?:light-dark\()?{re.escape(light_hex)}",
            )


class EscapedRawHtmlCheckTests(unittest.TestCase):
    def test_detects_escaped_html_outside_code_only(self) -> None:
        self.assertTrue(
            build.has_escaped_raw_html("<main><p>&lt;div class='x'&gt;oops&lt;/div&gt;</p></main>")
        )
        self.assertTrue(
            build.has_escaped_raw_html("<main><p>&lt;iframe src='x'&gt;</p></main>")
        )
        self.assertFalse(
            build.has_escaped_raw_html(
                '<main><pre><code>&lt;div class="x"&gt;&lt;span&gt;ok&lt;/span&gt;&lt;/div&gt;</code></pre></main>'
            )
        )
        self.assertFalse(
            build.has_escaped_raw_html('<main><div class="real"><img src="/x.png"></div></main>')
        )


class AtomFeedAndSitemapTests(unittest.TestCase):
    def test_atom_feed_generation_and_code_safety(self) -> None:
        meta = build.PageMeta(
            title="Sample Post",
            description="Sample description.",
            canonical_url="https://storopoli.com/posts/sample.html",
            og_type="article",
            published_time="2026-01-04",
            modified_time="2026-11-25",
            add_heading_anchors=True,
        )
        image_manifest = {
            "/images/demo.png": {"width": 800, "height": 600, "webp": "/images/demo.webp"},
        }
        built_post_html = build.postprocess_html(
            SAMPLE_TYPST_POST_HTML, "/css/site.deadbeef.css", meta, image_manifest
        )

        posts = [
            {
                "slug": "sample",
                "url": "/posts/sample.html",
                "title": "Sample Post",
                "date": "2026-01-04",
                "updated": "2026-11-25",
                "author": "Jose Storopoli",
                "description": "Sample description.",
                "tags": ["rust", "web development"],
                "reading_time": 5,
            },
            {
                "slug": "older",
                "url": "/posts/older.html",
                "title": "Older Post",
                "date": "2025-05-01",
                "author": "Jose Storopoli",
                "description": "Older summary.",
                "tags": ["math"],
                "reading_time": 3,
            },
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            site_dir = Path(tmpdir)
            (site_dir / "posts").mkdir()
            (site_dir / "posts" / "sample.html").write_text(built_post_html, encoding="utf-8")

            atom_xml = build.generate_atom_feed(posts, site_dir)

        self.assertIn('<?xml-stylesheet href="/atom.xsl" type="text/xsl"?>', atom_xml)
        root = ET.fromstring(atom_xml)
        self.assertEqual(root.findtext("atom:updated", namespaces=ATOM_NS), "2026-11-25T00:00:00Z")

        entries = root.findall("atom:entry", namespaces=ATOM_NS)
        self.assertEqual(len(entries), 2)

        first = entries[0]
        self.assertEqual(first.findtext("atom:published", namespaces=ATOM_NS), "2026-01-04T00:00:00Z")
        self.assertEqual(first.findtext("atom:updated", namespaces=ATOM_NS), "2026-11-25T00:00:00Z")
        cats = [el.attrib["term"] for el in first.findall("atom:category", namespaces=ATOM_NS)]
        self.assertEqual(cats, ["rust", "web development"])

        content = first.findtext("atom:content", namespaces=ATOM_NS)
        assert content is not None
        # Chrome stripped
        self.assertNotIn("<h1>", content)
        self.assertNotIn("post-meta", content)
        self.assertNotIn("table-of-contents", content)
        self.assertNotIn("post-nav", content)
        self.assertNotIn("heading-anchor", content)
        # Real links/images absolutized; <picture>/<source> unwrapped for feed readers
        self.assertNotIn("<picture", content)
        self.assertNotIn("<source", content)
        self.assertIn('href="https://storopoli.com/posts/other.html"', content)
        self.assertIn('src="https://storopoli.com/images/demo.png"', content)
        self.assertIn('href="https://storopoli.com/about.html"', content)
        self.assertIn('href="#fn1"', content)
        # Code block text containing href="/do-not-rewrite" MUST NOT be rewritten!
        self.assertIn('href="/do-not-rewrite"', content)
        self.assertNotIn("https://storopoli.com/do-not-rewrite", content)
        # Inline Flexoki WCAG AA light-mode colors applied to syntax highlight spans
        self.assertIn('<span style="color: #af3029">let</span>', content)
        self.assertIn('<span style="color: #205ea6">html</span>', content)
        self.assertIn('<span style="color: #575653">// comment</span>', content)
        self.assertNotIn("tok-red", content)
        # Layout wrappers (.code-block, .code-lang, .table-wrap) stripped/unwrapped cleanly
        self.assertNotIn("code-block", content)
        self.assertNotIn("code-lang", content)
        self.assertNotIn("table-wrap", content)
        self.assertIn('<pre><code data-lang="rust">', content)
        self.assertIn("<table><thead><tr><th><math><mi>b</mi></math></th>", content)

        # Second entry falls back to published date for <updated>
        second = entries[1]
        self.assertEqual(second.findtext("atom:published", namespaces=ATOM_NS), "2025-05-01T00:00:00Z")
        self.assertEqual(second.findtext("atom:updated", namespaces=ATOM_NS), "2025-05-01T00:00:00Z")

    def test_atom_xsl_is_valid_xml_and_lychee_safe(self) -> None:
        xsl_text = (REPO_ROOT / "static" / "atom.xsl").read_text(encoding="utf-8")
        ET.fromstring(xsl_text)
        # Avoid attribute value templates like href="{...}" that offline link checkers misread
        self.assertNotIn('href="{', xsl_text)
        self.assertIn('<xsl:attribute name="href">', xsl_text)

    def test_sitemap_xml_and_robots_txt(self) -> None:
        synthetic_posts = [
            {
                "slug": "2026-01-04-sample",
                "url": "/posts/2026-01-04-sample.html",
                "title": "Sample",
                "date": "2026-01-04",
                "updated": "2026-11-25",
                "tags": ["web development"],
            },
            {
                "slug": "2024-11-15-older",
                "url": "/posts/2024-11-15-older.html",
                "title": "Older",
                "date": "2024-11-15",
                "tags": ["math"],
            },
        ]
        synthetic_pages = [
            {"name": "404", "title": "Not Found"},
            {"name": "about", "title": "About"},
            {"name": "contact", "title": "Contact"},
        ]
        syn_root = ET.fromstring(build.generate_sitemap(synthetic_posts, synthetic_pages))
        syn_urls = {
            url.findtext("sm:loc", namespaces=SITEMAP_NS): url.findtext("sm:lastmod", namespaces=SITEMAP_NS)
            for url in syn_root.findall("sm:url", namespaces=SITEMAP_NS)
        }
        self.assertEqual(syn_urls["https://storopoli.com/"], "2026-11-25")
        self.assertEqual(syn_urls["https://storopoli.com/archive.html"], "2026-11-25")
        self.assertIn("https://storopoli.com/about.html", syn_urls)
        self.assertIn("https://storopoli.com/contact.html", syn_urls)
        self.assertNotIn("https://storopoli.com/404.html", syn_urls)
        self.assertEqual(syn_urls["https://storopoli.com/posts/2026-01-04-sample.html"], "2026-11-25")
        self.assertEqual(syn_urls["https://storopoli.com/posts/2024-11-15-older.html"], "2024-11-15")
        self.assertEqual(syn_urls["https://storopoli.com/tags/web-development.html"], "2026-11-25")

        posts = build.collect_posts(sorted((REPO_ROOT / "posts").glob("*.md")))
        pages = build.collect_pages(sorted((REPO_ROOT / "pages").glob("*.md")))
        root = ET.fromstring(build.generate_sitemap(posts, pages))
        urls = {
            url.findtext("sm:loc", namespaces=SITEMAP_NS): url.findtext("sm:lastmod", namespaces=SITEMAP_NS)
            for url in root.findall("sm:url", namespaces=SITEMAP_NS)
        }
        expected_latest = max(p.get("updated") or p["date"] for p in posts)
        self.assertEqual(urls["https://storopoli.com/"], expected_latest)
        self.assertEqual(urls["https://storopoli.com/archive.html"], expected_latest)
        self.assertNotIn("https://storopoli.com/404.html", urls)
        for page in pages:
            if page["name"] != "404":
                self.assertIn(f"https://storopoli.com/{page['name']}.html", urls)
        for post in posts:
            self.assertEqual(
                urls[f"https://storopoli.com{post['url']}"],
                post.get("updated") or post["date"],
            )
        for tag in {t for p in posts for t in p["tags"]}:
            self.assertIn(f"https://storopoli.com/tags/{build.slugify(tag)}.html", urls)

        robots = (REPO_ROOT / "static" / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("Sitemap: https://storopoli.com/sitemap.xml", robots)


class PipelineMechanicsTests(unittest.TestCase):
    def test_compile_typst_warning_filter(self) -> None:
        def fake_ok(cmd, **_kwargs):
            Path(cmd[-1]).write_text("<html><head></head><body></body></html>", encoding="utf-8")
            return subprocess.CompletedProcess(
                cmd,
                0,
                stdout="",
                stderr=(
                    "warning: html export is under active development and incomplete\n"
                    " = hint: its behaviour may change at any time\n"
                ),
            )

        with mock.patch.object(build.subprocess, "run", side_effect=fake_ok):
            out = build.compile_typst_html(REPO_ROOT, REPO_ROOT / "lib" / "page.typ", [])
            self.assertIn("<html>", out)

        def fake_warn(cmd, **_kwargs):
            Path(cmd[-1]).write_text("<html></html>", encoding="utf-8")
            return subprocess.CompletedProcess(
                cmd,
                0,
                stdout="",
                stderr=(
                    "warning: html export is under active development\n"
                    "warning: equation was ignored\n"
                ),
            )

        with mock.patch.object(build.subprocess, "run", side_effect=fake_warn):
            with self.assertRaises(build.BuildError) as ctx:
                build.compile_typst_html(REPO_ROOT, REPO_ROOT / "lib" / "page.typ", [])
            self.assertIn("equation was ignored", str(ctx.exception))

    def test_incremental_pandoc_cache(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            md = root / "demo.md"
            md.write_text("---\ntitle: Demo\n---\nhello\n", encoding="utf-8")
            lua = root / "filter.lua"
            lua.write_text("-- filter", encoding="utf-8")
            cache_bodies = root / ".cache" / "bodies"
            cache_bodies.mkdir(parents=True)

            calls = 0

            def fake_pandoc(cmd, **_kwargs):
                nonlocal calls
                calls += 1
                return subprocess.CompletedProcess(cmd, 0, stdout="= Demo\n", stderr="")

            with mock.patch.object(build.subprocess, "run", side_effect=fake_pandoc):
                hit1 = build.convert_body(md, cache_bodies, lua, b"v1")
                hit2 = build.convert_body(md, cache_bodies, lua, b"v1")
                md.write_text("---\ntitle: Demo\n---\nchanged\n", encoding="utf-8")
                hit3 = build.convert_body(md, cache_bodies, lua, b"v1")
                hit4 = build.convert_body(md, cache_bodies, lua, b"v2")

            self.assertFalse(hit1)
            self.assertTrue(hit2)
            self.assertFalse(hit3)
            self.assertFalse(hit4)
            self.assertEqual(calls, 3)

    def test_atomic_swap_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            target = root / "_site"
            staging1 = root / "_site.tmp.1"
            staging1.mkdir()
            (staging1 / "index.html").write_text("v1", encoding="utf-8")

            build.atomic_swap_dir(staging1, target)
            self.assertEqual((target / "index.html").read_text(encoding="utf-8"), "v1")
            self.assertFalse(staging1.exists())

            staging2 = root / "_site.tmp.2"
            staging2.mkdir()
            (staging2 / "index.html").write_text("v2", encoding="utf-8")
            build.atomic_swap_dir(staging2, target)
            self.assertEqual((target / "index.html").read_text(encoding="utf-8"), "v2")
            self.assertEqual(sorted(p.name for p in root.iterdir()), ["_site"])

    def test_end_to_end_build_site_with_mocked_tools(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "posts").mkdir()
            (root / "pages").mkdir()
            (root / "lib").mkdir()
            (root / "scripts").mkdir()
            (root / "static" / "css").mkdir(parents=True)

            (root / "static" / "css" / "site.css").write_text("body { color: #100f0f; }\n", encoding="utf-8")
            shutil.copyfile(REPO_ROOT / "static" / "atom.xsl", root / "static" / "atom.xsl")
            shutil.copyfile(REPO_ROOT / "static" / "favicon.ico", root / "static" / "favicon.ico")
            shutil.copyfile(REPO_ROOT / "static" / "robots.txt", root / "static" / "robots.txt")
            (root / "scripts" / "body-filter.lua").write_text("-- stub\n", encoding="utf-8")
            for typ in ("post.typ", "page.typ", "listing.typ"):
                (root / "lib" / typ).write_text("// stub\n", encoding="utf-8")

            (root / "posts" / "2026-01-04-alpha.md").write_text(
                "---\n"
                "title: Alpha Post\n"
                "date: 2026-01-04\n"
                "updated: 2026-11-25\n"
                "description: Alpha summary.\n"
                "tags: [rust, web development]\n"
                "published: true\n"
                "---\n"
                "Hello world from alpha.\n",
                encoding="utf-8",
            )
            (root / "posts" / "2026-01-05-draft-explicit.md").write_text(
                "---\n"
                "title: Explicit Draft\n"
                "date: 2026-01-05\n"
                "description: Hidden draft.\n"
                "tags: [draft-only]\n"
                "published: false\n"
                "---\n"
                "Should not be published.\n",
                encoding="utf-8",
            )
            (root / "posts" / "2026-01-06-draft-implicit.md").write_text(
                "---\n"
                "title: Implicit Draft\n"
                "date: 2026-01-06\n"
                "description: Hidden by default.\n"
                "tags: [implicit-only]\n"
                "---\n"
                "Should also not be published.\n",
                encoding="utf-8",
            )
            (root / "pages" / "about.md").write_text(
                "---\ntitle: About\ndescription: About me.\n---\nHi.\n",
                encoding="utf-8",
            )
            (root / "pages" / "404.md").write_text(
                "---\ntitle: Page Not Found\ndescription: Missing.\n---\nNope.\n",
                encoding="utf-8",
            )

            pandoc_calls = 0

            def fake_run(cmd, **_kwargs):
                nonlocal pandoc_calls
                if cmd[0] == "pandoc":
                    if cmd[1] == "--version":
                        return subprocess.CompletedProcess(cmd, 0, stdout="pandoc 3.14\n", stderr="")
                    pandoc_calls += 1
                    return subprocess.CompletedProcess(cmd, 0, stdout="= Body\n", stderr="")
                if cmd[0] == "typst":
                    dst = Path(cmd[-1])
                    inputs = {}
                    for i, arg in enumerate(cmd):
                        if arg == "--input" and i + 1 < len(cmd):
                            k, _, v = cmd[i + 1].partition("=")
                            inputs[k] = v
                    if "path" in inputs:
                        src_md = root / inputs["path"].lstrip("/")
                        fm, _ = build.parse_frontmatter(
                            src_md.read_text(encoding="utf-8"), str(src_md)
                        )
                        desc = str(fm.get("description") or "")
                    elif inputs.get("kind") == "index":
                        desc = "Home listing description from template."
                    elif inputs.get("kind") == "tag":
                        desc = f'Posts tagged "{inputs.get("tag", "")}" from template.'
                    else:
                        desc = "Archive listing description from template."
                    rendered_stub = SAMPLE_TYPST_POST_HTML.replace(
                        'content="Sample description."',
                        f'content="{build._xml_attr(desc)}"',
                    )
                    dst.write_text(rendered_stub, encoding="utf-8")
                    return subprocess.CompletedProcess(
                        cmd,
                        0,
                        stdout="",
                        stderr="warning: html export is under active development\n = hint: test\n",
                    )
                raise AssertionError(f"Unexpected command: {cmd}")

            with mock.patch.object(build.subprocess, "run", side_effect=fake_run):
                out_dir = build.build_site(root=root, jobs=2, clean=False)
                self.assertEqual(pandoc_calls, 3)
                # Second run should reuse cached Pandoc bodies (0 new pandoc calls)
                build.build_site(root=root, jobs=2, clean=False)
                self.assertEqual(pandoc_calls, 3)
                # --clean forces full re-conversion
                build.build_site(root=root, jobs=2, clean=True)
                self.assertEqual(pandoc_calls, 6)

            self.assertTrue((out_dir / "index.html").is_file())
            self.assertIn(
                '<meta property="og:description" content="Home listing description from template.">',
                (out_dir / "index.html").read_text(encoding="utf-8"),
            )
            self.assertTrue((out_dir / "archive.html").is_file())
            self.assertIn(
                '<meta name="twitter:description" content="Archive listing description from template.">',
                (out_dir / "archive.html").read_text(encoding="utf-8"),
            )
            self.assertTrue((out_dir / "about.html").is_file())
            self.assertTrue((out_dir / "404.html").is_file())
            self.assertTrue((out_dir / "posts" / "2026-01-04-alpha.html").is_file())
            self.assertFalse((out_dir / "posts" / "2026-01-05-draft-explicit.html").exists())
            self.assertFalse((out_dir / "posts" / "2026-01-06-draft-implicit.html").exists())
            self.assertTrue((out_dir / "tags" / "rust.html").is_file())
            self.assertTrue((out_dir / "tags" / "web-development.html").is_file())
            self.assertFalse((out_dir / "tags" / "draft-only.html").exists())
            self.assertFalse((out_dir / "tags" / "implicit-only.html").exists())
            self.assertTrue((out_dir / "atom.xml").is_file())
            self.assertTrue((out_dir / "index.xml").is_file())
            self.assertEqual(
                (out_dir / "index.xml").read_bytes(),
                (out_dir / "atom.xml").read_bytes(),
            )
            self.assertTrue((out_dir / "atom.xsl").is_file())
            self.assertTrue((out_dir / "favicon.ico").is_file())
            self.assertTrue((out_dir / "sitemap.xml").is_file())
            atom_text = (out_dir / "atom.xml").read_text(encoding="utf-8")
            self.assertIn('<link href="https://storopoli.com/atom.xml" rel="self"/>', atom_text)
            sitemap_text = (out_dir / "sitemap.xml").read_text(encoding="utf-8")
            posts_json_text = (root / ".cache" / "posts.json").read_text(encoding="utf-8")
            for hidden_slug in ("2026-01-05-draft-explicit", "2026-01-06-draft-implicit"):
                self.assertNotIn(hidden_slug, atom_text)
                self.assertNotIn(hidden_slug, sitemap_text)
                self.assertNotIn(hidden_slug, posts_json_text)
            # Fingerprinted CSS copy exists
            css_copies = list((out_dir / "css").glob("site.*.css"))
            self.assertEqual(len(css_copies), 1)
            # 404 has noindex and is absent from sitemap.xml
            self.assertIn('name="robots" content="noindex"', (out_dir / "404.html").read_text(encoding="utf-8"))
            self.assertNotIn("404.html", sitemap_text)
            # Flipping a published post to false removes it from _site and prunes its cached body
            (root / "posts" / "2026-01-04-alpha.md").write_text(
                "---\n"
                "title: Alpha Post\n"
                "date: 2026-01-04\n"
                "description: Alpha summary.\n"
                "tags: [rust]\n"
                "published: false\n"
                "---\n"
                "Now hidden.\n",
                encoding="utf-8",
            )
            with mock.patch.object(build.subprocess, "run", side_effect=fake_run):
                build.build_site(root=root, jobs=2, clean=False)
            self.assertFalse((out_dir / "posts" / "2026-01-04-alpha.html").exists())
            self.assertFalse((root / ".cache" / "bodies" / "2026-01-04-alpha.typ").exists())
            self.assertNotIn("2026-01-04-alpha", (out_dir / "atom.xml").read_text(encoding="utf-8"))
            self.assertNotIn("2026-01-04-alpha", (out_dir / "sitemap.xml").read_text(encoding="utf-8"))
            # No leftover staging directories
            self.assertEqual(list(root.glob("_site.tmp.*")), [])

    def test_run_optimize_images_uv_and_fallback_and_cache_preservation(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "scripts").mkdir()
            (root / "scripts" / "optimize-images.py").write_text("# stub\n", encoding="utf-8")
            static_dir = root / "static"
            staging_dir = root / "_site.tmp"
            cache_images = root / ".cache" / "images"
            manifest_path = root / ".cache" / "image-manifest.json"
            static_dir.mkdir()
            staging_dir.mkdir()
            cache_images.mkdir(parents=True)

            # uv path
            def fake_uv_run(cmd, **_kwargs):
                manifest_path.write_text(
                    '{"/images/demo.png": {"width": 640, "height": 480, "webp": "/images/demo.webp"}}\n',
                    encoding="utf-8",
                )
                return subprocess.CompletedProcess(cmd, 0)

            with (
                mock.patch.object(build.shutil, "which", return_value="/usr/bin/uv"),
                mock.patch.object(build.subprocess, "run", side_effect=fake_uv_run) as mrun,
            ):
                manifest = build.run_optimize_images(
                    root, 4, static_dir, staging_dir, cache_images, manifest_path
                )
                self.assertEqual(manifest["/images/demo.png"]["webp"], "/images/demo.webp")
                called_cmd = mrun.call_args.args[0]
                self.assertEqual(called_cmd[:3], ["/usr/bin/uv", "run", "--quiet"])

            # python3 + PIL fallback when uv is unavailable
            def fake_pil_fallback(cmd, **_kwargs):
                if "-c" in cmd:
                    return subprocess.CompletedProcess(cmd, 0)
                manifest_path.write_text('{"/pp.jpg": {"width": 200, "height": 200}}\n', encoding="utf-8")
                return subprocess.CompletedProcess(cmd, 0)

            with (
                mock.patch.object(build.shutil, "which", return_value=None),
                mock.patch.object(build.subprocess, "run", side_effect=fake_pil_fallback),
            ):
                manifest = build.run_optimize_images(
                    root, 2, static_dir, staging_dir, cache_images, manifest_path
                )
                self.assertEqual(manifest["/pp.jpg"]["width"], 200)

            # Clear error when neither uv nor PIL is available
            with (
                mock.patch.object(build.shutil, "which", return_value=None),
                mock.patch.object(
                    build.subprocess,
                    "run",
                    return_value=subprocess.CompletedProcess([], 1),
                ),
            ):
                with self.assertRaises(build.BuildError) as ctx:
                    build.run_optimize_images(
                        root, 2, static_dir, staging_dir, cache_images, manifest_path
                    )
                self.assertIn("requires uv", str(ctx.exception))


def _check_readme_toolchain_pins(readme_text: str, typst_ver: str, pandoc_ver: str) -> list[str]:
    """Return mismatch errors if README.md drifts from mise.toml toolchain pins."""
    errors: list[str] = []
    for tool, expected in (("Typst", typst_ver), ("Pandoc", pandoc_ver)):
        matches = re.findall(rf"\b{tool}\s+(\d+\.\d+(?:\.\d+)*)\b", readme_text)
        if not matches:
            errors.append(
                f"README.md does not mention {tool} {expected} (expected from mise.toml)"
            )
        else:
            for found in matches:
                if found != expected:
                    errors.append(
                        f"README.md mentions {tool} {found}, expected {expected} from mise.toml "
                        "— update README.md to match mise.toml"
                    )
    return errors


def _check_action_pin_consistency(workflows: dict[str, str]) -> list[str]:
    """Verify every GitHub Action is SHA-pinned consistently across workflows."""
    errors: list[str] = []
    seen: dict[str, tuple[str, str, str]] = {}
    uses_re = re.compile(r"^\s*-?\s*uses:\s*([^\s@#]+)@([^\s#]+)(?:\s*#\s*(.+?))?\s*$")
    sha_re = re.compile(r"^[0-9a-f]{40}$")
    for wf_name, content in sorted(workflows.items()):
        for lineno, line in enumerate(content.splitlines(), 1):
            m = uses_re.match(line)
            if not m:
                continue
            action, ref, comment = m.group(1), m.group(2), (m.group(3) or "").strip()
            if not sha_re.fullmatch(ref):
                errors.append(
                    f"{wf_name}:{lineno}: {action}@{ref} is not pinned to a 40-char commit SHA"
                )
            if not comment:
                errors.append(
                    f"{wf_name}:{lineno}: {action}@{ref} is missing a '# vX.Y.Z' version comment"
                )
            if action in seen:
                prev_wf, prev_ref, prev_comment = seen[action]
                if ref != prev_ref or comment != prev_comment:
                    errors.append(
                        f"{wf_name}:{lineno}: {action} pin ({ref} # {comment}) disagrees with "
                        f"{prev_wf} ({prev_ref} # {prev_comment}) — align pins across workflows"
                    )
            else:
                seen[action] = (wf_name, ref, comment)
    return errors


def _pages_artifact_hidden_file_errors(workflow_text: str, hidden_names: list[str]) -> list[str]:
    """Return errors when upload-pages-artifact would drop hidden paths.

    The pinned actions/upload-pages-artifact step runs
    `tar --exclude=.[^/]*` unless include-hidden-files is true.
    """
    if not hidden_names:
        return []
    names = ", ".join(hidden_names)
    lines = workflow_text.splitlines()
    errors: list[str] = []
    found = False
    for idx, line in enumerate(lines):
        if "uses:" not in line or "actions/upload-pages-artifact@" not in line:
            continue
        found = True
        flag: str | None = None
        for follow in lines[idx + 1 : idx + 40]:
            if re.match(r"\s*-\s+\w", follow) or (follow and not follow[0].isspace()):
                break
            match = re.match(
                r"\s*include-hidden-files:\s*['\"]?(\w+)['\"]?\s*(?:#.*)?$",
                follow,
            )
            if match:
                flag = match.group(1)
                break
        if flag != "true":
            seen = "omitted" if flag is None else repr(flag)
            errors.append(
                ".github/workflows/build.yml: actions/upload-pages-artifact "
                f"include-hidden-files is {seen}. Set include-hidden-files: true "
                f"or tar --exclude=.[^/]* drops {names} from the Pages artifact."
            )
    if not found:
        errors.append(
            ".github/workflows/build.yml: missing actions/upload-pages-artifact step. "
            f"Upload _site with include-hidden-files: true or {names} never ship."
        )
    return errors


def _tar_members(root: Path, *, exclude_hidden: bool) -> set[str]:
    """List archive members the way upload-pages-artifact invokes tar."""
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "artifact.tar"
        cmd = [
            "tar",
            "--directory",
            str(root),
            "-cf",
            str(archive),
            "--exclude=.git",
            "--exclude=.github",
        ]
        if exclude_hidden:
            cmd.append("--exclude=.[^/]*")
        cmd.append(".")
        subprocess.run(cmd, check=True, capture_output=True)
        listed = subprocess.run(
            ["tar", "-tf", str(archive)],
            check=True,
            capture_output=True,
            text=True,
        )
        return set(listed.stdout.splitlines())


class PagesArtifactTests(unittest.TestCase):
    def test_upload_pages_artifact_keeps_hidden_static_paths(self) -> None:
        hidden = sorted(
            p.name for p in (REPO_ROOT / "static").iterdir() if p.name.startswith(".")
        )
        workflow = (REPO_ROOT / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
        errors = _pages_artifact_hidden_file_errors(workflow, hidden)
        self.assertEqual(errors, [], "\n".join(errors))

    def test_pages_tar_exclude_drops_dot_directories(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "index.html").write_text("ok", encoding="utf-8")
            well_known = root / ".well-known"
            well_known.mkdir()
            (well_known / "security.txt").write_text("contact", encoding="utf-8")
            dropped = _tar_members(root, exclude_hidden=True)
            kept = _tar_members(root, exclude_hidden=False)
        self.assertTrue(any(member.endswith("index.html") for member in dropped))
        self.assertFalse(any(".well-known" in member for member in dropped))
        self.assertTrue(any(".well-known" in member for member in kept))


class ToolchainPinsTests(unittest.TestCase):
    def test_mise_toml_is_single_source_of_truth_for_ci_workflows(self) -> None:
        tools = tomllib.loads((REPO_ROOT / "mise.toml").read_text(encoding="utf-8")).get("tools", {})
        for name in ("typst", "pandoc"):
            self.assertRegex(
                str(tools.get(name, "")),
                r"^\d+\.\d+(?:\.\d+)*$",
                f"mise.toml must pin an exact {name} version",
            )

        for wf_name in ("build.yml", "links.yml"):
            wf_path = REPO_ROOT / ".github" / "workflows" / wf_name
            wf_text = wf_path.read_text(encoding="utf-8")
            with self.subTest(workflow=wf_name):
                self.assertIn(
                    'open("mise.toml"',
                    wf_text,
                    f"{wf_name}: read toolchain versions from mise.toml instead of hardcoding them",
                )
                self.assertIn(
                    "typst-version: ${{ steps.toolchain.outputs.typst }}",
                    wf_text,
                    f"{wf_name}: pass steps.toolchain.outputs.typst to setup-typst",
                )
                self.assertIn(
                    "version: ${{ steps.toolchain.outputs.pandoc }}",
                    wf_text,
                    f"{wf_name}: pass steps.toolchain.outputs.pandoc to pandoc/actions/setup",
                )

    def test_readme_matches_mise_toolchain_versions(self) -> None:
        tools = tomllib.loads((REPO_ROOT / "mise.toml").read_text(encoding="utf-8"))["tools"]
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        errors = _check_readme_toolchain_pins(readme, tools["typst"], tools["pandoc"])
        self.assertEqual(errors, [], "\n".join(errors))

    def test_zizmor_pin_consistent_across_workflows(self) -> None:
        versions: dict[str, str] = {}
        for wf_name in ("zizmor.yml", "cron-zizmor.yml"):
            wf_text = (REPO_ROOT / ".github" / "workflows" / wf_name).read_text(encoding="utf-8")
            m = re.search(r"uvx\s+zizmor==([0-9]+\.[0-9]+\.[0-9]+)\b", wf_text)
            self.assertIsNotNone(
                m,
                f".github/workflows/{wf_name}: pin zizmor with 'uvx zizmor==X.Y.Z'",
            )
            assert m is not None
            versions[wf_name] = m.group(1)
        self.assertEqual(
            versions["zizmor.yml"],
            versions["cron-zizmor.yml"],
            f"zizmor pins drifted between zizmor.yml ({versions['zizmor.yml']}) and "
            f"cron-zizmor.yml ({versions['cron-zizmor.yml']}) — align both files",
        )

    def test_github_action_pins_consistent_across_workflows(self) -> None:
        wf_dir = REPO_ROOT / ".github" / "workflows"
        workflows = {
            p.name: p.read_text(encoding="utf-8") for p in sorted(wf_dir.glob("*.yml"))
        }
        errors = _check_action_pin_consistency(workflows)
        self.assertEqual(errors, [], "\n".join(errors))


class BodyFilterDetailsTests(unittest.TestCase):
    def _run_pandoc(self, md: str) -> subprocess.CompletedProcess[str]:
        if shutil.which("pandoc") is None:
            self.skipTest("pandoc not installed")
        return subprocess.run(
            [
                "pandoc",
                "--from",
                "markdown-raw_attribute",
                "--to",
                "typst",
                "--shift-heading-level-by=-1",
                "--wrap=none",
                "--lua-filter",
                str(REPO_ROOT / "scripts" / "body-filter.lua"),
            ],
            input=md,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_details_block_converts_to_collapsible(self) -> None:
        md = (
            "<details>\n"
            "<summary>Show $alpha$ code</summary>\n\n"
            "```julia\n"
            "x = 1 + 1\n"
            "```\n\n"
            "</details>\n"
        )
        proc = self._run_pandoc(md)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("#collapsible([Show $alpha$ code])[", proc.stdout)
        self.assertIn("```julia\nx = 1 + 1\n```", proc.stdout)
        self.assertTrue(proc.stdout.rstrip().endswith("]"))

    def test_details_open_attribute(self) -> None:
        md = "<details open>\n<summary>Expanded</summary>\n\nHello.\n\n</details>\n"
        proc = self._run_pandoc(md)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("#collapsible([Expanded], open: true)[", proc.stdout)

    def test_unclosed_details_fails_loudly(self) -> None:
        md = "<details>\n<summary>Oops</summary>\n\nNever closed.\n"
        proc = self._run_pandoc(md)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("unclosed <details>", proc.stderr)

    def test_details_without_summary_fails_loudly(self) -> None:
        md = "<details>\n\nNo summary.\n\n</details>\n"
        proc = self._run_pandoc(md)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("<summary>", proc.stderr)


if __name__ == "__main__":
    unittest.main()
