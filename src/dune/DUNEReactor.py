#!/usr/bin/env python3

"""DUNE Reactor GUI — Light, Modern Control-Room Interface."""

import csv
import os
import threading
import time
from datetime import datetime

import matplotlib
import numpy as np
import wx

from . import reactor as rct
from .reactorPhysics import N235_0, qDecay, qTotal
from .uiWidgets import (
    ACCENT_AMBER,
    ACCENT_BLUE,
    ACCENT_CYAN,
    ACCENT_GREEN,
    ACCENT_RED,
    ACCENT_RED_DARK,
    ACCENT_ROSE,
    ACCENT_VIOLET,
    BG_CANVAS,
    BG_ELEVATED,
    BG_SURFACE,
    BORDER_SUBTLE,
    TXT_MUTED,
    TXT_ON_ACCENT,
    TXT_PRIMARY,
    TXT_SECONDARY,
    ControlRodMimic,
    KpiCard,
    PillButton,
    SegmentedControl,
    ui_font,
)

matplotlib.use('WXAgg')
matplotlib.rcParams["font.family"] = "sans-serif"
matplotlib.rcParams["font.sans-serif"] = ["Inter", "Noto Sans", "DejaVu Sans"]
from matplotlib.backends.backend_wxagg import FigureCanvasWxAgg as FigCanvas
from matplotlib.backends.backend_wxagg import NavigationToolbar2WxAgg as NavigationToolbar
from matplotlib.figure import Figure
from matplotlib.gridspec import GridSpec


def _format_sim_time(seconds):
    """Format simulation time cleanly for the status header."""
    if seconds >= 3600.0:
        hrs = int(seconds // 3600)
        mins = int((seconds % 3600) // 60)
        secs = seconds % 60.0
        return f"Time: {hrs:02d}:{mins:02d}:{secs:04.1f}"
    if seconds >= 60.0:
        mins = int(seconds // 60)
        secs = seconds % 60.0
        return f"Time: {mins:02d}m {secs:04.1f}s"
    return f"Time: {seconds:.1f} s"


def _format_power(watts):
    """Format power with appropriate unit (W, kW, MW)."""
    abs_w = abs(watts)
    if abs_w >= 1.0e6:
        return f"{watts / 1.0e6:.2f} MW"
    if abs_w >= 1.0e3:
        return f"{watts / 1.0e3:.2f} kW"
    return f"{watts:.1f} W"


def _parse_float(ctrl, fallback):
    try:
        return float(ctrl.GetValue().strip())
    except ValueError:
        return fallback


class CalcFrame(wx.Frame):
    """Main light, modern control-room window for the DUNE nuclear reactor simulator."""

    def __init__(self, parent):
        super().__init__(
            parent,
            id=wx.ID_ANY,
            title="DUNE — Nuclear Reactor Simulator",
            pos=wx.DefaultPosition,
            size=wx.Size(1480, 920),
            style=wx.DEFAULT_FRAME_STYLE | wx.TAB_TRAVERSAL,
        )
        self.SetMinSize(wx.Size(1120, 720))
        self.SetBackgroundColour(BG_CANVAS)

        # Simulation & hardware state
        self.paused = False
        self.scramToggle = False
        self.pwrCtrlToggle = False
        self.coolantCtrlToggle = False
        self.promptCriticalToggle = False
        self.zoom = 20
        self.plotView = "All 6"
        self.csvLoggingEnabled = False
        self.csv_file = None
        self.csv_writer = None
        self.csv_filename = None

        self.ser = initSerial()
        self._arduino_lock = threading.Lock()
        self._arduino_sending = False
        self._sim_lock = threading.Lock()
        self._sim_stop = threading.Event()

        self.duneReactor = rct.DUNEReactor(tstep=0.005)
        self.duneReactor.timeStep()
        self.data = [self.duneReactor.time.copy(), self.duneReactor.storVals.copy()]
        self._valid_points_snap = self.duneReactor.validPoints

        self._build_menu_bar()
        self._build_ui()
        self._sync_initial_inputs()

        self.redraw_timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self.on_redraw_timer, self.redraw_timer)
        self.Bind(wx.EVT_CLOSE, self.exitSim)

        self._sim_thread = threading.Thread(target=self._sim_worker, daemon=True)
        self._sim_thread.start()
        self.redraw_timer.Start(250)
        self.Maximize(True)

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------
    def _build_menu_bar(self):
        menubar = wx.MenuBar()
        file_menu = wx.Menu()
        self.menu_csv_item = file_menu.AppendCheckItem(wx.ID_ANY, "Record CSV Data\tCtrl+L", "Toggle CSV logging")
        exit_item = file_menu.Append(wx.ID_EXIT, "Exit\tCtrl+Q", "Exit DUNE simulator")
        menubar.Append(file_menu, "File")
        self.SetMenuBar(menubar)
        self.Bind(wx.EVT_MENU, self._on_menu_csv, self.menu_csv_item)
        self.Bind(wx.EVT_MENU, self.exitSim, exit_item)

    def _build_ui(self):
        root = wx.BoxSizer(wx.VERTICAL)

        # Colorful top accent bar across entire window
        top_stripe = wx.Panel(self, size=wx.Size(-1, 3))
        top_stripe.SetMinSize(wx.Size(-1, 3))
        top_stripe.SetBackgroundColour(ACCENT_BLUE)
        root.Add(top_stripe, 0, wx.EXPAND)

        root.Add(self._build_header_bar(), 0, wx.EXPAND)

        hdr_div = wx.Panel(self, size=wx.Size(-1, 1))
        hdr_div.SetBackgroundColour(BORDER_SUBTLE)
        root.Add(hdr_div, 0, wx.EXPAND)

        body = wx.BoxSizer(wx.HORIZONTAL)
        body.Add(self._build_sidebar(), 0, wx.EXPAND | wx.LEFT | wx.TOP | wx.BOTTOM, 10)

        right_col = wx.BoxSizer(wx.VERTICAL)
        right_col.Add(self._build_kpi_strip(), 0, wx.EXPAND | wx.BOTTOM, 10)
        right_col.Add(self._build_plot_area(), 1, wx.EXPAND)
        body.Add(right_col, 1, wx.EXPAND | wx.ALL, 10)

        root.Add(body, 1, wx.EXPAND)
        self.SetSizer(root)
        self.Layout()

    def _build_header_bar(self):
        header = wx.Panel(self)
        self._header = header
        header.SetBackgroundColour(BG_SURFACE)
        sizer = wx.BoxSizer(wx.HORIZONTAL)

        # Brand badge
        badge = wx.Panel(header, size=wx.Size(36, 36))
        badge.SetBackgroundColour(ACCENT_BLUE)
        b_sizer = wx.BoxSizer(wx.VERTICAL)
        b_txt = wx.StaticText(badge, label="D")
        b_txt.SetForegroundColour(TXT_ON_ACCENT)
        b_txt.SetFont(ui_font(13, bold=True))
        b_sizer.Add(b_txt, 1, wx.ALIGN_CENTER_HORIZONTAL | wx.TOP, 6)
        badge.SetSizer(b_sizer)
        sizer.Add(badge, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT | wx.TOP | wx.BOTTOM, 10)

        brand_box = wx.BoxSizer(wx.VERTICAL)
        title_lbl = wx.StaticText(header, label="DUNE Reactor Console")
        title_lbl.SetForegroundColour(TXT_PRIMARY)
        title_lbl.SetFont(ui_font(12, bold=True))
        subtitle_lbl = wx.StaticText(header, label="6-Group Point Kinetics · Thermal-Hydraulics · Burnup")
        subtitle_lbl.SetForegroundColour(TXT_MUTED)
        subtitle_lbl.SetFont(ui_font(8))
        brand_box.Add(title_lbl, 0)
        brand_box.Add(subtitle_lbl, 0)
        sizer.Add(brand_box, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT | wx.RIGHT, 12)

        # Reactor status pill
        self.statusPanel = wx.Panel(header)
        self.statusPanel.SetBackgroundColour(ACCENT_AMBER)
        status_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.statusBadge = wx.StaticText(self.statusPanel, label="Subcritical", size=wx.Size(98, -1), style=wx.ALIGN_CENTER_HORIZONTAL)
        self.statusBadge.SetForegroundColour(TXT_ON_ACCENT)
        self.statusBadge.SetFont(ui_font(9, semibold=True))
        status_sizer.Add(self.statusBadge, 0, wx.LEFT | wx.RIGHT | wx.TOP | wx.BOTTOM, 6)
        self.statusPanel.SetSizer(status_sizer)
        sizer.Add(self.statusPanel, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 14)

        # Sim clock
        self.simTimeLabel = wx.StaticText(header, label="Time: 0.0 s")
        self.simTimeLabel.SetForegroundColour(ACCENT_BLUE)
        self.simTimeLabel.SetFont(ui_font(10, bold=True))
        sizer.Add(self.simTimeLabel, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 16)

        # Hardware & optional CSV indicators
        hw_text = "● Arduino Online" if self.ser else "○ Arduino Offline"
        self.arduinoStatusLabel = wx.StaticText(header, label=hw_text)
        self.arduinoStatusLabel.SetForegroundColour(ACCENT_GREEN if self.ser else TXT_MUTED)
        self.arduinoStatusLabel.SetFont(ui_font(8, semibold=True))
        sizer.Add(self.arduinoStatusLabel, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 14)

        self.csvBtn = PillButton(
            header,
            "CSV: Off",
            on_click=self.toggleCSVLogging,
            bg=BG_ELEVATED,
            bg_active=ACCENT_GREEN,
            size=wx.Size(88, 28),
            toggle=True,
            font_size=8,
        )
        self.csvBtn.SetToolTip("Toggle optional CSV data logging to SimulationData/")
        sizer.Add(self.csvBtn, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)

        self.csvStatusLabel = wx.StaticText(header, label="")
        self.csvStatusLabel.SetForegroundColour(TXT_SECONDARY)
        self.csvStatusLabel.SetFont(ui_font(8))
        sizer.Add(self.csvStatusLabel, 0, wx.ALIGN_CENTER_VERTICAL)

        sizer.AddStretchSpacer(1)

        # Speed segmented control
        speed_lbl = wx.StaticText(header, label="Speed")
        speed_lbl.SetForegroundColour(TXT_MUTED)
        speed_lbl.SetFont(ui_font(8, semibold=True))
        sizer.Add(speed_lbl, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)

        self.simSpeedChoices = [("1x", 1), ("10x", 10), ("100x", 100), ("1000x", 1000)]
        self.simSpeedChoice = SegmentedControl(
            header,
            [label for label, _ in self.simSpeedChoices],
            on_change=self._on_speed_segment,
            selected=0,
            height=30,
            item_width=52,
            active_bg=ACCENT_BLUE,
        )
        sizer.Add(self.simSpeedChoice, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 14)

        # Pause button
        self.pausebutton = PillButton(
            header,
            "Pause",
            on_click=self.pauseSim,
            bg=BG_ELEVATED,
            bg_active=ACCENT_AMBER,
            size=wx.Size(88, 32),
            toggle=True,
        )
        sizer.Add(self.pausebutton, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)

        # Emergency SCRAM button
        self.scrambutton = PillButton(
            header,
            "SCRAM",
            on_click=self.SCRAM,
            bg=ACCENT_RED,
            bg_hover=ACCENT_RED_DARK,
            fg=TXT_ON_ACCENT,
            border=ACCENT_RED_DARK,
            size=wx.Size(116, 32),
        )
        sizer.Add(self.scrambutton, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 12)

        header.SetSizer(sizer)
        return header

    def _build_kpi_strip(self):
        strip = wx.BoxSizer(wx.HORIZONTAL)
        self.kpi_power = KpiCard(self, "Thermal Power", "0.0 W", accent=ACCENT_BLUE)
        self.kpi_rho = KpiCard(self, "Reactivity", "-5.000 $", accent=ACCENT_GREEN)
        self.kpi_fuel = KpiCard(self, "Fuel Temperature", "450.0 K", accent=ACCENT_ROSE, show_bar=True)
        self.kpi_cool = KpiCard(self, "Coolant Temperature", "450.0 K", accent=ACCENT_CYAN, show_bar=True)
        self.kpi_poison = KpiCard(self, "Xenon-135 / Burnup", "0.00e+00", accent=ACCENT_VIOLET)

        for idx, card in enumerate((self.kpi_power, self.kpi_rho, self.kpi_fuel, self.kpi_cool, self.kpi_poison)):
            flag = wx.EXPAND | (wx.RIGHT if idx < 4 else 0)
            strip.Add(card, 1, flag, 10)
        return strip

    def _make_card(self, parent, title, accent=ACCENT_BLUE):
        """Create a bordered light card with a colorful header accent dot."""
        outer = wx.Panel(parent)
        outer.SetBackgroundColour(BORDER_SUBTLE)
        outer_sizer = wx.BoxSizer(wx.VERTICAL)

        card = wx.Panel(outer)
        card.SetBackgroundColour(BG_SURFACE)
        card_sizer = wx.BoxSizer(wx.VERTICAL)

        hdr_row = wx.BoxSizer(wx.HORIZONTAL)
        dot = wx.Panel(card, size=wx.Size(4, 14))
        dot.SetMinSize(wx.Size(4, 14))
        dot.SetBackgroundColour(accent)
        hdr_row.Add(dot, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)

        header = wx.StaticText(card, label=title)
        header.SetForegroundColour(TXT_SECONDARY)
        header.SetFont(ui_font(9, bold=True))
        hdr_row.Add(header, 0, wx.ALIGN_CENTER_VERTICAL)
        card_sizer.Add(hdr_row, 0, wx.LEFT | wx.RIGHT | wx.TOP, 12)

        divider = wx.Panel(card, size=wx.Size(-1, 1))
        divider.SetBackgroundColour(wx.Colour(226, 232, 240))
        card_sizer.Add(divider, 0, wx.EXPAND | wx.TOP | wx.BOTTOM, 8)

        body = wx.BoxSizer(wx.VERTICAL)
        card_sizer.Add(body, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 12)
        card.SetSizer(card_sizer)

        outer_sizer.Add(card, 1, wx.EXPAND | wx.ALL, 1)
        outer.SetSizer(outer_sizer)
        return outer, card, body

    def _style_input(self, parent, value, width=90):
        ctrl = wx.TextCtrl(parent, value=value, size=wx.Size(width, 28), style=wx.TE_PROCESS_ENTER)
        ctrl.SetBackgroundColour(BG_SURFACE)
        ctrl.SetForegroundColour(TXT_PRIMARY)
        ctrl.SetFont(ui_font(9, semibold=True))
        return ctrl

    def _build_sidebar(self):
        sidebar = wx.ScrolledWindow(self, size=wx.Size(324, -1), style=wx.VSCROLL)
        sidebar.SetMinSize(wx.Size(324, -1))
        sidebar.SetScrollRate(0, 12)
        sidebar.SetBackgroundColour(BG_CANVAS)
        col = wx.BoxSizer(wx.VERTICAL)

        # --- Card 1: Control Rods ---
        rod_outer, rod_card, rod_body = self._make_card(sidebar, "Control Rod Bank", accent=ACCENT_CYAN)
        rod_row = wx.BoxSizer(wx.HORIZONTAL)

        self.rodMimic = ControlRodMimic(rod_card, on_setpoint=self._on_mimic_setpoint, size=wx.Size(146, 174))
        rod_row.Add(self.rodMimic, 0, wx.RIGHT, 12)

        rod_ctrl = wx.BoxSizer(wx.VERTICAL)
        pos_cap = wx.StaticText(rod_card, label="Withdrawn")
        pos_cap.SetForegroundColour(TXT_MUTED)
        pos_cap.SetFont(ui_font(8, semibold=True))
        self.rodPosOut = wx.StaticText(rod_card, label="0.0 %")
        self.rodPosOut.SetForegroundColour(ACCENT_BLUE)
        self.rodPosOut.SetFont(ui_font(18, bold=True))

        set_cap = wx.StaticText(rod_card, label="Setpoint (%)")
        set_cap.SetForegroundColour(TXT_SECONDARY)
        set_cap.SetFont(ui_font(8))

        set_row = wx.BoxSizer(wx.HORIZONTAL)
        self.rodSetPt = self._style_input(rod_card, "0.0", width=76)
        self.rodSetPt.Bind(wx.EVT_TEXT_ENTER, self.setRodPos)
        rod_apply = PillButton(rod_card, "Set", on_click=self.setRodPos, size=wx.Size(44, 28), font_size=8)
        set_row.Add(self.rodSetPt, 0, wx.RIGHT, 6)
        set_row.Add(rod_apply, 0)

        hint = wx.StaticText(rod_card, label="Drag core or enter %")
        hint.SetForegroundColour(TXT_MUTED)
        hint.SetFont(ui_font(7, italic=True))

        rod_ctrl.Add(pos_cap, 0)
        rod_ctrl.Add(self.rodPosOut, 0, wx.BOTTOM, 14)
        rod_ctrl.Add(set_cap, 0, wx.BOTTOM, 4)
        rod_ctrl.Add(set_row, 0, wx.BOTTOM, 6)
        rod_ctrl.Add(hint, 0)
        rod_row.Add(rod_ctrl, 1, wx.ALIGN_CENTER_VERTICAL)

        rod_body.Add(rod_row, 0, wx.EXPAND)
        col.Add(rod_outer, 0, wx.EXPAND | wx.BOTTOM, 10)

        # --- Card 2: Automatic & Flow Control ---
        mode_outer, mode_card, mode_body = self._make_card(sidebar, "Control Systems", accent=ACCENT_GREEN)

        pwr_lbl = wx.StaticText(mode_card, label="PID Power Controller (MW)")
        pwr_lbl.SetForegroundColour(TXT_SECONDARY)
        pwr_lbl.SetFont(ui_font(8, semibold=True))
        mode_body.Add(pwr_lbl, 0, wx.BOTTOM, 5)

        pwr_row = wx.BoxSizer(wx.HORIZONTAL)
        self.pwrBtn = PillButton(
            mode_card,
            "PID: Off",
            on_click=self.pwrCtrlON,
            bg=BG_ELEVATED,
            bg_active=ACCENT_GREEN,
            size=wx.Size(88, 28),
            toggle=True,
            font_size=8,
        )
        self.pwrSetPt = self._style_input(mode_card, "200.0", width=96)
        self.pwrSetPt.Bind(wx.EVT_TEXT_ENTER, self.setReactorPwr)
        pwr_set_btn = PillButton(mode_card, "Set", on_click=self.setReactorPwr, size=wx.Size(48, 28), font_size=8)
        pwr_row.Add(self.pwrBtn, 0, wx.RIGHT, 8)
        pwr_row.Add(self.pwrSetPt, 1, wx.RIGHT, 6)
        pwr_row.Add(pwr_set_btn, 0)
        mode_body.Add(pwr_row, 0, wx.EXPAND | wx.BOTTOM, 12)

        flow_lbl = wx.StaticText(mode_card, label="Coolant Mass Flow (kg/s)")
        flow_lbl.SetForegroundColour(TXT_SECONDARY)
        flow_lbl.SetFont(ui_font(8, semibold=True))
        mode_body.Add(flow_lbl, 0, wx.BOTTOM, 5)

        flow_row = wx.BoxSizer(wx.HORIZONTAL)
        self.coolantBtn = PillButton(
            mode_card,
            "Auto",
            on_click=self.coolantCtrlON,
            bg=BG_ELEVATED,
            bg_active=ACCENT_CYAN,
            size=wx.Size(88, 28),
            toggle=True,
            font_size=8,
        )
        self.coolantBox = self._style_input(mode_card, "200.0", width=96)
        self.coolantBox.Bind(wx.EVT_TEXT_ENTER, self.coolantSet)
        flow_set_btn = PillButton(mode_card, "Set", on_click=self.coolantSet, size=wx.Size(48, 28), font_size=8)
        flow_row.Add(self.coolantBtn, 0, wx.RIGHT, 8)
        flow_row.Add(self.coolantBox, 1, wx.RIGHT, 6)
        flow_row.Add(flow_set_btn, 0)
        mode_body.Add(flow_row, 0, wx.EXPAND | wx.BOTTOM, 12)

        self.promptJumpBtn = PillButton(
            mode_card,
            "Prompt Jump (+2% Rod)",
            on_click=self.PromptJumpON,
            bg=wx.Colour(254, 242, 242),
            bg_hover=wx.Colour(254, 226, 226),
            border=ACCENT_ROSE,
            fg=ACCENT_RED_DARK,
            size=wx.Size(-1, 32),
            font_size=8,
        )
        self.promptJumpBtn.SetToolTip("Instantly withdraws control rod by 2% (~$0.31 step near midplane)")
        mode_body.Add(self.promptJumpBtn, 0, wx.EXPAND)
        col.Add(mode_outer, 0, wx.EXPAND | wx.BOTTOM, 10)

        # --- Card 3: Isotope Inventory ---
        inv_outer, inv_card, inv_body = self._make_card(sidebar, "Isotope Inventory", accent=ACCENT_VIOLET)
        grid = wx.FlexGridSizer(4, 2, 10, 12)
        grid.AddGrowableCol(0, 1)
        grid.AddGrowableCol(1, 1)

        def _add_inv(label_text):
            box = wx.BoxSizer(wx.VERTICAL)
            lbl = wx.StaticText(inv_card, label=label_text)
            lbl.SetForegroundColour(TXT_MUTED)
            lbl.SetFont(ui_font(8))
            val = wx.StaticText(inv_card, label="--")
            val.SetForegroundColour(TXT_PRIMARY)
            val.SetFont(ui_font(9, bold=True))
            box.Add(lbl, 0)
            box.Add(val, 0)
            grid.Add(box, 1, wx.EXPAND)
            return val

        self.neutronOut = _add_inv("Neutrons [#/cm³]")
        self.decayOut = _add_inv("Decay Heat")
        self.samariumOut = _add_inv("Sm-149 [atoms/cm³]")
        self.burnupOut = _add_inv("Burnup [MWd/kgU]")
        self.u235Out = _add_inv("U-235 [atoms/cm³]")
        self.u238Out = _add_inv("U-238 [atoms/cm³]")
        self.pu239Out = _add_inv("Pu-239 [atoms/cm³]")
        self.fpOut = _add_inv("Fission Prod [#/cm³]")

        inv_body.Add(grid, 0, wx.EXPAND)
        col.Add(inv_outer, 0, wx.EXPAND)

        sidebar.SetSizer(col)
        sidebar.FitInside()
        return sidebar

    def _build_plot_area(self):
        outer = wx.Panel(self)
        outer.SetBackgroundColour(BORDER_SUBTLE)
        outer_sizer = wx.BoxSizer(wx.VERTICAL)

        panel = wx.Panel(outer)
        panel.SetBackgroundColour(BG_SURFACE)
        sizer = wx.BoxSizer(wx.VERTICAL)

        # Plot bar: view switcher + plot tools + history window
        bar = wx.BoxSizer(wx.HORIZONTAL)
        self.viewOptions = ["All 6", "Core", "Burnup"]
        self.viewSwitch = SegmentedControl(
            panel,
            self.viewOptions,
            on_change=self._on_view_change,
            selected=0,
            height=28,
            item_width=64,
            active_bg=ACCENT_BLUE,
        )
        bar.Add(self.viewSwitch, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 12)

        self.btn_home = PillButton(panel, "Reset", on_click=self._on_plot_home, size=wx.Size(56, 26), font_size=8)
        self.btn_pan = PillButton(panel, "Pan", on_click=self._on_plot_pan, size=wx.Size(48, 26), toggle=True, font_size=8)
        self.btn_zoom = PillButton(panel, "Zoom", on_click=self._on_plot_zoom_tool, size=wx.Size(54, 26), toggle=True, font_size=8)
        self.btn_save = PillButton(panel, "Export PNG", on_click=self._on_plot_save, size=wx.Size(82, 26), font_size=8)
        for btn in (self.btn_home, self.btn_pan, self.btn_zoom, self.btn_save):
            bar.Add(btn, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)

        bar.AddStretchSpacer(1)

        zoom_cap = wx.StaticText(panel, label="History Window")
        zoom_cap.SetForegroundColour(TXT_MUTED)
        zoom_cap.SetFont(ui_font(8, semibold=True))
        self.plotZoom = wx.Slider(panel, value=20, minValue=2, maxValue=100, size=wx.Size(140, -1), style=wx.SL_HORIZONTAL)
        self.plotZoom.Bind(wx.EVT_SCROLL, self.setPlotZoom)
        self.zoomLabel = wx.StaticText(panel, label="20%")
        self.zoomLabel.SetForegroundColour(ACCENT_BLUE)
        self.zoomLabel.SetFont(ui_font(9, bold=True))

        bar.Add(zoom_cap, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        bar.Add(self.plotZoom, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        bar.Add(self.zoomLabel, 0, wx.ALIGN_CENTER_VERTICAL)
        sizer.Add(bar, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 10)

        self.init_plot()
        self.canvas = FigCanvas(panel, -1, self.fig)
        self.toolbar = NavigationToolbar(self.canvas)
        self.toolbar.Realize()
        self.toolbar.Hide()

        sizer.Add(self.canvas, 1, wx.EXPAND | wx.ALL, 6)
        panel.SetSizer(sizer)

        outer_sizer.Add(panel, 1, wx.EXPAND | wx.ALL, 1)
        outer.SetSizer(outer_sizer)
        return outer

    def _sync_initial_inputs(self):
        self.pwrSetPt.SetValue("200.0")
        self.rodSetPt.SetValue("0.0")
        self.coolantBox.SetValue(str(round(self.duneReactor.mdotC / 1.e3, 2)))
        self.updateMonitors()

    # ------------------------------------------------------------------
    # Matplotlib Light & Colorful Telemetry Plots
    # ------------------------------------------------------------------
    @staticmethod
    def _style_axis(ax, title, ylabel):
        ax.set_facecolor("#F8FAFC")
        ax.set_title(title, fontsize=10, fontweight="bold", color="#0F172A", pad=14)
        ax.set_ylabel(ylabel, fontsize=8.5, color="#334155")
        ax.set_xlabel("time [s]", fontsize=8, color="#64748B")
        ax.tick_params(axis="both", labelsize=8, colors="#475569")
        ax.yaxis.get_offset_text().set_color("#64748B")
        ax.yaxis.get_offset_text().set_fontsize(8)
        ax.grid(True, linestyle="--", linewidth=0.6, color="#E2E8F0", alpha=0.95)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#CBD5E1")
        ax.spines["bottom"].set_color("#CBD5E1")

    def _build_axes_grid(self):
        self.fig.clear()
        if self.plotView == "Core":
            gs = GridSpec(2, 2, figure=self.fig)
            self.ax_power = self.fig.add_subplot(gs[0, 0])
            self.ax_rho = self.fig.add_subplot(gs[0, 1])
            self.ax_temp = self.fig.add_subplot(gs[1, 0])
            self.ax_poison = self.fig.add_subplot(gs[1, 1])
            self.ax_burnup = None
            self.ax_isotopes = None
        elif self.plotView == "Burnup":
            gs = GridSpec(2, 2, figure=self.fig)
            self.ax_poison = self.fig.add_subplot(gs[0, 0])
            self.ax_burnup = self.fig.add_subplot(gs[0, 1])
            self.ax_isotopes = self.fig.add_subplot(gs[1, :])
            self.ax_power = None
            self.ax_rho = None
            self.ax_temp = None
        else:
            gs = GridSpec(3, 2, figure=self.fig)
            self.ax_power = self.fig.add_subplot(gs[0, 0])
            self.ax_rho = self.fig.add_subplot(gs[0, 1])
            self.ax_temp = self.fig.add_subplot(gs[1, 0])
            self.ax_poison = self.fig.add_subplot(gs[1, 1])
            self.ax_burnup = self.fig.add_subplot(gs[2, 0])
            self.ax_isotopes = self.fig.add_subplot(gs[2, 1])

        legend_kw = dict(
            loc="upper left",
            fontsize=8,
            frameon=True,
            facecolor="#FFFFFF",
            edgecolor="#CBD5E1",
            labelcolor="#0F172A",
        )
        self._active_axes = []

        if self.ax_power is not None:
            self._style_axis(self.ax_power, "Thermal Power", "Power [MW]")
            (self.line_power,) = self.ax_power.plot([], [], color="#2563EB", linewidth=2.1, label="Total Power")
            (self.line_decay,) = self.ax_power.plot([], [], color="#F59E0B", linewidth=1.7, linestyle="--", label="Decay Heat")
            self.ax_power.legend(**legend_kw)
            self._active_axes.append(self.ax_power)

        if self.ax_rho is not None:
            self._style_axis(self.ax_rho, "Total Reactivity", "Reactivity [$]")
            (self.line_rho,) = self.ax_rho.plot([], [], color="#059669", linewidth=2.1)
            self.ax_rho.axhline(y=0.0, color="#64748B", linestyle="--", linewidth=1.0, alpha=0.8)
            self._active_axes.append(self.ax_rho)

        if self.ax_temp is not None:
            self._style_axis(self.ax_temp, "Fuel & Coolant Temperature", "Temperature [K]")
            (self.line_fuel_t,) = self.ax_temp.plot([], [], color="#E11D48", linewidth=2.1, label="Fuel T")
            (self.line_cool_t,) = self.ax_temp.plot([], [], color="#0284C7", linewidth=2.1, label="Coolant T")
            self.ax_temp.legend(**legend_kw)
            self._active_axes.append(self.ax_temp)

        if self.ax_poison is not None:
            self._style_axis(self.ax_poison, "Fission Product Poisons", "Concentration [atoms/cm³]")
            (self.line_xe,) = self.ax_poison.plot([], [], color="#7C3AED", linewidth=2.1, label="Xe-135")
            (self.line_sm,) = self.ax_poison.plot([], [], color="#EA580C", linewidth=2.1, label="Sm-149")
            self.ax_poison.ticklabel_format(style="scientific", axis="y", scilimits=(0, 0))
            self.ax_poison.legend(**legend_kw)
            self._active_axes.append(self.ax_poison)

        if self.ax_burnup is not None:
            self._style_axis(self.ax_burnup, "Core Burnup", "Burnup [MWd/kgU]")
            (self.line_burnup,) = self.ax_burnup.plot([], [], color="#D97706", linewidth=2.1)
            self.ax_burnup.ticklabel_format(style="scientific", axis="y", scilimits=(0, 0))
            self._active_axes.append(self.ax_burnup)

        if self.ax_isotopes is not None:
            self._style_axis(self.ax_isotopes, "Isotope Evolution", "Δ Concentration [atoms/cm³]")
            (self.line_pu,) = self.ax_isotopes.plot([], [], color="#E11D48", linewidth=2.1, label="Pu-239")
            (self.line_fp,) = self.ax_isotopes.plot([], [], color="#475569", linewidth=2.1, label="FP")
            (self.line_u235_burned,) = self.ax_isotopes.plot([], [], color="#059669", linewidth=1.7, linestyle="--", label="U-235 Burned")
            self.ax_isotopes.ticklabel_format(style="scientific", axis="y", scilimits=(0, 0))
            self.ax_isotopes.legend(**legend_kw)
            self._active_axes.append(self.ax_isotopes)

    def init_plot(self):
        self.fig = Figure((8.0, 4.5), dpi=100, facecolor="#FFFFFF", layout="constrained")
        self.fig.get_layout_engine().set(w_pad=0.05, h_pad=0.04, hspace=0.05, wspace=0.05)
        self._build_axes_grid()

    def _on_plot_home(self, _event):
        self.toolbar.home()

    def _on_plot_pan(self, _event):
        if self.btn_zoom.GetValue():
            self.btn_zoom.SetValue(False)
        self.toolbar.pan()

    def _on_plot_zoom_tool(self, _event):
        if self.btn_pan.GetValue():
            self.btn_pan.SetValue(False)
        self.toolbar.zoom()

    def _on_plot_save(self, _event):
        self.toolbar.save_figure(None)

    def _on_view_change(self, _idx, label):
        self.plotView = label
        self._build_axes_grid()
        self.draw_plot()

    def draw_plot(self):
        zoomPercentage = max(0.02, self.zoom / 100.0)
        plotMask = max(1, int(zoomPercentage * len(self.duneReactor.time)))
        valid_len = min(self._valid_points_snap, plotMask, len(self.data[0]))

        raw_t = self.data[0][-valid_len:]
        span_s = float(raw_t[-1] - raw_t[0]) if len(raw_t) > 1 else 0.0
        if span_s >= 7200.0:
            xdata = raw_t / 3600.0
            time_label = "time [hr]"
        elif span_s >= 600.0:
            xdata = raw_t / 60.0
            time_label = "time [min]"
        else:
            xdata = raw_t
            time_label = "time [s]"

        vals = self.data[1]
        pwrdata = vals[13, :][-valid_len:] / 1.e6
        decaydata = vals[14, :][-valid_len:] / 1.e6
        fuelTdata = vals[2, :][-valid_len:]
        coolTdata = vals[3, :][-valid_len:]
        reactivitydata = vals[5, :][-valid_len:]
        xenondata = vals[6, :][-valid_len:]
        samariumdata = vals[7, :][-valid_len:]
        u235_burned = N235_0 - vals[8, :][-valid_len:]
        n239pudata = vals[10, :][-valid_len:]
        nfpdata = vals[11, :][-valid_len:]
        burnupdata = vals[12, :][-valid_len:]

        if self.ax_power is not None:
            self.line_power.set_data(xdata, pwrdata)
            self.line_decay.set_data(xdata, decaydata)
        if self.ax_rho is not None:
            self.line_rho.set_data(xdata, reactivitydata)
        if self.ax_temp is not None:
            self.line_fuel_t.set_data(xdata, fuelTdata)
            self.line_cool_t.set_data(xdata, coolTdata)
        if self.ax_poison is not None:
            self.line_xe.set_data(xdata, xenondata)
            self.line_sm.set_data(xdata, samariumdata)
        if self.ax_burnup is not None:
            self.line_burnup.set_data(xdata, burnupdata)
        if self.ax_isotopes is not None:
            self.line_pu.set_data(xdata, n239pudata)
            self.line_fp.set_data(xdata, nfpdata)
            self.line_u235_burned.set_data(xdata, u235_burned)

        x_min = float(xdata[0])
        x_max = float(xdata[-1]) if len(xdata) > 1 and xdata[-1] > xdata[0] else x_min + 1.0
        for ax in self._active_axes:
            ax.set_xlabel(time_label, fontsize=8, color="#64748B")
            ax.set_xlim(x_min, x_max)
            ax.relim()
            ax.autoscale_view(scalex=False, scaley=True)

        if self.ax_power is not None:
            p_max = float(np.max(pwrdata)) if len(pwrdata) else 1.0e-4
            self.ax_power.set_ylim(0.0, max(1.0e-4, p_max * 1.2))
            self.ax_power.ticklabel_format(style="scientific", axis="y", scilimits=(-2, 3))

        if self.ax_temp is not None:
            t_min = float(min(np.min(fuelTdata), np.min(coolTdata)))
            t_max = float(max(np.max(fuelTdata), np.max(coolTdata)))
            self.ax_temp.set_ylim(min(435.0, t_min - 10.0), max(480.0, t_max + 20.0))

        self.canvas.draw_idle()

    # ------------------------------------------------------------------
    # Simulation Worker, Timers & Event Handlers
    # ------------------------------------------------------------------
    def _sim_worker(self):
        """Run reactor physics stepping off the GUI main thread."""
        while not self._sim_stop.is_set():
            t0 = time.perf_counter()
            if not self.paused:
                with self._sim_lock:
                    self.duneReactor.timeStep()
                    if self.csvLoggingEnabled:
                        self.logDataToCSV()
            elapsed = time.perf_counter() - t0
            self._sim_stop.wait(max(0.001, 0.01 - elapsed))

    def on_redraw_timer(self, event):
        with self._sim_lock:
            zoomPercentage = max(0.02, self.zoom / 100.0)
            plotMask = max(1, int(zoomPercentage * len(self.duneReactor.time)))
            valid_len = min(self.duneReactor.validPoints, plotMask)
            self.data = [
                self.duneReactor.time[-valid_len:].copy(),
                self.duneReactor.storVals[:, -valid_len:].copy(),
            ]
            self._valid_points_snap = valid_len
            if not self.paused:
                self.updateMonitors()
                self.writeToArduino()
        self.draw_plot()

    def pauseSim(self, event):
        self.paused = bool(self.pausebutton.GetValue())
        self.pausebutton.SetLabel("Resume" if self.paused else "Pause")

    def SCRAM(self, event):
        self.scramToggle = not self.scramToggle
        with self._sim_lock:
            self.duneReactor.SCRAM(bool(self.scramToggle))
            self.updateMonitors()
        if self.scramToggle:
            self.scrambutton.SetLabel("Reset SCRAM")
            self.scrambutton.SetColors(bg=ACCENT_RED_DARK, bg_hover=ACCENT_RED)
        else:
            self.scrambutton.SetLabel("SCRAM")
            self.scrambutton.SetColors(bg=ACCENT_RED, bg_hover=ACCENT_RED_DARK)

    def _on_speed_segment(self, idx, _label):
        _, mult = self.simSpeedChoices[idx]
        with self._sim_lock:
            self.duneReactor.setSpeedMultiplier(mult)

    def setSimSpeed(self, event):
        idx = self.simSpeedChoice.GetSelection()
        if 0 <= idx < len(self.simSpeedChoices):
            _, mult = self.simSpeedChoices[idx]
            with self._sim_lock:
                self.duneReactor.setSpeedMultiplier(mult)

    def _on_mimic_setpoint(self, pct):
        self.rodSetPt.SetValue(f"{pct:.1f}")
        with self._sim_lock:
            self.duneReactor.setRodPosition(pct)

    def pwrCtrlON(self, event):
        self.pwrCtrlToggle = bool(self.pwrBtn.GetValue())
        self.pwrBtn.SetLabel("PID: On" if self.pwrCtrlToggle else "PID: Off")
        with self._sim_lock:
            pwrSet = _parse_float(self.pwrSetPt, qTotal(self.duneReactor.S) / 1.e6)
            self.duneReactor.togglePwrCtrl(pwrSet, self.pwrCtrlToggle)

    def coolantCtrlON(self, event):
        self.coolantCtrlToggle = bool(self.coolantBtn.GetValue())
        self.coolantBtn.SetLabel("Manual" if self.coolantCtrlToggle else "Auto")
        with self._sim_lock:
            coolantSet = _parse_float(self.coolantBox, self.duneReactor.mdotC / 1.e3)
            self.duneReactor.toggleCoolantCtrl(coolantSet, self.coolantCtrlToggle)

    def PromptJumpON(self, event):
        self.promptCriticalToggle = True
        with self._sim_lock:
            self.duneReactor.togglePromptJumpMode(True)
            self.updateMonitors()
        print("WARNING: Prompt Jump Mode ACTIVATED - Inserting positive step reactivity (+2% rod)")

    def setReactorPwr(self, event):
        pwrSet = _parse_float(self.pwrSetPt, None)
        if pwrSet is not None and self.pwrCtrlToggle:
            with self._sim_lock:
                self.duneReactor.togglePwrCtrl(pwrSet)

    def setRodPos(self, event):
        enteredVal = _parse_float(self.rodSetPt, None)
        if enteredVal is not None:
            clamped = float(np.clip(enteredVal, 0.0, 100.0))
            with self._sim_lock:
                self.duneReactor.setRodPosition(clamped)
                self.rodMimic.SetState(self.duneReactor.S[9], clamped, qTotal(self.duneReactor.S) / 1.e6)

    def setPlotZoom(self, event):
        self.zoom = int(self.plotZoom.GetValue())
        self.zoomLabel.SetLabel(f"{self.zoom}%")
        self.draw_plot()

    def rodSlideSet(self, event):
        enteredVal = _parse_float(self.rodSetPt, 0.0)
        with self._sim_lock:
            self.duneReactor.setRodPosition(float(enteredVal))

    def coolantSet(self, event):
        coolantSet = _parse_float(self.coolantBox, None)
        if coolantSet is None:
            return
        with self._sim_lock:
            if self.coolantCtrlToggle:
                self.duneReactor.toggleCoolantCtrl(coolantSet)
            else:
                self.duneReactor.setCoolantRate(coolantSet * 1.e3)

    def updateMonitors(self):
        S = self.duneReactor.S
        rho_val = self.duneReactor.reactivity
        total_w = float(qTotal(S))
        decay_w = float(qDecay(S))
        flow_kgs = self.duneReactor.mdotC / 1.e3

        self.rodPosOut.SetLabel(f"{S[9]:.1f} %")
        self.rodMimic.SetState(S[9], self.duneReactor.rodSetPoint, total_w / 1.e6)

        # Headline KPI cards
        self.kpi_power.UpdateMetric(_format_power(total_w), f"Decay: {_format_power(decay_w)}", value_color=ACCENT_BLUE)

        rho_col = ACCENT_GREEN if abs(rho_val) < 0.05 else (ACCENT_RED if self.duneReactor.scramToggle else ACCENT_CYAN)
        rho_sub = "Prompt Critical!" if rho_val >= 1.0 else ("Critical" if abs(rho_val) < 0.01 else ("Supercritical" if rho_val > 0 else "Subcritical"))
        self.kpi_rho.UpdateMetric(f"{rho_val:+.4f} $", rho_sub, value_color=rho_col)

        fuel_frac = (S[7] - 450.0) / (1700.0 - 450.0)
        fuel_col = ACCENT_RED if S[7] > 1400.0 else (ACCENT_AMBER if S[7] > 1000.0 else ACCENT_ROSE)
        self.kpi_fuel.UpdateMetric(f"{S[7]:.1f} K", "Limit: 1700 K", bar_frac=fuel_frac, bar_color=fuel_col)

        cool_frac = (S[8] - 450.0) / (700.0 - 450.0)
        cool_col = ACCENT_RED if S[8] > 650.0 else ACCENT_CYAN
        self.kpi_cool.UpdateMetric(f"{S[8]:.1f} K", f"Flow: {flow_kgs:.1f} kg/s · Lim 700 K", bar_frac=cool_frac, bar_color=cool_col)

        self.kpi_poison.UpdateMetric(f"{S[11]:.2e}", f"Burnup: {S[19]:.2e} MWd/kgU", value_color=ACCENT_VIOLET)

        # Inventory card
        self.neutronOut.SetLabel(f"{S[0]:.2e}")
        self.decayOut.SetLabel(_format_power(decay_w))
        self.samariumOut.SetLabel(f"{S[14]:.2e}")
        self.burnupOut.SetLabel(f"{S[19]:.2e}")
        self.u235Out.SetLabel(f"{S[15]:.3e}")
        self.u238Out.SetLabel(f"{S[16]:.3e}")
        self.pu239Out.SetLabel(f"{S[17]:.2e}")
        self.fpOut.SetLabel(f"{S[18]:.2e}")

        self.simTimeLabel.SetLabel(_format_sim_time(float(self.duneReactor.t[-1])))

        # Status badge
        if self.duneReactor.scramToggle:
            self.statusBadge.SetLabel("SCRAM Active")
            self.statusPanel.SetBackgroundColour(ACCENT_RED)
        elif abs(rho_val) < 0.01:
            self.statusBadge.SetLabel("Critical")
            self.statusPanel.SetBackgroundColour(ACCENT_GREEN)
        elif rho_val >= 0.01:
            self.statusBadge.SetLabel("Supercritical")
            self.statusPanel.SetBackgroundColour(ACCENT_BLUE)
        else:
            self.statusBadge.SetLabel("Subcritical")
            self.statusPanel.SetBackgroundColour(ACCENT_AMBER)
        self.statusPanel.Layout()
        self.statusPanel.Refresh()

        if not self.coolantCtrlToggle:
            self.coolantBox.SetValue(str(round(flow_kgs, 2)))

    # ------------------------------------------------------------------
    # Arduino & Optional CSV Logging
    # ------------------------------------------------------------------
    def writeToArduino(self):
        """Write rod, power, coolant, and SCRAM status to Arduino without blocking the GUI thread."""
        if not self.ser or self._arduino_sending:
            return
        rod_pos = self.duneReactor.S[9]
        power_mw = qTotal(self.duneReactor.S) / 1.e6
        flow_gs = self.duneReactor.mdotC
        scram_active = self.duneReactor.scramToggle

        def _send():
            with self._arduino_lock:
                self._arduino_sending = True
                try:
                    rodWriteOut = min(max(abs((rod_pos / 50.) * 160.), 5.0), 140.0)
                    self.ser.write(("r" + str(rodWriteOut)).encode())
                    time.sleep(0.1)

                    maxPwr = 600.
                    normPwr = min(250. * abs(power_mw / maxPwr), 250.0)
                    self.ser.write(("p" + str(int(normPwr))).encode())
                    time.sleep(0.1)

                    minFlow = 200.e3
                    maxFlow = 1200.e3
                    currentFlow = min(max(flow_gs, minFlow), maxFlow)
                    motorSpeed = int(20 + (currentFlow - minFlow) / (maxFlow - minFlow) * 160)
                    self.ser.write(("c" + str(motorSpeed)).encode())
                    time.sleep(0.1)

                    scramValue = 1 if scram_active else 0
                    self.ser.write(("s" + str(int(scramValue))).encode())
                    time.sleep(0.1)
                finally:
                    self._arduino_sending = False

        threading.Thread(target=_send, daemon=True).start()

    def _on_menu_csv(self, _event):
        self.csvBtn.SetValue(self.menu_csv_item.IsChecked())
        self.toggleCSVLogging(None)

    def toggleCSVLogging(self, event):
        """Enable or disable optional CSV logging on user request."""
        enabled = bool(self.csvBtn.GetValue())
        if hasattr(self, "menu_csv_item"):
            self.menu_csv_item.Check(enabled)
        with self._sim_lock:
            self.csvLoggingEnabled = enabled
            if enabled:
                self.initCSVLogging()
                self.csvBtn.SetLabel("CSV: Rec")
            else:
                self.closeCSVLogging()
                self.csvBtn.SetLabel("CSV: Off")
                self.csvStatusLabel.SetLabel("")
                self._header.Layout()

    def initCSVLogging(self):
        """Initialize CSV file for logging simulation data."""
        if self.csv_file and not self.csv_file.closed:
            return
        self.csv_folder = "SimulationData"
        if not os.path.exists(self.csv_folder):
            os.makedirs(self.csv_folder)

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self.csv_filename = os.path.join(self.csv_folder, f"reactor_sim_{timestamp}.csv")

        self.csv_file = open(self.csv_filename, 'w', newline='')
        self.csv_writer = csv.writer(self.csv_file)
        self.csv_writer.writerow([
            'Time(s)', 'Neutron_Density(#/cc)', 'Power(MW)',
            'Reactivity($)', 'Fuel_Temp(K)', 'Coolant_Temp(K)',
            'Flow_Rate(kg/s)', 'Rod_Position(%)',
            'Xe-135(atoms/cc)', 'Sm-149(atoms/cc)',
            'Burnup(MWd/kgU)', 'U-235(atoms/cc)', 'U-238(atoms/cc)',
            'Pu-239(atoms/cc)', 'FP(atoms/cc)',
        ])
        self.log_interval = 0.5
        self.last_log_time = float(self.duneReactor.t[-1]) - self.log_interval
        self.csvStatusLabel.SetLabel(os.path.basename(self.csv_filename))
        self._header.Layout()
        print(f"CSV logging initialized: {self.csv_filename}")

    def logDataToCSV(self):
        """Log current simulation data to CSV file every 0.5 simulated seconds."""
        if self.csvLoggingEnabled and self.csv_writer:
            time_val = self.duneReactor.t[-1]
            if time_val - self.last_log_time >= self.log_interval:
                S = self.duneReactor.S
                self.csv_writer.writerow([
                    time_val, S[0], qTotal(S) / 1.e6,
                    self.duneReactor.reactivity, S[7], S[8],
                    self.duneReactor.mdotC / 1.e3, S[9],
                    S[11], S[14], S[19], S[15], S[16], S[17], S[18],
                ])
                self.last_log_time = time_val

    def closeCSVLogging(self):
        if self.csv_file and not self.csv_file.closed:
            self.csv_file.close()
            print(f"CSV file saved: {self.csv_filename}")
        self.csv_file = None
        self.csv_writer = None

    def exitSim(self, event):
        self._sim_stop.set()
        if hasattr(self, 'redraw_timer') and self.redraw_timer.IsRunning():
            self.redraw_timer.Stop()
        if hasattr(self, '_sim_thread') and self._sim_thread.is_alive():
            self._sim_thread.join(timeout=1.0)
        with self._sim_lock:
            self.closeCSVLogging()
        self.Destroy()


def initSerial():
    from sys import platform as _platform

    import serial
    from serial.tools import list_ports

    ser = None
    print("Platform " + _platform + " detected.")
    print("Attempting to establish connection with arduino.")
    port_candidates = []
    if _platform in ("linux", "linux2"):
        port_candidates.extend(["/dev/ttyACM" + str(i) for i in range(10)])
        port_candidates.extend(["/dev/ttyUSB" + str(i) for i in range(10)])
    elif _platform in ("windows", "win32", "win64"):
        port_candidates.extend(["COM" + str(i) for i in range(1, 11)])
    elif _platform == "darwin":
        port_candidates.extend(["/dev/cu.usbmodem14" + str(i + 10) for i in range(10)])

    port_candidates.extend([p.device for p in list_ports.comports()])

    tried = set()
    for port in port_candidates:
        if port in tried:
            continue
        tried.add(port)
        try:
            print("Attempting handshake with arduino on " + port + " :9600")
            ser = serial.Serial(port, 9600, timeout=2)
            time.sleep(3)
            break
        except Exception as exc:
            print("Connection failed on " + port + " because " + str(exc))
            ser = None
    if not ser:
        print("Arduino Not Detected.  Running without serial connection")
        return None
    print("Connection to Arduino Established on " + ser.port)
    return ser


def main():
    app = wx.App(False)
    frame = CalcFrame(None)
    frame.Show(True)
    app.MainLoop()


if __name__ == "__main__":
    main()
