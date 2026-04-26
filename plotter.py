import matplotlib.pyplot as plt
import numpy as np

def plot_stats_grouped_bars(stats_array, labels, plot_name, display):
    """
    stats_array: list of stat objects
    labels: list of names for each object
    plot_name: title of plot
    display: list of field names to plot (e.g. ["cmr", "ipc"])
    """

    assert len(stats_array) == len(labels), "Stats and labels must match"

    # Normalization constants
    max_vals = {
        "avg_miss_latency": 50000,
        "cmr": 0.5,
        "flush_per_1000" : 1200,
        "ipc": 1,
        "mpki": 100
    }

    # Validate display fields
    for field in display:
        if field not in max_vals:
            raise ValueError(f"Unknown field: {field}")

    n_groups = len(stats_array)
    n_fields = len(display)

    x = np.arange(n_groups)
    width = 0.8 / max(n_fields, 1)  # dynamic spacing

    fig, ax = plt.subplots(figsize=(2 * n_groups + 4, 6))

    ax.set_facecolor("#f7f7f7")
    fig.patch.set_facecolor("white")

    colors = plt.cm.Set2(np.linspace(0, 1, n_fields))
    max_val = 0
    # Plot only selected fields
    for i, field in enumerate(display):
        values = [
            getattr(stat, field) / max_vals[field]
            for stat in stats_array
        ]

        if max(values) > max_val:
            max_val = max(values)

        ax.bar(
            x + i * width,
            values,
            width,
            label=field,
            edgecolor="black",
            linewidth=0.8
        )

    ax.set_ylim(0, 1.1 * max_val)
    # Center labels under grouped bars
    ax.set_xticks(x + width * (n_fields - 1) / 2)
    ax.set_xticklabels(labels)


    # Title styling
    ax.set_title(plot_name, fontsize=14, pad=15)

    # Grid for readability
    ax.yaxis.grid(True, linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)

    # Legend styling
    ax.legend(frameon=True, fancybox=True, shadow=True)

    # Clean up spines
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    plt.savefig(plot_name + '.png')
