# ZSXQ Clean Export

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Skill](https://img.shields.io/badge/Agent%20Skill-Codex%20%7C%20Claude%20Code%20%7C%20Hermes-blue.svg)](#quick-install)
[![Use responsibly](https://img.shields.io/badge/Use-Personal%20backup%20only-red.svg)](DISCLAIMER.md)

Export accessible Knowledge Planet / ZSXQ group content into a clean personal backup document.

This project is a Codex Skill plus a deterministic Python exporter. It uses the official `zsxq-cli` authentication flow and exports only content that the currently logged-in account can access.

## Quick Install

GitHub does not provide a native "Install Skill" button for regular repositories. Use one of the commands below.

Codex:

```bash
curl -fsSL https://raw.githubusercontent.com/thelenver/zsxq-clean-export/main/install.sh | bash -s -- codex
```

Claude Code:

```bash
curl -fsSL https://raw.githubusercontent.com/thelenver/zsxq-clean-export/main/install.sh | bash -s -- claude-code
```

Hermes Agent:

```bash
curl -fsSL https://raw.githubusercontent.com/thelenver/zsxq-clean-export/main/install.sh | bash -s -- hermes
```

Manual install:

```bash
git clone https://github.com/thelenver/zsxq-clean-export.git
mkdir -p ~/.codex/skills
cp -R zsxq-clean-export ~/.codex/skills/
```

After installation, restart your agent app if needed, then invoke the Skill:

```text
$zsxq-clean-export
```

For Claude Code or Hermes, use:

```text
/zsxq-clean-export
```

## 快速安装

普通 GitHub 仓库不会自动出现真正的「安装 Skill」按钮。你可以复制下面的一行命令安装。

Codex：

```bash
curl -fsSL https://raw.githubusercontent.com/thelenver/zsxq-clean-export/main/install.sh | bash -s -- codex
```

Claude Code：

```bash
curl -fsSL https://raw.githubusercontent.com/thelenver/zsxq-clean-export/main/install.sh | bash -s -- claude-code
```

Hermes Agent：

```bash
curl -fsSL https://raw.githubusercontent.com/thelenver/zsxq-clean-export/main/install.sh | bash -s -- hermes
```

## Features

- Guided user flow: log in, open the target group, copy the group link, choose an output format.
- Accepts Knowledge Planet group links such as:

```text
https://wx.zsxq.com/group/12345678901234
```

- Exports topic bodies into one clean main document.
- Supports four output formats:
  - Markdown (`.md`)
  - DOC / Word (`.docx`)
  - PDF (`.pdf`)
  - HTML (`.html`)
- Detects the group name and creates `~/Desktop/<group name>/` by default.
- Names the main file as `<group name>全部内容.<ext>`.
- Embeds images in Markdown / HTML when possible.
- Downloads file attachments separately into `附件/`.
- Omits noisy metadata such as topic ID, author, publish time, likes, and comments.
- Retries temporary CLI/network/download failures.

## Important Notice

This project is provided only for personal backup of content that you are legally authorized to access.

Do not use this project for illegal purposes, unauthorized copying, redistribution, credential abuse, platform rule violations, privacy invasion, copyright infringement, or any activity that violates Knowledge Planet / ZSXQ terms, community rules, applicable laws, or third-party rights.

Commercial use, redistribution, public sharing, resale, or any non-personal use may require separate permission from the content owner and/or platform. You are solely responsible for ensuring that your use is lawful and compliant. If you use this project for illegal, infringing, commercial, or otherwise unauthorized purposes, you must bear all resulting legal and financial responsibility yourself.

## 中文说明

本项目仅用于个人备份自己有权访问的知识星球内容。

请勿将本项目用于任何非法用途、未授权复制、未授权传播、侵犯版权、侵犯隐私、凭证滥用、违反平台规则、绕过访问限制、商业倒卖或其他未获授权的用途。

如果你将本项目用于商业用途、公开传播、售卖、侵权或其他非法/违规场景，由此产生的一切法律责任、经济责任和平台责任均由使用者自行承担。

## 快速开始

1. 先在浏览器里登录自己的知识星球账号。
2. 打开要导出的星球，把浏览器地址栏里的星球链接复制出来，例如：

```text
https://wx.zsxq.com/group/12345678901234
```

3. 选择导出格式：

```text
1. Markdown 文件
2. DOC 文件（Word，输出 .docx）
3. PDF 文件
4. HTML 文件
```

4. 默认会在桌面创建 `~/Desktop/<星球名>/`，并生成 `<星球名>全部内容.<ext>`。星球附件会单独下载到同一个文件夹下的 `附件/`。

## Requirements

Required:

- Python 3.10+
- `zsxq-cli`
- A Knowledge Planet account with access to the target group

Optional, depending on output format:

- `python-docx` for DOC / Word output
- `reportlab` and `pillow` for PDF output

Markdown and HTML output work without those optional Python packages.

## Install Details

Install or initialize the official Knowledge Planet CLI first. Then log in:

```bash
zsxq-cli auth login
zsxq-cli auth status --json
```

Install this Skill in Codex by copying this repository folder into your Codex skills directory, or by using your Skill installer once this repository is published:

```bash
mkdir -p ~/.codex/skills
cp -R zsxq-clean-export ~/.codex/skills/
```

After installation, restart Codex if needed, then mention `$zsxq-clean-export` or ask to export a Knowledge Planet group.

## Agent Compatibility

This repository follows the common `SKILL.md` folder pattern. The Python exporter is agent-agnostic as long as the agent can run local shell commands and access the filesystem.

| Agent | Install path | Invoke |
|---|---|---|
| Codex | `~/.codex/skills/zsxq-clean-export` | `$zsxq-clean-export` |
| Claude Code | `~/.claude/skills/zsxq-clean-export` | `/zsxq-clean-export` |
| Hermes Agent | `~/.hermes/skills/zsxq-clean-export` | `/zsxq-clean-export` |

The current exporter depends on the user's local `zsxq-cli` login state, so browser-only or hosted agent environments may not be able to run it directly.

## Guided Usage

When using the Skill, the assistant should first remind the user:

```text
先在浏览器里登录自己的知识星球账号，打开要导出的那个星球，再把浏览器地址栏里的星球链接复制出来发给我。
链接示例：https://wx.zsxq.com/group/12345678901234
```

After the user provides the link, choose an output format:

```text
请选择导出格式：
1. Markdown 文件
2. DOC 文件（Word，输出 .docx）
3. PDF 文件
4. HTML 文件
```

Then run the export.

## Script Usage

Markdown:

```bash
python3 scripts/export_zsxq_clean.py \
  --group https://wx.zsxq.com/group/12345678901234 \
  --formats markdown
```

DOC / Word:

```bash
python3 scripts/export_zsxq_clean.py \
  --group https://wx.zsxq.com/group/12345678901234 \
  --formats doc
```

PDF:

```bash
python3 scripts/export_zsxq_clean.py \
  --group https://wx.zsxq.com/group/12345678901234 \
  --formats pdf
```

HTML:

```bash
python3 scripts/export_zsxq_clean.py \
  --group https://wx.zsxq.com/group/12345678901234 \
  --formats html
```

Multiple formats:

```bash
python3 scripts/export_zsxq_clean.py \
  --group https://wx.zsxq.com/group/12345678901234 \
  --formats markdown,docx,pdf,html
```

Useful options:

```bash
--output-dir <path>               Optional output folder; default: ~/Desktop/<group name>
--markdown-name <filename.md>     Optional Markdown source filename
--no-embed-images                 Store images as files and link them
--sleep-seconds <seconds>         Delay between detail requests; default: 1.0
--max-topics <n>                  Test limit
```

## Output Structure

Default output:

```text
~/Desktop/<星球名>/
├── <星球名>全部内容.md
└── 附件/
```

If DOC / PDF is requested, image files may also be stored under `images/` so the document generator can resolve them.

## Verification Checklist

After export, verify:

```bash
find "$OUTPUT_DIR" -maxdepth 3 -type f | sort
rg -c '^## [0-9]+\\.' "$OUTPUT_FILE"
rg -n '图片下载失败|附件下载失败|主题 ID|类型:|作者:|发布时间:|是否精华|点赞:|评论:' "$OUTPUT_FILE"
```

The last command should normally return no matches.

## Limitations

- The exporter can only access content available to the logged-in account.
- Comments are excluded by default.
- Very large groups can take a long time because topic details and images are fetched one by one.
- DOC/PDF formatting is intentionally simple and focused on preserving clean content.
- Platform API behavior and rate limits can change.

## Security

Never share tokens, cookies, browser credentials, or private exported content. See [SECURITY.md](SECURITY.md).

## License

MIT License. See [LICENSE](LICENSE).
