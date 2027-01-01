#!/bin/bash
# Monthly GitHub Audit for hcindus — full local audit
set -uo pipefail
AUDIT_DIR="/tmp/gh-audit"
rm -rf "$AUDIT_DIR"; mkdir -p "$AUDIT_DIR"; cd "$AUDIT_DIR"

gh repo list hcindus --limit 200 --json name,visibility,pushedAt --jq '.[] | .name' > repos.txt

echo "=== CLONING + AUDIT ==="
while read -r name; do
  echo ""
  echo "########## hcindus/$name ##########"
  git clone --quiet --depth 1 "https://x-access-token:$(gh auth token)@github.com/hcindus/$name.git" "$name" 2>&1 | head -3
  if [ ! -d "$name" ]; then echo "  [CLONE FAILED]"; continue; fi
  cd "$name"

  # 1. README
  if [ -f README.md ] || [ -f README ] || [ -f readme.md ]; then
    rd_size=$(wc -c < "$(ls README* readme* 2>/dev/null | head -1)" 2>/dev/null || echo 0)
    echo "  README: present ($rd_size bytes)"
  else
    echo "  README: MISSING"
  fi

  # 2. Large files (>1MB)
  echo "  LARGE FILES (>1MB):"
  find . -type f -not -path './.git/*' -size +1M -exec du -h {} \; 2>/dev/null | sort -rh | head -10
  if [ -z "$(find . -type f -not -path './.git/*' -size +1M 2>/dev/null)" ]; then echo "    (none)"; fi

  # 3. Dependency files + vuln scan
  echo "  DEPS:"
  for f in package.json requirements.txt pyproject.toml Pipfile go.mod Cargo.toml Gemfile pom.xml composer.json; do
    if [ -f "$f" ]; then echo "    $f"; fi
  done
  if [ -f package.json ]; then
    echo "  npm audit:"
    npm audit --json 2>/dev/null | jq -r 'if .metadata.vulnerabilities then "    vulns: \(.metadata.vulnerabilities)" else "    (clean or no lockfile)" end' 2>/dev/null
  fi
  if [ -f requirements.txt ]; then
    cnt=$(wc -l < requirements.txt)
    echo "    requirements.txt: $cnt lines"
  fi

  # 4. gitignore
  if [ -f .gitignore ]; then echo "  .gitignore: present"; else echo "  .gitignore: MISSING"; fi

  # 5. tracked large blobs hint
  cd ..
done < repos.txt

echo ""
echo "=== DONE ==="
