"""Central theme palette — the single source of truth for GuildDraw colors.

Every color the app paints lives here as a named token with a (light, dark)
default pair. Painters query :func:`color` / :func:`layer_color` at
refresh/paint time, so switching modes or applying user overrides recolors
everything the next time it redraws — no widget holds a private palette.

User customization (Preferences ▸ Appearance / Layers & Colors) is stored as
``prefs["theme"] = {"light": {token: "#rrggbb"}, "dark": {...}}`` and applied
via :func:`set_overrides`. Tokens absent from the overrides fall back to the
defaults below, so new tokens in future versions always resolve.

Alpha-carrying colors use the ``#AARRGGBB`` form (QColor parses it natively).

Qt-free on purpose: everything returns/accepts plain hex strings so the token
logic is unit-testable without a QApplication.
"""
from __future__ import annotations

from pathlib import Path

from . import ui_font

# The check mark a checked box shows: one file per mode, in that mode's
# chrome.checked_ink (a stylesheet can only take an image by file).
_CHECK_GLYPH = {False: Path(__file__).parent / "resources" / "icons" / "check-light.svg",
                True:  Path(__file__).parent / "resources" / "icons" / "check-dark.svg"}


def _chevron(direction: str, dark: bool, off: bool = False) -> str:
    """The arrow a spin box or a combo box shows, in that mode's chrome ink,
    or its disabled ink when *off* (one file each, as for the check mark).
    The stylesheet styles these fields, and Qt then draws no arrows of its
    own: before 2.0 every spin box and combo box looked like a plain text
    field."""
    name = f"chevron-{direction}-{'dark' if dark else 'light'}{'-off' if off else ''}.svg"
    return (Path(__file__).parent / "resources" / "icons" / name).as_posix()

# token -> (light, dark)
_TOKENS: dict[str, tuple[str, str]] = {
    # ── UI chrome (drives the QSS template) ──────────────────────────────
    "chrome.bg":           ("#ffd580", "#1a1a1a"),
    "chrome.panel":        ("#fce9c2", "#2a2a2a"),
    "chrome.ink":          ("#1f1f1f", "#d4cfc0"),
    "chrome.border":       ("#d4a840", "#554433"),
    "chrome.hover":        ("#ffe9b8", "#3a3a3a"),
    "chrome.checked_bg":   ("#1f1f1f", "#d4cfc0"),
    "chrome.checked_ink":  ("#ffd580", "#1a1a1a"),
    "chrome.slider_hover": ("#555555", "#e8e0d0"),
    # Secondary text — the hints under a Preferences group, a dialog's small
    # print. Chosen for contrast on chrome.bg (about 5:1 in both modes); the
    # gray #888 it replaces read at 2.5:1 on the light chrome.
    "chrome.muted":        ("#6e5520", "#9a917f"),
    # A warning in the dock's prose (a formed lens past ISO's tolerance, a
    # bend out of range): a red that holds 4.5:1 on the chrome in both modes.
    "chrome.warning":      ("#9b2d20", "#e05555"),
    # A dock section's header under the pointer (Road to 2.0, item 5):
    # GuildModel's values, so the two docks' fold headers answer alike.
    "chrome.fold_hover":   ("#8a6d2f", "#e8c07a"),
    # Disabled controls — GuildModel's values, so an inert button reads the
    # same in both apps. Before these, a disabled control here looked exactly
    # like an enabled one.
    "chrome.disabled_bg":     ("#f4dfae", "#222222"),
    "chrome.disabled_border": ("#b89c5e", "#3a3328"),
    "chrome.disabled_ink":    ("#a08c58", "#6a6558"),
    # ── Canvas / viewport ────────────────────────────────────────────────
    "canvas.bg":             ("#faf6ee", "#1e1e1e"),
    "canvas.cross":          ("#ccbbaa", "#554433"),
    "canvas.mirror_axis":    ("#c0392b", "#e05555"),
    "canvas.selection_halo": ("#82ff8c00", "#96ffaa3c"),   # amber glow, alpha
    "canvas.grid_minor":     ("#ece4d2", "#2a2926"),
    "canvas.grid_major":     ("#dbcfb4", "#3a3833"),
    # ── Geometry + editing dots ──────────────────────────────────────────
    "geometry.ink":           ("#1f1f1f", "#d4cfc0"),
    "geometry.node_fill":     ("#fce9c2", "#3a3020"),
    "geometry.node_hover":    ("#2e8b57", "#4aca7a"),
    "geometry.node_selected": ("#e74c3c", "#e74c3c"),
    "geometry.handle":        ("#2a7f9e", "#4ab8d8"),
    "geometry.handle_fill":   ("#dff0f7", "#1a3040"),
    # ── Guides ───────────────────────────────────────────────────────────
    "guide.construction": ("#2a7f9e", "#4ab8d8"),
    "guide.boxing":       ("#d35400", "#e8730a"),
    "guide.stock":        ("#27ae60", "#2ecc71"),
    "guide.pad":          ("#8e44ad", "#9b59b6"),
    "guide.dim":          ("#7a5c2e", "#7a5c2e"),
    "guide.dim_selected": ("#e67e22", "#e67e22"),
    # ── Canvas HUD overlays (Move / Point Move / Measure bar) ────────────
    # The dark chip is deliberate in BOTH modes — HUDs float over the canvas,
    # not the chrome — but the colors route through tokens so makers can
    # retheme them per mode. Child rules must always set an explicit
    # background: the app-level QWidget rule otherwise paints opaque chrome
    # boxes under HUD labels (unreadable in light mode).
    "hud.bg":           ("#dc141414", "#dc141414"),
    "hud.border":       ("#e67e22",   "#e67e22"),
    "hud.ink":          ("#e0e0e0",   "#e0e0e0"),
    "hud.muted":        ("#888888",   "#888888"),
    "hud.field_bg":     ("#e62d2d2d", "#e62d2d2d"),
    "hud.field_ink":    ("#f0f0f0",   "#f0f0f0"),
    "hud.field_border": ("#606060",   "#606060"),
    "hud.accent":       ("#ffd580",   "#ffd580"),
    "hud.divider":      ("#28ffffff", "#28ffffff"),
    # ── Snap indicator colors (mode-independent today) ───────────────────
    "snap.endpoint":     ("#2e8b57", "#2e8b57"),
    "snap.node":         ("#2e8b57", "#2e8b57"),
    "snap.handle":       ("#2a7f9e", "#2a7f9e"),
    "snap.mirror":       ("#c0392b", "#c0392b"),
    "snap.axis":         ("#7b5ea7", "#7b5ea7"),
    "snap.midpoint":     ("#e67e22", "#e67e22"),
    "snap.center":       ("#16a085", "#16a085"),
    "snap.quadrant":     ("#d4a840", "#d4a840"),
    "snap.intersection": ("#d35400", "#d35400"),
    "snap.tangent":      ("#8e44ad", "#a569bd"),
    "snap.perpendicular":("#2980b9", "#5499c7"),
    "snap.curve":        ("#5d8aa8", "#5d8aa8"),
    "snap.grid":         ("#7f8c8d", "#95a5a6"),
}

# Layers that own a distinct color; every other layer follows geometry.ink so
# the drawing reads as one ink except where a layer means something special.
_LAYER_DEFAULTS: dict[str, tuple[str, str]] = {
    "SCULPT":    ("#8e44ad", "#c39bd3"),   # purple — back-surface geometry
    "ENGRAVING": ("#16a085", "#48c9b0"),   # teal   — engraving marks
    "INLAY":     ("#a67c00", "#e0b84c"),   # gold   — a seat for a plaque or a plate
}

_dark: bool = False
_overrides: dict[str, dict[str, str]] = {"light": {}, "dark": {}}
_dot_radius: int = 4          # node dot radius, screen px (handles are 1 less)
_compact: bool = False        # compact toolbar: tight button padding + smaller icons

_MIN_DOT_R, _MAX_DOT_R = 2, 10


# ---------------------------------------------------------------------------
# Mode + overrides
# ---------------------------------------------------------------------------

def set_dark(dark: bool) -> None:
    global _dark
    _dark = bool(dark)


def is_dark() -> bool:
    return _dark


def set_overrides(theme_prefs: dict | None) -> None:
    """Install user overrides from ``prefs["theme"]`` (replaces the current
    set). Unknown tokens are kept — a future version may define them."""
    global _overrides
    theme_prefs = theme_prefs if isinstance(theme_prefs, dict) else {}

    def _mode(key):
        v = theme_prefs.get(key)
        # A hand-edited prefs file with the wrong shape must not stop the app
        # from starting; anything that isn't a mapping is simply no override.
        return dict(v) if isinstance(v, dict) else {}
    _overrides = {"light": _mode("light"), "dark": _mode("dark")}


def set_override(token: str, value: str | None, dark: bool | None = None) -> None:
    """Set (or clear with ``None``) one token override in one mode.

    ``dark=None`` targets the current mode."""
    mode = ("dark" if _dark else "light") if dark is None else \
           ("dark" if dark else "light")
    if value is None:
        _overrides[mode].pop(token, None)
    else:
        _overrides[mode][token] = value


# ---------------------------------------------------------------------------
# Resolution
# ---------------------------------------------------------------------------

def color(token: str) -> str:
    """Resolved hex color for *token* in the current mode."""
    mode = "dark" if _dark else "light"
    ov = _overrides[mode].get(token)
    if ov:
        return ov
    try:
        pair = _TOKENS[token]
    except KeyError:
        raise KeyError(f"unknown theme token: {token!r}") from None
    return pair[1] if _dark else pair[0]


def default_color(token: str, dark: bool) -> str:
    """Factory default for *token* (ignores overrides) — for the prefs UI."""
    pair = _TOKENS[token]
    return pair[1] if dark else pair[0]


def layer_color(layer) -> str:
    """Resolved color for a document Layer (enum or name string).

    Order: user override for ``layer.<NAME>`` → the layer's own default
    (SCULPT/ENGRAVING/INLAY) → the shared ``geometry.ink``."""
    name = getattr(layer, "value", str(layer))
    mode = "dark" if _dark else "light"
    ov = _overrides[mode].get(f"layer.{name}")
    if ov:
        return ov
    pair = _LAYER_DEFAULTS.get(name)
    if pair:
        return pair[1] if _dark else pair[0]
    return color("geometry.ink")


def default_layer_color(layer, dark: bool) -> str:
    """Factory default for a layer's color (ignores overrides)."""
    name = getattr(layer, "value", str(layer))
    pair = _LAYER_DEFAULTS.get(name)
    if pair:
        return pair[1] if dark else pair[0]
    return default_color("geometry.ink", dark)


# ---------------------------------------------------------------------------
# Viewport presets (Preferences ▸ Appearance)
#
# A preset overlays the three viewport tokens in BOTH modes, so the canvas
# looks the same whichever UI mode is active; "auto" clears the overlay and
# the canvas follows the UI theme again. "custom" derives a legible ink and
# cross from the chosen background's luminance.
# ---------------------------------------------------------------------------

_VIEWPORT_TOKENS = ("canvas.bg", "geometry.ink", "canvas.cross")

VIEWPORT_PRESETS: dict[str, dict[str, str]] = {
    "parchment": {"canvas.bg": "#faf6ee", "geometry.ink": "#1f1f1f",
                  "canvas.cross": "#ccbbaa"},
    # Dimmed: between Parchment and dark — easy on the eyes but still light
    # enough that the standard light-mode line palette keeps its contrast.
    "dimmed":    {"canvas.bg": "#d8d1c3", "geometry.ink": "#1f1f1f",
                  "canvas.cross": "#aaa49a"},
    "blueprint": {"canvas.bg": "#16324f", "geometry.ink": "#dce8f2",
                  "canvas.cross": "#3a5a78"},
    "matte":     {"canvas.bg": "#1e1e1e", "geometry.ink": "#d4cfc0",
                  "canvas.cross": "#554433"},
    "white":     {"canvas.bg": "#ffffff", "geometry.ink": "#1f1f1f",
                  "canvas.cross": "#d8d8d8"},
}


def _rgb(hex_color: str) -> tuple[int, int, int]:
    """(r, g, b) from #rrggbb / #AARRGGBB. Falls back to mid-gray on a
    malformed value so a hand-corrupted prefs color can't crash startup
    (apply_viewport runs during MainWindow.__init__)."""
    try:
        h = hex_color.lstrip("#")
        if len(h) == 8:          # #AARRGGBB
            h = h[2:]
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except (ValueError, AttributeError, IndexError):
        return (128, 128, 128)


def _luminance(hex_color: str) -> float:
    r, g, b = _rgb(hex_color)
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0


def _mix(a: str, b: str, t: float) -> str:
    """Blend color *a* toward *b* by t in [0, 1]."""
    ar, ag, ab_ = _rgb(a)
    br, bg, bb = _rgb(b)
    return "#{:02x}{:02x}{:02x}".format(
        round(ar + (br - ar) * t),
        round(ag + (bg - ag) * t),
        round(ab_ + (bb - ab_) * t))


def apply_viewport(preset: str | None, custom_bg: str | None = None) -> None:
    """Overlay (or clear, for "auto") the viewport tokens in both modes."""
    for dark in (False, True):
        for tok in _VIEWPORT_TOKENS:
            set_override(tok, None, dark=dark)
    if preset in (None, "", "auto"):
        return
    if preset == "custom":
        bg = custom_bg or default_color("canvas.bg", False)
        ink = "#d4cfc0" if _luminance(bg) < 0.5 else "#1f1f1f"
        vals = {"canvas.bg": bg, "geometry.ink": ink,
                "canvas.cross": _mix(bg, ink, 0.25)}
    else:
        vals = VIEWPORT_PRESETS.get(preset)
        if vals is None:
            return
    for dark in (False, True):
        for tok, v in vals.items():
            set_override(tok, v, dark=dark)


# ---------------------------------------------------------------------------
# Editing-dot size (4K/accessibility; exposed in Preferences ▸ Appearance)
# ---------------------------------------------------------------------------

def dot_radius() -> int:
    return _dot_radius


def set_dot_radius(px: int) -> None:
    global _dot_radius
    _dot_radius = max(_MIN_DOT_R, min(_MAX_DOT_R, int(px)))


# ---------------------------------------------------------------------------
# Compact toolbar (Preferences ▸ Appearance) — tighter chrome for more canvas
# ---------------------------------------------------------------------------

def set_compact(on: bool) -> None:
    global _compact
    _compact = bool(on)


def is_compact() -> bool:
    return _compact


def toolbar_icon_px() -> int:
    """Toolbar icon size in px — slightly smaller when compact."""
    return 18 if _compact else 20


# ---------------------------------------------------------------------------
# Application stylesheet — ONE template rendered from the chrome tokens
# (replaces the former hardcoded QSS / QSS_DARK string pair in app.py)
# ---------------------------------------------------------------------------

_QSS_TEMPLATE = """
QMainWindow, QWidget {
    background-color: %(bg)s;
    color: %(ink)s;
    font-family: %(font_stack)s;
    font-size: 13px;
}
QToolBar {
    background-color: %(bg)s;
    border: none;
    spacing: 2px;
    padding: 4px;
}
QToolButton, QPushButton {
    background-color: %(panel)s;
    border: 1px solid %(btn_border)s;
    border-radius: 4px;
    color: %(ink)s;
}
QToolButton { padding: %(tb_pad)s; min-width: %(tb_minw)s; }
QPushButton { padding: 4px 10px; min-width: 54px; }
QToolButton:hover, QPushButton:hover { background-color: %(hover)s; }
QToolButton:checked, QPushButton:checked { background-color: %(checked_bg)s; color: %(checked_ink)s; }
QToolButton:disabled, QPushButton:disabled {
    background-color: %(disabled_bg)s; border-color: %(disabled_border)s;
    color: %(disabled_ink)s;
}
QLabel:disabled, QCheckBox:disabled, QRadioButton:disabled, QGroupBox:disabled,
QDoubleSpinBox:disabled, QSpinBox:disabled, QLineEdit:disabled,
QComboBox:disabled { color: %(disabled_ink)s; }
QToolBar::separator { background: %(border)s; width: 1px; margin: 4px 3px; }
QProgressBar { border: 1px solid %(border)s; border-radius: 3px; text-align: center; }
QProgressBar::chunk { background-color: %(checked_bg)s; border-radius: 2px; }
/* The tool bar stands on the left edge: a vertical bar's separator is a
   horizontal rule, and the width-only rule above drew nothing, so the tools,
   the toggles and the operations ran together. */
QToolBar::separator:vertical { height: 1px; width: auto; margin: 4px 6px; }
/* The overflow ⋯ is only PM_ToolBarExtensionExtent (12 px) deep: the button
   padding above left it no room, and it drew as an empty pill. */
QToolButton#qt_toolbar_ext_button {
    padding: 0px; min-width: 0px; min-height: 0px;
    border: none; background: transparent;
}
QToolButton#qt_toolbar_ext_button:hover { background-color: %(hover)s; }
QStatusBar {
    background-color: %(bg)s;
    border-top: 1px solid %(border)s;
}
QMenuBar { background-color: %(bg)s; color: %(ink)s; }
QMenuBar::item:selected { background-color: %(panel)s; }
QMenu { background-color: %(panel)s; color: %(ink)s; border: 1px solid %(menu_border)s; }
QMenu::item:selected { background-color: %(checked_bg)s; color: %(checked_ink)s; }
QMenu::item:disabled { color: %(disabled_ink)s; }
QMenu::separator { height: 1px; background: %(border)s; margin: 2px 6px; }
QDockWidget { background-color: %(bg)s; }
QDockWidget::title {
    background-color: %(dock_title)s;
    padding: 4px 6px;
    font-weight: bold;
}
QGroupBox {
    border: 1px solid %(border)s;
    border-radius: 4px;
    margin-top: 8px;
    padding-top: 6px;
    font-weight: bold;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 4px;
    background-color: %(bg)s;
}
/* A dock section's header (framedraft/collapsible.py, GuildModel's M20): a
   heading with an arrow, not a button; its checked state means "expanded"
   and must not take the checked button fill. */
QToolButton#collapsibleHeader, QToolButton#collapsibleHeader:checked,
QToolButton#collapsibleHeader:hover, QToolButton#collapsibleHeader:pressed {
    background: transparent; border: none; border-radius: 0; padding: 4px 2px;
    min-width: 0; font-size: 12px; font-weight: bold; color: %(ink)s;
    text-align: left;
}
QToolButton#collapsibleHeader:hover { color: %(fold_hover)s; }
QDoubleSpinBox, QSpinBox, QLineEdit, QComboBox {
    background-color: %(panel)s;
    border: 1px solid %(border)s;
    border-radius: 3px;
    padding: 2px 4px;
    color: %(ink)s;
}
QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus { border-color: %(focus_border)s; }
/* The arrows of a spin box and a combo box, drawn here because the rules
   above take the fields away from the platform style. GuildModel's sheet
   carries the same rules (gui/style/theme.py); keep the two in step. No
   padding-right on either field: Qt already takes the buttons' width off the
   text and adds it to the size hint, and the 18 px and 20 px that stood here
   until 2.3.1 only left that much blank beside the arrows. */
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {
    subcontrol-origin: border; width: 16px;
    border: none; border-left: 1px solid %(border)s; background: transparent;
}
QAbstractSpinBox::up-button { subcontrol-position: top right; border-top-right-radius: 3px; }
QAbstractSpinBox::down-button { subcontrol-position: bottom right; border-bottom-right-radius: 3px; }
QAbstractSpinBox::up-button:hover, QAbstractSpinBox::down-button:hover {
    background-color: %(hover)s;
}
QAbstractSpinBox::up-arrow { image: url("%(up_img)s"); width: 9px; height: 9px; }
QAbstractSpinBox::down-arrow { image: url("%(down_img)s"); width: 9px; height: 9px; }
QAbstractSpinBox::up-arrow:disabled, QAbstractSpinBox::up-arrow:off {
    image: url("%(up_off_img)s");
}
QAbstractSpinBox::down-arrow:disabled, QAbstractSpinBox::down-arrow:off {
    image: url("%(down_off_img)s");
}
QComboBox::drop-down {
    subcontrol-origin: padding; subcontrol-position: center right;
    width: 18px; border: none;
}
QComboBox::down-arrow { image: url("%(down_img)s"); width: 10px; height: 10px; }
QComboBox::down-arrow:disabled { image: url("%(down_off_img)s"); }
QComboBox QAbstractItemView {
    background-color: %(panel)s;
    border: 1px solid %(menu_border)s;
    selection-background-color: %(checked_bg)s;
    selection-color: %(checked_ink)s;
}
QSlider::groove:horizontal {
    border: 1px solid %(border)s;
    height: 4px;
    background: %(panel)s;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    background: %(checked_bg)s;
    border: 1px solid %(checked_bg)s;
    width: 12px;
    margin: -5px 0;
    border-radius: 6px;
}
QSlider::handle:horizontal:hover { background: %(slider_hover)s; }
QSlider::handle:horizontal:disabled {
    background: %(disabled_ink)s; border-color: %(disabled_ink)s;
}
/* Lists and trees: rows alternate in the chrome's own colors, and a picked
   row takes the checked fill. The platform's near-white alternate row left
   the dark theme's pale text unreadable. */
QAbstractItemView {
    alternate-background-color: %(panel)s;
    selection-background-color: %(checked_bg)s;
    selection-color: %(checked_ink)s;
}
QTabWidget::pane { border-top: 1px solid %(border)s; }
QTabBar::tab {
    background: %(panel)s;
    color: %(ink)s;
    border: 1px solid %(border)s;
    border-bottom: none;
    padding: 5px 8px;
    min-width: 40px;
}
QTabBar::tab:selected { background: %(bg)s; font-weight: bold; }
QTabBar::tab:hover:!selected { background: %(hover)s; }
/* The scroll arrows of a tab bar too narrow for its tabs: the button padding
   above left them no room, and they drew as blank boxes. */
QTabBar QToolButton { padding: 0px; min-width: 0px; }
/* The Properties dock's five tabs, a little tighter so the dock stays narrow. */
QTabBar#sideTabs::tab { padding: 5px 6px; }
QToolTip {
    background-color: %(panel)s;
    color: %(ink)s;
    border: 1px solid %(btn_border)s;
    padding: 4px 6px;
}
QLabel#hintLabel { color: %(muted)s; font-size: 12px; background: transparent; }
/* Checkboxes drawn here, not by the platform style: the platform's box took
   its outline from the chrome background, and on the dark chrome an unchecked
   box all but vanished. On: filled with the ink and ticked, like a checked
   toolbar button. GuildModel's stylesheet carries the same rules. */
QCheckBox::indicator, QAbstractItemView::indicator {
    width: 14px; height: 14px;
    border: 1px solid %(check_border)s;
    border-radius: 3px;
    background-color: %(panel)s;
}
QCheckBox::indicator:hover { border-color: %(ink)s; }
QCheckBox::indicator:checked, QAbstractItemView::indicator:checked {
    background-color: %(checked_bg)s;
    border-color: %(checked_bg)s;
    image: url("%(check_img)s");
}
QCheckBox::indicator:disabled {
    background-color: %(disabled_bg)s;
    border-color: %(disabled_border)s;
}
QCheckBox::indicator:checked:disabled {
    background-color: %(disabled_ink)s;
    border-color: %(disabled_ink)s;
}
"""


def build_hud_qss(container: str) -> str:
    """Stylesheet for a floating canvas HUD (Move / Point Move / MeasureBar).

    *container* is an objectName selector like ``#moveHud``. Every child rule
    sets an explicit background — the application-level ``QWidget``
    background-color otherwise paints opaque chrome boxes under the HUD's
    labels, which made them unreadable in light mode. Callers re-apply this
    each time the HUD is shown so theme changes/overrides take effect.
    """
    return (
        f"{container} {{ background: {color('hud.bg')}; "
        f"border: 1px solid {color('hud.border')}; border-radius: 4px; }}"
        f"{container} QLabel {{ background: transparent; "
        f"color: {color('hud.ink')}; }}"
        f'{container} QLabel[hudRole="hint"] {{ color: {color("hud.muted")}; }}'
        f"{container} QLineEdit {{ background: {color('hud.field_bg')}; "
        f"color: {color('hud.field_ink')}; "
        f"border: 1px solid {color('hud.field_border')}; "
        f"border-radius: 3px; padding: 2px 5px; }}"
        f"{container} QLineEdit:focus {{ border-color: {color('hud.accent')}; }}"
    )


# The typeface. The stylesheet used to name only the faces each computer has
# of its own (`ui_font.SYSTEM_STACK`); the program ships one, Noto Sans, and by
# default names it first, so the interface is drawn in the same face on
# Windows, macOS and Linux (`framedraft/ui_font.py`, Preferences ▸ Appearance ▸
# Typeface).
_FONTS = Path(__file__).parent / "resources" / "fonts"
_ui_font_bundled = True


def set_ui_font(bundled: bool) -> None:
    """The shipped face (True) or the computer's own (False), from the
    preferences. Takes effect at the next `apply_look`."""
    global _ui_font_bundled
    _ui_font_bundled = bool(bundled)


def ui_font_bundled() -> bool:
    return _ui_font_bundled


def look_colors() -> dict[str, str]:
    """What the application's palette is built from in the current mode, the
    maker's overrides included (`framedraft/look.py`): the chrome, a field's
    ground, the ink, a disabled control's ink, a placeholder's. They color
    what the stylesheet leaves to Qt: scroll bars, disabled icons, a menu's
    check marks."""
    return {"window": color("chrome.bg"), "base": color("chrome.panel"),
            "text": color("chrome.ink"),
            "disabled_text": color("chrome.disabled_ink"),
            "placeholder": color("chrome.muted")}


def apply_look(app) -> None:
    """Give the application its whole look: the base style every platform
    shares, the palette of this mode, and the stylesheet. Use this wherever
    the stylesheet alone used to be set; `framedraft/look.py` says why the
    other two matter. (Qt is imported here and not above: the rest of this
    module stays Qt-free.)"""
    from . import look

    if _ui_font_bundled:
        ui_font.load(_FONTS)        # a failure leaves the sheet to its fallbacks
    look.apply(app, look_colors(), build_qss())


def build_qss() -> str:
    """Render the application stylesheet for the current mode + overrides."""
    ink    = color("chrome.ink")
    border = color("chrome.border")
    # Historical light theme drew button/menu borders and the focus ring in
    # ink (not the softer border color) and titled docks with the border
    # color; dark theme used its border color throughout. Preserve that.
    dark = is_dark()
    return _QSS_TEMPLATE % {
        "font_stack":   ui_font.stack(_ui_font_bundled),
        "tb_pad":       "1px"  if _compact else "5px",
        "tb_minw":      "0px"  if _compact else "30px",
        "bg":           color("chrome.bg"),
        "panel":        color("chrome.panel"),
        "ink":          ink,
        "border":       border,
        "hover":        color("chrome.hover"),
        "checked_bg":   color("chrome.checked_bg"),
        "checked_ink":  color("chrome.checked_ink"),
        "slider_hover": color("chrome.slider_hover"),
        "muted":        color("chrome.muted"),
        "fold_hover":   color("chrome.fold_hover"),
        "disabled_bg":     color("chrome.disabled_bg"),
        "disabled_border": color("chrome.disabled_border"),
        "disabled_ink":    color("chrome.disabled_ink"),
        # Ink in light mode, as the button borders are; the muted token in
        # dark, where the border token is too close to the background.
        "check_border":    color("chrome.muted") if dark else ink,
        "check_img":       _CHECK_GLYPH[dark].as_posix(),
        "up_img":          _chevron("up", dark),
        "down_img":        _chevron("down", dark),
        "up_off_img":      _chevron("up", dark, off=True),
        "down_off_img":    _chevron("down", dark, off=True),
        "btn_border":   border if dark else ink,
        "menu_border":  border if dark else ink,
        "focus_border": ink,
        "dock_title":   color("chrome.panel") if dark else border,
    }
