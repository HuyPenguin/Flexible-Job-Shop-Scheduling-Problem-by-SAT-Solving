"""Generate the five solver-comparison figures from the results CSV files."""

import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle


SOLVERS = [
    ("sat", "SAT", "#78b7b9"),
    ("cp", "CP", "#a4b3bd"),
    ("cp_sat", "CP-SAT", "#8099c3"),
    ("mip", "CPLEX MIP", "#d19a9e"),
    ("gurobi", "Gurobi", "#c5ba8e"),
]
SUCCESS_COLOR = "#9eadb9"
BEST_COLOR = "#087e83"
BETTER_COLOR = "#087e83"
EQUAL_COLOR = "#aab8c2"
WORSE_COLOR = "#b85b61"
HEATMAP_COLORS = {
    "best": "#c1ddd8",
    "near": "#ece3bd",
    "worse": "#ddb1b0",
    "missing": "#eceff1",
}
RUNTIME_TICKS = [0.01, 0.1, 1, 10, 100]
RUNTIME_TICK_LABELS = ["0,01", "0,1", "1", "10", "100"]


def load_results(results_dir):
    results = defaultdict(dict)
    instance_names = set()

    for solver, _, _ in SOLVERS:
        solver_dir = results_dir / solver
        files = sorted(solver_dir.glob("*.csv"))
        if not files:
            raise FileNotFoundError(f"No result CSV files found in {solver_dir}")

        for path in files:
            with path.open(newline="", encoding="utf-8-sig") as csv_file:
                reader = csv.DictReader(csv_file)
                required = {
                    "solver",
                    "dataset",
                    "instance",
                    "best_makespan",
                    "total_time_s",
                }
                if not reader.fieldnames or not required.issubset(reader.fieldnames):
                    raise ValueError(f"{path} must contain columns: {', '.join(sorted(required))}")

                for row in reader:
                    if row["solver"] != solver:
                        raise ValueError(
                            f"Solver mismatch in {path}: expected {solver}, got {row['solver']}"
                        )
                    instance = (row["dataset"], row["instance"])
                    if solver in results[instance]:
                        raise ValueError(f"Duplicate result for {solver} on {instance}")

                    makespan_text = row["best_makespan"].strip()
                    makespan = (
                        None
                        if makespan_text.lower() in {"", "null", "none"}
                        else int(makespan_text)
                    )
                    runtime = float(row["total_time_s"])
                    if not math.isfinite(runtime) or runtime <= 0:
                        raise ValueError(f"Invalid total_time_s in {path}: {row['total_time_s']}")

                    results[instance][solver] = {
                        "makespan": makespan,
                        "runtime": runtime,
                    }
                    instance_names.add(instance)

    if not results:
        raise ValueError(f"No results found in {results_dir}")
    return results, sorted(instance_names)


def successful_records(results, solver):
    return [
        (instance, result)
        for instance, solver_results in results.items()
        if (result := solver_results.get(solver)) is not None
        and result["makespan"] is not None
    ]


def best_makespan_by_instance(results):
    best = {}
    for instance, solver_results in results.items():
        makespans = [
            result["makespan"]
            for result in solver_results.values()
            if result["makespan"] is not None
        ]
        if makespans:
            best[instance] = min(makespans)
    return best


def set_runtime_axis(ax):
    ax.set_xscale("log")
    ax.set_xticks(RUNTIME_TICKS, RUNTIME_TICK_LABELS)
    ax.grid(axis="x", color="#d9dfe2", linewidth=0.8)
    ax.set_axisbelow(True)


def save_figure(fig, output_dir, filename):
    for suffix in ("png", "pdf"):
        fig.savefig(
            output_dir / f"{filename}.{suffix}",
            dpi=300,
            bbox_inches="tight",
            facecolor="white",
        )
    plt.close(fig)


def plot_runtime_boxplot(results, output_dir):
    fig, ax = plt.subplots(figsize=(10.8, 5.2))
    for y, (solver, label, color) in zip(range(5, 0, -1), SOLVERS):
        runtimes = [
            result["runtime"] for _, result in successful_records(results, solver)
        ]
        box = ax.boxplot(
            runtimes,
            positions=[y],
            orientation="horizontal",
            widths=0.55,
            patch_artist=True,
            flierprops={
                "marker": "o",
                "markersize": 3.5,
                "markerfacecolor": "#89949b",
                "markeredgecolor": "#89949b",
                "alpha": 0.9,
            },
            medianprops={"color": "#263238", "linewidth": 1.8},
            whiskerprops={"color": "#89949b", "linewidth": 1.5},
            capprops={"color": "#89949b", "linewidth": 1.5},
        )
        box["boxes"][0].set_facecolor(color)

    ax.set_yticks(range(5, 0, -1), [label for _, label, _ in SOLVERS])
    set_runtime_axis(ax)
    ax.set_xlabel("Tổng thời gian thực thi (giây)")
    ax.set_xlim(0.004, 500)
    ax.tick_params(axis="both", labelsize=11, colors="#4b5053")
    ax.tick_params(axis="y", length=0)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color("#656b6e")
    fig.tight_layout()
    save_figure(fig, output_dir, "hinh_bo_sung_thoi_gian_cung_makespan")


def plot_summary(results, instances, output_dir):
    best = best_makespan_by_instance(results)
    solved_counts = []
    best_counts = []
    for solver, _, _ in SOLVERS:
        solved = successful_records(results, solver)
        solved_counts.append(len(solved))
        best_counts.append(
            sum(result["makespan"] == best[instance] for instance, result in solved)
        )

    fig, ax = plt.subplots(figsize=(11.5, 5.2))
    positions = list(range(len(SOLVERS)))
    width = 0.32
    first = ax.bar(
        [position - width / 2 for position in positions],
        solved_counts,
        width,
        color=SUCCESS_COLOR,
        label="Có nghiệm",
    )
    second = ax.bar(
        [position + width / 2 for position in positions],
        best_counts,
        width,
        color=BEST_COLOR,
        label="Đạt best",
    )
    ax.axhline(len(instances), color="#7f8c93", linestyle="--", linewidth=1.2)
    ax.bar_label(first, padding=5, fontsize=11, color="#30363a")
    ax.bar_label(second, padding=5, fontsize=11, color="#30363a")
    ax.set_xticks(positions, [label for _, label, _ in SOLVERS])
    ax.set_ylabel("Số instance")
    ax.set_ylim(0, max(len(instances) + 2, max(solved_counts) + 4))
    ax.grid(axis="y", color="#d9dfe2", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2, frameon=False)
    ax.tick_params(axis="both", labelsize=11, colors="#4b5053")
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color("#656b6e")
    fig.tight_layout()
    save_figure(fig, output_dir, "hinh2_tong_hop")


def plot_sat_comparison(results, output_dir):
    comparisons = []
    sat_solver = "sat"
    for solver, label, _ in SOLVERS[1:]:
        better = equal = worse = 0
        for solver_results in results.values():
            sat = solver_results.get(sat_solver)
            other = solver_results.get(solver)
            if (
                sat is None
                or other is None
                or sat["makespan"] is None
                or other["makespan"] is None
            ):
                continue
            if sat["makespan"] < other["makespan"]:
                better += 1
            elif sat["makespan"] == other["makespan"]:
                equal += 1
            else:
                worse += 1
        total = better + equal + worse
        comparisons.append((label, better, equal, worse, total))

    fig, ax = plt.subplots(figsize=(10, 4.7))
    y_positions = list(range(len(comparisons) - 1, -1, -1))
    for y, (_, better, equal, worse, total) in zip(y_positions, comparisons):
        if not total:
            continue
        left = 0
        for count, color in (
            (better, BETTER_COLOR),
            (equal, EQUAL_COLOR),
            (worse, WORSE_COLOR),
        ):
            width = count / total * 100
            ax.barh(y, width, left=left, height=0.62, color=color)
            if count:
                text_color = "white" if color in (BETTER_COLOR, WORSE_COLOR) else "#263238"
                ax.text(
                    left + width / 2,
                    y,
                    str(count),
                    ha="center",
                    va="center",
                    color=text_color,
                    fontsize=10,
                    fontweight="bold",
                )
            left += width
    labels = [f"{label} (n={total})" for label, _, _, _, total in comparisons]
    ax.set_yticks(y_positions, labels)
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_xlabel("Tỷ lệ trên các instance cùng có nghiệm (%)")
    ax.grid(axis="x", color="#d9dfe2", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.legend(
        handles=[
            Patch(facecolor=BETTER_COLOR, label="SAT tốt hơn"),
            Patch(facecolor=EQUAL_COLOR, label="Bằng nhau"),
            Patch(facecolor=WORSE_COLOR, label="SAT kém hơn"),
        ],
        loc="upper center",
        bbox_to_anchor=(0.5, -0.2),
        ncol=3,
        frameon=False,
    )
    ax.tick_params(axis="both", labelsize=10, colors="#4b5053")
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color("#656b6e")
    fig.tight_layout()
    save_figure(fig, output_dir, "hinh3_so_sanh_sat")


def plot_cumulative_runtime(results, output_dir):
    line_colors = {
        "sat": "#087e83",
        "cp": "#536c83",
        "cp_sat": "#365fa5",
        "mip": "#b85b61",
        "gurobi": "#97833b",
    }
    line_styles = {
        "sat": "-",
        "cp": "--",
        "cp_sat": "-",
        "mip": "-.",
        "gurobi": ":",
    }
    fig, ax = plt.subplots(figsize=(10.8, 5.2))
    for solver, label, _ in SOLVERS:
        runtimes = sorted(
            result["runtime"] for _, result in successful_records(results, solver)
        )
        if not runtimes:
            continue
        ax.step(
            [0.004] + runtimes,
            [0] + list(range(1, len(runtimes) + 1)),
            where="post",
            color=line_colors[solver],
            linewidth=2,
            linestyle=line_styles[solver],
            label=f"{label} ({len(runtimes)})",
        )

    set_runtime_axis(ax)
    ax.set_xlim(0.004, 350)
    ax.set_ylim(0, max(len(results) + 1, 40))
    ax.set_yticks([0, 10, 20, 30, 39])
    ax.set_ylabel("Số instance có nghiệm đã kết thúc")
    ax.set_xlabel("Tổng thời gian thực thi (giây)")
    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.16),
        ncol=3,
        frameon=False,
        columnspacing=1.5,
    )
    ax.tick_params(axis="both", labelsize=10, colors="#4b5053")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    ax.spines["left"].set_color("#656b6e")
    ax.spines["bottom"].set_color("#656b6e")
    fig.tight_layout()
    save_figure(fig, output_dir, "hinh4_thoi_gian_tich_luy")


def plot_brandimarte_heatmap(results, output_dir):
    instances = sorted(
        (instance for instance in results if instance[0] == "brandimarte"),
        key=lambda instance: int(instance[1][2:]),
    )
    solver_order = [solver for solver, _, _ in SOLVERS]
    best = best_makespan_by_instance(results)
    fig, ax = plt.subplots(figsize=(9.5, 8))

    for row, instance in enumerate(instances):
        row_best = best.get(instance)
        solver_results = results[instance]
        for column, solver in enumerate(solver_order):
            result = solver_results.get(solver)
            makespan = result["makespan"] if result is not None else None
            if makespan is None:
                category = "missing"
            elif makespan == row_best:
                category = "best"
            elif makespan <= row_best * 1.1:
                category = "near"
            else:
                category = "worse"

            ax.add_patch(
                Rectangle(
                    (column, row),
                    1,
                    1,
                    facecolor=HEATMAP_COLORS[category],
                    edgecolor="white",
                    linewidth=1.5,
                )
            )
            text = "—" if makespan is None else str(makespan)
            ax.text(
                column + 0.5,
                row + 0.5,
                text,
                ha="center",
                va="center",
                fontsize=11,
                fontweight="bold" if category == "best" else "normal",
                color="#30363a" if makespan is not None else "#879198",
            )

    ax.set_xlim(0, len(solver_order))
    ax.set_ylim(len(instances), 0)
    ax.set_xticks(
        [column + 0.5 for column in range(len(solver_order))],
        [label for _, label, _ in SOLVERS],
    )
    ax.xaxis.tick_top()
    ax.tick_params(axis="x", length=0, pad=8, labelsize=11, colors="#4b5053")
    ax.set_yticks(
        [row + 0.5 for row in range(len(instances))],
        [instance[1] for instance in instances],
    )
    ax.tick_params(axis="y", length=0, pad=8, labelsize=10, colors="#4b5053")
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_aspect("auto")
    ax.legend(
        handles=[
            Patch(facecolor=HEATMAP_COLORS["best"], label="Đạt best"),
            Patch(facecolor=HEATMAP_COLORS["near"], label="Lệch (0; 10%]"),
            Patch(facecolor=HEATMAP_COLORS["worse"], label="Lệch > 10%"),
            Patch(facecolor=HEATMAP_COLORS["missing"], label="Không có kết quả"),
        ],
        loc="upper center",
        bbox_to_anchor=(0.5, -0.035),
        ncol=2,
        frameon=False,
        columnspacing=2,
    )
    fig.tight_layout()
    save_figure(fig, output_dir, "hinh5_heatmap_brandimarte")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--results-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "results",
        help="Directory containing one subdirectory per solver (default: ./results)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "results" / "figures",
        help="Directory for generated PNG and PDF files (default: ./results/figures)",
    )
    args = parser.parse_args()

    plt.rcParams.update(
        {
            "font.family": "DejaVu Serif",
            "axes.labelsize": 12,
            "axes.edgecolor": "#656b6e",
            "axes.linewidth": 1,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )
    results, instances = load_results(args.results_dir)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    plot_runtime_boxplot(results, args.output_dir)
    plot_summary(results, instances, args.output_dir)
    plot_sat_comparison(results, args.output_dir)
    plot_cumulative_runtime(results, args.output_dir)
    plot_brandimarte_heatmap(results, args.output_dir)
    print(f"Generated 5 figures (PNG and PDF) in {args.output_dir}")


if __name__ == "__main__":
    main()
