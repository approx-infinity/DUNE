"""Custom anti-aliased wx.GraphicsContext widgets for the DUNE light control-room UI."""

import wx

# Shared light, modern, colorful palette
BG_CANVAS = wx.Colour(241, 245, 249)     # #F1F5F9 soft cool slate canvas
BG_SURFACE = wx.Colour(255, 255, 255)    # #FFFFFF crisp white card surface
BG_ELEVATED = wx.Colour(248, 250, 252)   # #F8FAFC subtle button/track fill
BG_TRACK = wx.Colour(226, 232, 240)      # #E2E8F0 segmented track / bar bg
BG_HOVER = wx.Colour(226, 232, 240)      # #E2E8F0 hover state
BORDER_SUBTLE = wx.Colour(203, 213, 225) # #CBD5E1 clean card border
BORDER_ACTIVE = wx.Colour(37, 99, 235)   # #2563EB

TXT_PRIMARY = wx.Colour(15, 23, 42)      # #0F172A deep slate ink
TXT_SECONDARY = wx.Colour(51, 65, 85)    # #334155
TXT_MUTED = wx.Colour(100, 116, 139)     # #64748B
TXT_ON_ACCENT = wx.Colour(255, 255, 255) # #FFFFFF

ACCENT_BLUE = wx.Colour(37, 99, 235)     # #2563EB royal blue
ACCENT_CYAN = wx.Colour(2, 132, 199)     # #0284C7 sky/cyan
ACCENT_GREEN = wx.Colour(5, 150, 105)    # #059669 emerald
ACCENT_AMBER = wx.Colour(217, 119, 6)    # #D97706 amber
ACCENT_RED = wx.Colour(220, 38, 38)      # #DC2626 crimson
ACCENT_RED_DARK = wx.Colour(185, 28, 28) # #B91C1C
ACCENT_VIOLET = wx.Colour(124, 58, 237)  # #7C3AED violet
ACCENT_ROSE = wx.Colour(225, 29, 72)     # #E11D48 rose

_RESOLVED_FACE = None


def ui_font(size, bold=False, semibold=False, italic=False):
    """Return a clean sans-serif UI font (preferring Inter, with graceful fallback)."""
    global _RESOLVED_FACE
    if _RESOLVED_FACE is None:
        _RESOLVED_FACE = ""
        for candidate in ("Inter", "Noto Sans", "Segoe UI", "Ubuntu"):
            if wx.FontEnumerator.IsValidFacename(candidate):
                _RESOLVED_FACE = candidate
                break

    if bold:
        weight = wx.FONTWEIGHT_BOLD
    elif semibold:
        weight = getattr(wx, "FONTWEIGHT_SEMIBOLD", wx.FONTWEIGHT_BOLD)
    else:
        weight = wx.FONTWEIGHT_NORMAL
    style = wx.FONTSTYLE_ITALIC if italic else wx.FONTSTYLE_NORMAL
    font = wx.Font(size, wx.FONTFAMILY_SWISS, style, weight)
    if _RESOLVED_FACE:
        font.SetFaceName(_RESOLVED_FACE)
    return font


class PillButton(wx.Panel):
    """Rounded anti-aliased button with hover, active, and toggle support."""

    def __init__(
        self,
        parent,
        label,
        on_click=None,
        bg=BG_ELEVATED,
        bg_hover=BG_HOVER,
        bg_active=ACCENT_BLUE,
        fg=TXT_PRIMARY,
        fg_active=TXT_ON_ACCENT,
        border=BORDER_SUBTLE,
        size=wx.Size(96, 32),
        toggle=False,
        font_size=9,
    ):
        super().__init__(parent, size=size)
        self.SetMinSize(size)
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        self._label = label
        self._on_click = on_click
        self._bg = bg
        self._bg_hover = bg_hover
        self._bg_active = bg_active
        self._fg = fg
        self._fg_active = fg_active
        self._border = border
        self._toggle = toggle
        self._active = False
        self._hover = False
        self._pressed = False
        self._font = ui_font(font_size, semibold=True)

        self.Bind(wx.EVT_PAINT, self._on_paint)
        self.Bind(wx.EVT_ENTER_WINDOW, self._on_enter)
        self.Bind(wx.EVT_LEAVE_WINDOW, self._on_leave)
        self.Bind(wx.EVT_LEFT_DOWN, self._on_down)
        self.Bind(wx.EVT_LEFT_UP, self._on_up)

    def SetLabel(self, label):
        self._label = label
        self.Refresh()

    def GetValue(self):
        return self._active

    def SetValue(self, active):
        self._active = bool(active)
        self.Refresh()

    def SetColors(self, bg=None, bg_hover=None, border=None, fg=None):
        if bg is not None:
            self._bg = bg
        if bg_hover is not None:
            self._bg_hover = bg_hover
        if border is not None:
            self._border = border
        if fg is not None:
            self._fg = fg
        self.Refresh()

    def _on_enter(self, event):
        self._hover = True
        self.Refresh()

    def _on_leave(self, event):
        self._hover = False
        self._pressed = False
        self.Refresh()

    def _on_down(self, event):
        self._pressed = True
        self.Refresh()

    def _on_up(self, event):
        was_pressed = self._pressed
        self._pressed = False
        if was_pressed and self._hover:
            if self._toggle:
                self._active = not self._active
            if self._on_click:
                self._on_click(event)
        self.Refresh()

    def _on_paint(self, event):
        dc = wx.BufferedPaintDC(self)
        w, h = self.GetClientSize()
        dc.SetBackground(wx.Brush(self.GetParent().GetBackgroundColour()))
        dc.Clear()

        gc = wx.GraphicsContext.Create(dc)
        if not gc:
            return

        if self._active:
            fill = self._bg_active
            txt_col = self._fg_active
        elif self._pressed or self._hover:
            fill = self._bg_hover
            txt_col = self._fg
        else:
            fill = self._bg
            txt_col = self._fg

        gc.SetBrush(wx.Brush(fill))
        gc.SetPen(wx.Pen(self._border, 1))
        gc.DrawRoundedRectangle(0.5, 0.5, max(1, w - 1), max(1, h - 1), 6)

        gc.SetFont(self._font, txt_col)
        tw, th = gc.GetTextExtent(self._label)[:2]
        gc.DrawText(self._label, (w - tw) / 2.0, (h - th) / 2.0)


class SegmentedControl(wx.Panel):
    """Horizontal segmented pill selector (e.g. 1x | 10x | 100x | 1000x)."""

    def __init__(self, parent, options, on_change=None, selected=0, height=30, item_width=52, active_bg=ACCENT_BLUE):
        total_w = len(options) * item_width + 4
        super().__init__(parent, size=wx.Size(total_w, height))
        self.SetMinSize(wx.Size(total_w, height))
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        self._options = list(options)
        self._on_change = on_change
        self._selected = selected
        self._hover_idx = -1
        self._item_width = item_width
        self._active_bg = active_bg
        self._font = ui_font(8, semibold=True)

        self.Bind(wx.EVT_PAINT, self._on_paint)
        self.Bind(wx.EVT_MOTION, self._on_motion)
        self.Bind(wx.EVT_LEAVE_WINDOW, self._on_leave)
        self.Bind(wx.EVT_LEFT_DOWN, self._on_click)

    def GetSelection(self):
        return self._selected

    def SetSelection(self, idx):
        if 0 <= idx < len(self._options):
            self._selected = idx
            self.Refresh()

    def _on_motion(self, event):
        x = event.GetX()
        idx = min(max(int((x - 2) // self._item_width), 0), len(self._options) - 1)
        if idx != self._hover_idx:
            self._hover_idx = idx
            self.Refresh()

    def _on_leave(self, event):
        self._hover_idx = -1
        self.Refresh()

    def _on_click(self, event):
        x = event.GetX()
        idx = min(max(int((x - 2) // self._item_width), 0), len(self._options) - 1)
        if idx != self._selected:
            self._selected = idx
            self.Refresh()
            if self._on_change:
                self._on_change(idx, self._options[idx])

    def _on_paint(self, event):
        dc = wx.BufferedPaintDC(self)
        w, h = self.GetClientSize()
        dc.SetBackground(wx.Brush(self.GetParent().GetBackgroundColour()))
        dc.Clear()

        gc = wx.GraphicsContext.Create(dc)
        if not gc:
            return

        gc.SetBrush(wx.Brush(BG_TRACK))
        gc.SetPen(wx.Pen(BORDER_SUBTLE, 1))
        gc.DrawRoundedRectangle(0.5, 0.5, w - 1, h - 1, 6)

        for i, label in enumerate(self._options):
            rx = 2 + i * self._item_width
            ry = 2
            rw = self._item_width - 2
            rh = h - 4
            if i == self._selected:
                gc.SetBrush(wx.Brush(self._active_bg))
                gc.SetPen(wx.TRANSPARENT_PEN)
                gc.DrawRoundedRectangle(rx, ry, rw, rh, 4)
                txt_col = TXT_ON_ACCENT
            elif i == self._hover_idx:
                gc.SetBrush(wx.Brush(BG_SURFACE))
                gc.SetPen(wx.TRANSPARENT_PEN)
                gc.DrawRoundedRectangle(rx, ry, rw, rh, 4)
                txt_col = TXT_PRIMARY
            else:
                txt_col = TXT_SECONDARY

            gc.SetFont(self._font, txt_col)
            tw, th = gc.GetTextExtent(label)[:2]
            gc.DrawText(label, rx + (rw - tw) / 2.0, ry + (rh - th) / 2.0)


class ControlRodMimic(wx.Panel):
    """Interactive light-themed reactor core and control-rod bank mimic."""

    def __init__(self, parent, on_setpoint=None, size=wx.Size(148, 174)):
        super().__init__(parent, size=size)
        self.SetMinSize(size)
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        self._rod_pos = 0.0
        self._setpoint = 0.0
        self._power_frac = 0.0
        self._dragging = False
        self._on_setpoint = on_setpoint
        self._font = ui_font(7, semibold=True)

        self.Bind(wx.EVT_PAINT, self._on_paint)
        self.Bind(wx.EVT_LEFT_DOWN, self._on_down)
        self.Bind(wx.EVT_MOTION, self._on_motion)
        self.Bind(wx.EVT_LEFT_UP, self._on_up)

    def SetState(self, rod_pos, setpoint, power_mw):
        self._rod_pos = max(0.0, min(100.0, float(rod_pos)))
        self._setpoint = max(0.0, min(100.0, float(setpoint)))
        self._power_frac = max(0.0, min(1.0, float(power_mw) / 600.0))
        self.Refresh()

    def _y_to_pct(self, y):
        _, h = self.GetClientSize()
        top = 14.0
        bot = h - 14.0
        frac = 1.0 - (y - top) / max(1.0, bot - top)
        return max(0.0, min(100.0, round(frac * 100.0, 1)))

    def _on_down(self, event):
        self._dragging = True
        self.CaptureMouse()
        pct = self._y_to_pct(event.GetY())
        self._setpoint = pct
        if self._on_setpoint:
            self._on_setpoint(pct)
        self.Refresh()

    def _on_motion(self, event):
        if self._dragging and event.Dragging():
            pct = self._y_to_pct(event.GetY())
            self._setpoint = pct
            if self._on_setpoint:
                self._on_setpoint(pct)
            self.Refresh()

    def _on_up(self, event):
        if self._dragging:
            self._dragging = False
            if self.HasCapture():
                self.ReleaseMouse()

    def _on_paint(self, event):
        dc = wx.BufferedPaintDC(self)
        w, h = self.GetClientSize()
        dc.SetBackground(wx.Brush(BG_SURFACE))
        dc.Clear()

        gc = wx.GraphicsContext.Create(dc)
        if not gc:
            return

        top = 14.0
        bot = h - 14.0
        core_h = bot - top
        core_x = 40.0
        core_w = w - 50.0

        # Light water-filled reactor vessel
        gc.SetBrush(wx.Brush(wx.Colour(224, 242, 254)))
        gc.SetPen(wx.Pen(wx.Colour(148, 163, 184), 2))
        gc.DrawRoundedRectangle(core_x, top, core_w, core_h, 6)

        # Cherenkov cyan/blue core glow proportional to power
        if self._power_frac > 0.001:
            alpha = int(35 + 165 * self._power_frac)
            gc.SetBrush(wx.Brush(wx.Colour(14, 165, 233, alpha)))
            gc.SetPen(wx.TRANSPARENT_PEN)
            gc.DrawRoundedRectangle(core_x + 3, top + 3, core_w - 6, core_h - 6, 4)

        # Fuel assembly channels (5 bars)
        n_assemblies = 5
        gap = (core_w - 16) / n_assemblies
        for i in range(n_assemblies):
            ax = core_x + 8 + i * gap + gap * 0.2
            aw = gap * 0.6
            gc.SetBrush(wx.Brush(wx.Colour(255, 255, 255, 210)))
            gc.SetPen(wx.Pen(wx.Colour(100, 116, 139), 1))
            gc.DrawRectangle(ax, top + 6, aw, core_h - 12)

        # Control rod absorber blades
        insertion_frac = 1.0 - self._rod_pos / 100.0
        rod_depth = max(4.0, (core_h - 10) * insertion_frac)
        rod_col = wx.Colour(225, 29, 72) if self._rod_pos < 99.0 else wx.Colour(71, 85, 105)
        for i in range(n_assemblies - 1):
            rx = core_x + 8 + (i + 0.85) * gap
            gc.SetBrush(wx.Brush(rod_col))
            gc.SetPen(wx.Pen(wx.Colour(15, 23, 42), 1))
            gc.DrawRectangle(rx, top + 4, 5, rod_depth)

        # Spider bar
        gc.SetBrush(wx.Brush(wx.Colour(51, 65, 85)))
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.DrawRectangle(core_x + 10, top + 2, core_w - 20, 4)

        # Setpoint dashed blue target line
        set_y = top + (1.0 - self._setpoint / 100.0) * (core_h - 10) + 4
        gc.SetPen(wx.Pen(ACCENT_BLUE, 2, wx.PENSTYLE_SHORT_DASH))
        gc.StrokeLine(core_x + 2, set_y, core_x + core_w - 2, set_y)

        # Left scale ticks (100%, 50%, 0%)
        gc.SetFont(self._font, TXT_MUTED)
        for pct in (100, 50, 0):
            ty = top + (1.0 - pct / 100.0) * core_h
            gc.SetPen(wx.Pen(BORDER_SUBTLE, 1))
            gc.StrokeLine(core_x - 5, ty, core_x, ty)
            lbl = f"{pct}%"
            tw, th = gc.GetTextExtent(lbl)[:2]
            gc.DrawText(lbl, core_x - 8 - tw, ty - th / 2.0)


class KpiCard(wx.Panel):
    """Headline light telemetry card with colored top accent stripe and optional margin bar."""

    def __init__(self, parent, title, init_value="--", accent=ACCENT_BLUE, show_bar=False):
        super().__init__(parent)
        self.SetBackgroundColour(BG_SURFACE)
        self._accent = accent
        self._show_bar = show_bar
        self._bar_frac = 0.0
        self._bar_color = accent

        outer = wx.BoxSizer(wx.VERTICAL)
        border = wx.Panel(self)
        border.SetBackgroundColour(BORDER_SUBTLE)
        b_sizer = wx.BoxSizer(wx.VERTICAL)

        card = wx.Panel(border)
        card.SetBackgroundColour(BG_SURFACE)
        card_sizer = wx.BoxSizer(wx.VERTICAL)

        stripe = wx.Panel(card, size=wx.Size(-1, 3))
        stripe.SetMinSize(wx.Size(-1, 3))
        stripe.SetBackgroundColour(accent)
        card_sizer.Add(stripe, 0, wx.EXPAND)

        v = wx.BoxSizer(wx.VERTICAL)
        self._title_lbl = wx.StaticText(card, label=title)
        self._title_lbl.SetForegroundColour(TXT_MUTED)
        self._title_lbl.SetFont(ui_font(8, semibold=True))

        self._val_lbl = wx.StaticText(card, label=init_value)
        self._val_lbl.SetForegroundColour(TXT_PRIMARY)
        self._val_lbl.SetFont(ui_font(15, bold=True))

        self._sub_lbl = wx.StaticText(card, label="")
        self._sub_lbl.SetForegroundColour(TXT_MUTED)
        self._sub_lbl.SetFont(ui_font(8))

        v.Add(self._title_lbl, 0, wx.BOTTOM, 2)
        v.Add(self._val_lbl, 0, wx.BOTTOM, 2)
        v.Add(self._sub_lbl, 0)

        if show_bar:
            self._bar = wx.Panel(card, size=wx.Size(-1, 5))
            self._bar.SetMinSize(wx.Size(-1, 5))
            self._bar.SetBackgroundStyle(wx.BG_STYLE_PAINT)
            self._bar.Bind(wx.EVT_PAINT, self._paint_bar)
            v.Add(self._bar, 0, wx.EXPAND | wx.TOP, 6)

        card_sizer.Add(v, 1, wx.EXPAND | wx.ALL, 10)
        card.SetSizer(card_sizer)

        b_sizer.Add(card, 1, wx.EXPAND | wx.ALL, 1)
        border.SetSizer(b_sizer)
        outer.Add(border, 1, wx.EXPAND)
        self.SetSizer(outer)

    def UpdateMetric(self, value_str, sub_str="", value_color=None, bar_frac=None, bar_color=None):
        self._val_lbl.SetLabel(value_str)
        if value_color is not None:
            self._val_lbl.SetForegroundColour(value_color)
        self._sub_lbl.SetLabel(sub_str)
        if self._show_bar and bar_frac is not None:
            self._bar_frac = max(0.0, min(1.0, float(bar_frac)))
            if bar_color is not None:
                self._bar_color = bar_color
            self._bar.Refresh()
        self.Layout()

    def _paint_bar(self, event):
        dc = wx.BufferedPaintDC(self._bar)
        w, h = self._bar.GetClientSize()
        dc.SetBackground(wx.Brush(BG_TRACK))
        dc.Clear()
        fill_w = int(w * self._bar_frac)
        if fill_w > 0:
            dc.SetBrush(wx.Brush(self._bar_color))
            dc.SetPen(wx.TRANSPARENT_PEN)
            dc.DrawRectangle(0, 0, fill_w, h)
