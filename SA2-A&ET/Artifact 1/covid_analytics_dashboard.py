# -*- coding: utf-8 -*-
"""Deep-Graphite Research Suite — COVID-19 (high-density, scientific clarity)."""
import ctypes

# Windows: tell the OS we're DPI-aware up front so Tk + Matplotlib text isn't blurry on scaled displays.
ctypes.windll.shcore.SetProcessDpiAwareness(1)  # sharp text — first on Windows

import math
import os
import tkinter as tk
import tkinter.messagebox as tkmsg
import tkinter.ttk as ttk
from typing import Any, cast

import matplotlib

matplotlib.use("TkAgg")

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from mpl_toolkits.axes_grid1 import make_axes_locatable

import numpy as np
import pandas as pd

# --- Visual language (everything else keys off these) -----------------------------
FONT_FAMILY = "Arial"

BG_DEEP = "#0A0A0A"
FACE_PANEL = "#111111"
C_GRID = "#2C2C2C"
C_TEXT_DIM = "#B0B0B0"
C_TEXT = "#FFFFFF"
C_BORDER = "#3A3A3A"
C_GHOST_EDGE = "#757575"
EMERALD = "#2ECC71"
AZURE_BLUE = "#3498DB"

VIOLIN_COLORS = [AZURE_BLUE, EMERALD, "#2980B9", "#1ABC9C", "#95A5A6", "#7F8C8D"]

# Charts intentionally ignore window resize: same inch size every time = predictable layout & exports.
# Pixel width/height are what we hand to the Tk canvas widget.
CHART_FIXED_DPI = 100.0
CHART_FIXED_WIDTH_IN = 9.5
CHART_FIXED_HEIGHT_IN = 6.0
CHART_FIXED_PX_W = max(320, int(CHART_FIXED_WIDTH_IN * CHART_FIXED_DPI))
CHART_FIXED_PX_H = max(240, int(CHART_FIXED_HEIGHT_IN * CHART_FIXED_DPI))
CHART_FONT_SCALE = 1.0

# Headroom for titles: multiline titles need a lower `top` in subplots_adjust or the first line gets eaten.
PANEL_TITLE_TOP = 0.84
PANEL_TITLE_FONTSIZE = 9.6
PANEL_TITLE_PAD = 11.0


def _fs_scale(text_obj: Any, factor: float) -> float:
    raw = text_obj.get_fontsize()
    if type(raw) in (int, float):
        return float(raw) * factor
    try:
        return float(raw) * factor
    except (TypeError, ValueError):
        return 10.0 * factor


# Matplotlib defaults once; all figures inherit this dark-lab look without repeating kwargs.
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "figure.facecolor": BG_DEEP,
    "axes.facecolor": FACE_PANEL,
    "axes.edgecolor": C_BORDER,
    "axes.labelcolor": C_TEXT_DIM,
    "axes.titlecolor": C_TEXT,
    "axes.titlesize": 10,
    "axes.titleweight": "bold",
    "axes.labelsize": 9,
    "axes.linewidth": 0.55,
    "xtick.color": C_TEXT_DIM,
    "ytick.color": C_TEXT_DIM,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "text.color": C_TEXT,
    "grid.color": C_GRID,
    "grid.linestyle": ":",
    "grid.linewidth": 0.45,
    "grid.alpha": 0.42,
})

def load_data() -> pd.DataFrame:
    """Load the bundled CSV; we strip header whitespace because real-world files are messy."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "country_wise_latest.csv")
    df = pd.read_csv(path)
    df.columns = [c.strip() for c in df.columns]
    df = df.dropna(subset=["Country/Region", "Confirmed"])
    # Coerce metrics to numbers quietly — blanks become zero so plots don't explode mid-draw.
    for col in ["Confirmed", "Deaths", "Recovered", "Active",
                "New cases", "Deaths / 100 Cases",
                "Recovered / 100 Cases", "1 week % increase"]:
        if col in df.columns:
            coerced = cast(pd.Series, pd.to_numeric(df[col], errors="coerce"))
            df[col] = coerced.fillna(0)
    return df


class CovidAnalyticsDashboard:
    """Main window: sidebar (KPIs + filter) + tabbed charts. One dataframe slice drives everything."""

    # Layout tuning — tweak these if the window feels cramped on your machine
    HEADER_H = 46
    FOOTER_H = 50
    SIDEBAR_W = 362
    STAGE_PAD_ALL = 15

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Deep-Graphite Research Suite — COVID-19")
        self.root.configure(bg=BG_DEEP)
        self.root.state("zoomed")
        self.root.minsize(960, 680)

        self.df = load_data()
        self._page_figures: list[Any] = []
        self._page_canvases: list[FigureCanvasTkAgg] = []
        self._notebook: ttk.Notebook | None = None
        self._tab_frames: list[tk.Frame] = []
        self.focus_var = tk.StringVar(value="All")
        self._kpi_value_labels: list[tk.Label] = []
        self._sidebar_outer: tk.Frame | None = None

        self._build_header()
        self._build_body()
        self._build_footer()

        self.root.update_idletasks()
        self.root.update()
        self._draw_charts()

    def _effective_df(self) -> pd.DataFrame:
        # Single source of truth for "what the user is looking at" — every chart pulls from here.
        r = self.focus_var.get().strip()
        if not r or r == "All":
            return self.df
        if "WHO Region" not in self.df.columns:
            return self.df
        mask = cast(pd.Series, self.df["WHO Region"]).astype(str) == str(r)
        return self.df.loc[mask].copy()

    def _regions_for_combo(self) -> list[str]:
        if "WHO Region" not in self.df.columns:
            return ["All"]
        parts = sorted(
            cast(pd.Series, self.df["WHO Region"]).dropna().astype(str).unique(),
            key=str.lower,
        )
        return ["All"] + cast(list[str], parts)

    def _build_header(self):
        hdr = tk.Frame(self.root, bg=BG_DEEP, height=self.HEADER_H)
        hdr.pack(fill="x", side="top")
        hdr.pack_propagate(False)
        tk.Label(
            hdr,
            text=("DEEP–GRAPHITE RESEARCH SUITE · GLOBAL COVID-19 SIGNAL ANALYSIS"),
            bg=BG_DEEP,
            fg=C_TEXT,
            font=(FONT_FAMILY, 13, "bold"),
            anchor="center",
        ).pack(expand=True, fill="both")
        tk.Frame(self.root, bg=C_BORDER, height=1).pack(fill="x")

    def _build_body(self):
        body = tk.Frame(self.root, bg=BG_DEEP)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=0)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        self._build_sidebar(body)
        self._build_stage(body)

    # --- Left column: headline stats that always match the active chart scope ----------
    def _kpis_tuple(self, dfi: pd.DataFrame) -> list[tuple[str, str, str]]:
        tc = int(np.nansum(dfi["Confirmed"].to_numpy(dtype=np.float64)))
        td = int(np.nansum(dfi["Deaths"].to_numpy(dtype=np.float64)))
        rate = (td / tc * 100.0) if tc else 0.0
        zones = (
            int(cast(pd.Series, dfi["WHO Region"]).dropna().nunique())
            if ("WHO Region" in dfi.columns and len(dfi))
            else "—"
        )
        return [
            ("TOTAL CONFIRMED", f"{tc:,}",
             "Cumulative confirmed in current scope"),
            ("TOTAL DEATHS", f"{td:,}",
             "Cumulative deaths in current scope"),
            ("AGGREGATE MORTALITY", f"{rate:.2f}%",
             "Deaths ÷ confirmed (scope aggregate)"),
            ("REPORTING ZONES", str(zones),
             "Distinct WHO regions in scope"),
        ]

    def _build_sidebar(self, parent):
        # Fixed width so the right side always gets the leftover space for plots.
        self._sidebar_outer = tk.Frame(
            parent,
            bg=BG_DEEP,
            width=self.SIDEBAR_W,
            highlightbackground=C_BORDER,
            highlightthickness=1,
        )
        sb = cast(tk.Frame, self._sidebar_outer)
        sb.grid(row=0, column=0, sticky="nsew")
        sb.pack_propagate(False)
        sb.grid_propagate(False)

        tk.Label(sb, text="KEY PARAMETERS",
                 bg=BG_DEEP, fg=C_TEXT_DIM,
                 font=(FONT_FAMILY, 8, "bold"),
                 anchor="w", padx=22).pack(fill="x", pady=(24, 12))

        self._populate_kpis(sb)

        fr = tk.Frame(sb, bg=BG_DEEP)
        fr.pack(fill="x", padx=18, pady=(12, 4))
        tk.Label(fr, text="FOCUS MODE (WHO region)",
                 bg=BG_DEEP, fg=C_TEXT_DIM,
                 font=(FONT_FAMILY, 8, "bold"), anchor="w").pack(fill="x")
        # The only "query" the user has: everything downstream reacts when this changes.
        self._focus_combo = ttk.Combobox(
            fr,
            textvariable=self.focus_var,
            state="readonly",
            font=(FONT_FAMILY, 10),
            width=30,
            values=self._regions_for_combo(),
        )
        self._focus_combo.current(0)
        self._focus_combo.bind("<<ComboboxSelected>>", lambda _e=None: self._focus_changed())
        self._focus_combo.pack(fill="x", pady=(6, 0))

        # Tiny provenance line — markers know which file they're tied to.
        tk.Label(sb,
                 text="Source: Johns Hopkins / WHO · country_wise_latest.csv",
                 bg=BG_DEEP, fg="#5C5C5C",
                 font=(FONT_FAMILY, 7),
                 anchor="w", padx=22
                 ).pack(side="bottom", pady=16, fill="x")

    def _populate_kpis(self, sidebar: tk.Frame):
        # KPI rows are rebuilt wholesale on reload; we tag frames so we only nuke our own widgets.
        for slave in sidebar.pack_slaves():
            if getattr(slave, "_kpi_row_marker", False):
                slave.destroy()
        self._kpi_value_labels = []
        for h, val, sub in self._kpis_tuple(self._effective_df()):
            self._kpi_value_labels.append(self._kpi_section(sidebar, h, val, sub))

    def _kpi_section(self, sidebar: tk.Frame, label: str, value: str, sub: str) -> tk.Label:
        wrap = tk.Frame(sidebar, bg=BG_DEEP)
        wrap._kpi_row_marker = True  # type: ignore[attr-defined]
        wrap.pack(fill="x", padx=18, pady=(0, 8))

        tk.Label(wrap, text=label, bg=BG_DEEP, fg=C_TEXT_DIM,
                 font=(FONT_FAMILY, 8, "bold"), anchor="w").pack(fill="x")
        vl = tk.Label(wrap, text=value, bg=BG_DEEP, fg=EMERALD,
                      font=(FONT_FAMILY, 22, "bold"), anchor="w")
        vl.pack(fill="x", pady=(2, 0))
        tk.Label(wrap, text=sub, bg=BG_DEEP, fg="#6F6F6F",
                 font=(FONT_FAMILY, 7), anchor="w").pack(fill="x")
        tk.Frame(wrap, bg=C_BORDER, height=1).pack(fill="x", pady=(8, 0))
        return vl

    def _refresh_only_values(self):
        for vl, (_, v, _) in zip(
                self._kpi_value_labels, self._kpis_tuple(self._effective_df())):
            vl.config(text=v)

    def _focus_changed(self):
        self._refresh_only_values()
        self._draw_charts()

    def _build_stage(self, parent):
        # Chart land: notebook tabs, each page gets its own matplotlib canvas later.
        self.stage = tk.Frame(parent, bg=BG_DEEP)
        self.stage.grid(row=0, column=1, sticky="nsew")
        self.stage.columnconfigure(0, weight=1)
        self.stage.rowconfigure(0, weight=1)
        self.stage.pack_propagate(False)

        self.chart_frame = tk.Frame(self.stage, bg=BG_DEEP)
        self.chart_frame.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=self.STAGE_PAD_ALL,
            pady=self.STAGE_PAD_ALL,
        )
        self.chart_frame.rowconfigure(0, weight=1)
        self.chart_frame.columnconfigure(0, weight=1)

        # Default "clam" lets us recolour notebook tabs; vanilla Win32 theme ignores a lot of this.
        style = ttk.Style()
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("TNotebook", background=BG_DEEP, borderwidth=0)
        style.configure(
            "TNotebook.Tab",
            background="#141414",
            foreground=C_TEXT_DIM,
            padding=[14, 6],
            font=(FONT_FAMILY, 9),
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", FACE_PANEL)],
            foreground=[("selected", C_TEXT)],
        )

        self._notebook = ttk.Notebook(self.chart_frame)
        self._notebook.grid(row=0, column=0, sticky="nsew")
        tab_labels = (
            "Impact",
            "Distribution",
            "Correlation",
            "Composition",
        )
        self._tab_frames = []
        for title in tab_labels:
            page = tk.Frame(self._notebook, bg=BG_DEEP)
            page.rowconfigure(0, weight=1)
            page.columnconfigure(0, weight=1)
            self._notebook.add(page, text=title)
            self._tab_frames.append(page)

    def _build_footer(self):
        # Flat buttons + hover states so it feels a bit less "stock tk".
        tk.Frame(self.root, bg=C_BORDER, height=1).pack(fill="x")
        bar = tk.Frame(self.root, bg=BG_DEEP, height=self.FOOTER_H)
        bar.pack(fill="x", side="bottom")
        bar.pack_propagate(False)

        for txt, cb in (
            ("Save PNG (300 DPI)", self._action_save),
            ("Reload CSV", self._action_refresh),
            ("Methods & layout", self._action_info),
        ):
            bt = tk.Button(
                bar,
                text=txt,
                command=cb,
                bg="#121212",
                fg=C_TEXT_DIM,
                font=(FONT_FAMILY, 9),
                relief="flat",
                bd=0,
                padx=18,
                pady=10,
                cursor="hand2",
                activebackground="#1F1F1F",
                activeforeground=EMERALD,
            )
            bt.pack(side="left", padx=8, pady=8)
            bt.bind("<Enter>", lambda e, b=bt: b.config(fg=EMERALD, bg="#1A1A1A"))
            bt.bind("<Leave>", lambda e, b=bt: b.config(fg=C_TEXT_DIM, bg="#121212"))

        tk.Label(bar,
                 text="Export: PNG 300 DPI · Helvetica fallback if Arial unavailable",
                 bg=BG_DEEP,
                 fg="#4A5058",
                 font=(FONT_FAMILY, 8)).pack(side="right", padx=14)

    @staticmethod
    def _country_is_us(name: object) -> bool:
        s = str(name).strip().upper()
        return s in ("US", "USA", "UNITED STATES")

    # --- Rebuild all four tab figures (cheap enough for this dataset; keeps code simple) ---
    def _draw_charts(self):
        self.root.update_idletasks()

        # Clean slate: embedded Tk closes get fussy if we leave old figures hanging around.
        for c in self._page_canvases:
            try:
                c.get_tk_widget().destroy()
            except tk.TclError:
                pass
        self._page_canvases.clear()
        for f in self._page_figures:
            plt.close(f)
        self._page_figures.clear()

        dpi = CHART_FIXED_DPI
        w_in = CHART_FIXED_WIDTH_IN
        h_in = CHART_FIXED_HEIGHT_IN
        px_w = CHART_FIXED_PX_W
        px_h = CHART_FIXED_PX_H
        font_scale = CHART_FONT_SCALE

        dfi = self._effective_df()
        # Same four stories every time; margins differ because violin x-labels eat the bottom.
        plotters = (
            self._plot_impact,
            self._plot_violin_swarm,
            self._plot_correlation,
            self._plot_composition,
        )
        margins = (
            dict(left=0.10, right=0.96, top=PANEL_TITLE_TOP, bottom=0.12),
            dict(left=0.10, right=0.96, top=PANEL_TITLE_TOP, bottom=0.18),
            dict(left=0.10, right=0.92, top=PANEL_TITLE_TOP, bottom=0.11),
            dict(left=0.04, right=0.96, top=PANEL_TITLE_TOP, bottom=0.06),
        )

        for page, plot_fn, mar in zip(self._tab_frames, plotters, margins):
            # One figure per tab; sizes are fixed so we never fight Tk resize glitches.
            fig, ax = plt.subplots(
                1,
                1,
                figsize=(w_in, h_in),
                facecolor=BG_DEEP,
                dpi=dpi,
            )
            fig.subplots_adjust(**mar)
            plot_fn(ax, dfi)
            ax.title.set_fontsize(_fs_scale(ax.title, font_scale))
            ax.xaxis.label.set_fontsize(_fs_scale(ax.xaxis.label, font_scale))
            ax.yaxis.label.set_fontsize(_fs_scale(ax.yaxis.label, font_scale))
            ax.tick_params(labelsize=8.5 * font_scale)

            canvas = FigureCanvasTkAgg(fig, master=page)
            canvas.draw()
            wig = canvas.get_tk_widget()
            wig.configure(width=px_w, height=px_h)
            # Centered: maximising the window won't stretch the plot — you get letterboxing instead.
            wig.place(in_=page, relx=0.5, rely=0.5, anchor="center")
            self._page_figures.append(fig)
            self._page_canvases.append(canvas)

    def _panel_title_text(self, ax, line_main: str, line_sub: str | None = None) -> Any:
        # Two lines read better than one long em-dash title on a narrow figure.
        text = line_main if not line_sub else f"{line_main}\n{line_sub}"
        t = ax.set_title(
            text,
            color=C_TEXT,
            fontsize=PANEL_TITLE_FONTSIZE,
            fontweight="bold",
            pad=PANEL_TITLE_PAD,
            loc="center",
        )
        t.set_ma("center")

    def _ax_base(self, ax, line_main: str, line_sub: str | None = None):
        # Shared look for the three "axes with grid" panels — composition rolls its own later.
        ax.set_facecolor(FACE_PANEL)
        self._panel_title_text(ax, line_main, line_sub)
        ax.tick_params(colors=C_TEXT_DIM, labelsize=8)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(C_BORDER)
        ax.spines["bottom"].set_color(C_BORDER)
        ax.grid(True, alpha=0.42)

    def _plot_impact(self, ax, dfi: pd.DataFrame):
        # Who's biggest? Horizontal bars read fastest for country names.
        self._ax_base(ax, "Impact · Top 10 countries", "confirmed cumulative")
        if len(dfi) == 0:
            ax.text(
                0.5,
                0.5,
                "No observational units",
                ha="center",
                va="center",
                transform=ax.transAxes,
                color=C_TEXT_DIM,
                fontsize=9,
            )
            return

        ser = cast(
            pd.Series,
            dfi.groupby("Country/Region", observed=True)["Confirmed"].sum(),
        ).nlargest(10)
        if ser.empty:
            ax.text(
                0.5,
                0.5,
                "No records",
                transform=ax.transAxes,
                ha="center",
                va="center",
                color=C_TEXT_DIM,
            )
            return

        sdf = cast(pd.DataFrame, ser.reset_index()).sort_values("Confirmed", ascending=True)
        labs = sdf["Country/Region"].astype(str).to_numpy()
        vals = cast(np.ndarray, sdf["Confirmed"].to_numpy(dtype=np.float64)) / 1e6

        y = np.arange(len(labs))
        for i in range(len(labs)):
            v = float(vals[i])
            us = self._country_is_us(labs[i])
            # US gets solid fill; everyone else is a ghost hatch so comparison stays honest.
            ax.barh(
                i,
                v,
                height=0.64,
                color=(EMERALD if us else (0.0, 0.0, 0.0, 0.0)),
                edgecolor=(EMERALD if us else C_GHOST_EDGE),
                linewidth=(1.5 if us else 1.05),
                zorder=2,
                hatch=None if us else "/////",
            )

        ax.set_yticks(y)
        ax.set_yticklabels(list(labs), fontsize=8, color=C_TEXT)
        ax.set_xlabel("Confirmed (millions)", color=C_TEXT_DIM, fontsize=8.8)
        ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.2f}"))
        xmax = float(np.nanmax(vals)) if len(vals) else 1.0
        ax.set_xlim(0, max(xmax * 1.34, 0.06))
        for i, v in enumerate(vals.astype(float)):
            ax.text(float(v) + xmax * 0.0125, float(i),
                    f"{v:.2f}M", va="center", ha="left", color=C_TEXT_DIM, fontsize=7.4,
                    clip_on=False)

    def _plot_violin_swarm(self, ax, dfi: pd.DataFrame):
        # Shape of mortality per region + actual countries as jittered dots (needs ≥2 points per violin).
        self._ax_base(ax, "Distribution · Mortality %", "by WHO region")
        col = "Deaths / 100 Cases"
        if ("WHO Region" not in dfi.columns) or (col not in dfi.columns) or len(dfi) == 0:
            ax.text(0.5, 0.5, "Required columns missing",
                    transform=ax.transAxes, ha="center", va="center", color=C_TEXT_DIM)
            return

        # Order regions by how much case mass they carry — feels more "epidemic relevant" than alphabetical.
        order = cast(
            list[str],
            cast(pd.Series,
                 dfi.groupby("WHO Region", observed=True)["Confirmed"].sum(),
                 ).sort_values(ascending=False).index.astype(str).tolist(),
        )

        data: list[np.ndarray[Any, Any]] = []
        labs: list[str] = []
        for reg in order:
            v = cast(
                pd.Series,
                dfi.loc[cast(pd.Series, dfi["WHO Region"]).astype(str) == reg, col],
            ).dropna().to_numpy(dtype=np.float64)
            v = cast(np.ndarray, np.asarray(v, dtype=float))
            if len(v) >= 2:
                data.append(cast(np.ndarray, v))
                labs.append(reg)

        if not data:
            ax.text(0.5, 0.5, "Need ≥ 2 territories per violin",
                    transform=ax.transAxes, ha="center", va="center", color=C_TEXT_DIM)
            return

        rng = np.random.default_rng(seed=90421)
        # Fixed seed so the swarm doesn't dance around every time you flip tabs.
        parts = ax.violinplot(
            data,
            positions=range(len(data)),
            showmedians=False,
            showextrema=True,
            widths=0.74,
        )
        for j, body in enumerate(parts["bodies"]):
            fc = VIOLIN_COLORS[j % len(VIOLIN_COLORS)]
            body.set_facecolor(fc)
            body.set_alpha(0.32)
            body.set_edgecolor(AZURE_BLUE)
            body.set_linewidth(0.95)

        if "cbars" in parts:
            parts["cbars"].set_color("#CFCFCF")
            parts["cbars"].set_linewidth(0.55)
        for key in ("cmins", "cmaxes"):
            if key in parts:
                parts[key].set_color(C_TEXT_DIM)
                parts[key].set_linewidth(0.7)

        for pos, arr in enumerate(data):
            n = len(arr)
            jitter = rng.uniform(-0.16, 0.16, size=n)
            xj = cast(np.ndarray, np.full(n, float(pos))) + jitter
            ax.scatter(
                xj, arr.astype(float),
                s=12, lw=0.28, alpha=0.88,
                edgecolors=C_TEXT_DIM, facecolor=C_TEXT,
                zorder=4,
            )

        ax.set_xticks(range(len(labs)))
        ax.set_xticklabels(labs, rotation=37, ha="right", fontsize=7.9, color=C_TEXT_DIM)
        ax.set_ylabel("Deaths / 100 confirmed", color=C_TEXT_DIM, fontsize=8.9)
        ax.set_xlim(-0.6, len(labs) - 0.4)
        ax.margins(y=0.12)

    def _plot_correlation(self, ax, dfi: pd.DataFrame):
        self._ax_base(ax, "Correlation · Confirmed vs deaths", "log-log OLS")
        # Drop tiny counts — log(0) and one-death noise make this plot misleading.
        sub = cast(
            pd.DataFrame,
            dfi.loc[(dfi["Confirmed"] > 100) & (dfi["Deaths"] > 0)].copy(),
        )
        if len(sub) < 4:
            ax.text(0.5, 0.5, "Insufficient sample for regression",
                    transform=ax.transAxes, ha="center", va="center", color=C_TEXT_DIM)
            return

        x_raw = cast(np.ndarray, sub["Confirmed"].to_numpy(dtype=np.float64))
        y_raw = cast(np.ndarray, sub["Deaths"].to_numpy(dtype=np.float64))

        lx = cast(np.ndarray, np.log10(x_raw))
        ly = cast(np.ndarray, np.log10(y_raw))

        coeffs = cast(np.ndarray, np.polyfit(lx, ly, 1))
        slope, intercept = float(coeffs[0]), float(coeffs[1])
        y_fit = slope * lx + intercept
        ss_res = float(np.sum((ly - y_fit) ** 2))
        ly_mean = float(np.mean(ly))
        ss_tot = float(np.sum((ly - ly_mean) ** 2))
        r_squared = max(0.0, min(1.0, 1.0 - ss_res / ss_tot)) if ss_tot > 1e-12 else 0.0

        # Point colour = log10(confirmed) — same info as the x scale but helps the eye cluster countries.
        sc = ax.scatter(
            x_raw,
            y_raw,
            s=38,
            c=lx,
            cmap="turbo",
            alpha=0.85,
            edgecolors=C_TEXT_DIM,
            linewidths=0.25,
            zorder=2,
        )

        ax.set_xscale("log")
        ax.set_yscale("log")
        x_lo, x_hi = float(lx.min()), float(lx.max())
        xs = cast(np.ndarray, np.logspace(x_lo, x_hi, 280))
        ys = 10 ** (slope * np.log10(xs) + intercept)
        ax.plot(xs, ys, color=EMERALD, lw=2.2, ls="--", zorder=3, alpha=0.95)

        ax.text(
            0.03,
            0.97,
            f"OLS (log–log)  R² = {r_squared:.4f}\nslope = {slope:.3f}",
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=8.4,
            color=C_TEXT,
            fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.35", facecolor="#0C0C0C",
                       edgecolor=C_BORDER, linewidth=0.55, alpha=0.9),
            zorder=5,
        )

        ax.set_xlabel("Confirmed (log₁₀ scale)", color=C_TEXT_DIM, fontsize=8.8)
        ax.set_ylabel("Deaths (log₁₀ scale)", color=C_TEXT_DIM, fontsize=8.8)

        # Colourbar in its own slim axes — avoids gnarly overlaps with the main plot on embedded Tk.
        cax = make_axes_locatable(ax).append_axes("right", size="4.2%", pad=0.07)
        cb = ax.figure.colorbar(sc, cax=cax)
        cb.set_label("log₁₀(confirmed)", color=C_TEXT_DIM, fontsize=7.8)
        cb.ax.tick_params(colors=C_TEXT_DIM, labelsize=7)
        poly = cast(Any, cb).outline
        if hasattr(poly, "set_edgecolor"):
            poly.set_edgecolor(C_BORDER)

    def _plot_composition(self, ax, dfi: pd.DataFrame):
        # Pie shares: globally by WHO region, or by country when focus has locked you to one region.
        ax.set_facecolor(FACE_PANEL)
        self._panel_title_text(ax, "Composition · Share of confirmed", "scope aggregate")
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.tick_params(left=False, bottom=False)
        ax.grid(False)

        if len(dfi) == 0:
            ax.text(0.5, 0.5, "No data", transform=ax.transAxes,
                    ha="center", va="center", color=C_TEXT_DIM)
            return

        fv = self.focus_var.get().strip()
        mono = (
            fv not in ("", "All")
            and "WHO Region" in dfi.columns
            and int(cast(pd.Series, dfi["WHO Region"]).astype(str).nunique()) <= 1
        )

        if mono:
            # Drill into countries for that region — top 8 plus an "Other" bucket so labels stay sane.
            g = cast(
                pd.Series,
                dfi.groupby("Country/Region", observed=True)["Confirmed"].sum(),
            ).sort_values(ascending=False)
            top = cast(pd.DataFrame, g.head(8).reset_index())
            short_lbl = top["Country/Region"].astype(str).tolist()
            parts = cast(np.ndarray, top["Confirmed"].to_numpy(dtype=np.float64))
            rest_sum = float(g.iloc[8:].sum()) if len(g) > 8 else 0.0
            if rest_sum > 0:
                short_lbl.append("Other")
                parts = np.concatenate([parts, np.array([rest_sum], dtype=np.float64)])
        else:
            # Classic world view: how big is each region's share of confirmed cases.
            if "WHO Region" not in dfi.columns:
                ax.text(0.5, 0.5, "WHO Region missing",
                        transform=ax.transAxes, ha="center", va="center", color=C_TEXT_DIM)
                return
            g_reg = cast(
                pd.Series,
                dfi.groupby("WHO Region", observed=True)["Confirmed"].sum(),
            ).sort_values(ascending=False)
            short_lbl = cast(list[str], g_reg.index.astype(str).tolist())
            parts = g_reg.to_numpy(dtype=np.float64)

        totals = cast(np.ndarray, np.asarray(parts, dtype=np.float64))
        totmass = float(totals.sum()) or 1.0

        colors = [
            AZURE_BLUE if idx % 2 else EMERALD for idx in range(len(short_lbl))
        ]
        wedges, _ = ax.pie(
            totals,
            colors=colors,
            startangle=90,
            radius=1.02,
            wedgeprops=dict(width=0.50, edgecolor=BG_DEEP, linewidth=1.2),
            counterclock=False,
        )

        ax.text(
            0,
            0,
            f"{totmass / 1e6:.2f}M\nconfirmed",
            ha="center",
            va="center",
            color=C_TEXT,
            fontsize=10,
            fontweight="bold",
        )

        bbox = dict(
            boxstyle="round,pad=0.18",
            facecolor=FACE_PANEL,
            edgecolor=C_BORDER,
            linewidth=0.45,
            alpha=0.92,
        )

        for wedge, name, share in zip(wedges, short_lbl, totals / totmass * 100.0):
            t1, t2 = wedge.theta1, wedge.theta2
            ang = math.radians((t1 + t2) / 2.0)
            r_out = wedge.r
            xi = math.cos(ang) * r_out * 0.68
            yi = math.sin(ang) * r_out * 0.68
            xo = math.cos(ang) * r_out * 1.34
            yo = math.sin(ang) * r_out * 1.34
            nm = name if len(name) <= 16 else name[:14] + "…"
            ha = "left" if math.cos(ang) >= -0.05 else "right"
            ann = ax.annotate(
                f"{nm}\n{share:.1f}%",
                xy=(xi, yi),
                xytext=(xo, yo),
                arrowprops=dict(
                    arrowstyle="-",
                    color=C_TEXT_DIM,
                    lw=0.55,
                    shrinkA=0,
                    shrinkB=2,
                ),
                fontsize=6.8,
                ha=ha,
                va="center",
                color=C_TEXT,
                bbox=bbox,
                zorder=10,
            )
            ann.set_clip_on(False)

        # Donut lives in data coordinates — lock the box so leader lines don't get cropped.
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlim(-1.78, 1.78)
        ax.set_ylim(-1.78, 1.78)

    # --- Footer buttons --------------------------------------------------------
    def _active_figure(self):
        # Whatever tab is visible is what "Export" should grab.
        if not self._notebook or not self._page_figures:
            return None
        try:
            idx = int(self._notebook.index(self._notebook.select()))
        except tk.TclError:
            return None
        if 0 <= idx < len(self._page_figures):
            return self._page_figures[idx]
        return None

    def _action_save(self):
        fig = self._active_figure()
        if fig is None:
            return
        tab_name = "chart"
        if self._notebook:
            try:
                tab_name = str(self._notebook.tab(self._notebook.select(), "text"))
            except tk.TclError:
                pass
        # Filenames stay filesystem-safe even if someone renames a tab strangely.
        safe = "".join(c if c.isalnum() else "_" for c in tab_name.lower())
        out = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            f"research_suite_{safe}_300dpi.png",
        )
        fig.savefig(
            out,
            dpi=300,
            bbox_inches="tight",
            facecolor=BG_DEEP,
            pad_inches=0.14,
        )
        tkmsg.showinfo("Export", f"Publication PNG (300 DPI) — {tab_name}:\n{out}")

    def _action_refresh(self):
        # Hot-reload the CSV in place — handy if you've dropped in a new export.
        self.df = load_data()
        regions = self._regions_for_combo()
        self._focus_combo["values"] = regions
        cur = self.focus_var.get()
        if cur not in regions:
            self._focus_combo.current(0)
            self.focus_var.set("All")
        if self._sidebar_outer is not None:
            self._populate_kpis(cast(tk.Frame, self._sidebar_outer))
        self._draw_charts()

    def _action_info(self):
        # In-app crib sheet so you don't have to remember figure sizes during a demo.
        tkmsg.showinfo(
            "Methods",
            "Deep-Graphite Research Suite\n"
            "────────────────────────────\n"
            "Layout: tabbed pages (ttk.Notebook) — fixed-size figure per tab,\n"
            f"centered ({CHART_FIXED_WIDTH_IN}\"×{CHART_FIXED_HEIGHT_IN}\" @ {int(CHART_FIXED_DPI)} DPI → "
            f"{CHART_FIXED_PX_W}×{CHART_FIXED_PX_H} px); window resize does not rescale plots.\n"
            "Stage padding: 15 px\n"
            "Figure: single axes per tab; manual subplots_adjust · face #0A0A0A\n\n"
            "Pages:\n"
            "  Impact — hollow / ghost bars; US emphasised in emerald\n"
            "  Distribution — violin + jittered country swarm\n"
            "  Correlation — log-log scatter, OLS in log space, colour bar\n"
            "  Composition — donut with slice labels + leaders\n\n"
            "Focus Mode filters all views and KPI totals to one WHO region.\n"
            "Save PNG exports the currently selected tab at 300 DPI.\n\n"
            "Dataset: country_wise_latest.csv",
        )

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    # Entry point for "python covid_analytics_dashboard.py" from the project folder.
    CovidAnalyticsDashboard().run()
