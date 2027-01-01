"""Hydrograph plot: observed flow against one or two simulated lines."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

# The third line is dashed so a line it lies exactly on top of stays visible
STYLES = [("#257de0", "-"), ("#f47230", "-"), ("#00b894", (0, (2, 2)))]


def hydrograph(dates, lines, title, path):
    """lines is an ordered {label: daily flow}."""
    fig, ax = plt.subplots(figsize=(10, 4.2), facecolor="white")
    for (label, flow), (colour, dash) in zip(lines.items(), STYLES):
        ax.plot(dates, flow, lw=1.8, color=colour, ls=dash, label=label)
    ax.set_title(title, loc="left", fontsize=12, color="#222222")
    ax.set_ylabel("River flow (m³/s)", color="#555555")
    ax.set_ylim(bottom=0)
    ax.margins(x=0.01)
    ax.grid(axis="y", color="#e6e6e6", lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors="#555555", length=0, pad=6)
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#cccccc")
    ax.legend(frameon=False, loc="upper left", labelcolor="#333333")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)
