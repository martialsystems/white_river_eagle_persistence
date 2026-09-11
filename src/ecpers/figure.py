# Copyright (c) 2026 Martial Systems LLC
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from ecpers.claims import require_clean
from ecpers.config import MAX_FIGURES
from ecpers.errors import FigureCapError


def _cap(n: int) -> None:
    if n > MAX_FIGURES:
        raise FigureCapError(f"this tree stops at {MAX_FIGURES} figures")


def _fmt_cfs(v: float) -> str:
    return f"{int(round(float(v))):,}"


_KEYS = [
    ("eagle_nora_fall_creek", "Eagle+Nora+FC"),
    ("eagle_nora", "Eagle+Nora"),
    ("eagle_fall_creek", "Eagle+FC"),
    ("eagle", "Eagle only"),
    ("persistence_target", "Centerton lag 1 d (bar)"),
    ("nwm_cited", "NWM cited"),
]
_COLORS = ["#1b6ca8", "#3d8fbf", "#6aa9c9", "#b36b00", "#7a7a7a", "#555555"]
_PERS_IDX = 4


def write_hydrograph(dest: Path, *, fit: dict[str, Any], title: str, subtitle: str) -> Path:
    require_clean(title, source="fig1_title")
    require_clean(subtitle, source="fig1_sub")
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    ho = fit["holdout"]
    dates = [datetime.strptime(str(x)[:10], "%Y-%m-%d") for x in ho["dates"]]
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.plot(dates, ho["centerton_cfs"], color="#222222", lw=1.4, label="Centerton 00060")
    ax.plot(dates, ho["persistence_cfs"], color="#7a7a7a", lw=1.0, ls="--", label="Centerton 00060 lag 1 d")
    ax.plot(dates, ho["eagle_cfs"], color="#b36b00", lw=1.1, label="Eagle Creek lag 1 d")
    ax.plot(
        dates,
        ho["eagle_nora_fall_creek_cfs"],
        color="#1b6ca8",
        lw=1.2,
        label="Eagle + Nora + Fall Creek",
    )
    ax.set_ylabel("USGS daily mean 00060 (cfs)")
    ax.set_title(title, fontsize=10)
    ax.legend(loc="upper left", fontsize=7, frameon=False)
    ax.xaxis.set_major_locator(mdates.AutoDateLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.text(0.5, 0.02, subtitle, ha="center", fontsize=8)
    fig.subplots_adjust(bottom=0.16, top=0.88, left=0.12, right=0.98)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(dest, dpi=130)
    plt.close(fig)
    return dest


def write_bars(dest: Path, *, fit: dict[str, Any], title: str, subtitle: str) -> Path:
    require_clean(title, source="fig2_title")
    require_clean(subtitle, source="fig2_sub")
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    skill = fit["skill"]
    labels = [k[1] for k in _KEYS]
    rmse = [float(skill[k[0]]["rmse_cfs"]) for k in _KEYS]
    mae = [skill[k[0]].get("mae_cfs") for k in _KEYS]
    has_mae = any(v is not None for v in mae)
    x = range(len(labels))
    if has_mae:
        fig, axes = plt.subplots(2, 1, figsize=(7.4, 6.2), sharex=True)
        panels = (
            (axes[0], rmse, "Holdout RMSE (cfs)", True),
            (axes[1], mae, "Holdout MAE (cfs)", False),
        )
    else:
        fig, ax = plt.subplots(figsize=(7.2, 4.0))
        panels = ((ax, rmse, "Holdout RMSE (cfs)", True),)
        subtitle = subtitle + " MAE missing in this report."
    for ax, vals, ylabel, _is_rmse in panels:
        plotted: list[float] = []
        for i, val in enumerate(vals):
            if val is None:
                continue
            kw: dict[str, Any] = {"color": _COLORS[i]}
            if i == _PERS_IDX:
                kw["edgecolor"] = "#111111"
                kw["linewidth"] = 1.4
            ax.bar(i, float(val), **kw)
            plotted.append(float(val))
        for i, val in enumerate(vals):
            if val is None:
                ax.text(i, 0.0, "n/a", ha="center", va="bottom", fontsize=7, color="#555555")
                continue
            ax.text(
                i,
                float(val),
                _fmt_cfs(float(val)),
                ha="center",
                va="bottom",
                fontsize=7,
            )
        ax.set_ylabel(ylabel)
        hi = max(plotted) if plotted else 1.0
        ax.set_ylim(0, hi * 1.18)
    axes_list = fig.axes
    axes_list[-1].set_xticks(list(x))
    axes_list[-1].set_xticklabels(labels, fontsize=8)
    axes_list[0].set_title(title, fontsize=10)
    fig.text(0.5, 0.02, subtitle, ha="center", fontsize=8)
    fig.subplots_adjust(bottom=0.16, top=0.90, left=0.12, right=0.98, hspace=0.18)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(dest, dpi=130)
    plt.close(fig)
    return dest


def write_two(log_dir: Path, *, fit: dict[str, Any]) -> list[Path]:
    log_dir.mkdir(parents=True, exist_ok=True)
    pers = fit["skill"]["persistence_target"]["rmse_cfs"]
    paths: list[Path] = []
    if fit.get("holdout"):
        paths.append(
            write_hydrograph(
                log_dir / "hydrograph.png",
                fit=fit,
                title="Centerton holdout: USGS daily mean 00060",
                subtitle="Observed Centerton, lag 1 d, Eagle Creek lag 1 d, Eagle+Nora+Fall Creek. cfs.",
            )
        )
    paths.append(
        write_bars(
            log_dir / "rmse_bars.png",
            fit=fit,
            title="Holdout RMSE and MAE vs Centerton persistence",
            subtitle=f"Persistence RMSE {pers:.0f} cfs is the bar. Cited NWM is fa2e315, not downloaded. OLS, not a pour.",
        )
    )
    _cap(len(paths))
    return paths
