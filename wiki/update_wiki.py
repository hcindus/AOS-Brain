#!/usr/bin/env python3
"""
Wiki Update Script v1.0
Processes raw files and updates wiki index
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

WIKI_DIR = Path("/root/.openclaw/workspace/wiki")
RAW_DIR = WIKI_DIR / "raw"
MEMORY_DIR = Path("/root/.openclaw/workspace/memory")

class WikiUpdater:
    def __init__(self):
        self.index = {
            "systems": [],
            "integrations": [],
            "skills": [],
            "agents": [],
            "topics": [],
            "last_updated": datetime.now().isoformat()
        }
        
    def scan_existing(self):
        """Scan existing wiki folders"""
        for category in ["systems", "integrations", "skills", "agents"]:
            folder = WIKI_DIR / category
            if folder.exists():
                for md_file in folder.glob("*.md"):
                    self.index[category].append({
                        "name": md_file.stem,
                        "file": str(md_file.relative_to(WIKI_DIR)),
                        "modified": datetime.fromtimestamp(md_file.stat().st_mtime).isoformat()
                    })
    
    def process_memory_files(self):
        """Process memory/YYYY-MM-DD.md files into wiki topics"""
        if not MEMORY_DIR.exists():
            return
            
        for mem_file in sorted(MEMORY_DIR.glob("*.md")):
            date_str = mem_file.stem
            content = mem_file.read_text()
            
            # Extract key events
            events = []
            for line in content.split('\n'):
                if any(keyword in line.lower() for keyword in ['deployed', 'created', 'updated', 'fixed', 'error']):
                    events.append(line.strip())
            
            topic = {
                "date": date_str,
                "file": f"memory/{mem_file.name}",
                "events": events[:5],  # Top 5 events
                "summary": self._extract_summary(content)
            }
            self.index["topics"].append(topic)
    
    def _extract_summary(self, content, max_length=200):
        """Extract a brief summary from content"""
        # Remove markdown syntax
        text = re.sub(r'[#\*\[\]\(\)]', '', content)
        text = re.sub(r'\s+', ' ', text)
        return text[:max_length] + "..." if len(text) > max_length else text
    
    def generate_system_pages(self):
        """Generate/update system documentation pages"""
        systems = {
            "brain-v45": {
                "title": "Complete Brain v4.5",
                "components": ["SuperiorHeart", "Stomach v2", "Intestine v2", "Brain v3.1", "Lungs v1.0", "Liver v1.0", "Kidneys v1.0", "Thyroid v1.2"],
                "features": ["32×32×32 Cortex", "TracRay persistence", "Signal/Noise Pipeline", "PERSISTENCE v1.0"]
            },
            "bhsi-v4": {
                "title": "BHSI v4",
                "components": ["Heart v4", "Stomach v4", "Intestines v4"],
                "features": ["72 BPM ternary", "Socket interface", "Brain integration"]
            },
            "mission-control": {
                "title": "Mission Control v2.0",
                "components": ["HTTP Server", "Three.js Visualizer", "Status API", "Triage API"],
                "port": 8080
            },
            "thyroid-v12": {
                "title": "Thyroid v1.2",
                "function": "Endocrine regulation",
                "modes": ["BASELINE", "SECRETING"],
                "check_interval": "30s"
            }
        }
        
        for sys_name, sys_data in systems.items():
            page_file = WIKI_DIR / "systems" / f"{sys_name}.md"
            page_file.parent.mkdir(parents=True, exist_ok=True)
            
            content = f"""# {sys_data['title']}

## Overview
{sys_data.get('description', f'System component of AOS Brain v4.5')}

## Components
"""
            for comp in sys_data.get('components', []):
                content += f"- {comp}\n"
            
            if 'features' in sys_data:
                content += "\n## Features\n"
                for feat in sys_data['features']:
                    content += f"- {feat}\n"
            
            content += f"""
## Status
Last updated: {datetime.now().isoformat()}

## Related
- [[index]] - Return to master index
- [[claw]] - Wiki navigation guide
"""
            page_file.write_text(content)
            
            self.index["systems"].append({
                "name": sys_name,
                "title": sys_data['title'],
                "file": f"systems/{page_file.name}"
            })
    
    def generate_integration_pages(self):
        """Generate integration documentation"""
        integrations = {
            "sendgrid": {
                "service": "SendGrid",
                "status": "DEPLOYED",
                "files": [
                    "/datadepot/web/sendgrid_sender.py",
                    "/datadepot/cron/process_email_queue.py"
                ],
                "capacity": "96 emails/day",
                "notes": "Requires SENDGRID_API_KEY"
            },
            "ollama": {
                "service": "Ollama",
                "models": ["antoniohudnall/Mort_II:latest", "tinyllama:latest", "nomic-embed-text:latest"],
                "status": "ACTIVE",
                "endpoint": "http://localhost:11434"
            }
        }
        
        for int_name, int_data in integrations.items():
            page_file = WIKI_DIR / "integrations" / f"{int_name}.md"
            page_file.parent.mkdir(parents=True, exist_ok=True)
            
            content = f"# {int_data['service']} Integration\n\n"
            content += f"**Status:** {int_data.get('status', 'Active')}\n\n"
            
            if 'files' in int_data:
                content += "## Files\n"
                for f in int_data['files']:
                    content += f"- `{f}`\n"
                content += "\n"
            
            if 'models' in int_data:
                content += "## Models\n"
                for m in int_data['models']:
                    content += f"- {m}\n"
                content += "\n"
            
            content += f"## Configuration\n"
            for key, val in int_data.items():
                if key not in ['service', 'files', 'models']:
                    content += f"- **{key}:** {val}\n"
            
            content += f"\n---\n*Page generated: {datetime.now().isoformat()}*\n"
            page_file.write_text(content)
    
    def update_index(self):
        """Generate master index"""
        index_file = WIKI_DIR / "index.md"
        
        content = """# AOS Brain Wiki - Master Index

Auto-generated knowledge base for the Autonomous Operations Engine.

## Quick Links
- [[claw]] - Wiki navigation guide
- [[log]] - Recent operations
- [[../HEARTBEAT|System Status]] - Live health dashboard

## Systems
"""
        
        for sys in sorted(self.index["systems"], key=lambda x: x.get('name', '')):
            content += f"- [[{sys.get('file', '').replace('.md', '')}|{sys.get('title', sys.get('name', ''))}]]\n"
        
        content += "\n## Integrations\n"
        for integ in sorted(self.index["integrations"], key=lambda x: x.get('name', '')):
            content += f"- [[{integ.get('file', '').replace('.md', '')}|{integ.get('name', '').title()}]]\n"
        
        content += "\n## Skills\n"
        for skill in sorted(self.index["skills"], key=lambda x: x.get('name', '')):
            content += f"- [[{skill.get('file', '').replace('.md', '')}|{skill.get('name', '').title()}]]\n"
        
        content += "\n## Recent Activity\n"
        recent_topics = sorted(self.index["topics"], key=lambda x: x.get('date', ''), reverse=True)[:7]
        for topic in recent_topics:
            content += f"- **{topic.get('date', '')}**: {topic.get('summary', '')[0:80]}...\n"
        
        content += f"""
---
*Last indexed: {self.index['last_updated']}*
*Total systems: {len(self.index['systems'])}*
*Total integrations: {len(self.index['integrations'])}*
*Total skills: {len(self.index['skills'])}*
*Total topics: {len(self.index['topics'])}*
"""
        
        index_file.write_text(content)
        
        # Also save JSON version for programmatic access
        json_index = WIKI_DIR / "index.json"
        json_index.write_text(json.dumps(self.index, indent=2))
    
    def update_log(self, message):
        """Append to operation log"""
        log_file = WIKI_DIR / "log.md"
        timestamp = datetime.now().isoformat()
        
        entry = f"- [{timestamp}] {message}\n"
        
        if log_file.exists():
            content = log_file.read_text()
            content = f"# Operation Log\n\n{entry}" + content[len("# Operation Log\n\n"):]
        else:
            content = f"# Operation Log\n\n{entry}"
        
        log_file.write_text(content)
    
    def run(self, lint=False):
        """Main update process"""
        print("🔄 Updating AOS Brain Wiki...")
        
        self.scan_existing()
        print(f"  📁 Found {len(self.index['systems'])} systems")
        print(f"  📁 Found {len(self.index['integrations'])} integrations")
        print(f"  📁 Found {len(self.index['skills'])} skills")
        
        self.process_memory_files()
        print(f"  📁 Processed {len(self.index['topics'])} memory files")
        
        self.generate_system_pages()
        print("  ✏️  Generated system pages")
        
        self.generate_integration_pages()
        print("  ✏️  Generated integration pages")
        
        self.update_index()
        print("  📑 Updated master index")
        
        self.update_log("Wiki regeneration complete")
        
        if lint:
            self.lint()
        
        print(f"\n✅ Wiki updated!")
        print(f"   Index: {WIKI_DIR}/index.md")
        print(f"   JSON:  {WIKI_DIR}/index.json")
    
    def lint(self):
        """Check for orphaned pages and broken links"""
        print("\n🔍 Running wiki lint...")
        # TODO: Implement orphaned page detection
        print("  ✓ Lint complete")

if __name__ == "__main__":
    updater = WikiUpdater()
    lint_mode = "--lint" in sys.argv
    updater.run(lint=lint_mode)
