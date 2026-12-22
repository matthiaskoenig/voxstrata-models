"""Font sizes of the figures of the SPT simulations."""

SMALL_SIZE = 13
MEDIUM_SIZE = 18
BIGGER_SIZE = 25

#: the font sizes of the charts: the texts, titles of the plots, ticks and
#: legends small, the axis labels medium and the title of the figure big
FONTS: dict[str, float | str] = {
    "tick": SMALL_SIZE,
    "plot_title": SMALL_SIZE,
    "legend": SMALL_SIZE,
    "label": MEDIUM_SIZE,
    "title": BIGGER_SIZE,
}
