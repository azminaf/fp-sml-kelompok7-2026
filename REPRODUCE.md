# Reproducing the study

1. Open `code/code.ipynb` in Google Colab (GPU runtime recommended for Chronos-2 and CatBoost).
2. In Section 0.2 set `DATA_SOURCE = "github"` and `REPO_URL` to this repository; the notebook clones it.
3. Install the pinned environment if needed: `pip install -r requirements.txt`.
4. Run all cells. Cached results in `output/data/` are reused when present; set `RERUN = True` in Section 6.1 to recompute everything.
5. Compare the MD5 checksums in `output/MANIFEST.json` with the regenerated files.

- Seed: 42
- Observation window: 2008-01-01 to 2025-12-31; test period 2023-01-01 to 2025-12-31 (opened once, Chapter VII)
- Raw data: INRAE AgroClim network, Recherche Data Gouv, doi:10.57745/BQ0BWB (Version 4), Etalab Open Licence 2.0
