---
name: zsxq-clean-export
description: Export a Knowledge Planet/ZSXQ group from a group link or group_id into clean Markdown, DOC/Word, PDF, or HTML. Use when the user asks to download, export, archive, back up, or convert all content from a 知识星球/星球/Zsxq group; when they provide a wx.zsxq.com group link; or when they want a clean Markdown/DOC/PDF/HTML package of a Knowledge Planet's topics, images, and attachments.
---

# ZSXQ Clean Export

## Purpose

Export all accessible topics from a Knowledge Planet group through the official `zsxq-cli`, then package the topic bodies as one clean reader-facing main document.

Use `scripts/export_zsxq_clean.py` for the deterministic export. It handles pagination, topic detail retrieval, image embedding, attachment downloading, Markdown generation, and optional DOC/Word, PDF, and HTML generation.

## User Intake

- First remind the user: 先在浏览器里登录自己的知识星球账号，打开要导出的那个星球，再把浏览器地址栏里的星球链接复制出来发给你。
- Give a concrete example of the expected link shape:

```text
https://wx.zsxq.com/group/12345678901234
```

- After the user provides the link or raw `group_id`, ask which output format they want before exporting.
- Present exactly four options unless the user already specified a format:

```text
请选择导出格式：
1. Markdown 文件
2. DOC 文件（Word，输出 .docx）
3. PDF 文件
4. HTML 文件
```

- Accept Chinese or English format names such as `Markdown`, `MD`, `DOC`, `Word`, `DOCX`, `PDF`, `HTML`.
- If the user provides both the link and a clear format in the same message, proceed without asking again.

## Export Behavior

- If the user does not specify an output folder, detect the group name from the fetched group/topic data, create `~/Desktop/<星球名>/`, and put all outputs there.
- If the user does not specify the main document filename, name it after the group: `<星球名>全部内容.md` / `.docx` / `.pdf` / `.html`.
- If the user specifies `Markdown`, `DOC`, `Word`, `PDF`, or `HTML`, proceed with those formats. The selected format controls only the main topic-content file.
- Keep output clean: include topic text, inline images, and attachment links; omit topic IDs, type, author, publish time, likes, comments, and other metadata from the document body.
- Exclude comments unless the user explicitly asks to include comments.
- Embed topic images directly in Markdown as base64 data URIs by default so Markdown-only export is portable as a single file.
- When `docx` or `pdf` is requested, store images as local files and link them from Markdown so document generators can resolve the images.
- When `html` is requested without `docx` or `pdf`, embed images directly in the HTML. If `html` is requested with `docx` or `pdf`, store images as local files and link them from HTML.
- Always download topic file attachments separately, regardless of whether they are PDF, Word, Excel, archives, or other files.
- Store file attachments under an `附件/` subfolder in the same output folder as the main document, and link them from the corresponding topic position in the main document.
- Do not merge file attachments into the main Markdown/DOC/PDF/HTML document. The main document is only the topic-content collection.

## Workflow

1. Confirm `zsxq-cli` is installed:

```bash
command -v zsxq-cli
```

If missing, tell the user to install or initialize the official Knowledge Planet CLI before exporting.

2. Confirm login:

```bash
zsxq-cli auth status --json
```

If not logged in, run `zsxq-cli auth login`, give the authorization URL/code to the user, and wait for completion.

3. Extract the group ID from the provided link. Accept:

- `https://wx.zsxq.com/group/<group_id>`
- mobile links containing `group_id=<group_id>`
- a raw numeric `group_id`

4. Choose the output directory. If the user does not specify one, let the script create a folder on the Desktop named after the detected group name. If the group name cannot be detected, use `知识星球导出-<group_id>`.

5. Run the export script after the user chooses a format:

```bash
python3 /path/to/zsxq-clean-export/scripts/export_zsxq_clean.py \
  --group https://wx.zsxq.com/group/123456789 \
  --formats markdown
```

Multiple formats:

```bash
python3 /path/to/zsxq-clean-export/scripts/export_zsxq_clean.py \
  --group 123456789 \
  --formats markdown,docx,pdf,html
```

6. Verify the final folder:

```bash
find "$OUTPUT_DIR" -maxdepth 2 -type f | sort
```

Report the final main document paths, the `附件/` folder path when attachments exist, topic count, image count, attachment count, and any skipped conversion.

## Format Notes

- `markdown` is always available.
- `docx` is generated directly with `python-docx` when available; otherwise the script falls back to converter-based generation when possible.
- `pdf` is generated directly with `reportlab` when available; otherwise the script falls back to converter-based generation when possible.
- `html` is generated directly by the script and does not require extra dependencies.
- When `docx`, `pdf`, or `html` is requested, generate Markdown first as the canonical content source. If Markdown was not requested and the requested final format succeeds, remove the intermediate Markdown file before reporting outputs.
- For a GitHub-published version, document optional Python dependencies: `python-docx`, `reportlab`, and `pillow`. Markdown export works without them.

## Safety And Scope

- Use official `zsxq-cli` authentication and APIs. Do not ask users for raw cookies or tokens.
- Export only content accessible to the currently logged-in account.
- Do not publish or upload exported private content unless the user explicitly asks.
- Never print access tokens or credential material.

## Script Options

The script supports:

```bash
--group <link-or-id>              Required group link or ID
--output-dir <path>               Optional output folder; default: ~/Desktop/<星球名>
--formats markdown,docx,pdf,html  Output formats
--markdown-name <filename.md>     Optional output Markdown filename
--no-embed-images                 Store images as files and link them instead
--include-comments                Reserved for explicit comment exports
--sleep-seconds <seconds>         Delay between detail requests, default 1.0
--max-topics <n>                  Optional test limit
```
