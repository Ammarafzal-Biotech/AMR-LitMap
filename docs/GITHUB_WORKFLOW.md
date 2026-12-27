# GitHub Workflow and Repository Integration

## 1. Current state (as of 2026-12-27, final release preparation)

- Git repository: `D:\AMR-LitMap`, branch `main`.
- 6 local commits exist (`89c226f`, `68d8536`, `e78daaf`, `bec9b43`, `3ed2bb5`, and the
  final release commit). No remote is configured.
- Nothing has been pushed, published, or deployed. The project is NOT yet on GitHub.
- No GitHub credentials are configured in this environment (no `gh` CLI, no
  `GITHUB_TOKEN`/`GH_TOKEN`, no credential helper, no `~/.git-credentials`, no SSH key).
  Repository creation, push, and Pages deployment therefore remain blocked until
  authentication is provided.

## 2. One-time setup

```bash
cd D:/AMR-LitMap
git config user.name  "Your Name"
git config user.email "you@example.com"

# Review what will be committed, in size order
git add -A
git status --short
git ls-files | wc -l

# Initial local commit (no remote, no push)
git commit -m "chore: consolidate AMR-LitMap repository, QA gate, and documentation"
```

Then add a remote only when you have a repository and intend to publish:

```bash
git remote add origin https://github.com/<owner>/<repo>.git
git push -u origin main
```

If the repository already exists and has history, do **not** force-push. Merge or
rebase deliberately, and preserve the existing commits.

## 3. What is and is not committed

Committed: code, docs, curated CSVs, source GenBank/FASTA inputs, figures, GraphML,
reports, CI config, manifest/lock files.

Ignored: `AgentScientist/`, `AgentScientistHome/`, `OllamaModels/`, regenerable BLAST
indexes, caches, virtualenvs, logs, backups, secrets.

Check before pushing:

```bash
git ls-files | wc -l                     # expect a few hundred, not thousands
git ls-files -s | awk '$4 ~ /^Dec 31 19/ {print}'   # (informational)
git count-objects -vH                   # repo size
```

If `AgentScientist/` shows up in `git ls-files`, the `.gitignore` was not effective
(it was newly added) — run `git rm -r --cached AgentScientist` and commit.

## 4. Secrets hygiene

- Never commit `.env`, keys, or tokens. `.gitignore` covers common patterns.
- `boltzmann_test.py` currently contains a placeholder API-key literal
  (`YOUR_ACTUAL_API_KEY`). Replace it with an environment lookup before your first
  public push, for example:

  ```python
  import os
  api_key = os.environ.get("BOLTZMANN_API_KEY")
  if not api_key:
      raise SystemExit("Set BOLTZMANN_API_KEY in the environment")
  ```

- If a real key is ever committed, treat it as compromised: rotate it, then purge
  history (`git filter-repo`) — deleting the file in a new commit is not enough.

## 5. Branch and commit conventions

- Branches: `docs/...`, `fix/...`, `feat/...`, `data/...`.
- Commit messages: `area: short description` (e.g. `data: add evidence-grade column`).
- One logical change per commit. Never commit generated binaries that can be
  regenerated (BLAST indexes, `__pycache__`).
- Update `CHANGELOG.md` under *Unreleased* for any user-visible or data change.

## 6. CI

`.github/workflows/ci.yml` runs on push and pull request:
1. `scripts/validate_repo.py` (dependency-free integrity gate).
2. `py_compile` on all Python sources.

The gate is non-strict in CI (green with tracked known defects). Use
`--strict` locally or in a required status check once Phase A closes the known
defects.

## 7. Releases

Tag versions that correspond to reproducible states:

```bash
git tag -a v0.1.0 -m "Audit and QA baseline; 0 confirmed AMR genes, 1 abstract-supported edge"
git push origin v0.1.0
```

Pair each tag with `results/reproduction_status.json` and its checksums.

## 8. Pre-push checklist

- [ ] `python scripts/bootstrap.py` exits 0
- [ ] `python scripts/validate_repo.py` shows no ERROR
- [ ] `python -m compileall app scripts` succeeds
- [ ] No secrets or keys staged (`git diff --cached | grep -iE 'api[_-]?key|token'`)
- [ ] `CHANGELOG.md` updated
- [ ] Large-file review done (`git count-objects -vH`)
- [ ] You have explicitly approved the push
