# GitHub publish checklist

## Security (must pass)

- [ ] `.env` is **not** tracked (`git check-ignore -v .env`)
- [ ] `.env.example` has **placeholders only** (no real password or project host)
- [ ] No secrets in `scripts/`, `app/`, `sql/`, or `README.md`
- [ ] If `.env.example` ever had real credentials, **rotate Supabase DB password** before publishing

## Documentation

- [ ] `README.md` complete (setup, architecture, disclaimer)
- [ ] Screenshots added under `docs/screenshots/` (optional but recommended)
- [ ] `LICENSE` present (MIT)

## Works locally

- [ ] Virtualenv at project root (if you moved the folder: `rm -rf .venv && python3 -m venv .venv && pip install -r requirements.txt`)
- [ ] `.env` has a **real** Supabase URI (`python3 scripts/check_database_url.py` prints host only)
- [ ] `python3 scripts/generate_synthetic_data.py --seed 42` (deterministic; re-import CSVs after regen)
- [ ] `./run_golden_pandas.sh --check` passes
- [ ] Supabase loaded + `./run_golden.sh --apply-views` runs
- [ ] `./run_dashboard.sh` opens without errors

## Git / GitHub

- [ ] `git status` — no `.env`, no `.venv`, no `data/raw/*.csv`
- [ ] First commit created
- [ ] GitHub repo created (public or private)
- [ ] `git push -u origin main`

## After publish

- [ ] Add repo link to CV / LinkedIn
- [ ] Pin repo or add to portfolio README
