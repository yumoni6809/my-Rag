import re
from pathlib import Path

import frontmatter
from markdown_it import MarkdownIt

_WIKI_LINK_RE = re.compile(r"\[\[([^\]|]+)(?:\|[^\]]+)?\]\]")
_IMAGE_WIKI_RE = re.compile(r"!\[\[[^\]]+\]\]")
_IMAGE_MD_RE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_HASH_TAG_RE = re.compile(r"(?:^|\s)#([A-Za-z0-9_\u4e00-\u9fff]+)")


def parse_markdown(file_path: str, source_path: str) -> dict:
    raw = Path(file_path).read_text(encoding="utf-8", errors="ignore")

    post = frontmatter.loads(raw)
    fm = dict(post.metadata) if post.metadata else {}
    text = post.content

    title = fm.get("title", "")
    if not title:
        h1_match = re.match(r"^#\s+(.+)", text.strip())
        if h1_match:
            title = h1_match.group(1).strip()
    if not title:
        title = Path(source_path).stem

    tags: list[str] = []
    if "tags" in fm:
        raw_tags = fm["tags"]
        if isinstance(raw_tags, list):
            tags = [str(t) for t in raw_tags]
        elif isinstance(raw_tags, str):
            tags = [t.strip() for t in raw_tags.split(",") if t.strip()]
    inline_tags = _HASH_TAG_RE.findall(text)
    tags = list(dict.fromkeys(tags + inline_tags))

    text = _IMAGE_WIKI_RE.sub("", text)
    text = _IMAGE_MD_RE.sub("", text)
    text = _WIKI_LINK_RE.sub(r"\1", text)
    text = _strip_markdown_formatting(text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()

    return {
        "title": title,
        "text": text,
        "frontmatter": fm,
        "tags": tags,
        "source_path": source_path,
    }


def _strip_markdown_formatting(text: str) -> str:
    md = MarkdownIt("commonmark")
    tokens = md.parse(text)
    parts: list[str] = []
    for tok in tokens:
        if tok.type == "inline" and tok.children:
            for child in tok.children:
                if child.type == "text":
                    parts.append(child.content)
                elif child.type == "code_inline":
                    parts.append(child.content)
        elif tok.type == "fence":
            parts.append(tok.content)
        elif tok.type == "code_block":
            parts.append(tok.content)
    result = "\n".join(parts)
    if not result.strip():
        result = text
    return result
