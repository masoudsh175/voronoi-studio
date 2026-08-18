"""Validation of a dataset before it reaches the layout solver.

Errors block the render; warnings are advisory and surface in the status bar. The
distinction matters: a dataset with 300 tiny slivers is still drawable, it just will
not read well, and that is the user's call rather than ours.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .config import ChartConfig
from .treemap import Item

# Below this share of the total, a cell is thinner than a hairline at print size.
TINY_SHARE = 0.0004
# The solver struggles to converge when the largest item dwarfs the smallest.
EXTREME_RATIO = 20000.0


@dataclass
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def summary(self) -> str:
        parts = []
        if self.errors:
            parts.append("; ".join(self.errors))
        if self.warnings:
            parts.append("; ".join(self.warnings))
        return " — ".join(parts)


def validate(items: list[Item], cfg: ChartConfig | None = None) -> ValidationReport:
    report = ValidationReport()
    cfg = cfg or ChartConfig()

    if not items:
        report.errors.append("No rows to draw: add at least one item with a positive value.")
        return report

    values = [i.value for i in items]
    if any(v <= 0 for v in values):
        report.errors.append("Every value must be greater than zero.")
    if all(v <= 0 for v in values):
        return report

    names = [i.name.strip() for i in items]
    if any(not n for n in names):
        report.errors.append("Every row needs a name.")

    duplicates = sorted({n for n in names if n and names.count(n) > 1})
    if duplicates:
        report.warnings.append(
            "Duplicate names: " + ", ".join(duplicates[:4])
            + ("…" if len(duplicates) > 4 else "") + ". Cells will be hard to tell apart.")

    positive = [v for v in values if v > 0]
    total = sum(positive)
    if total > 0:
        tiny = [i.name for i in items if 0 < i.value / total < TINY_SHARE]
        if tiny:
            report.warnings.append(
                f"{len(tiny)} item(s) hold under {TINY_SHARE * 100:.2f}% of the total and will "
                "be almost invisible. Consider merging them into an 'Other' row.")
        ratio = max(positive) / min(positive)
        if ratio > EXTREME_RATIO:
            report.warnings.append(
                f"The largest value is {ratio:,.0f}x the smallest; the solver may need "
                "'High' accuracy to converge cleanly.")

    if len(items) > cfg.max_cells:
        report.warnings.append(
            f"{len(items)} cells exceed the readable cap of {cfg.max_cells}; labels will "
            "crowd and the solve will be slow.")

    groups = {i.group.strip() for i in items}
    if len(groups) > 12:
        report.warnings.append(f"{len(groups)} groups is a lot; group labels will overlap.")

    return report


def merge_small(items: list[Item], threshold_share: float = 0.005,
                other_name: str = "Other", other_name_fa: str = "سایر") -> list[Item]:
    """Fold every item below `threshold_share` of the total into a single row.

    This is the standard fix for the long tail that makes these charts unreadable.
    """
    total = sum(max(i.value, 0) for i in items)
    if total <= 0:
        return list(items)
    kept, folded = [], []
    for item in items:
        (folded if item.value / total < threshold_share else kept).append(item)
    if len(folded) < 2:
        return list(items)
    kept.append(Item(name=other_name, name_fa=other_name_fa,
                     value=sum(i.value for i in folded), group=folded[0].group,
                     group_fa=folded[0].group_fa,
                     note=f"{len(folded)} items merged"))
    return kept
