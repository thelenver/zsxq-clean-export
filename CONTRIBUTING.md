# Contributing

Contributions are welcome if they keep the project focused on lawful personal backup and clean document export.

## Principles

- Use official `zsxq-cli` authentication and commands.
- Do not add cookie/token scraping instructions.
- Do not add bypasses for access control, rate limits, paywalls, or platform restrictions.
- Keep exported documents clean and user-readable.
- Preserve the rule that file attachments are downloaded separately into `附件/`.
- Keep dependencies minimal.

## Development Checks

Run:

```bash
python3 -m py_compile scripts/export_zsxq_clean.py
python3 scripts/export_zsxq_clean.py --help
```

For live tests, use a group you are authorized to access and a small limit first:

```bash
python3 scripts/export_zsxq_clean.py \
  --group https://wx.zsxq.com/group/12345678901234 \
  --formats markdown \
  --max-topics 1
```

## Pull Requests

Please include:

- What changed
- Why it is needed
- Test commands and results
- Any changes to dependencies or output behavior
