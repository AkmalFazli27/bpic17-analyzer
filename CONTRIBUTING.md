# Panduan Kontribusi

## Branch

- `main` selalu bisa dijalankan dan test lulus.
- Satu branch per anggota:
  - `feat/a1-core`
  - `feat/a2-ex117-abc`
  - `feat/a3-ex117-de-explorer`
  - `feat/a4-ex1115`
  - `feat/a5-gui-ex1118`

## Alur

```powershell
git checkout main
git pull
git checkout -b feat/a1-core
# kerjakan task
git add .
git commit -m "feat(core): add loader"
git push -u origin feat/a1-core
```

Buka pull request ke `main`, minimal satu reviewer, dan pastikan `pytest` lulus.

## Aturan file

- Satu file satu owner. Jangan mengedit file anggota lain tanpa koordinasi.
- Gunakan stub dengan signature kontrak yang sama.
- Jangan commit `.xes`, `.xes.gz`, `datasets/`, `exports/`, `.venv`, `__pycache__`.
- Jangan mengubah kontrak `AnalysisResult`, evidence schema, atau signature tanpa persetujuan tim.
- Test unit memakai log sintetis; test integration dataset BPIC17 memakai penanda `slow`.
- Jangan membuat test lulus dengan mock/shim sementara untuk dependency yang sudah tersedia.

## Menjalankan test

```powershell
py -3.12 -m pytest -q
py -3.12 -m pytest -q -m "not slow"
```

## Gaya commit

- `feat(scope): ...`
- `fix(scope): ...`
- `test(scope): ...`
- `docs(scope): ...`
- `chore(scope): ...`

## Review

- A1 <-> A2
- A3 <-> A4
- A5 mereview integrasi dan GUI
