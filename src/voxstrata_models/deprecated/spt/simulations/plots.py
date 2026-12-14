"""Font sizes of the figures of the deprecated SPT simulations."""

SMALL_SIZE = 13
MEDIUM_SIZE = 18
BIGGER_SIZE = 25

#: the font sizes of the charts: the texts, titles of the plots, ticks and
#: legends small, the axis labels medium and the title of the figure big, the
#: titles in normal weight as matplotlib's
FONTS: dict[str, float | str] = {
    "tick": SMALL_SIZE,
    "plot_title": SMALL_SIZE,
    "legend": SMALL_SIZE,
    "label": MEDIUM_SIZE,
    "title": BIGGER_SIZE,
    "title_weight": "normal",
}
