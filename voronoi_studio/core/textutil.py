"""Text helpers: Persian/Arabic shaping, bidi ordering, digits, number formats.

Matplotlib draws glyphs in logical order and does no complex text layout, so Persian
has to be shaped (letters joined into their contextual forms) and reordered (right to
left) *before* it reaches the renderer. Otherwise "عنوان" comes out as isolated letters
in reverse.

Two backends do that here:

* ``arabic_reshaper`` + ``python-bidi`` when they are installed — the reference
  implementation, and what the requirements file asks for.
* a built-in shaper otherwise. It derives the contextual forms from the Unicode
  database at import time and reorders runs itself. It is not a full implementation
  of the Unicode bidi algorithm, but it covers exactly what chart labels contain:
  Persian text with embedded Latin words, numbers and punctuation.

The fallback exists because a silent failure here is invisible in code and glaring on
screen: the app keeps working and the chart quietly renders unreadable Persian.
"""
from __future__ import annotations

import glob
import os
import unicodedata

# --------------------------------------------------------------- backends ---
_reshaper = None
_get_display = None

try:                                                     # preferred backend
    import arabic_reshaper as _reshaper                  # type: ignore
except Exception:                                        # pragma: no cover
    _reshaper = None

for _import in ("bidi.algorithm", "bidi"):               # the API moved in 0.5
    try:
        _module = __import__(_import, fromlist=["get_display"])
        _get_display = getattr(_module, "get_display")
        break
    except Exception:                                    # pragma: no cover
        continue


def shaping_backend() -> str:
    """Which path shape() will take. Useful for diagnostics and the self-test."""
    if _reshaper is not None and _get_display is not None:
        return "arabic_reshaper + python-bidi"
    if _reshaper is not None or _get_display is not None:
        return "built-in (partial libraries found)"
    return "built-in"


# ------------------------------------------------------- built-in shaper ---
def _build_forms() -> dict[str, dict[str, str]]:
    """Map each Arabic-script letter to its contextual presentation forms."""
    forms: dict[str, dict[str, str]] = {}
    ranges = list(range(0xFB50, 0xFC00)) + list(range(0xFE70, 0xFEFD))
    suffixes = (("ISOLATED FORM", "isolated"), ("INITIAL FORM", "initial"),
                ("MEDIAL FORM", "medial"), ("FINAL FORM", "final"))
    for cp in ranges:
        ch = chr(cp)
        try:
            name = unicodedata.name(ch)
        except ValueError:
            continue
        for suffix, key in suffixes:
            if not name.endswith(suffix):
                continue
            try:
                base = unicodedata.lookup(name[:-len(suffix)].strip())
            except KeyError:
                break
            forms.setdefault(base, {})[key] = ch
            break
    return forms


_FORMS = _build_forms()
# A letter that never has an initial form cannot connect to the letter after it.
_DUAL = {ch for ch, f in _FORMS.items() if "initial" in f}
# Marks sit above or below and must not break a join.
_TRANSPARENT = {c for c in map(chr, range(0x064B, 0x0660))} | {"\u0640"}

_ARABIC_RANGES = ((0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF),
                  (0xFB50, 0xFDFF), (0xFE70, 0xFEFF))
_NEUTRAL = set(" \t\u200c.,:;!?()[]{}<>\"'/\\|-–—_+=*&%٪،؛؟…\u00a0")


def _is_arabic(ch: str) -> bool:
    code = ord(ch)
    return any(lo <= code <= hi for lo, hi in _ARABIC_RANGES)


def has_rtl(text) -> bool:
    return any(_is_arabic(ch) for ch in str(text))


def _join(text: str) -> str:
    """Replace Arabic letters with the presentation form their context requires."""
    chars = list(text)
    out = []
    for i, ch in enumerate(chars):
        forms = _FORMS.get(ch)
        if not forms:
            out.append(ch)
            continue

        prev = None
        for j in range(i - 1, -1, -1):
            if chars[j] not in _TRANSPARENT:
                prev = chars[j]
                break
        nxt = None
        for j in range(i + 1, len(chars)):
            if chars[j] not in _TRANSPARENT:
                nxt = chars[j]
                break

        joins_before = prev is not None and prev in _DUAL
        joins_after = nxt is not None and nxt in _FORMS

        if joins_before and joins_after and "medial" in forms:
            out.append(forms["medial"])
        elif joins_before and "final" in forms:
            out.append(forms["final"])
        elif joins_after and "initial" in forms:
            out.append(forms["initial"])
        else:
            out.append(forms.get("isolated", ch))
    return "".join(out)


_MIRROR = {"(": ")", ")": "(", "[": "]", "]": "[", "{": "}", "}": "{",
           "<": ">", ">": "<"}

_DIGITS = set("0123456789") | {chr(c) for c in range(0x0660, 0x066A)} \
    | {chr(c) for c in range(0x06F0, 0x06FA)} | set("٬٫,.")


def _reverse_rtl_run(chunk: str) -> str:
    """Reverse a right-to-left run, but keep digit groups reading left to right."""
    out = []
    buffer: list[str] = []
    for ch in reversed(chunk):
        if ch in _DIGITS:
            buffer.append(ch)
            continue
        if buffer:
            out.extend(reversed(buffer))
            buffer = []
        out.append(_MIRROR.get(ch, ch))
    if buffer:
        out.extend(reversed(buffer))
    return "".join(out)


def _base_is_rtl(text: str) -> bool:
    """Paragraph direction follows the first strong character, as the UBA says."""
    for ch in text:
        if _is_arabic(ch):
            return True
        if ch.isalpha():
            return False
    return True


def _reorder(text: str) -> str:
    """Put a mixed Persian/Latin string into visual order."""
    runs: list[tuple[str, list[str]]] = []
    for ch in text:
        kind = "rtl" if _is_arabic(ch) else ("neutral" if ch in _NEUTRAL else "ltr")
        if runs and runs[-1][0] == kind:
            runs[-1][1].append(ch)
        else:
            runs.append((kind, [ch]))

    # A neutral run takes the direction of its neighbours when they agree, and
    # the paragraph direction when they disagree — the rule the UBA uses for
    # spaces and punctuation sitting on a script boundary.
    base = "rtl" if _base_is_rtl(text) else "ltr"
    resolved = []
    for i, (kind, chars) in enumerate(runs):
        if kind == "neutral":
            before = runs[i - 1][0] if i > 0 else base
            after = runs[i + 1][0] if i + 1 < len(runs) else base
            kind = before if before == after else base
        resolved.append((kind, "".join(chars)))

    merged: list[tuple[str, str]] = []
    for kind, chunk in resolved:
        if merged and merged[-1][0] == kind:
            merged[-1] = (kind, merged[-1][1] + chunk)
        else:
            merged.append((kind, chunk))

    ordered = list(reversed(merged)) if _base_is_rtl(text) else merged
    pieces = []
    for kind, chunk in ordered:
        pieces.append(_reverse_rtl_run(chunk) if kind == "rtl" else chunk)
    return "".join(pieces)


_SUB = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
_SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
_FA_DIGITS = str.maketrans("0123456789,.", "۰۱۲۳۴۵۶۷۸۹٬٫")


def shape(text) -> str:
    """Prepare a string for matplotlib. Latin-only strings pass through untouched."""
    value = str(text).translate(_SUB).translate(_SUP)
    if not has_rtl(value):
        return value
    if _reshaper is not None and _get_display is not None:
        try:
            return _get_display(_reshaper.reshape(value))
        except Exception:                                # pragma: no cover
            pass
    # The zero-width non-joiner has done its work once the forms are chosen.
    return _reorder(_join(value).replace("\u200c", ""))


def to_fa_digits(text) -> str:
    return str(text).translate(_FA_DIGITS)


def fmt_number(value: float, digits: str = "fa", decimals: int | None = None,
               compact: bool = False) -> str:
    """Format a number for a chart label.

    digits   -- 'fa' for Persian numerals, 'en' for Latin
    compact  -- 1_250_000 -> '1.25M' (or the Persian equivalent)
    """
    v = float(value)
    if compact:
        for div, suffix_en, suffix_fa in ((1e9, "B", " میلیارد"), (1e6, "M", " میلیون"),
                                          (1e3, "K", " هزار")):
            if abs(v) >= div:
                s = f"{v / div:,.2f}".rstrip("0").rstrip(".")
                out = s + (suffix_fa if digits == "fa" else suffix_en)
                return to_fa_digits(out) if digits == "fa" else out
    if decimals is None:
        decimals = 0 if abs(v) >= 100 or float(v).is_integer() else 1
    s = f"{v:,.{decimals}f}"
    return to_fa_digits(s) if digits == "fa" else s


def register_fonts(font_dir: str) -> dict:
    """Register the bundled TTFs with matplotlib and return FontProperties by weight."""
    from matplotlib import font_manager
    from matplotlib.font_manager import FontProperties

    found = sorted(glob.glob(os.path.join(font_dir, "*.ttf")))
    for path in found:
        try:
            font_manager.fontManager.addfont(path)
        except Exception:
            pass
    family = "Vazirmatn" if found else "DejaVu Sans"
    return {
        "light": FontProperties(family=family, weight="light"),
        "regular": FontProperties(family=family, weight="normal"),
        "medium": FontProperties(family=family, weight="medium"),
        "bold": FontProperties(family=family, weight="bold"),
        "black": FontProperties(family=family, weight="black"),
        "family": family,
        "found": len(found),
    }


def diagnose(font_dir: str | None = None) -> list[str]:
    """Human-readable report used by the --selftest switch."""
    lines = [f"Shaping backend : {shaping_backend()}",
             f"arabic_reshaper : {'yes' if _reshaper else 'NO'}",
             f"python-bidi     : {'yes' if _get_display else 'NO'}",
             f"Built-in forms  : {len(_FORMS)} letters"]
    sample = "عنوان نمودار"
    lines.append(f"Sample in       : {sample}")
    lines.append(f"Sample shaped   : {shape(sample)}")
    lines.append(f"Joined correctly: {'yes' if shape(sample) != sample else 'NO'}")
    if font_dir:
        ttf = sorted(glob.glob(os.path.join(font_dir, '*.ttf')))
        lines.append(f"Font folder     : {font_dir}")
        lines.append(f"Fonts found     : {len(ttf)} " +
                     (", ".join(os.path.basename(f) for f in ttf) if ttf else "(NONE)"))
    return lines
