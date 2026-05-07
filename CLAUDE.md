# Project Harness

Engineering constraints and rules for this Obsidian knowledge vault project.

---

## Tech Stack

- **Knowledge management**: Obsidian vault (Markdown)
- **Version control**: Git + GitHub (`origin/main`)
- **Auth**: GitHub CLI token-based HTTPS

---

## Architecture Constraints

- Vault root: `MyVault/` — all vault content lives here
- Folder structure follows Karpathy learning method (00–99 numbered folders)
- Notes are Markdown files with Obsidian wikilink syntax
- Images use `Pasted image YYYYMMDDHHmmss.png` naming, embedded via `![[filename]]`
- System prompt (behavioral rules) lives at `MyVault/CLAUDE.md`

---

## Git Constraints

- **NEVER force push to main** — no exceptions
- **NEVER commit `.env` files or credentials** — token/auth/config files
- **No empty commits** — every commit must have meaningful changes
- **Commit message in Chinese or English**, concise, describing WHY
- **Push after every commit** — `git commit && git push`
- **No `git add -A` outside this project** — stay in `/Users/thorne/Documents/Obsidian`

---

## File Constraints

- **Check `.gitignore` before adding new file types** — avoid committing generated artifacts
- **No `.DS_Store`** (already in `.gitignore`)
- **No `node_modules/`** or other dependency directories
- **No large binary files** — images should be optimized; PDFs should be linked externally
- **Use `git status --short` to verify** what's being committed

---

## Quality Gates

Before committing:
1. Verify file changes with `git diff --stat`
2. Check no credentials or tokens in diff
3. Ensure commit message describes WHY, not just WHAT
4. Push immediately after successful commit

## Anti-Slop

- No vague commit messages like "update" or "fix stuff"
- No committing autosave/temp files
- No committing Obsidian workspace cache (`.obsidian/workspace*`, `.obsidian/cache`)
- If the `.gitignore` doesn't cover a generated file, add it first, then commit
