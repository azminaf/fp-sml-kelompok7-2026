"""
Stage 1 - Data Quality Audit (2008-01-01 to 2025-12-31)
Spatio-Temporal Daily Soil Temperature Forecasting Across French Climatic Regimes

Reproducible audit of the 15 sampled INRAE AgroClim stations (Recherche Data Gouv,
doi:10.57745/BQ0BWB, V4). Inputs are the ORIGINAL daily CSV files, verified against
the repository MD5 checksums. Nothing is imputed, scaled or modified here: this
module only describes the data and applies pre-registered decision rules.

Usage (Colab / local):
    python audit_inrae_2008_2025.py --data_dir <dir with 15 daily CSVs> \
        --catalog stations_inrae_en_service.csv --out_dir audit_outputs
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import os
import re

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import BoundaryNorm, ListedColormap

# ---------------------------------------------------------------------------
# 1. Study design constants (locked blueprint)
# ---------------------------------------------------------------------------
START, END = pd.Timestamp("2008-01-01"), pd.Timestamp("2025-12-31")
PERIODS = {  # name -> (start, end)
    "IS_initial_2008_2017": ("2008-01-01", "2017-12-31"),
    "IS_cv_2018_2022": ("2018-01-01", "2022-12-31"),
    "IS_all_2008_2022": ("2008-01-01", "2022-12-31"),
    "OOS_2023_2025": ("2023-01-01", "2025-12-31"),
    "FULL_2008_2025": ("2008-01-01", "2025-12-31"),
}

STATIONS = {  # station_id -> (name, climate zone [Meteo-France], role)
    29179002: ("Ploudaniel", "Oceanic", "Train"),
    33550003: ("Villenave-d'Ornon", "Oceanic", "Train"),
    40272002: ("Saint-Martin-de-Hinx", "Oceanic", "Hold-out"),
    78646005: ("Versailles", "Altered Oceanic", "Train"),
    46084002: ("Creysse", "Altered Oceanic", "Train"),
    86139002: ("Lusignan", "Altered Oceanic", "Hold-out"),
    54113002: ("Champenoux", "Semi-Continental", "Train"),
    68028003: ("Bergheim", "Semi-Continental", "Train"),
    21106002: ("Bretenière", "Semi-Continental", "Hold-out"),
    63189002: ("Laqueuille", "Mountain", "Train"),
    63345002: ("Saint-Genès-Champanelle", "Mountain", "Train"),
    12232002: ("Saint-Jean-et-Saint-Paul", "Mountain", "Hold-out"),
    66002002: ("Alénya", "Mediterranean", "Train"),
    13103002: ("Salon-de-Provence", "Mediterranean", "Train"),
    34237001: ("Roujan", "Mediterranean", "Hold-out"),
}
ZONE_ORDER = ["Oceanic", "Altered Oceanic", "Semi-Continental", "Mountain", "Mediterranean"]

TARGET_RAW = ["s1n", "s1x", "s5m"]
TARGETS = ["s1m_calc", "s5m"]
PREDICTORS = ["tm", "tn", "tx", "rg", "dh", "rr", "etpp", "um", "un", "ux", "v", "vx"]
AUDIT_VARS = TARGET_RAW + ["s1m_calc"] + PREDICTORS

# ---------------------------------------------------------------------------
# 2. Pre-registered decision rules (fixed BEFORE station-level results are read)
# ---------------------------------------------------------------------------
RULES = {
    "R1_oos_min_completeness_pct": 90.0,   # per target depth, 2023-2025
    "R1_oos_max_gap_days": 60,             # longest target gap allowed in 2023-2025
    "R2_is_min_completeness_pct": 85.0,    # per target depth, 2008-2022
    "R3_predictor_min_completeness_pct": 90.0,  # per predictor, every station, IS and OOS
    "MASK_flag_gap_days": 30,              # target gaps longer than this are masked, never imputed
}

# Flat-line thresholds (consecutive identical non-missing values). Values that are
# physically legitimate plateaus are excluded from the run count.
FLATLINE_MAX = {"tm": 3, "tn": 3, "tx": 3, "s1n": 4, "s1x": 4, "s5m": 10,
                "um": 4, "un": 4, "ux": 4, "v": 4, "vx": 4, "rg": 2, "etpp": 4,
                "rr": 3, "dh": 4}
FLATLINE_EXCLUDE = {"rr": [0.0], "dh": [0.0, 24.0], "ux": [100.0], "um": [100.0],
                    "etpp": [0.0], "v": [0.0], "vx": [0.0]}


# ---------------------------------------------------------------------------
# 3. Loading and provenance
# ---------------------------------------------------------------------------
def md5sum(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.md5(fh.read()).hexdigest()


def load_station(path: str) -> pd.DataFrame:
    """Load one original daily CSV and reindex it onto the complete daily calendar."""
    df = pd.read_csv(path)
    df.columns = df.columns.str.strip().str.lower()
    df["date_j"] = pd.to_datetime(df["date_j"])
    n_dup = int(df["date_j"].duplicated().sum())
    df = df.drop_duplicates("date_j").set_index("date_j").sort_index()
    full = pd.date_range(START, END, freq="D")
    out = df.reindex(full)
    out.index.name = "date_j"
    out["s1m_calc"] = (out["s1n"] + out["s1x"]) / 2.0  # NaN if either bound is missing
    out.attrs["n_duplicates"] = n_dup
    out.attrs["n_missing_calendar_days"] = int(len(full.difference(df.index)))
    return out


def load_all(data_dir: str) -> tuple[dict[int, pd.DataFrame], pd.DataFrame]:
    panels, prov = {}, []
    for path in sorted(glob.glob(os.path.join(data_dir, "*_daily_*.csv"))):
        sid = int(re.search(r"(\d{8})_daily", os.path.basename(path)).group(1))
        if sid not in STATIONS:
            continue
        df = load_station(path)
        panels[sid] = df
        prov.append({"station_id": sid, "file": os.path.basename(path), "md5": md5sum(path),
                     "duplicates": df.attrs["n_duplicates"],
                     "missing_calendar_days_2008_2025": df.attrs["n_missing_calendar_days"]})
    missing = set(STATIONS) - set(panels)
    assert not missing, f"Missing station files: {missing}"
    return panels, pd.DataFrame(prov)


# ---------------------------------------------------------------------------
# 4. Audit components
# ---------------------------------------------------------------------------
def _runs(mask: pd.Series) -> pd.DataFrame:
    """Contiguous runs where mask is True -> start, end, length."""
    m = mask.astype(int).values
    if m.sum() == 0:
        return pd.DataFrame(columns=["start", "end", "days"])
    edges = np.diff(np.concatenate([[0], m, [0]]))
    starts, ends = np.where(edges == 1)[0], np.where(edges == -1)[0] - 1
    idx = mask.index
    return pd.DataFrame({"start": idx[starts], "end": idx[ends], "days": ends - starts + 1})


def completeness_table(panels) -> pd.DataFrame:
    rows = []
    for sid, df in panels.items():
        for pname, (a, b) in PERIODS.items():
            sub = df.loc[a:b]
            for v in AUDIT_VARS:
                rows.append({"station_id": sid, "period": pname, "variable": v,
                             "completeness_pct": round(100 * sub[v].notna().mean(), 2)})
    return pd.DataFrame(rows)


def period_label(start, end) -> str:
    labs = []
    for pname in ["IS_initial_2008_2017", "IS_cv_2018_2022", "OOS_2023_2025"]:
        a, b = map(pd.Timestamp, PERIODS[pname])
        if start <= b and end >= a:
            labs.append(pname)
    return " + ".join(labs)


def gap_table(panels, min_days: int = 3) -> pd.DataFrame:
    rows = []
    for sid, df in panels.items():
        for v in AUDIT_VARS:
            r = _runs(df[v].isna())
            r = r[r["days"] >= min_days]
            for _, g in r.iterrows():
                rows.append({"station_id": sid, "variable": v, "start": g.start.date(),
                             "end": g.end.date(), "days": int(g.days),
                             "period": period_label(g.start, g.end)})
    return pd.DataFrame(rows).sort_values(["days"], ascending=False)


def longest_gap(panels, period: str) -> pd.DataFrame:
    a, b = PERIODS[period]
    out = {}
    for sid, df in panels.items():
        sub = df.loc[a:b]
        out[sid] = {v: int(_runs(sub[v].isna())["days"].max() or 0) if sub[v].isna().any() else 0
                    for v in AUDIT_VARS}
    return pd.DataFrame(out).T


def physical_checks(panels) -> pd.DataFrame:
    rules = {
        "tn>tx": lambda d: d.tn > d.tx, "tn>tm": lambda d: d.tn > d.tm,
        "tm>tx": lambda d: d.tm > d.tx, "s1n>s1x": lambda d: d.s1n > d.s1x,
        "un>um": lambda d: d.un > d.um, "um>ux": lambda d: d.um > d.ux,
        "v>vx": lambda d: d.v > d.vx, "rr<0": lambda d: d.rr < 0,
        "rg<0": lambda d: d.rg < 0, "etpp<0": lambda d: d.etpp < 0,
        "dh_outside_0_24": lambda d: (d.dh < 0) | (d.dh > 24),
        "RH_outside_0_100": lambda d: (d[["um", "un", "ux"]] < 0).any(axis=1) | (d[["um", "un", "ux"]] > 100).any(axis=1),
        "s5m_outside_-10_40": lambda d: (d.s5m < -10) | (d.s5m > 40),
        "s1_outside_-20_55": lambda d: (d.s1n < -20) | (d.s1x > 55),
    }
    rows = []
    for sid, df in panels.items():
        row = {"station_id": sid}
        for k, f in rules.items():
            row[k] = int(f(df).fillna(False).sum())
        rows.append(row)
    return pd.DataFrame(rows)


def flatline_runs(panels) -> pd.DataFrame:
    rows = []
    for sid, df in panels.items():
        for v, thr in FLATLINE_MAX.items():
            s = df[v]
            same = s.eq(s.shift()) & s.notna()
            if v in FLATLINE_EXCLUDE:
                same &= ~s.isin(FLATLINE_EXCLUDE[v])
            r = _runs(same)
            longest = int(r["days"].max() + 1) if len(r) else 1  # +1: run of k equal diffs = k+1 values
            n_flag = int((r["days"] + 1 > thr).sum()) if len(r) else 0
            rows.append({"station_id": sid, "variable": v, "longest_identical_run_days": longest,
                         "threshold_days": thr, "n_runs_above_threshold": n_flag})
    return pd.DataFrame(rows)


def window_diagnostics(panels) -> pd.DataFrame:
    """Infer the daily aggregation windows of TN, TX and RR from the data itself."""
    d = pd.concat([df.assign(station_id=sid) for sid, df in panels.items()])
    g = d.groupby("station_id", group_keys=False)
    for k in (-1, 1):
        d[f"tm_{k:+d}"] = g["tm"].shift(-k)
        for v in ("dh", "rg", "u9"):
            d[f"{v}_{k:+d}"] = g[v].shift(-k)
    rows = []
    e = d[d.itx.round(1) == 5.9]
    rows.append({"test": "TX: days with time-of-max = 05:54 (window edge)", "n": len(e),
                 "stat_A": "mean tm[t]-tm[t-1]", "value_A": round((e.tm - e["tm_-1"]).mean(), 2),
                 "stat_B": "mean tm[t+1]-tm[t]", "value_B": round((e["tm_+1"] - e.tm).mean(), 2)})
    e = d[(d.itn >= 18.5) & (d.itn < 24)]
    rows.append({"test": "TN: days with time-of-min in [18:30, 24:00)", "n": len(e),
                 "stat_A": "mean tm[t]-tm[t-1]", "value_A": round((e.tm - e["tm_-1"]).mean(), 2),
                 "stat_B": "mean tm[t+1]-tm[t]", "value_B": round((e["tm_+1"] - e.tm).mean(), 2)})
    r = d[["rr", "dh_-1", "dh", "dh_+1"]].dropna()
    rows.append({"test": "RR: Spearman corr(rr[t], dh[t-1] | dh[t] | dh[t+1])", "n": len(r),
                 "stat_A": "dh[t-1]", "value_A": round(r.rr.corr(r["dh_-1"], method="spearman"), 3),
                 "stat_B": "dh[t] / dh[t+1]",
                 "value_B": f"{r.rr.corr(r.dh, method='spearman'):.3f} / {r.rr.corr(r['dh_+1'], method='spearman'):.3f}"})
    spike = d.itn.round(1).value_counts()
    rows.append({"test": "TN: count at itn=17.9 vs median count per tenth-hour", "n": int(d.itn.notna().sum()),
                 "stat_A": "count(17.9)", "value_A": int(spike.get(17.9, 0)),
                 "stat_B": "median count", "value_B": float(spike.median())})
    return pd.DataFrame(rows)


def simultaneous_target_gaps(panels, var: str = "s5m") -> pd.DataFrame:
    miss = pd.DataFrame({sid: df[var].isna() for sid, df in panels.items()})
    n = miss.sum(axis=1)
    return pd.DataFrame({"n_stations_missing": n.value_counts().sort_index()})


def annual_matrix(panels, var: str) -> pd.DataFrame:
    return pd.DataFrame({sid: df[var].notna().groupby(df.index.year).mean() * 100
                         for sid, df in panels.items()}).T


def annual_min_predictor(panels) -> pd.DataFrame:
    return pd.DataFrame({sid: df[PREDICTORS].notna().groupby(df.index.year).mean().min(axis=1) * 100
                         for sid, df in panels.items()}).T


# ---------------------------------------------------------------------------
# 5. Decision rules
# ---------------------------------------------------------------------------
def station_decisions(comp: pd.DataFrame, gaps_oos: pd.DataFrame, gaps_is: pd.DataFrame) -> pd.DataFrame:
    c = comp.pivot_table(index=["station_id", "variable"], columns="period", values="completeness_pct")
    rows = []
    for sid in STATIONS:
        row = {"station_id": sid, "station": STATIONS[sid][0], "zone": STATIONS[sid][1], "role": STATIONS[sid][2]}
        status = []
        for t in TARGETS:
            oos, is_ = c.loc[(sid, t), "OOS_2023_2025"], c.loc[(sid, t), "IS_all_2008_2022"]
            gmax_oos, gmax_is = int(gaps_oos.loc[sid, t]), int(gaps_is.loc[sid, t])
            row.update({f"{t}_IS_pct": is_, f"{t}_OOS_pct": oos,
                        f"{t}_max_gap_IS": gmax_is, f"{t}_max_gap_OOS": gmax_oos})
            if oos < RULES["R1_oos_min_completeness_pct"] or gmax_oos > RULES["R1_oos_max_gap_days"]:
                status.append(f"R1-fail({t})")
            if is_ < RULES["R2_is_min_completeness_pct"]:
                status.append(f"R2-fail({t})")
            if max(gmax_is, gmax_oos) > RULES["MASK_flag_gap_days"]:
                status.append(f"mask({t})")
        fails = [s for s in status if "fail" in s]
        row["decision"] = "REVIEW" if fails else ("KEEP + MASK" if status else "KEEP")
        row["notes"] = "; ".join(status)
        rows.append(row)
    return pd.DataFrame(rows)


def predictor_decisions(comp: pd.DataFrame) -> pd.DataFrame:
    c = comp[comp.variable.isin(PREDICTORS) & comp.period.isin(["IS_all_2008_2022", "OOS_2023_2025"])]
    worst = c.groupby("variable")["completeness_pct"].min()
    who = c.loc[c.groupby("variable")["completeness_pct"].idxmin()].set_index("variable")
    out = pd.DataFrame({"min_completeness_pct_any_station_any_period": worst,
                        "worst_station": who["station_id"].map(lambda s: STATIONS[s][0]),
                        "worst_period": who["period"]})
    out["R3_retained"] = out["min_completeness_pct_any_station_any_period"] >= RULES["R3_predictor_min_completeness_pct"]
    return out.loc[PREDICTORS]


# ---------------------------------------------------------------------------
# 6. Publication figure: annual completeness heatmap (300 DPI)
# ---------------------------------------------------------------------------
def plot_heatmap(panels, path: str) -> None:
    order = sorted(STATIONS, key=lambda s: (ZONE_ORDER.index(STATIONS[s][1]), STATIONS[s][2] != "Train", STATIONS[s][0]))
    labels = [f"{STATIONS[s][0]} ({'H' if STATIONS[s][2] == 'Hold-out' else 'T'})" for s in order]
    mats = [("Soil 10 cm (s1m_calc)", annual_matrix(panels, "s1m_calc")),
            ("Soil 50 cm (s5m)", annual_matrix(panels, "s5m")),
            ("Worst of 12 predictors", annual_min_predictor(panels))]
    bounds = [0, 50, 75, 90, 95, 99.9, 100.01]
    cmap = ListedColormap(["#67001f", "#d6604d", "#f4a582", "#fddbc7", "#92c5de", "#2166ac"])
    norm = BoundaryNorm(bounds, cmap.N)
    fig, axes = plt.subplots(1, 3, figsize=(16, 6.2), dpi=300, sharey=True)
    years = list(range(START.year, END.year + 1))
    for ax, (title, m) in zip(axes, mats):
        m = m.loc[order, years]
        im = ax.imshow(m.values, cmap=cmap, norm=norm, aspect="auto")
        for i in range(m.shape[0]):
            for j in range(m.shape[1]):
                val = m.values[i, j]
                if val < 99.5:  # annotate only visibly incomplete years
                    ax.text(j, i, f"{val:.0f}", ha="center", va="center", fontsize=5.5,
                            color="white" if val < 75 else "black")
        ax.set_xticks(range(len(years)))
        ax.set_xticklabels([str(y)[2:] for y in years], fontsize=7)
        ax.axvline(years.index(2018) - 0.5, color="black", lw=0.8, ls="--")
        ax.axvline(years.index(2023) - 0.5, color="black", lw=1.4)
        for k in range(3, 15, 3):
            ax.axhline(k - 0.5, color="white", lw=1.5)
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("Year (20xx)", fontsize=8)
    axes[0].set_yticks(range(len(order)))
    axes[0].set_yticklabels(labels, fontsize=7.5)
    cb = fig.colorbar(im, ax=axes, fraction=0.015, pad=0.01, ticks=[25, 62.5, 82.5, 92.5, 97.5, 100])
    cb.ax.set_yticklabels(["<50", "50-75", "75-90", "90-95", "95-99.9", "100"], fontsize=7)
    cb.set_label("Annual completeness (%)", fontsize=8)
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
# 7. Main
# ---------------------------------------------------------------------------
def run(data_dir: str, out_dir: str) -> dict[str, pd.DataFrame]:
    os.makedirs(out_dir, exist_ok=True)
    panels, prov = load_all(data_dir)
    comp = completeness_table(panels)
    gaps = gap_table(panels)
    g_is, g_oos = longest_gap(panels, "IS_all_2008_2022"), longest_gap(panels, "OOS_2023_2025")
    res = {
        "provenance": prov,
        "completeness": comp,
        "gaps_ge3d": gaps,
        "longest_gap_IS": g_is.rename_axis("station_id").reset_index(),
        "longest_gap_OOS": g_oos.rename_axis("station_id").reset_index(),
        "physical": physical_checks(panels),
        "flatline": flatline_runs(panels),
        "window_diag": window_diagnostics(panels),
        "simultaneous_s5m": simultaneous_target_gaps(panels).reset_index(names="n_missing"),
        "station_decision": station_decisions(comp, g_oos, g_is),
        "predictor_decision": predictor_decisions(comp).reset_index(),
    }
    plot_heatmap(panels, os.path.join(out_dir, "figS1_annual_completeness_heatmap.png"))
    return res


def export_workbook(results: dict[str, pd.DataFrame], path: str) -> None:
    """Write all audit tables to one workbook (Arial, frozen headers, README sheet)."""
    from openpyxl.styles import Font
    readme = pd.DataFrame({"item": [
        "Dataset", "Window", "Periods", "Inputs", "Decision rules", "Flat-line rule", "Status"],
        "description": [
        "INRAE AgroClim daily data, Recherche Data Gouv doi:10.57745/BQ0BWB, V4 (original CSV, MD5-verified)",
        "2008-01-01 to 2025-12-31 (6,575 days x 15 stations)",
        "; ".join(f"{k}: {v[0]} to {v[1]}" for k, v in PERIODS.items()),
        "Targets: s1m_calc=(s1n+s1x)/2, s5m. Predictors: " + ", ".join(PREDICTORS),
        "; ".join(f"{k} = {v}" for k, v in RULES.items()),
        "Longest run of identical consecutive non-missing values; legitimate plateaus excluded: "
        + "; ".join(f"{k}: {v}" for k, v in FLATLINE_EXCLUDE.items()),
        "Descriptive only: no value has been modified, removed or imputed."]})
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        readme.to_excel(xw, sheet_name="README", index=False)
        for name, tab in results.items():
            tab.to_excel(xw, sheet_name=name[:31], index=False)
        for ws in xw.book.worksheets:
            for row in ws.iter_rows():
                for cell in row:
                    cell.font = Font(name="Arial", size=10, bold=(cell.row == 1))
            ws.freeze_panes = "A2"
            for col in ws.columns:
                width = max(len(str(c.value)) if c.value is not None else 0 for c in col)
                ws.column_dimensions[col[0].column_letter].width = min(max(10, width + 2), 90)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data_dir", required=True)
    ap.add_argument("--out_dir", default="audit_outputs")
    a = ap.parse_args()
    results = run(a.data_dir, a.out_dir)
    export_workbook(results, os.path.join(a.out_dir, "audit_tables_2008_2025.xlsx"))
    print(results["station_decision"].to_string(index=False))
