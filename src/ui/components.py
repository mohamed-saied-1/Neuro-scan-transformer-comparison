"""Small HTML/Streamlit building blocks shared by every page."""
from __future__ import annotations

import html as _html
import inspect

import streamlit as st

from ..config import Artifact

PAGE_STATE_KEY = "nav"


def flat(markup: str) -> str:
    """Markdown treats indented lines as code and blank lines as block ends — remove both."""
    return "\n".join(line.strip() for line in markup.splitlines() if line.strip())


def html(markup: str) -> None:
    st.markdown(flat(markup), unsafe_allow_html=True)


def esc(value) -> str:
    """Escape user/file content for HTML. `$` is escaped too so Markdown never starts LaTeX math."""
    return _html.escape(str(value), quote=True).replace("$", "&#36;")


def stretch_kwargs(fn) -> dict:
    """`width="stretch"` on current Streamlit, `use_container_width=True` on older releases."""
    try:
        params = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return {}
    if "width" in params:
        return {"width": "stretch"}
    if "use_container_width" in params:
        return {"use_container_width": True}
    return {}


# --------------------------------------------------------------------------- #
# Number formatting (every metric is shown with its unit)
# --------------------------------------------------------------------------- #
def pct(x: float, digits: int = 2) -> str:
    return f"{x * 100:.{digits}f}%"


def ms(x: float) -> str:
    return f"{x:.2f} ms" if x < 100 else f"{x:.0f} ms"


def count(x: float) -> str:
    return f"{int(round(x)):,}"


def compact(x: float) -> str:
    return f"{x / 1e6:.2f} M" if x >= 1e6 else f"{x / 1e3:.1f} K" if x >= 1e3 else f"{x:.0f}"


def seconds(x: float) -> str:
    return f"{x:.1f} s"


# --------------------------------------------------------------------------- #
# Layout blocks
# --------------------------------------------------------------------------- #
def page_header(title: str, subtitle: str) -> None:
    html(f'<div class="ns-pagehead ns-rise"><h2>{esc(title)}</h2><p>{esc(subtitle)}</p></div>')


def section(title: str, subtitle: str | None = None, i: int = 0) -> None:
    sub = f'<p class="ns-sub">{subtitle}</p>' if subtitle else ""
    html(f'<div class="ns-rise" style="--i:{i}"><div class="ns-h">{esc(title)}</div>{sub}</div>')


def pill(text: str, kind: str = "") -> str:
    return f'<span class="ns-pill {kind}"><i></i>{esc(text)}</span>'


def card(title: str, body: str, i: int = 0) -> str:
    """Return card HTML. `body` is trusted markup written in this codebase."""
    return f'<div class="ns-card ns-rise" style="--i:{i}"><h4>{esc(title)}</h4><p>{body}</p></div>'


def grid(cards: list[str], kind: str = "") -> None:
    html(f'<div class="ns-grid {kind}">{"".join(cards)}</div>')


def note(text: str, kind: str = "") -> None:
    html(f'<div class="ns-note {kind}">{text}</div>')


def kpi_card(name: str, rows: list[tuple[str, str, str, str, float]], note_text: str = "", i: int = 0) -> str:
    """rows: (who, colour, value, unit, bar fraction 0-1)."""
    body = ""
    for who, color, value, unit, frac in rows:
        width = max(2.0, min(100.0, frac * 100))
        body += (f'<div class="row"><div class="who"><span class="dot" style="background:{color}"></span>{esc(who)}</div>'
                 f'<div class="val">{esc(value)}<span class="unit">{esc(unit)}</span></div><div></div>'
                 f'<div class="bar"><b style="width:{width:.1f}%;background:{color}"></b></div></div>')
    extra = f'<div class="note">{esc(note_text)}</div>' if note_text else ""
    return f'<div class="ns-card ns-kpi ns-rise" style="--i:{i}"><div class="name">{esc(name)}</div>{body}{extra}</div>'


def setup_required(title: str, missing: list[Artifact], intro: str = "") -> None:
    items = "".join(
        f'<li><code>{esc(a.rel)}</code><span class="ns-muted">{esc(a.how_to_generate)}</span></li>' for a in missing
    )
    intro = intro or "These files are produced by the notebook. The app only reads them; it never trains a model."
    html(f'<div class="ns-empty ns-rise"><h4>{esc(title)}</h4><p>{esc(intro)}</p><ul>{items}</ul></div>')


def empty_state(title: str, body: str) -> None:
    html(f'<div class="ns-empty ns-rise"><h4>{esc(title)}</h4><p>{body}</p></div>')


def error_box(title: str, detail: str) -> None:
    html(f'<div class="ns-empty" style="border-color:rgba(244,63,94,.5)"><h4>{esc(title)}</h4><p>{esc(detail)}</p></div>')


# --------------------------------------------------------------------------- #
# Navigation helper (buttons that switch the sidebar page)
# --------------------------------------------------------------------------- #
def _go(page: str) -> None:
    st.session_state[PAGE_STATE_KEY] = page


def go_button(label: str, page: str, key: str, primary: bool = False) -> None:
    st.button(label, key=key, on_click=_go, args=(page,), type="primary" if primary else "secondary",
              **stretch_kwargs(st.button))
