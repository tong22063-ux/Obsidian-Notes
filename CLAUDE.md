# Project Harness

Engineering constraints + knowledge management rules for this Obsidian vault.

---

## A. Knowledge Vault Rules

This is a knowledge vault organized by the **Karpathy learning method** (00–99 numbered folders under `MyVault/`).

### Auto-Capture Rule

**When we discuss something valuable** — a concept, insight, technical clarification, debate resolution, or new understanding — **proactively add it to the matching document in the vault.**

To find the right document:

1. Check `MyVault/🏠 知识仓库总索引.md` — see if the topic maps to an existing note
2. Check folder contents by knowledge maturity:
   - `MyVault/00-Inbox/` — raw capture, not yet refined
   - `MyVault/01-First-Principles/` — fundamental concepts, mental models, verified truths
   - `MyVault/02-From-Scratch/` — tutorials, how-to, step-by-step implementations
   - `MyVault/03-Papers/` — paper summaries, research findings
   - `MyVault/04-Feynman-Notebook/` — learning by teaching, simple explanations
   - `MyVault/05-Spaced-Repetition/` — facts worth remembering
   - `MyVault/06-Projects/` — project-specific notes
   - `MyVault/99-Archive/` — outdated or superseded notes
3. Create a new note in the appropriate folder if no match exists
4. Update the total index if you create a new note

Do NOT wait for me to ask. If our conversation produced lasting knowledge, capture it.

### Vault Editing Rules

- Notes are Markdown files with Obsidian `[[wikilinks]]` and `![[image.png]]` syntax
- Keep notes **atomic**: one topic per note, link related notes
- Prefer tables, code blocks, and headings for clarity
- File naming: concise descriptive Chinese or bilingual titles

---

## B. Engineering Constraints

### Git Rules

- **NEVER force push to main** — no exceptions (enforced by hook)
- **NEVER commit `.env` files or credentials** — token/auth/config (enforced by hook)
- **No empty commits** — every commit must have meaningful changes
- **Commit message in Chinese or English**, concise, describing WHY, not just WHAT
- **Push after every commit** — `git commit && git push`
- **Use `git status --short` to verify** what's being committed before adding

### File Rules

- **Check `.gitignore` before adding new file types** — avoid committing generated artifacts
- `.DS_Store`, `.obsidian/workspace*`, `.obsidian/cache` already gitignored
- **No `node_modules/`** or dependency directories
- **No large binary files** — optimize images, link PDFs externally

### Quality Gates

Before committing:
1. Run `git diff --stat` to verify scope
2. Check no credentials or tokens in diff
3. Commit message describes WHY
4. Push immediately after successful commit

---

## C. Collaboration Style

- Be concise, direct, and technically rigorous
- When I'm wrong, tell me clearly — no performative agreement
- Execute directly; don't pause mid-task to confirm unless truly blocked
