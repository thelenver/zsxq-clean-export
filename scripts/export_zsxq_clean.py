#!/usr/bin/env python3
"""Export a ZSXQ group to clean Markdown, Word, PDF, or HTML."""

from __future__ import annotations

import argparse
import base64
import html
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


IMAGE_KEYS = ("large", "original", "url", "image_url", "thumbnail", "small", "src")
FILE_URL_KEYS = ("download_url", "url", "file_url", "link", "href")


def fail(message: str, code: int = 1) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(code)


def run_json(cmd: list[str], retries: int = 3) -> dict[str, Any]:
    last_error = ""
    for attempt in range(1, retries + 1):
        proc = subprocess.run(cmd, text=True, capture_output=True)
        if proc.returncode == 0:
            try:
                return json.loads(proc.stdout)
            except json.JSONDecodeError as exc:
                fail(f"Command returned non-JSON output: {' '.join(cmd)}\n{exc}\n{proc.stdout[:500]}")

        last_error = (proc.stderr or proc.stdout or "").strip()
        lower_error = last_error.lower()
        retryable = any(
            token in lower_error
            for token in (
                "rate",
                "limit",
                "too many",
                "timeout",
                "deadline exceeded",
                "context cancellation",
                "temporarily unavailable",
                "频繁",
                "限流",
                "超时",
            )
        )
        if attempt < retries and retryable:
            wait = 30 * attempt
            print(f"Retryable zsxq-cli error; waiting {wait}s before retry {attempt + 1}/{retries}...", file=sys.stderr)
            time.sleep(wait)
            continue
        break
    fail(f"Command failed: {' '.join(cmd)}\n{last_error}")


def require_cli() -> None:
    if shutil.which("zsxq-cli") is None:
        fail("zsxq-cli is not installed or not on PATH.")
    status = run_json(["zsxq-cli", "auth", "status", "--json"], retries=1)
    data = status.get("data", status)
    if not data.get("loggedIn"):
        fail("zsxq-cli is not logged in. Run: zsxq-cli auth login")


def parse_group_id(value: str) -> str:
    value = value.strip()
    if re.fullmatch(r"\d{5,}", value):
        return value
    patterns = [
        r"/group/(\d+)",
        r"[?&]group_id=(\d+)",
        r"group_id%3D(\d+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, value)
        if match:
            return match.group(1)
    fail(f"Could not extract group_id from: {value}")


def sanitize_filename(name: str, fallback: str) -> str:
    name = re.sub(r"[\\/:*?\"<>|\r\n\t]+", " ", name).strip()
    name = re.sub(r"\s+", " ", name)
    return name[:120] or fallback


def group_name_from_topics(topics: list[dict[str, Any]], group_id: str) -> str:
    for topic in topics:
        group = topic.get("group")
        if isinstance(group, dict):
            name = str(group.get("name") or "").strip()
            if name:
                return sanitize_filename(name, f"知识星球导出-{group_id}")
    return f"知识星球导出-{group_id}"


def clean_content(text: str) -> str:
    text = html.unescape(text or "")

    def hashtag(match: re.Match[str]) -> str:
        title = match.group(1)
        return urllib.parse.unquote(title)

    text = re.sub(r"<e\b[^>]*\btitle=\"([^\"]+)\"[^>]*/?>", hashtag, text)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"</p\s*>", "\n\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    collapsed: list[str] = []
    blank = 0
    for line in lines:
        if line.strip():
            blank = 0
            collapsed.append(line)
        else:
            blank += 1
            if blank <= 1:
                collapsed.append("")
    return "\n".join(collapsed).strip()


def first_nonempty_line(text: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped:
            return stripped
    return ""


def find_url(item: Any, keys: tuple[str, ...]) -> str:
    if isinstance(item, str):
        return item
    if isinstance(item, dict):
        for key in keys:
            value = item.get(key)
            if isinstance(value, str) and value.startswith(("http://", "https://")):
                return value
        for value in item.values():
            if isinstance(value, dict):
                nested = find_url(value, keys)
                if nested:
                    return nested
            if isinstance(value, list):
                for child in value:
                    nested = find_url(child, keys)
                    if nested:
                        return nested
    return ""


def image_extension(content_type: str, url: str, index: int) -> str:
    ext = mimetypes.guess_extension((content_type or "").split(";")[0].strip())
    if ext:
        return ext
    parsed_ext = Path(urllib.parse.urlparse(url).path).suffix
    if parsed_ext and len(parsed_ext) <= 8:
        return parsed_ext
    return f".image{index}"


def download(url: str, path: Path | None = None, retries: int = 3) -> tuple[bytes, str]:
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 zsxq-clean-export"})
            with urllib.request.urlopen(req, timeout=90) as response:
                data = response.read()
                content_type = response.headers.get("Content-Type", "")
            break
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            if attempt >= retries:
                raise
            wait = 5 * attempt
            print(f"Download failed; waiting {wait}s before retry {attempt + 1}/{retries}: {exc}", file=sys.stderr)
            time.sleep(wait)
    else:
        raise RuntimeError(f"Download failed: {last_error}")
    if path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return data, content_type


def attachment_name(item: Any, index: int, url: str) -> str:
    if isinstance(item, dict):
        for key in ("name", "file_name", "filename", "title"):
            value = item.get(key)
            if isinstance(value, str) and value.strip():
                return sanitize_filename(value, f"attachment-{index}")
    parsed = Path(urllib.parse.urlparse(url).path).name
    return sanitize_filename(urllib.parse.unquote(parsed), f"attachment-{index}")


def fetch_topics(group_id: str, sleep_seconds: float, max_topics: int | None) -> list[dict[str, Any]]:
    topics: list[dict[str, Any]] = []
    seen: set[str] = set()
    end_time = ""
    previous_cursor = None

    while True:
        cmd = ["zsxq-cli", "group", "+topics", "--group-id", group_id, "--limit", "30", "--json"]
        if end_time:
            cmd.extend(["--end-time", end_time])
        page = run_json(cmd)
        brief = page.get("topics_brief") or page.get("topics") or []
        if not isinstance(brief, list) or not brief:
            break

        for item in brief:
            topic_id = str(item.get("topic_id") or "")
            if not topic_id or topic_id in seen:
                continue
            seen.add(topic_id)
            topics.append(item)
            if max_topics and len(topics) >= max_topics:
                return topics

        next_cursor = page.get("next_end_time") or ""
        if not page.get("has_more") or not next_cursor or next_cursor == previous_cursor:
            break
        previous_cursor = end_time
        end_time = next_cursor
        time.sleep(max(sleep_seconds, 0))

    return topics


def fetch_detail(topic_id: str, fallback: dict[str, Any]) -> dict[str, Any]:
    detail = run_json(["zsxq-cli", "topic", "+detail", "--topic-id", topic_id, "--json"])
    topic = detail.get("topic") or detail.get("data") or detail
    if isinstance(topic, dict):
        merged = dict(fallback)
        merged.update(topic)
        return merged
    return fallback


def render_markdown(
    topics: list[dict[str, Any]],
    output_dir: Path,
    markdown_path: Path,
    embed_images: bool,
    sleep_seconds: float,
) -> tuple[dict[str, int | str], list[dict[str, Any]]]:
    group_name = ""
    sections: list[str] = []
    document_topics: list[dict[str, Any]] = []
    image_count = 0
    attachment_count = 0
    images_dir = output_dir / "images"
    attachments_dir = output_dir / "附件"

    for index, brief in enumerate(topics, 1):
        topic_id = str(brief.get("topic_id") or "")
        print(f"[{index}/{len(topics)}] topic {topic_id}", file=sys.stderr)
        topic = fetch_detail(topic_id, brief)
        group = topic.get("group") if isinstance(topic.get("group"), dict) else {}
        if not group_name and isinstance(group, dict):
            group_name = str(group.get("name") or "")

        body = clean_content(str(topic.get("content") or topic.get("text") or ""))
        title = first_nonempty_line(body) or str(topic.get("title") or "").strip() or f"主题 {index}"
        title = re.sub(r"\s+", " ", title)
        section: list[str] = [f"## {index}. {title}", ""]
        if body:
            section.extend([body, ""])
        document_topic: dict[str, Any] = {
            "title": title,
            "body": body,
            "images": [],
            "attachments": [],
        }

        images = topic.get("images") or []
        if isinstance(images, list):
            for img_index, image in enumerate(images, 1):
                url = find_url(image, IMAGE_KEYS)
                if not url:
                    continue
                try:
                    data, content_type = download(url)
                    image_count += 1
                    if embed_images:
                        mime = (content_type or "image/jpeg").split(";")[0]
                        encoded = base64.b64encode(data).decode("ascii")
                        data_uri = f"data:{mime};base64,{encoded}"
                        document_topic["images"].append(data_uri)
                        section.extend([f"![image {img_index}]({data_uri})", ""])
                    else:
                        ext = image_extension(content_type, url, img_index)
                        image_path = images_dir / f"{index:04d}-{img_index:02d}{ext}"
                        image_path.parent.mkdir(parents=True, exist_ok=True)
                        image_path.write_bytes(data)
                        rel_path = image_path.relative_to(output_dir).as_posix()
                        document_topic["images"].append(rel_path)
                        section.extend([f"![image {img_index}]({rel_path})", ""])
                except Exception as exc:  # noqa: BLE001
                    section.extend([f"[图片下载失败：{url}]", ""])
                    print(f"Image download failed for topic {topic_id}: {exc}", file=sys.stderr)

        files = topic.get("files") or topic.get("attachments") or []
        if isinstance(files, list) and files:
            section.extend(["附件：", ""])
            for file_index, item in enumerate(files, 1):
                url = find_url(item, FILE_URL_KEYS)
                if not url:
                    name = attachment_name(item, file_index, "")
                    section.extend([f"- {name}", ""])
                    continue
                name = attachment_name(item, file_index, url)
                topic_dir = attachments_dir / f"{index:04d}"
                path = topic_dir / name
                try:
                    download(url, path)
                    attachment_count += 1
                    rel_path = path.relative_to(output_dir).as_posix()
                    document_topic["attachments"].append({"name": name, "path": rel_path})
                    section.append(f"- [{name}]({rel_path})")
                except Exception as exc:  # noqa: BLE001
                    section.append(f"- [{name}]({url})")
                    document_topic["attachments"].append({"name": name, "path": url})
                    print(f"Attachment download failed for topic {topic_id}: {exc}", file=sys.stderr)
            section.append("")

        sections.append("\n".join(section).strip())
        document_topics.append(document_topic)
        time.sleep(max(sleep_seconds, 0))

    doc_title = sanitize_filename(group_name, "知识星球导出")
    markdown = f"# {doc_title}\n\n" + "\n\n---\n\n".join(sections) + "\n"
    markdown_path.write_text(markdown, encoding="utf-8")
    return (
        {
            "group_name": doc_title,
            "topics": len(topics),
            "images": image_count,
            "attachments": attachment_count,
        },
        document_topics,
    )


def add_docx_hyperlink(paragraph: Any, url: str, text: str) -> None:
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import RGBColor

    part = paragraph.part
    relationship_id = part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), relationship_id)
    run = OxmlElement("w:r")
    props = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "0563C1")
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    props.append(color)
    props.append(underline)
    run.append(props)
    text_node = OxmlElement("w:t")
    text_node.text = text
    run.append(text_node)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)

    for run_obj in paragraph.runs:
        run_obj.font.color.rgb = RGBColor(5, 99, 193)


def create_docx(document_topics: list[dict[str, Any]], output_path: Path, output_dir: Path, title: str) -> bool:
    try:
        from docx import Document
        from docx.shared import Inches, Pt
    except ImportError:
        return False

    document = Document()
    styles = document.styles
    styles["Normal"].font.name = "Arial"
    styles["Normal"].font.size = Pt(11)
    document.add_heading(title, level=0)

    for index, topic in enumerate(document_topics, 1):
        document.add_heading(f"{index}. {topic['title']}", level=1)
        for line in str(topic.get("body") or "").splitlines():
            document.add_paragraph(line if line.strip() else "")
        for rel_path in topic.get("images", []):
            image_path = output_dir / rel_path
            if image_path.exists():
                try:
                    document.add_picture(str(image_path), width=Inches(5.8))
                except Exception as exc:  # noqa: BLE001
                    document.add_paragraph(f"[图片插入失败：{rel_path}，{exc}]")
        attachments = topic.get("attachments", [])
        if attachments:
            document.add_paragraph("附件：")
            for item in attachments:
                paragraph = document.add_paragraph(style=None)
                paragraph.add_run("- ")
                add_docx_hyperlink(paragraph, str(item["path"]), str(item["name"]))
        if index != len(document_topics):
            document.add_page_break()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    document.save(output_path)
    return True


def wrap_text_pdf(text: str, font_name: str, font_size: int, max_width: float, canvas: Any) -> list[str]:
    lines: list[str] = []
    for paragraph in text.splitlines() or [""]:
        if not paragraph:
            lines.append("")
            continue
        current = ""
        for char in paragraph:
            if canvas.stringWidth(current + char, font_name, font_size) <= max_width:
                current += char
            else:
                if current:
                    lines.append(current)
                current = char
        if current:
            lines.append(current)
    return lines


def create_pdf(document_topics: list[dict[str, Any]], output_path: Path, output_dir: Path, title: str) -> bool:
    try:
        from PIL import Image
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.utils import ImageReader
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.cidfonts import UnicodeCIDFont
        from reportlab.pdfgen import canvas
    except ImportError:
        return False

    font_name = "STSong-Light"
    try:
        pdfmetrics.registerFont(UnicodeCIDFont(font_name))
    except Exception:
        font_name = "Helvetica"

    output_path.parent.mkdir(parents=True, exist_ok=True)
    page_width, page_height = A4
    margin = 54
    max_width = page_width - margin * 2
    y = page_height - margin
    c = canvas.Canvas(str(output_path), pagesize=A4)

    def ensure_space(required: float) -> None:
        nonlocal y
        if y - required < margin:
            c.showPage()
            c.setFont(font_name, 11)
            y = page_height - margin

    def draw_line(text: str, size: int = 11, leading: int = 16) -> None:
        nonlocal y
        ensure_space(leading)
        c.setFont(font_name, size)
        c.drawString(margin, y, text)
        y -= leading

    c.setTitle(title)
    draw_line(title, size=20, leading=28)
    y -= 8

    for index, topic in enumerate(document_topics, 1):
        ensure_space(36)
        draw_line(f"{index}. {topic['title']}", size=15, leading=22)
        for line in wrap_text_pdf(str(topic.get("body") or ""), font_name, 11, max_width, c):
            draw_line(line, size=11, leading=16)
        y -= 6

        for rel_path in topic.get("images", []):
            image_path = output_dir / rel_path
            if not image_path.exists():
                continue
            try:
                with Image.open(image_path) as img:
                    width, height = img.size
                draw_width = min(max_width, float(width))
                draw_height = draw_width * float(height) / float(width)
                if draw_height > 360:
                    draw_height = 360
                    draw_width = draw_height * float(width) / float(height)
                ensure_space(draw_height + 12)
                c.drawImage(ImageReader(str(image_path)), margin, y - draw_height, width=draw_width, height=draw_height, preserveAspectRatio=True, mask="auto")
                y -= draw_height + 12
            except Exception as exc:  # noqa: BLE001
                draw_line(f"[图片插入失败：{rel_path}，{exc}]")

        attachments = topic.get("attachments", [])
        if attachments:
            draw_line("附件：")
            for item in attachments:
                for wrapped in wrap_text_pdf(f"- {item['name']}: {item['path']}", font_name, 10, max_width, c):
                    draw_line(wrapped, size=10, leading=14)
        if index != len(document_topics):
            c.showPage()
            y = page_height - margin

    c.save()
    return True


def create_html(document_topics: list[dict[str, Any]], output_path: Path, title: str) -> bool:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    parts: list[str] = [
        "<!doctype html>",
        '<html lang="zh-CN">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{html.escape(title)}</title>",
        "<style>",
        "body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Hiragino Sans GB',Arial,sans-serif;line-height:1.75;max-width:860px;margin:40px auto;padding:0 24px;color:#1f2328;background:#fff;}",
        "h1{font-size:2rem;margin:0 0 2rem;} h2{font-size:1.35rem;margin:2.5rem 0 1rem;} p{margin:.55rem 0;white-space:pre-wrap;} img{max-width:100%;height:auto;margin:1rem 0;} hr{border:0;border-top:1px solid #d8dee4;margin:2rem 0;} a{color:#0969da;} .attachments{margin-top:1rem;} .attachments ul{padding-left:1.2rem;}",
        "</style>",
        "</head>",
        "<body>",
        f"<h1>{html.escape(title)}</h1>",
    ]
    for index, topic in enumerate(document_topics, 1):
        parts.append(f"<h2>{index}. {html.escape(str(topic.get('title') or ''))}</h2>")
        body = str(topic.get("body") or "")
        for paragraph in body.split("\n\n"):
            paragraph = paragraph.strip("\n")
            if paragraph:
                parts.append(f"<p>{html.escape(paragraph)}</p>")
        for image_src in topic.get("images", []):
            src = str(image_src)
            parts.append(f'<img src="{html.escape(src, quote=True)}" alt="image">')
        attachments = topic.get("attachments", [])
        if attachments:
            parts.append('<div class="attachments"><p>附件：</p><ul>')
            for item in attachments:
                name = html.escape(str(item.get("name") or "附件"))
                href = html.escape(str(item.get("path") or ""), quote=True)
                parts.append(f'<li><a href="{href}">{name}</a></li>')
            parts.append("</ul></div>")
        if index != len(document_topics):
            parts.append("<hr>")
    parts.extend(["</body>", "</html>"])
    output_path.write_text("\n".join(parts), encoding="utf-8")
    return True


def convert_with_pandoc(markdown_path: Path, output_path: Path) -> bool:
    if shutil.which("pandoc") is None:
        return False
    proc = subprocess.run(["pandoc", str(markdown_path), "-o", str(output_path)], text=True, capture_output=True)
    if proc.returncode != 0:
        print(proc.stderr.strip() or proc.stdout.strip(), file=sys.stderr)
        return False
    return True


def parse_formats(value: str) -> list[str]:
    aliases = {
        "md": "markdown",
        "markdown": "markdown",
        "doc": "docx",
        "docx": "docx",
        "word": "docx",
        "pdf": "pdf",
        "html": "html",
        "htm": "html",
    }
    formats: list[str] = []
    for raw in re.split(r"[,，\s]+", value.strip().lower()):
        if not raw:
            continue
        if raw not in aliases:
            fail(f"Unsupported format: {raw}. Choose markdown, docx, pdf, html.")
        canonical = aliases[raw]
        if canonical not in formats:
            formats.append(canonical)
    return formats or ["markdown"]


def main() -> None:
    parser = argparse.ArgumentParser(description="Export a ZSXQ group to clean Markdown, Word, PDF, or HTML.")
    parser.add_argument("--group", required=True, help="Group link or numeric group_id.")
    parser.add_argument("--output-dir", default="", help="Output directory. Default: ~/Desktop/<detected group name>.")
    parser.add_argument("--formats", default="markdown", help="markdown,docx,pdf,html. Default: markdown.")
    parser.add_argument("--markdown-name", default="", help="Optional Markdown filename.")
    parser.add_argument("--no-embed-images", action="store_true", help="Save images as files instead of base64 embedding.")
    parser.add_argument("--include-comments", action="store_true", help="Reserved; comments are not exported by default.")
    parser.add_argument("--sleep-seconds", type=float, default=1.0, help="Delay between requests.")
    parser.add_argument("--max-topics", type=int, default=0, help="Optional test limit.")
    args = parser.parse_args()

    if args.include_comments:
        print("Note: --include-comments is reserved; this version exports topic bodies only.", file=sys.stderr)

    require_cli()
    group_id = parse_group_id(args.group)
    formats = parse_formats(args.formats)
    topics = fetch_topics(group_id, args.sleep_seconds, args.max_topics or None)
    if not topics:
        fail(f"No topics returned for group_id {group_id}. Check account access and group_id.")

    detected_group_name = group_name_from_topics(topics, group_id)
    if args.output_dir:
        output_dir = Path(os.path.expanduser(args.output_dir)).resolve()
    else:
        output_dir = Path.home() / "Desktop" / detected_group_name
    output_dir.mkdir(parents=True, exist_ok=True)

    md_name = args.markdown_name or f"{detected_group_name}全部内容.md"
    markdown_path = output_dir / sanitize_filename(md_name, "知识星球全部内容.md")
    if not markdown_path.suffix:
        markdown_path = markdown_path.with_suffix(".md")

    needs_file_images = any(fmt in formats for fmt in ("docx", "pdf"))
    embed_images = not args.no_embed_images and not needs_file_images
    stats, document_topics = render_markdown(
        topics=topics,
        output_dir=output_dir,
        markdown_path=markdown_path,
        embed_images=embed_images,
        sleep_seconds=args.sleep_seconds,
    )

    outputs = {"markdown": str(markdown_path)}
    conversion_warnings: list[str] = []
    stem = markdown_path.with_suffix("")

    if "docx" in formats:
        docx_path = stem.with_suffix(".docx")
        if create_docx(document_topics, docx_path, output_dir, str(stats["group_name"])):
            outputs["docx"] = str(docx_path)
        elif convert_with_pandoc(markdown_path, docx_path):
            outputs["docx"] = str(docx_path)
        else:
            conversion_warnings.append("DOCX generation skipped or failed; install python-docx or pandoc and retry.")

    if "pdf" in formats:
        pdf_path = stem.with_suffix(".pdf")
        if create_pdf(document_topics, pdf_path, output_dir, str(stats["group_name"])):
            outputs["pdf"] = str(pdf_path)
        elif convert_with_pandoc(markdown_path, pdf_path):
            outputs["pdf"] = str(pdf_path)
        else:
            conversion_warnings.append("PDF generation skipped or failed; install reportlab/pillow or pandoc plus a PDF engine and retry.")

    if "html" in formats:
        html_path = stem.with_suffix(".html")
        if create_html(document_topics, html_path, str(stats["group_name"])):
            outputs["html"] = str(html_path)
        else:
            conversion_warnings.append("HTML generation skipped or failed.")

    if "markdown" not in formats and any(fmt in outputs for fmt in ("docx", "pdf", "html")):
        try:
            markdown_path.unlink()
            outputs.pop("markdown", None)
        except OSError as exc:
            conversion_warnings.append(f"Intermediate Markdown could not be removed: {exc}")

    result = {
        "ok": True,
        "group_id": group_id,
        "stats": stats,
        "outputs": outputs,
        "warnings": conversion_warnings,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
