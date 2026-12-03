# pyright: reportUnknownMemberType=false
from pathlib import Path
from typing import TYPE_CHECKING, Literal

import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns

if TYPE_CHECKING:
    import os

    import numpy.typing as npt
    import polars as pl
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

__all__ = [
    "save_figure",
    "create_correlation_bar_chart",
    "create_gam_fit",
    "create_interaction_bar_chart",
]


def save_figure(figure: Figure, output_path: str | os.PathLike[str]) -> None:
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, dpi=300, bbox_inches="tight")


def create_correlation_bar_chart(
    correlations: dict[str, float],
    title: str,
    negligible_threshold: float = 0.10,
) -> tuple[Figure, Axes]:
    sns.set_theme(style="whitegrid", context="talk")

    sorted_items = sorted(
        correlations.items(),
        key=lambda item: item[1],
        reverse=True,
    )
    features = [key for key, _ in sorted_items]
    values: npt.NDArray[np.float64] = np.array(
        [value for _, value in sorted_items],
        dtype=np.float64,
    )

    max_abs = max(
        float(np.max(np.abs(values)))  # pyright: ignore[reportAny]
        if len(values)
        else 0.0,
        0.25,
    )
    norm_values = np.clip(values / max_abs, -1.0, 1.0)
    color_map = sns.diverging_palette(230, 15, s=80, l=50, as_cmap=True)
    bar_colors: list[tuple[np.float64, np.float64, np.float64, np.float64]] = [
        color_map((value + 1.0) / 2.0)  # pyright: ignore[reportAny]
        for value in norm_values  # pyright: ignore[reportAny]
    ]

    fig, ax = plt.subplots(figsize=(10, 6))
    _ = sns.barplot(
        x=values,
        y=features,
        hue=features,
        palette=bar_colors,
        legend=False,
        edgecolor="0.25",
        linewidth=0.6,
        ax=ax,
    )

    if negligible_threshold > 0:
        _ = ax.axvspan(
            -negligible_threshold,
            negligible_threshold,
            color="grey",
            alpha=0.08,
            label=f"|ρ| < {negligible_threshold:.2f} (small/negligible guide)",
        )

    _ = ax.axvline(0, color="0.3", linewidth=1.0, linestyle="--")

    limit = min(
        1.0,
        np.ceil((max_abs + 0.08) * 10) / 10,  # pyright: ignore[reportAny]
    )
    _ = ax.set_xlim(-limit, limit)
    _ = ax.set_xlabel("Spearman Rank Correlation (ρ)", fontsize=12)
    _ = ax.set_ylabel("")
    _ = ax.set_title(title, fontsize=14, fontweight="bold", pad=12)

    offset = limit * 0.02
    for index, value in enumerate(values):  # pyright: ignore[reportAny]
        value: np.float64
        is_positive = value >= 0
        x_positive = value + offset if is_positive else value - offset
        _ = ax.text(
            x_positive,
            index,
            f"{value:+.3f}",
            va="center",
            ha="left" if is_positive else "right",
            fontsize=10,
            fontweight="medium",
            color="0.15",
        )

    if negligible_threshold > 0:
        _ = ax.legend(loc="lower right", frameon=True, fontsize=9)

    sns.despine(ax=ax, left=True, bottom=False)
    fig.tight_layout()
    return fig, ax


def create_gam_fit(
    x: npt.NDArray[np.float64],
    y: npt.NDArray[np.float64],
    x_grid: npt.NDArray[np.float64],
    prediction: npt.NDArray[np.float64],
    confidence_intervals: npt.NDArray[np.float64],
    title: str,
) -> tuple[Figure, Axes]:
    fig, ax = plt.subplots(figsize=(10, 6))
    _ = ax.scatter(x, y, alpha=0.05, color="black", label="Tracks")
    _ = ax.plot(
        x_grid,
        prediction,
        color="red",
        linewidth=3,
        label="GAM Fit (Smooth Spline)",
    )
    _ = ax.fill_between(
        x_grid,
        confidence_intervals[:, 0],
        confidence_intervals[:, 1],
        color="red",
        alpha=0.2,
        label="95% Confidence Interval",
    )

    _ = ax.set_title(title, fontsize=14, fontweight="bold")
    _ = ax.set_xlabel("Duration (Minutes)", fontsize=12)
    _ = ax.set_ylabel("Popularity (0-100)", fontsize=12)
    _ = ax.legend(loc="upper right")
    ax.grid(True, linestyle="--", alpha=0.5)
    fig.tight_layout()
    return fig, ax


def create_interaction_bar_chart(
    interaction_df: pl.DataFrame,
    title: str,
    top_n: int = 20,
    method: Literal["spearman", "pearson"] = "spearman",
    method_label: str | None = None,
    negligible_threshold: float = 0.10,
    format_labels: bool = True,
) -> tuple[Figure, Axes]:
    sns.set_theme(style="whitegrid", context="talk")

    df_top = interaction_df.head(top_n)
    raw_names: list[str] = df_top.get_column("interaction").to_list()
    correlations_list: list[float] = df_top.get_column("correlation").to_list()

    ordered = list(reversed(list(zip(raw_names, correlations_list))))
    labels = [
        _format_interaction_label(name) if format_labels else name
        for name, _ in ordered
    ]
    values = np.array(
        [correlation for _, correlation in ordered],
        dtype=np.float64,
    )

    max_abs = max(
        float(np.max(np.abs(values)))  # pyright: ignore[reportAny]
        if len(values) > 0
        else 0.0,
        0.25,
    )
    norm_values = np.clip(values / max_abs, -1.0, 1.0)
    color_map = sns.diverging_palette(230, 15, s=80, l=50, as_cmap=True)
    bar_colors: list[tuple[np.float64, np.float64, np.float64, np.float64]] = [
        color_map((value + 1.0) / 2.0)  # pyright: ignore[reportAny]
        for value in norm_values  # pyright: ignore[reportAny]
    ]

    fig_height = max(6.0, min(14.0, 0.42 * len(labels) + 2.0))
    fig, ax = plt.subplots(figsize=(11, fig_height))

    _ = sns.barplot(
        x=values,
        y=labels,
        hue=labels,
        palette=bar_colors,
        legend=False,
        edgecolor="0.25",
        linewidth=0.6,
        ax=ax,
    )

    if negligible_threshold > 0:
        _ = ax.axvspan(
            -negligible_threshold,
            negligible_threshold,
            color="grey",
            alpha=0.08,
            label=f"|r| < {negligible_threshold:.2f} (small/negligible guide)",
        )

    _ = ax.axvline(0, color="0.3", linewidth=1.0, linestyle="--")

    limit = min(
        1.0,
        float(
            np.ceil((max_abs + 0.08) * 10) / 10  # pyright: ignore[reportAny]
        ),
    )
    _ = ax.set_xlim(-limit, limit)
    resolved_label = _resolve_method_label(method, method_label)
    _ = ax.set_xlabel(f"{resolved_label} Correlation Coefficient", fontsize=12)
    _ = ax.set_ylabel("")
    _ = ax.set_title(title, fontsize=14, fontweight="bold", pad=12)

    offset = limit * 0.018
    for index, value in enumerate(values):
        value: np.float64
        is_positive = value >= 0
        x_positive = value + offset if is_positive else value - offset
        _ = ax.text(
            x_positive,
            index,
            f"{value:+.3f}",
            va="center",
            ha="left" if is_positive else "right",
            fontsize=9.5,
            fontweight="medium",
            color="0.15",
        )

    if negligible_threshold > 0:
        _ = ax.legend(loc="lower right", frameon=True, fontsize=9)

    sns.despine(ax=ax, left=True, bottom=False)
    fig.tight_layout()
    return fig, ax


def _format_interaction_label(raw_name: str) -> str:
    if "_x_" in raw_name:
        left, right = raw_name.split("_x_", maxsplit=1)
        return f"{left} × {right}"
    if "_div_" in raw_name:
        left, right = raw_name.split("_div_", maxsplit=1)
        return f"{left} / {right}"
    return raw_name


def _resolve_method_label(
    method: Literal["spearman", "pearson"],
    method_label: str | None,
) -> str:
    if method_label is not None:
        return method_label
    if method == "spearman":
        return "Spearman Rank"
    return "Pearson Linear"
