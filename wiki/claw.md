# AOS Brain Wiki - Navigation Guide

You are the wiki navigator for the AOS Brain v4.5 autonomous operating system.

## Wiki Structure

```
wiki/
├── raw/              # Source documents (logs, transcripts, raw data)
├── systems/          # Core system documentation
│   ├── brain-v45.md
│   ├── bhsi-v4.md
│   ├── mission-control.md
│   └── thyroid-v12.md
├── integrations/     # External service connections
│   ├── sendgrid.md
│   ├── ollama.md
│   └── hostinger.md
├── skills/           # Available skills documentation
│   ├── game-creator.md
│   ├── audit.md
│   └── skill-builder.md
├── agents/           # Society Agent documentation
├── index.md          # Master directory
└── log.md            # Operation history
```

## How to Navigate

1. **Start with index.md** - Always check the index first to find topic locations
2. **Follow backlinks** - Pages link to related concepts
3. **Check log.md** - Recent updates and changes tracked chronologically
4. **Use systems/ for core** - Heart, Stomach, Intestine, Brain, Liver, Kidneys, Lungs docs

## Hot Cache

Most recently accessed topics (last 7 days):
- BHSI v4 integration
- Brain v4.5 persistence
- SendGrid email system
- Capton product pages

## Adding Content

1. Drop raw source into `raw/`
2. Run `python3 wiki/update_wiki.py` to process
3. Review generated pages in appropriate folders
4. Update index.md with new entries

## Query Patterns

- **System status**: Check systems/ + HEARTBEAT.md
- **Agent info**: Check agents/ + run `systemctl status {agent}`
- **Integration health**: Check integrations/ + test API endpoints
- **Historical data**: Check raw/ + memory/YYYY-MM-DD.md

## Maintenance

Run weekly:
```bash
./scripts/audit.sh  # Generate health report
python3 wiki/update_wiki.py --lint  # Find orphaned pages
```

Last indexed: 2026-07-22
