# Spatio-Temporal Daily Soil Temperature Forecasting Across French Climatic Regimes

Final project, Statistical Machine Learning, Department of Statistics, Institut Teknologi Sepuluh Nopember (ITS) Surabaya.

Group 7. Supervisor: Novri Suhermi, S.Si., M.Sc. — [LinkedIn](https://www.linkedin.com/in/novri-suhermi/)

## Authors
- **Evriza Ramadhan Maulana** — [LinkedIn](https://www.linkedin.com/in/evriza-ramadhan-maulana) · [GitHub](https://github.com/Adhonevriza)
- **Fahriezal Azmi Shidqii Abdillah** — [LinkedIn](https://www.linkedin.com/in/fahriezalazmi/) · [GitHub](https://github.com/azminaf)
- **Athallah Rafi Nurdiyanto** — [LinkedIn](https://www.linkedin.com/in/athallah-rafi-nurdiyanto/)
- **Akbar Kurnia Habibi** — [LinkedIn](https://www.linkedin.com/in/akbar-kurnia-habibi-7aa778338/)
- **Donni Sondang Siagian Pardosi** — [LinkedIn](https://www.linkedin.com/in/donnisondang/)
- **Luthfi Adiyatma** — [LinkedIn](https://www.linkedin.com/in/luthfiadiyatma/)

## What this repository contains
Code, data and outputs of a study that forecasts daily soil temperature at 10 cm and 50 cm depth, 1, 7 and 14 days ahead,
at 15 INRAE AgroClim stations in five French climate types (2008-2025). It compares persistence and climatology, a dynamic
harmonic regression (SARIMAX), local and global LightGBM, global CatBoost and zero-shot Chronos-2, with temporal and
spatial hold-out evaluation. The paper itself is not part of this repository.

## Repository layout
```
code/code.ipynb                  main notebook (Chapters 0-VIII)
code/audit_inrae_2008_2025.py    data-quality module used by the notebook
Dataset/ (or data/raw/)          the 15 original daily CSV files of the INRAE AgroClim dataset
export.json, stations_inrae_en_service.csv, variables_brutes_et_elaborees.csv, departements.geojson
                                 dataset checksums, station catalogue, variable dictionary, map layer
data/README_INRAE_dataset.md     original dataset description (INRAE)
output/figures, output/tables    figures (PNG + PDF, 300 DPI) and tables of the study
output/data/                     prediction store, tuning results and small manifests
output/models/                   checkpoints of the global LightGBM / CatBoost models (used for SHAP)
output/MANIFEST.json             study configuration and MD5 checksum of every artifact
requirements.txt, REPRODUCE.md   environment and reproduction steps
```

## How to reproduce
1. Open `code/code.ipynb` in Google Colab (GPU runtime recommended for Chronos-2 and CatBoost).
2. In Section 0.2 set `DATA_SOURCE = "github"`. The notebook clones this repository.
3. Run Chapters 0-IV. The prediction store `output/data/predictions_ch5_ch6.parquet` is included, so Chapters V-VI
   (several hours) can be skipped; run Chapters VII-VIII afterwards. To recompute everything, run all chapters and set
   `RERUN = True` in Section 6.1.
4. The last cell checks that all artifacts exist and that checksums match.

Random seed: 42. The test period (2023-2025) is opened once, in Chapter VII.

## Data
INRAE AgroClim network, Recherche Data Gouv, [doi:10.57745/BQ0BWB](https://doi.org/10.57745/BQ0BWB) (Version 4), Etalab Open Licence 2.0. Please cite the dataset when reusing the data.
Please cite the dataset when reusing the data.

## Use of generative AI
ChatGPT supported brainstorming and organization of research content. Claude supported drafting and refining the
manuscript, translation from Indonesian to English, and code revision. All AI-assisted content was reviewed, edited and
verified by the authors, who take full responsibility for it.
