# -*- coding: utf-8 -*-
import tkinter as tk
from tkinter import ttk, messagebox, font as tkfont
import numpy as np
import time
import random
from PIL import Image, ImageTk, ImageFilter

import ctypes
import ctypes.wintypes
import sys
import os

def _res_path(filename):
    """Resolve a bundled/asset path.
    When frozen by PyInstaller, assets live in sys._MEIPASS (temp extract dir
    for --onefile, or the dist folder for --onedir).  When run as a script,
    assets live in the user's Downloads folder.
    """
    if getattr(sys, "frozen", False):
        return os.path.join(sys._MEIPASS, filename)
    return os.path.join(r'C:\Users\Vince\Downloads', filename)

_HOVER_SOUND_PATH = _res_path('neon.mp3')
_CLICK_SOUND_PATH = _res_path('mixkit-plastic-bubble-click-1124.wav')
_MENU_MUSIC_PATH  = _res_path('OST Eternum - Main Theme (Orion).wav')
_BG_PATH = r'C:\Users\Vince\Downloads\—Pngtree—purple city circuit board starry_1598079.jpg'
_mci = ctypes.windll.winmm.mciSendStringW
_hover_sound = True  # sentinel: winmm is always available on Windows

def _play_hover():
    if not _settings["sound_on"]:
        return
    try:
        import threading
        def _play():
            _mci("close hover", None, 0, None)
            _mci(f'open "{_HOVER_SOUND_PATH}" type mpegvideo alias hover', None, 0, None)
            vol = int(_settings["volume"] * 1000)
            _mci(f"setaudio hover volume to {vol}", None, 0, None)
            _mci("play hover", None, 0, None)
        threading.Thread(target=_play, daemon=True).start()
    except Exception as _e:
        print(f"[audio] Playback error: {_e}")

def _play_click():
    """Play the bubble-click SFX for tab / button presses (WAV via MCI waveaudio)."""
    if not _settings["sound_on"]:
        return
    try:
        import threading
        def _play():
            _mci("close click_sfx", None, 0, None)
            _mci(f'open "{_CLICK_SOUND_PATH}" type waveaudio alias click_sfx', None, 0, None)
            vol = int(_settings["volume"] * 1000)
            _mci(f"setaudio click_sfx volume to {vol}", None, 0, None)
            _mci("play click_sfx", None, 0, None)
        threading.Thread(target=_play, daemon=True).start()
    except Exception as _e:
        print(f"[click sfx] Playback error: {_e}")

# ---------------------------------------------------------------------------
# Global settings state
# ---------------------------------------------------------------------------
_settings = {
    "sound_on":     True,
    "volume":       0.7,   # 0.0 – 1.0
    "music_on":     True,
    "music_volume": 70,    # 0 – 100
}

# ---------------------------------------------------------------------------
# Menu music — MCI waveaudio backend (WAV, no codec required)
# ---------------------------------------------------------------------------
_music_state = {
    "open":       False,  # True when MCI device is open
    "playing":    False,  # True when actively playing
    "poll_job":   None,   # root.after job id for end-of-track polling
    "root_ref":   None,   # reference to root window
}

def _music_set_volume():
    """Apply _settings['music_volume'] to the open MCI device."""
    if _music_state["open"]:
        vol = int(_settings["music_volume"] * 10)  # 0-100 -> 0-1000
        _mci(f"setaudio menu_music volume to {vol}", None, 0, None)

def _music_poll():
    """Poll for end-of-track every 500 ms; loop when it ends."""
    if not _music_state["playing"]:
        return
    root = _music_state["root_ref"]
    if root is None or not root.winfo_exists():
        return
    buf = ctypes.create_unicode_buffer(64)
    _mci("status menu_music position", buf, 64, None)
    pos_str = buf.value.strip()
    _mci("status menu_music length", buf, 64, None)
    len_str = buf.value.strip()
    try:
        pos = int(pos_str)
        length = int(len_str)
        if length > 0 and pos >= length - 500:
            _mci("seek menu_music to start", None, 0, None)
            _mci("play menu_music", None, 0, None)
    except (ValueError, TypeError):
        pass
    _music_state["poll_job"] = root.after(500, _music_poll)

def _play_menu_music(root):
    """Start (or resume) looping menu music if the toggle is on."""
    _music_state["root_ref"] = root
    if not _settings["music_on"]:
        return
    try:
        if not _music_state["open"]:
            ret = _mci(
                f'open "{_MENU_MUSIC_PATH}" type waveaudio alias menu_music',
                None, 0, None,
            )
            if ret != 0:
                print(f"[music] MCI open error: {ret}")
                return
            _music_state["open"] = True
        _music_set_volume()
        _mci("seek menu_music to start", None, 0, None)
        _mci("play menu_music", None, 0, None)
        _music_state["playing"] = True
        if _music_state["poll_job"] is not None:
            try:
                root.after_cancel(_music_state["poll_job"])
            except Exception:
                pass
            _music_state["poll_job"] = None
        _music_state["poll_job"] = root.after(500, _music_poll)
    except Exception as _e:
        print(f"[music] Playback error: {_e}")

def _stop_menu_music():
    """Stop menu music playback and close the MCI device."""
    if _music_state["poll_job"] is not None and _music_state["root_ref"] is not None:
        try:
            _music_state["root_ref"].after_cancel(_music_state["poll_job"])
        except Exception:
            pass
        _music_state["poll_job"] = None
    if _music_state["open"]:
        try:
            _mci("stop menu_music", None, 0, None)
            _mci("close menu_music", None, 0, None)
        except Exception:
            pass
        _music_state["open"] = False
    _music_state["playing"] = False

# ---------------------------------------------------------------------------
# New palette colour constants
# ---------------------------------------------------------------------------
_BG        = '#121417'   # main background
_BG2       = '#1E2229'   # elevated card surfaces
_ACCENT    = '#A78BFA'   # light purple accent
_ACCENT2   = '#C4B5FD'   # lighter accent for headings
_FG        = '#D1D5DB'   # body text
_FG_HEAD   = '#F3F4F6'   # heading text
_ENTRY_BG  = '#1E2229'   # entry field background
_ENTRY_FG  = '#E5E7EB'   # entry text
_BTN_BG    = '#2D2F36'   # button background
_BTN_FG    = '#C4B5FD'   # button text (accent)
_BTN_ACT   = '#3D3F4A'   # button hover
_SEL       = '#3730A3'   # selection
_BORDER    = '#A78BFA'   # border (accent)

# ---------------------------------------------------------------------------
# Tab bar colour constants (new palette — no animation)
# ---------------------------------------------------------------------------
_TAB_BAR_BG    = _BG2
_TAB_DEFAULT_BG = _BTN_BG
_TAB_DEFAULT_FG = _FG
_TAB_HOVER_BG   = _BTN_ACT
_TAB_HOVER_FG   = _FG_HEAD
_TAB_SEL_BG     = _ACCENT
_TAB_SEL_FG     = '#1a0033'

# Onboarding timing
_SCREEN_SLIDE_MS = 700  # fade duration (ms)
_WELCOME_MS      = 4800
_MEMBERS_MS      = 4500
_STEP_MS         = 16


# ===========================================================================
# WELCOME SPLASH
# ===========================================================================
def _build_welcome(parent):
    """Welcome splash — Caribdis-style vortex animation on pure black."""
    import math

    frame = tk.Frame(parent, bg="#000000")

    cv = tk.Canvas(frame, bg="#000000", highlightthickness=0, bd=0)
    cv.place(relx=0, rely=0, relwidth=1, relheight=1)

    N_ARCS   = 8
    FULL_R   = 90
    ARC_SPAN = 70
    ARC_W    = 7

    _ids   = {"arcs": [], "text": None, "initialized": False}
    _phase = {"t": 0.0, "job": None}

    _T_VORTEX_END  = 0.19
    _T_TEXT_START  = 0.19
    _T_TEXT_END    = 0.34
    _T_HOLD_END    = 0.68
    _T_FADE_END    = 1.00

    _TOTAL_MS = 4500
    _TICK_MS  = 16

    def _smoothstep(t):
        t = max(0.0, min(1.0, t))
        return t * t * (3 - 2 * t)

    def _remap(t, lo, hi):
        if hi <= lo:
            return 1.0
        return max(0.0, min(1.0, (t - lo) / (hi - lo)))

    def _gray(v):
        c = max(0, min(255, int(v)))
        return f"#{c:02x}{c:02x}{c:02x}"

    def _build_items(cx, cy):
        cv.delete("all")
        _ids["arcs"] = []
        for i in range(N_ARCS):
            angle_start = i * (360 / N_ARCS)
            item = cv.create_arc(
                cx - FULL_R, cy - FULL_R,
                cx + FULL_R, cy + FULL_R,
                start=angle_start,
                extent=ARC_SPAN,
                style=tk.ARC,
                outline="#ffffff",
                width=ARC_W,
                tags="vortex",
            )
            _ids["arcs"].append(item)
        _ids["text"] = cv.create_text(
            cx, cy + FULL_R + 36,
            text="WELCOME!",
            font=("Arial", 28, "bold"),
            fill="#000000",
            anchor="center",
            tags="wtext",
        )

    def _apply_phase(t, cx, cy):
        v_prog  = _smoothstep(_remap(t, 0.0, _T_VORTEX_END))
        scale   = 0.3 + 0.7 * v_prog
        spin    = (1.0 - v_prog) * 135
        v_alpha = v_prog
        fade_out = _smoothstep(_remap(t, _T_HOLD_END, _T_FADE_END))
        combined_alpha = v_alpha * (1.0 - fade_out)
        arc_color = _gray(255 * combined_alpha)
        r = FULL_R * scale
        stroke = max(1, int(ARC_W * scale))
        for i, item in enumerate(_ids["arcs"]):
            base_angle = i * (360 / N_ARCS) + spin
            cv.coords(item,
                cx - r, cy - r,
                cx + r, cy + r)
            cv.itemconfig(item,
                start=base_angle,
                extent=ARC_SPAN,
                outline=arc_color,
                width=stroke)
        txt_prog  = _smoothstep(_remap(t, _T_TEXT_START, _T_TEXT_END))
        txt_alpha = txt_prog * (1.0 - fade_out)
        txt_color = _gray(255 * txt_alpha)
        cv.itemconfig(_ids["text"], fill=txt_color)
        cv.coords(_ids["text"], cx, cy + FULL_R + 36)

    def _tick():
        if not cv.winfo_exists():
            return
        _phase["t"] += _TICK_MS / _TOTAL_MS
        t = min(_phase["t"], 1.0)
        w = cv.winfo_width()
        h = cv.winfo_height()
        if w < 2 or h < 2:
            _phase["job"] = cv.after(_TICK_MS, _tick)
            return
        cx, cy = w // 2, h // 2 - 20
        if not _ids["initialized"] or len(_ids["arcs"]) == 0:
            _build_items(cx, cy)
            _ids["initialized"] = True
        _apply_phase(t, cx, cy)
        if t < 1.0:
            _phase["job"] = cv.after(_TICK_MS, _tick)

    def _on_resize(e):
        if _ids["initialized"]:
            _ids["arcs"] = []
            _ids["initialized"] = False

    cv.bind("<Configure>", _on_resize)
    cv.after(80, _tick)
    return frame


# ===========================================================================
# GROUP MEMBERS SCREEN
# ===========================================================================
def _build_members(parent):
    """The 'Group Members' credits screen with a full-screen background image."""
    _MEMBERS_BG_PATH = _res_path('purple-aesthetic-3840x2160-17517.jpg')

    frame = tk.Frame(parent, bg="#000000")

    # Canvas fills the whole frame and holds the background image
    cv = tk.Canvas(frame, highlightthickness=0, bd=0, bg="#000000")
    cv.place(relx=0, rely=0, relwidth=1, relheight=1)

    _members_bg_pil   = None
    _members_bg_photo = [None]  # list so the closure can rebind it

    try:
        _members_bg_pil = Image.open(_MEMBERS_BG_PATH).convert("RGB")
    except Exception as _e:
        print(f"[members bg] Could not load image: {_e}")

    def _redraw(event=None):
        w = cv.winfo_width()
        h = cv.winfo_height()
        if w < 2 or h < 2:
            return
        if _members_bg_pil is not None:
            resized = _members_bg_pil.resize((w, h), Image.LANCZOS)
            _members_bg_photo[0] = ImageTk.PhotoImage(resized)
            cv.delete("bg_img")
            cv.create_image(0, 0, image=_members_bg_photo[0], anchor="nw", tags="bg_img")
            cv.tag_lower("bg_img")
        # Reposition text items
        cv.coords("heading_txt", w * 0.5, h * 0.30)
        cv.coords("members_txt", w * 0.5, h * 0.64)

    cv.bind("<Configure>", _redraw)

    cv.create_text(
        0, 0,
        text="~~ Group 11, BSEE - 3D ~~\n\n[Members]:",
        font=("Times New Roman", 30, "bold"),
        fill=_ACCENT2,
        justify="center",
        anchor="center",
        tags="heading_txt",
    )
    cv.create_text(
        0, 0,
        text=(
            "Raymond B. Abecia - Research Adviser\n"
            "Vince Aldrin A. Atolle - Tech Organizer/Supervisor\n"
            "Jean Renze L. Mateo - Lead Designer\n"
            "John Oscar C. Rosaupan - Data Manager\n"
            "Aiven A. Tuazon - Project Assessor"
        ),
        font=("Times New Roman", 18, "italic"),
        fill=_FG,
        justify="center",
        anchor="center",
        tags="members_txt",
    )

    return frame


# ===========================================================================
# SLIDE-UP TRANSITION
# ===========================================================================
def _fade_to(root, out_frame, in_frame, duration=_SCREEN_SLIDE_MS, step=_STEP_MS, on_done=None):
    """Cross-fade from *out_frame* to *in_frame* through black.

    Uses a borderless black Toplevel with wm_attributes('-alpha') for smooth
    per-frame alpha — no stipple tricks needed.
    """
    # Ensure both frames are placed; in_frame sits behind out_frame initially
    out_frame.place(relx=0, rely=0, relwidth=1, relheight=1)
    in_frame.place(relx=0, rely=0, relwidth=1, relheight=1)
    out_frame.lift()

    # Black overlay Toplevel, starts transparent, fades to opaque then back
    overlay = tk.Toplevel(root)
    overlay.overrideredirect(True)
    overlay.configure(bg="black")
    overlay.attributes("-alpha", 0.0)
    overlay.attributes("-topmost", True)

    def _reposition(e=None):
        x = root.winfo_rootx()
        y = root.winfo_rooty()
        w = root.winfo_width()
        h = root.winfo_height()
        overlay.geometry(f"{w}x{h}+{x}+{y}")

    _reposition()
    root.bind("<Configure>", _reposition, add="+")

    steps = max(1, duration // step)
    half  = steps // 2

    def _smoothstep(t):
        t = max(0.0, min(1.0, t))
        return t * t * (3 - 2 * t)

    def _tick(k):
        if not overlay.winfo_exists():
            return
        if k <= half:
            alpha = _smoothstep(k / max(1, half))
        else:
            if k == half + 1:
                # Midpoint: swap to in_frame before fading back out
                in_frame.lift()
            alpha = _smoothstep(1.0 - (k - half) / max(1, steps - half))

        overlay.attributes("-alpha", alpha)

        if k < steps:
            root.after(step, lambda: _tick(k + 1))
        else:
            root.unbind("<Configure>")
            overlay.destroy()
            out_frame.place_forget()
            if on_done:
                on_done()

    _tick(1)


# ===========================================================================
# NUMERIC-ONLY ENTRY VALIDATION
# ===========================================================================
# Allowed characters: digits 0-9, a leading minus sign, and a single decimal
# point — covers integers, negative numbers, and scientific notation values
# like tolerance (0.0001).  The validate command is registered once per
# widget's root window and reused across every Entry in the app.

_vcmd_cache = {}   # maps id(root_widget) -> (vcmd, ivcmd)

def _get_vcmd(widget):
    """Return (vcmd, ivcmd) for *widget*, registering them on first call."""
    root_id = id(widget.winfo_toplevel())
    if root_id not in _vcmd_cache:
        def _validate(new_val):
            # Allow empty string (user deleted everything), optional leading
            # minus, digits, and at most one dot.
            if new_val == "" or new_val == "-":
                return True
            try:
                # Accept anything that could be a partial valid number:
                # one dot alone, "-.", digits with optional leading minus/dot
                stripped = new_val.lstrip("-")
                if stripped.count(".") > 1:
                    return False
                float(new_val)   # will raise if truly invalid
                return True
            except ValueError:
                # Still allow partial input like "1." or "-0."
                if new_val in ("-", ".") or (new_val.startswith("-") and new_val.endswith(".")):
                    return True
                # Allow trailing dot: "3."
                if new_val.replace("-", "", 1).replace(".", "", 1).isdigit():
                    return True
                return False

        top = widget.winfo_toplevel()
        vcmd  = (top.register(_validate), "%P")
        ivcmd = None
        _vcmd_cache[root_id] = (vcmd, ivcmd)
    return _vcmd_cache[root_id]


def _num_entry(parent, **kwargs):
    """Drop-in for tk.Entry that restricts input to numbers only."""
    vcmd, _ = _get_vcmd(parent)
    return tk.Entry(
        parent,
        validate="key",
        validatecommand=vcmd,
        **kwargs,
    )


def _num_ttk_entry(parent, **kwargs):
    """Drop-in for ttk.Entry that restricts input to numbers only."""
    vcmd, _ = _get_vcmd(parent)
    return ttk.Entry(
        parent,
        validate="key",
        validatecommand=vcmd,
        **kwargs,
    )


def _no_select(widget):
    """Prevent the user from highlighting/selecting text in a Text widget."""
    widget.configure(cursor="arrow")
    widget.bind("<Button-1>",  lambda e: "break")
    widget.bind("<B1-Motion>", lambda e: "break")
    widget.bind("<Double-Button-1>", lambda e: "break")
    widget.bind("<Triple-Button-1>", lambda e: "break")
    widget.bind("<<SelectAll>>",     lambda e: "break")
    widget.bind("<Control-a>",       lambda e: "break")
    widget.bind("<Control-A>",       lambda e: "break")


# ===========================================================================
# MAIN APPLICATION CLASS
# ===========================================================================
class JacobiAllApp:
    def __init__(self, root):
        self.root = root

        self.style = ttk.Style()
        self.style.theme_use("clam")

        # Apply new palette to ttk styles
        self.style.configure(".",
            font=("Times New Roman", 12),
            background=_BG, foreground=_FG,
            fieldbackground=_ENTRY_BG, troughcolor=_BG2,
            bordercolor=_BORDER, darkcolor=_BG2, lightcolor=_BG2,
            selectbackground=_SEL, selectforeground=_FG_HEAD,
        )
        self.style.configure("TLabel",
            font=("Times New Roman", 12),
            background=_BG, foreground=_FG)
        self.style.configure("TFrame", background=_BG)
        self.style.configure("TButton",
            font=("Times New Roman", 12),
            background=_BTN_BG, foreground=_BTN_FG,
            bordercolor=_BORDER, focuscolor=_BG)
        self.style.map("TButton",
            background=[("active", _BTN_ACT), ("pressed", _BTN_ACT)],
            foreground=[("active", _FG_HEAD)])
        self.style.configure("TEntry",
            font=("Times New Roman", 12),
            fieldbackground=_ENTRY_BG, foreground=_ENTRY_FG,
            insertcolor=_ENTRY_FG, bordercolor=_BORDER)
        self.style.configure("TLabelframe",
            background=_BG2, bordercolor=_BORDER)
        self.style.configure("TLabelframe.Label",
            font=("Times New Roman", 12, "bold"),
            background=_BG2, foreground=_ACCENT2)
        self.style.configure("TNotebook",
            background=_BG, bordercolor=_BORDER, tabmargins=0)
        self.style.configure("TNotebook.Tab",
            font=("Times New Roman", 11),
            background=_BTN_BG, foreground=_BTN_FG,
            padding=[8, 3])
        self.style.map("TNotebook.Tab",
            background=[("selected", _BG), ("active", _BTN_ACT)],
            foreground=[("selected", _FG_HEAD), ("active", _FG_HEAD)])
        self.style.configure("TScrollbar",
            background=_BG2, troughcolor=_BG,
            arrowcolor=_FG, bordercolor=_BORDER)

        # Card-style label frame
        self.style.configure("Card.TLabelframe",
            background=_BG2, bordercolor=_BORDER, relief="solid", borderwidth=1)
        self.style.configure("Card.TLabelframe.Label",
            font=("Times New Roman", 12, "bold"),
            background=_BG2, foreground=_ACCENT2)
        self.style.configure("Card.TFrame", background=_BG2)

        # Two top-level layers: menu screen and main app
        self.menu_frame = tk.Frame(self.root, bg=_BG)
        self.app_frame  = tk.Frame(self.root, bg=_BG)

        self.menu_frame.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.app_frame.place(relx=0, rely=0, relwidth=1, relheight=1)

        self._menu_visible = False  # tracks whether the menu is currently shown

        self._build_menu()
        self._build_app()
        self._build_guide()
        self._build_settings()

        # Start on the menu screen
        self.menu_frame.lift()

    # =========================================================================
    # MENU SCREEN
    # =========================================================================
    def _build_menu(self):
        f = self.menu_frame

        ov = tk.Canvas(f, highlightthickness=0, bd=0, bg=_BG)
        ov.place(relx=0, rely=0, relwidth=1, relheight=1)
        self._menu_canvas   = ov
        self._menu_bg_photo = None

        try:
            self._menu_bg_pil = Image.open(_res_path('menu_bg.jpg')).convert("RGB")
        except Exception as _e:
            print(f"[bg] Could not load menu background image: {_e}")
            self._menu_bg_pil = None

        def _redraw_bg(event=None):
            w = ov.winfo_width()
            h = ov.winfo_height()
            if w < 2 or h < 2:
                return
            if self._menu_bg_pil is not None:
                resized = self._menu_bg_pil.resize((w, h), Image.LANCZOS)
                resized = resized.filter(ImageFilter.GaussianBlur(radius=8))
                self._menu_bg_photo = ImageTk.PhotoImage(resized)
                ov.delete("bg_img")
                ov.create_image(0, 0, image=self._menu_bg_photo,
                                anchor="nw", tags="bg_img")
                ov.tag_lower("bg_img")
            ov.coords("title_txt",    w * 0.5, h * 0.16)
            ov.coords("subtitle_txt", w * 0.5, h * 0.275)
            ov.coords("footer_txt",   w * 0.5, h * 0.86)

        ov.bind("<Configure>", _redraw_bg)

        ov.create_text(
            0, 0,
            text="Jacobi Iteration\nMethod Program",
            font=("Times New Roman", 38, "bold"),
            fill="#ffffff", justify="center",
            anchor="center", tags="title_txt",
        )
        ov.create_text(
            0, 0,
            text="Numerical Methods  ·  Mini-Games  ·  Quiz",
            font=("Times New Roman", 15, "bold italic"),
            fill="#e0d0ff", justify="center",
            anchor="center", tags="subtitle_txt",
        )
        ov.create_text(
            0, 0,
            text="Press  Start  to begin",
            font=("Times New Roman", 12, "bold italic"),
            fill="#c8b8ff",
            anchor="center", tags="footer_txt",
        )

        BTN_W, BTN_H = 280, 46

        NEON      = "#cc99ff"
        NEON_DIM  = "#aa77dd"
        TEXT_IDLE = "#9999bb"
        TEXT_HOV  = "#1a0033"
        TEXT_EXIT_HOV = "#1a0000"

        def _hex_to_rgb(h):
            h = h.lstrip("#")
            return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

        def _rgb_to_hex(r, g, b):
            return f"#{max(0,min(255,int(r))):02x}{max(0,min(255,int(g))):02x}{max(0,min(255,int(b))):02x}"

        def _lerp(a, b, t):
            return a + (b - a) * t

        def _make_anim_btn(parent, text, bg_idle, hover_bg, hover_fg, command, rely):
            ri = _hex_to_rgb(bg_idle)
            rh = _hex_to_rgb(hover_bg)
            fi = _hex_to_rgb(TEXT_IDLE)
            fh = _hex_to_rgb(hover_fg)

            cv = tk.Canvas(
                parent, width=BTN_W, height=BTN_H,
                bg=bg_idle, highlightthickness=0, bd=0, cursor="hand2",
            )
            cv.place(relx=0.5, rely=rely, anchor="center")

            glow = cv.create_rectangle(
                -4, -4, BTN_W + 4, BTN_H + 4,
                fill="", outline="", width=4, tags="glow",
            )
            bg_rect = cv.create_rectangle(
                0, 0, BTN_W, BTN_H,
                fill=bg_idle, outline="", tags="bg",
            )
            lbl = cv.create_text(
                BTN_W // 2, BTN_H // 2,
                text=text, fill=TEXT_IDLE,
                font=("Times New Roman", 15, "bold"),
                anchor="center", tags="txt",
            )

            def _paint(t):
                s = t * t * (3 - 2 * t)
                bg_c  = _rgb_to_hex(_lerp(ri[0], rh[0], s), _lerp(ri[1], rh[1], s), _lerp(ri[2], rh[2], s))
                fg_c  = _rgb_to_hex(_lerp(fi[0], fh[0], s), _lerp(fi[1], fh[1], s), _lerp(fi[2], fh[2], s))
                g_r   = _lerp(ri[0], 0xcc, s)
                g_g   = _lerp(ri[1], 0x99, s)
                g_b   = _lerp(ri[2], 0xff, s)
                glow_c = _rgb_to_hex(g_r, g_g, g_b)
                cv.itemconfig(bg_rect, fill=bg_c)
                cv.itemconfig(lbl,     fill=fg_c)
                cv.itemconfig(glow,    outline=glow_c if s > 0.05 else "")
                cv.tag_raise("bg")
                cv.tag_raise("txt")

            _st = {"t": 0.0, "hovering": False, "job": None}
            _MS = 12

            def _tick():
                target = 1.0 if _st["hovering"] else 0.0
                if abs(_st["t"] - target) < 1e-3:
                    _st["t"] = target
                    _st["job"] = None
                    return
                _st["t"] += (target - _st["t"]) * 0.35
                _paint(_st["t"])
                _st["job"] = cv.after(_MS, _tick)

            def _start_tick():
                if _st["job"] is None:
                    _st["job"] = cv.after(0, _tick)

            def _on_enter(e):
                _st["hovering"] = True
                _start_tick()
                _play_hover()

            def _on_leave(e):
                _st["hovering"] = False
                _start_tick()

            def _on_press(e):
                cv.itemconfig(bg_rect, fill="#eeccff")
                cv.itemconfig(lbl, fill="#1a0033")
                cv.after(80, lambda: _paint(_st["t"]))
                command()

            cv.bind("<Enter>",    _on_enter)
            cv.bind("<Leave>",    _on_leave)
            cv.bind("<Button-1>", _on_press)

            return cv

        _make_anim_btn(f, "\u25B6   Start",     "#35356a", NEON, TEXT_HOV,      self._show_app,       0.40)
        _make_anim_btn(f, "?   Guide",     "#262646", NEON, TEXT_HOV,      self._show_guide,     0.49)
        _make_anim_btn(f, "\u2699   Settings",  "#262646", NEON, TEXT_HOV,      self._show_settings,  0.58)
        _make_anim_btn(f, "\u2139   About",     "#262646", NEON, TEXT_HOV,      self._show_about,     0.67)
        _make_anim_btn(f, "\u2715   Exit",      "#3a1a1a", "#ff4444", TEXT_EXIT_HOV, self.root.destroy, 0.76)

    # =========================================================================
    # GUIDE SCREEN
    # =========================================================================
    def _build_guide(self):
        self.guide_frame = tk.Frame(self.root, bg=_BG)
        self.guide_frame.place(relx=1, rely=0, relwidth=1, relheight=1)

        topbar = tk.Frame(self.guide_frame, bg=_BG2, pady=4)
        topbar.pack(fill="x", side="top")

        tk.Button(
            topbar,
            text="\u2190  Back",
            font=("Times New Roman", 12),
            bg=_BG2, fg=_ACCENT2,
            activebackground=_BTN_ACT, activeforeground=_FG_HEAD,
            relief="flat", cursor="hand2",
            command=self._hide_guide,
            padx=12,
        ).pack(side="left", padx=8)

        tk.Label(
            topbar,
            text="User Guide",
            font=("Times New Roman", 13, "bold"),
            bg=_BG2, fg=_FG_HEAD,
        ).pack(side="left", padx=20)

        body = tk.Frame(self.guide_frame, bg=_BG)
        body.pack(fill="both", expand=True)

        txt = tk.Text(
            body, wrap="word", relief="flat", bd=0,
            bg=_BG, fg=_FG, insertbackground=_FG,
            font=("Times New Roman", 12), padx=24, pady=16,
            spacing1=2, spacing3=4,
        )
        ysb = ttk.Scrollbar(body, orient="vertical", command=txt.yview)
        txt.configure(yscrollcommand=ysb.set)
        txt.pack(side="left", fill="both", expand=True)
        ysb.pack(side="right", fill="y")

        txt.tag_configure("title", font=("Times New Roman", 22, "bold"),
                          foreground=_FG_HEAD, spacing1=8, spacing3=8)
        txt.tag_configure("h", font=("Times New Roman", 14, "bold"),
                          foreground=_ACCENT2, spacing1=12, spacing3=4)
        txt.tag_configure("body", foreground=_FG)
        txt.tag_configure("bullet", lmargin1=28, lmargin2=28, foreground=_FG)

        def add(text, tag):
            txt.insert("end", text, tag)

        add("User Guide\n", "title")
        add("A short manual for every part of the program.\n\n", "body")

        add("Main Menu\n", "h")
        add("•  Start — opens the solvers, mini-games, and quiz.\n", "bullet")
        add("•  Guide — this manual.\n", "bullet")
        add("•  About — program summary and credits.\n", "bullet")
        add("•  Exit — closes the program.\n\n", "bullet")

        add("Matrix Operation  (2×2 – 8×8)\n", "h")
        add("Each tab solves a system  Ax = b  for one matrix size.\n", "body")
        add("1.  Fill the Matrix A coefficients (left panel, Card 1).\n", "bullet")
        add("2.  Fill the Vector b values (left panel, Card 2).\n", "bullet")
        add("3.  Fill the Initial guess x\u207D\u2070\u207E (left panel, Card 3; defaults to all zeros).\n", "bullet")
        add("4.  Set Tolerance \u03B5 and Max Iterations in the Parameters card.\n", "bullet")
        add("5.  Press Compute to run the iteration.\n", "bullet")
        add("Use Enter or Space to move between entries automatically.\n\n", "body")

        add("Reading the Results\n", "h")
        add("•  The solution vector appears at the top of the right panel (accent colour).\n", "bullet")
        add("•  The determinant of A is shown directly below the solution.\n", "bullet")
        add("•  The iteration table follows: iteration number, x values, max residual, and a step-by-step breakdown.\n", "bullet")
        add("•  [OK] means the answer converged; [FAIL] means max iterations was reached first.\n", "bullet")
        add("•  A warning appears when the matrix is not strictly diagonally dominant.\n\n", "bullet")

        add("Inverse / Determinant  (2×2 – 8×8)\n", "h")
        add("Each tab accepts its own independent n×n matrix.\n", "body")
        add("•  Enter the matrix values and press Compute.\n", "bullet")
        add("•  The determinant and inverse matrix are displayed side by side.\n", "bullet")
        add("•  If the matrix is singular (det \u2248 0), a clear message is shown instead of the inverse.\n\n", "bullet")

        add("Formula Reference\n", "h")
        add("Click the \"Jacobi Formula Reference\" bar at the top of a solver tab to show or hide the update formula.\n\n", "body")

        add("Mini-Games\n", "h")
        add("•  Number Guessing — pick a whole number from 1–100.\n", "bullet")
        add("•  Reaction Timer — press Start Test, wait for green, then click as fast as you can.\n\n", "bullet")

        add("Quiz\n", "h")
        add("Ten random questions about the Jacobi method. Choose an option, press Submit Answer, then Next Question. After the last question your score and grade appear.\n\n", "body")

        add("Navigation\n", "h")
        add("•  Use the collapsible group headers to show/hide solver tabs.\n", "bullet")
        add("•  Press the Menu button (top-left) to return to the Main Menu.\n\n", "bullet")

        add("Built with Python · tkinter · NumPy\n", "body")

        txt.configure(state="disabled")
        _no_select(txt)

    def _show_guide(self):
        _play_click()
        self._slide_h(self.guide_frame, 1, 0)

    def _hide_guide(self):
        _play_click()
        self._slide_h(self.guide_frame, 0, 1)

    # =========================================================================
    # SETTINGS PANEL
    # =========================================================================
    def _build_settings(self):
        self.settings_frame = tk.Frame(self.root, bg=_BG)
        self.settings_frame.place(relx=1, rely=0, relwidth=1, relheight=1)

        topbar = tk.Frame(self.settings_frame, bg=_BG2, pady=4)
        topbar.pack(fill="x", side="top")

        tk.Button(
            topbar, text="\u2190  Back",
            font=("Times New Roman", 12),
            bg=_BG2, fg=_ACCENT2,
            activebackground=_BTN_ACT, activeforeground=_FG_HEAD,
            relief="flat", cursor="hand2",
            command=self._hide_settings, padx=12,
        ).pack(side="left", padx=8)

        tk.Label(
            topbar, text="Settings",
            font=("Times New Roman", 13, "bold"),
            bg=_BG2, fg=_FG_HEAD,
        ).pack(side="left", padx=20)

        body = tk.Frame(self.settings_frame, bg=_BG)
        body.pack(fill="both", expand=True)

        canvas = tk.Canvas(body, bg=_BG, highlightthickness=0, bd=0)
        ysb = ttk.Scrollbar(body, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=ysb.set)
        ysb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        inner = tk.Frame(canvas, bg=_BG)
        win_id = canvas.create_window((0, 0), window=inner, anchor="nw")

        def _on_configure(e):
            canvas.configure(scrollregion=canvas.bbox("all"))
        inner.bind("<Configure>", _on_configure)

        def _resize_inner(e):
            canvas.itemconfig(win_id, width=e.width)
        canvas.bind("<Configure>", _resize_inner)

        def _on_wheel(e):
            canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _on_wheel)

        pad = dict(padx=32, pady=6)

        def _section(text):
            tk.Label(
                inner, text=text,
                font=("Times New Roman", 13, "bold"),
                bg=_BG, fg=_ACCENT2,
                anchor="w",
            ).pack(fill="x", padx=24, pady=(18, 2))
            tk.Frame(inner, bg=_BORDER, height=1).pack(fill="x", padx=24, pady=(0, 6))

        def _row(parent=inner):
            f = tk.Frame(parent, bg=_BG)
            f.pack(fill="x", **pad)
            return f

        def _label(parent, text, width=22):
            tk.Label(
                parent, text=text,
                font=("Times New Roman", 12),
                bg=_BG, fg=_FG,
                anchor="w", width=width,
            ).pack(side="left")

        # SOUND
        _section("\u1F50A  Sound")

        r = _row()
        _label(r, "SFX")
        sound_var = tk.BooleanVar(value=_settings["sound_on"])
        def _toggle_sound():
            _settings["sound_on"] = sound_var.get()
        tk.Checkbutton(
            r, variable=sound_var, command=_toggle_sound,
            bg=_BG, fg=_FG,
            activebackground=_BG, activeforeground=_FG,
            selectcolor=_ENTRY_BG,
        ).pack(side="left")

        r = _row()
        _label(r, "Volume")
        vol_val = tk.Label(r, text=f"{int(_settings['volume']*100)}%",
                           font=("Times New Roman", 11), bg=_BG, fg=_ACCENT, width=5)
        vol_val.pack(side="right")
        def _set_volume(v):
            _settings["volume"] = float(v) / 100
            vol_val.config(text=f"{int(float(v))}%")
        vol_slider = tk.Scale(
            r, from_=0, to=100, orient="horizontal",
            command=_set_volume,
            bg=_BG, fg=_FG, troughcolor=_ENTRY_BG,
            highlightthickness=0, bd=0, length=280,
            showvalue=False,
        )
        vol_slider.set(int(_settings["volume"] * 100))
        vol_slider.pack(side="left", fill="x", expand=True)

        tk.Frame(inner, bg=_BG, height=24).pack()

        # Menu Music toggle
        r = _row()
        _label(r, "Menu Music")
        music_var = tk.BooleanVar(value=_settings["music_on"])
        def _toggle_music():
            _settings["music_on"] = music_var.get()
            if not _settings["music_on"]:
                _stop_menu_music()
            else:
                if self._menu_visible:
                    _play_menu_music(self.root)
        tk.Checkbutton(
            r, variable=music_var, command=_toggle_music,
            bg=_BG, fg=_FG,
            activebackground=_BG, activeforeground=_FG,
            selectcolor=_ENTRY_BG,
        ).pack(side="left")

        r = _row()
        _label(r, "Music Volume")
        music_vol_val = tk.Label(r, text=f"{int(_settings['music_volume'])}%",
                                 font=("Times New Roman", 11), bg=_BG, fg=_ACCENT, width=5)
        music_vol_val.pack(side="right")
        def _set_music_volume(v):
            _settings["music_volume"] = int(float(v))
            music_vol_val.config(text=f"{int(float(v))}%")
            _music_set_volume()
        music_vol_slider = tk.Scale(
            r, from_=0, to=100, orient="horizontal",
            command=_set_music_volume,
            bg=_BG, fg=_FG, troughcolor=_ENTRY_BG,
            highlightthickness=0, bd=0, length=280,
            showvalue=False,
        )
        music_vol_slider.set(int(_settings["music_volume"]))
        music_vol_slider.pack(side="left", fill="x", expand=True)

        tk.Frame(inner, bg=_BG, height=24).pack()

    def _show_settings(self):
        _play_click()
        self._slide_h(self.settings_frame, 1, 0)

    def _hide_settings(self):
        _play_click()
        self._slide_h(self.settings_frame, 0, 1)

    def _slide_h(self, frame, start_relx, end_relx, duration=300, step=_STEP_MS):
        """Slide *frame* horizontally between two relx positions."""
        frame.place(relx=start_relx, rely=0, relwidth=1, relheight=1)
        frame.lift()

        steps = max(1, duration // step)

        def _animate(k):
            t = k / steps
            t = t * t * (3 - 2 * t)
            relx = start_relx + (end_relx - start_relx) * t
            frame.place(relx=relx, rely=0, relwidth=1, relheight=1)
            if k < steps:
                self.root.after(step, lambda: _animate(k + 1))
            else:
                frame.place(relx=end_relx, rely=0, relwidth=1, relheight=1)

        _animate(1)

    def _show_app(self):
        self._menu_visible = False
        _stop_menu_music()
        self.app_frame.lift()

    def _show_menu(self):
        _play_click()
        self._menu_visible = True
        self.menu_frame.lift()
        # Force background redraw in case <Configure> never fired while hidden
        self.menu_frame.after(10, lambda: self._menu_canvas.event_generate("<Configure>"))
        _play_menu_music(self.root)

    def _show_about(self):
        messagebox.showinfo(
            "About",
            "Jacobi Iteration Method Program\n\n"
            "Solve systems of linear equations (Ax = b) using the\n"
            "Jacobi iterative method for matrix sizes 2×2 through 8×8.\n\n"
            "Features:\n"
            "  • Matrix Operation (2×2 – 8×8)\n"
            "  • Inverse / Determinant (2×2 – 8×8)\n"
            "  • Number Guessing game\n"
            "  • Reaction Timer game\n"
            "  • 10-question Jacobi Quiz\n\n"
            "Built with Python · tkinter · NumPy",
        )

    # =========================================================================
    # MAIN APP  –  static tab bar + collapsible groups + content area
    # =========================================================================
    def _build_app(self):
        # Top bar
        topbar = tk.Frame(self.app_frame, bg=_BG2, pady=4)
        topbar.pack(fill="x", side="top")

        tk.Button(
            topbar,
            text="\u2630  Menu",
            font=("Times New Roman", 12),
            bg=_BG2, fg=_ACCENT2,
            activebackground=_BTN_ACT, activeforeground=_FG_HEAD,
            relief="flat", cursor="hand2",
            command=self._show_menu,
            padx=12,
        ).pack(side="left", padx=8)

        tk.Label(
            topbar,
            text="Jacobi Iteration Method Program",
            font=("Times New Roman", 13, "bold"),
            bg=_BG2, fg=_FG_HEAD,
        ).pack(side="left", padx=20)

        # Static tab bar
        self._tab_bar = tk.Frame(self.app_frame, bg=_TAB_BAR_BG)
        self._tab_bar.pack(fill="x", side="top")

        # Scrollable tab bar canvas
        self._tab_canvas = tk.Canvas(
            self._tab_bar, bg=_TAB_BAR_BG, height=36,
            highlightthickness=0, bd=0,
        )
        self._tab_canvas.pack(side="left", fill="x", expand=True)

        self._tab_inner = tk.Frame(self._tab_canvas, bg=_TAB_BAR_BG)
        self._tab_canvas.create_window((0, 0), window=self._tab_inner, anchor="nw")

        self._tab_inner.bind(
            "<Configure>",
            lambda e: self._tab_canvas.configure(
                scrollregion=self._tab_canvas.bbox("all")
            ),
        )

        # Content area
        self._content_host = tk.Frame(self.app_frame, bg=_BG)
        self._content_host.pack(fill="both", expand=True)

        # Tab state
        self._tabs     = []   # list of (label, content_frame)
        self._tab_btns = []   # parallel list of tk.Button
        self._active_tab = -1

        # Collapsible group state: maps group_name -> list of tab indices
        self._groups = {}
        # Maps group_name -> bool (expanded?)
        self._group_expanded = {}
        # Maps group_name -> group header button
        self._group_btns = {}

        # Build Matrix Operation group header
        self._add_group_header("Matrix Operation")
        for n in (2, 3, 4, 5, 6, 7, 8):
            self._setup_jacobi_tab(n, group="Matrix Operation")

        # Build Inverse/Determinant group header
        self._add_group_header("Inverse / Determinant")
        for n in (2, 3, 4, 5, 6, 7, 8):
            self._setup_inv_det_tab(n, group="Inverse / Determinant")

        # Always-visible tabs
        self._setup_games_tab()
        self._setup_quiz_tab()

        # Both groups start collapsed — hide all their member buttons
        for grp in ("Matrix Operation", "Inverse / Determinant"):
            for idx in self._groups[grp]:
                self._tab_btns[idx].pack_forget()

        # Show first always-visible tab (Mini-Games)
        always_visible_indices = [
            i for i in range(len(self._tabs))
            if not any(i in self._groups[g] for g in self._groups)
        ]
        if always_visible_indices:
            first = always_visible_indices[0]
            self._active_tab = first
            self._tabs[first][1].place(relx=0, rely=0, relwidth=1, relheight=1)
        else:
            # Fallback: show first jacobi tab
            self._active_tab = 0
            self._tabs[0][1].place(relx=0, rely=0, relwidth=1, relheight=1)

        self._refresh_tab_buttons()

    # ------------------------------------------------------------------
    # Group header helper
    # ------------------------------------------------------------------
    def _add_group_header(self, group_name):
        """Add a collapsible group header button to the tab bar."""
        self._groups[group_name] = []
        self._group_expanded[group_name] = False

        btn = tk.Button(
            self._tab_inner,
            text=f"\u25B6 {group_name}",
            font=("Times New Roman", 11, "bold"),
            bg=_BG2, fg=_ACCENT,
            activebackground=_BTN_ACT, activeforeground=_ACCENT2,
            relief="flat", padx=10, pady=4,
            cursor="hand2",
            command=lambda g=group_name: self._toggle_group(g),
        )
        btn.pack(side="left", padx=2, pady=2)
        self._group_btns[group_name] = btn

    def _collapse_all_groups_except(self, keep=None):
        """Collapse every group except *keep*. Rebuilds tab bar order if anything changed."""
        changed = False
        for g in self._groups:
            if g != keep and self._group_expanded.get(g):
                self._group_expanded[g] = False
                self._group_btns[g].config(text=f"\u25B6 {g}")
                for idx in self._groups[g]:
                    self._tab_btns[idx].pack_forget()
                changed = True
        return changed

    def _toggle_group(self, group_name):
        """Toggle the visibility of a collapsible group's tab buttons."""
        expanded = self._group_expanded[group_name]
        new_expanded = not expanded
        self._group_expanded[group_name] = new_expanded
        _play_click()

        # Update header arrow
        arrow = "\u25BC" if new_expanded else "\u25B6"
        self._group_btns[group_name].config(text=f"{arrow} {group_name}")

        if new_expanded:
            # Collapse all other groups first, then rebuild order
            self._collapse_all_groups_except(keep=group_name)
            self._rebuild_tab_bar_order()
        else:
            # Hide member tabs
            for idx in self._groups[group_name]:
                self._tab_btns[idx].pack_forget()

        self._refresh_tab_buttons()

    def _rebuild_tab_bar_order(self):
        """Re-pack all tab bar buttons in the correct order after a group toggle."""
        # Unpack everything
        for child in self._tab_inner.winfo_children():
            child.pack_forget()

        # Re-pack in order: group header, then its members (if expanded), then next group, etc.
        # We need to track the original ordering. The order of groups is Matrix Operation, then Inverse/Det.
        # Always-visible tabs are added after both groups.
        group_order = ["Matrix Operation", "Inverse / Determinant"]
        group_member_set = set()
        for g in group_order:
            group_member_set.update(self._groups[g])

        # Pack group headers and their members
        for grp in group_order:
            self._group_btns[grp].pack(side="left", padx=2, pady=2)
            if self._group_expanded[grp]:
                for idx in self._groups[grp]:
                    self._tab_btns[idx].pack(side="left", padx=1, pady=2)

        # Pack always-visible tab buttons
        for i, btn in enumerate(self._tab_btns):
            if i not in group_member_set:
                btn.pack(side="left", padx=1, pady=2)

    # ------------------------------------------------------------------
    # Static tab helpers (no animation)
    # ------------------------------------------------------------------
    def _add_tab(self, label, frame, group=None):
        """Register a tab label + content frame; create the button."""
        idx = len(self._tabs)
        self._tabs.append((label, frame))

        btn = tk.Button(
            self._tab_inner,
            text=label,
            font=("Times New Roman", 11),
            bg=_TAB_DEFAULT_BG, fg=_TAB_DEFAULT_FG,
            activebackground=_TAB_HOVER_BG, activeforeground=_TAB_HOVER_FG,
            relief="flat", padx=10, pady=4,
            cursor="hand2",
            command=lambda i=idx: self._switch_tab(i),
        )
        btn.pack(side="left", padx=1, pady=2)

        btn.bind("<Enter>", lambda e, i=idx: self._tab_hover_enter(i))
        btn.bind("<Leave>", lambda e, i=idx: self._tab_hover_leave(i))

        self._tab_btns.append(btn)

        if group is not None and group in self._groups:
            self._groups[group].append(idx)

        return idx

    def _refresh_tab_buttons(self):
        """Repaint all tab buttons to reflect the current active index."""
        for i, btn in enumerate(self._tab_btns):
            if i == self._active_tab:
                btn.config(bg=_TAB_SEL_BG, fg=_TAB_SEL_FG)
            else:
                btn.config(bg=_TAB_DEFAULT_BG, fg=_TAB_DEFAULT_FG)

    def _tab_hover_enter(self, idx):
        if idx != self._active_tab:
            self._tab_btns[idx].config(bg=_TAB_HOVER_BG, fg=_TAB_HOVER_FG)

    def _tab_hover_leave(self, idx):
        if idx == self._active_tab:
            self._tab_btns[idx].config(bg=_TAB_SEL_BG, fg=_TAB_SEL_FG)
        else:
            self._tab_btns[idx].config(bg=_TAB_DEFAULT_BG, fg=_TAB_DEFAULT_FG)

    def _switch_tab(self, new_idx):
        """Switch to the tab at new_idx — no animation, immediate swap."""
        if new_idx == self._active_tab:
            return
        _play_click()

        old_idx = self._active_tab

        # Collapse any expanded group that doesn't own the new tab
        if old_idx >= 0:
            new_group = next((g for g, members in self._groups.items() if new_idx in members), None)
            self._collapse_all_groups_except(keep=new_group)

        if old_idx >= 0:
            self._tabs[old_idx][1].place_forget()

        self._active_tab = new_idx
        self._tabs[new_idx][1].place(relx=0, rely=0, relwidth=1, relheight=1)
        self._refresh_tab_buttons()

    # =========================================================================
    # GENERIC NxN JACOBI TAB — two separate tabs: Solve and Solution
    # =========================================================================
    def _setup_jacobi_tab(self, n, group=None):
        """Build two tabs for an n×n Jacobi system: one for inputs, one for results."""

        # ---- TAB 1: Solve (inputs) ----
        solve_outer = tk.Frame(self._content_host, bg=_BG)
        solve_outer.grid_rowconfigure(0, weight=0)
        solve_outer.grid_rowconfigure(1, weight=0)
        solve_outer.grid_rowconfigure(2, weight=1)
        solve_outer.grid_columnconfigure(0, weight=1)

        # -----------------------------------------------------------------
        # ROW 0 — Jacobi Formula Reference (collapsible header)
        # -----------------------------------------------------------------
        formula_header = tk.Label(
            solve_outer,
            text="\u25B6   Jacobi Formula Reference",
            font=("Times New Roman", 12, "bold"),
            bg=_BG2, fg=_ACCENT,
            anchor="w", padx=12, pady=6,
            cursor="hand2",
        )
        formula_header.grid(row=0, column=0, sticky="ew", padx=12, pady=(8, 0))

        formula_frame = tk.Frame(solve_outer, bg=_BG2)

        def _toggle_formula(_e=None, ff=formula_frame, hdr=formula_header):
            if ff.winfo_ismapped():
                ff.grid_remove()
                hdr.config(text="\u25B6   Jacobi Formula Reference")
            else:
                ff.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 4))
                hdr.config(text="\u25BC   Jacobi Formula Reference")

        formula_header.bind("<Button-1>", _toggle_formula)
        formula_header.bind("<Enter>",
            lambda e, h=formula_header: h.config(fg=_ACCENT2))
        formula_header.bind("<Leave>",
            lambda e, h=formula_header: h.config(fg=_ACCENT))

        # Build formula lines
        formula_lines = []
        for i in range(n):
            off_terms = " - ".join(
                f"a{i+1}{j+1}·x{j+1}(k)"
                for j in range(n) if j != i
            )
            formula_lines.append(
                f"x{i+1}(k+1) = ( b{i+1} - {off_terms} ) / a{i+1}{i+1}"
            )
        max_width = max(len(line) for line in formula_lines)

        for i in range(n):
            t = tk.Text(
                formula_frame,
                bg=_BG2, relief='flat', bd=0, highlightthickness=0,
                font=('Courier New', 11),
                height=1,
                width=max_width,
                state='normal',
            )
            t.tag_configure('var',      foreground=_ACCENT2)
            t.tag_configure('eq_paren', foreground=_FG)
            t.tag_configure('b_val',    foreground='#ffd700')
            t.tag_configure('off_diag', foreground='#ffaa55')
            t.tag_configure('diag',     foreground=_ACCENT)

            t.insert(tk.END, f'x{i+1}(k+1)', 'var')
            t.insert(tk.END, ' = ( ',         'eq_paren')
            t.insert(tk.END, f'b{i+1}',       'b_val')
            t.insert(tk.END, ' - ',            'eq_paren')
            off_diag_js = [j for j in range(n) if j != i]
            for idx_j, j in enumerate(off_diag_js):
                t.insert(tk.END, f'a{i+1}{j+1}·x{j+1}(k)', 'off_diag')
                if idx_j < len(off_diag_js) - 1:
                    t.insert(tk.END, ' - ', 'eq_paren')
            t.insert(tk.END, ' ) / ', 'eq_paren')
            t.insert(tk.END, f'a{i+1}{i+1}', 'diag')
            t.insert(tk.END, '\n')
            t.configure(state='disabled')
            _no_select(t)
            t.pack(anchor='w')

        # -----------------------------------------------------------------
        # ROW 2 — scrollable left panel (inputs only)
        # -----------------------------------------------------------------
        left_host = tk.Frame(solve_outer, bg=_BG)
        left_host.grid(row=2, column=0, sticky="nsew", padx=4, pady=4)

        left_canvas = tk.Canvas(left_host, bg=_BG, highlightthickness=0, bd=0)
        left_vsb = ttk.Scrollbar(left_host, orient="vertical", command=left_canvas.yview)
        left_canvas.configure(yscrollcommand=left_vsb.set)
        left_vsb.pack(side="right", fill="y")
        left_canvas.pack(side="left", fill="both", expand=True)

        left_inner = tk.Frame(left_canvas, bg=_BG)
        left_win = left_canvas.create_window((0, 0), window=left_inner, anchor="nw")

        def _left_configure(e):
            left_canvas.configure(scrollregion=left_canvas.bbox("all"))
        left_inner.bind("<Configure>", _left_configure)

        def _left_resize(e):
            left_canvas.itemconfig(left_win, width=e.width)
        left_canvas.bind("<Configure>", _left_resize)

        def _left_wheel(e):
            left_canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        left_canvas.bind("<MouseWheel>", _left_wheel)

        # Card helper
        def _make_card(parent, title):
            card = tk.LabelFrame(
                parent, text=f" {title} ",
                font=("Times New Roman", 12, "bold"),
                bg=_BG2, fg=_ACCENT2,
                bd=1, relief="solid",
                highlightbackground=_BORDER,
                highlightthickness=1,
            )
            card.pack(fill="x", padx=10, pady=6)
            return card

        # Card 1 — Matrix A
        card_a = _make_card(left_inner, "Matrix [A]")
        a_entries = []
        for i in range(n):
            row_entries = []
            for j in range(n):
                e = _num_entry(card_a, width=6, justify="center",
                             bg=_ENTRY_BG, fg=_ENTRY_FG,
                             insertbackground=_ENTRY_FG,
                             relief="flat", bd=1,
                             highlightbackground=_BORDER,
                             highlightthickness=1,
                             font=("Times New Roman", 11))
                e.grid(row=i, column=j, padx=3, pady=3)
                e.insert(0, str(random.randint(10, 15)) if i == j else str(random.randint(1, 3)))
                row_entries.append(e)
            a_entries.append(row_entries)

        # Card 2 — Vector b
        card_b = _make_card(left_inner, "Vector [b]")
        b_entries = []
        for i in range(n):
            tk.Label(card_b, text=f"\u2022  b{i+1} =",
                     bg=_BG2, fg=_ACCENT2,
                     font=("Times New Roman", 11)).grid(row=i, column=0, padx=(8, 2), pady=3, sticky="w")
            e = _num_entry(card_b, width=8, justify="center",
                         bg=_ENTRY_BG, fg=_ENTRY_FG,
                         insertbackground=_ENTRY_FG,
                         relief="flat", bd=1,
                         highlightbackground=_BORDER,
                         highlightthickness=1,
                         font=("Times New Roman", 11))
            e.grid(row=i, column=1, padx=(2, 6), pady=3, sticky="w")
            e.insert(0, str(random.randint(5, 30)))
            b_entries.append(e)

        # Card 3 — Initial guess x(0)
        card_x0 = _make_card(left_inner, "Initial Guess [x(0)]")
        x0_entries = []
        for i in range(n):
            tk.Label(card_x0, text=f"\u2022  x{i+1} =",
                     bg=_BG2, fg=_ACCENT2,
                     font=("Times New Roman", 11)).grid(row=i, column=0, padx=(8, 2), pady=3, sticky="w")
            e = _num_entry(card_x0, width=8, justify="center",
                         bg=_ENTRY_BG, fg=_ENTRY_FG,
                         insertbackground=_ENTRY_FG,
                         relief="flat", bd=1,
                         highlightbackground=_BORDER,
                         highlightthickness=1,
                         font=("Times New Roman", 11))
            e.grid(row=i, column=1, padx=(2, 6), pady=3, sticky="w")
            e.insert(0, "0")
            x0_entries.append(e)

        # Card 4 — Parameters
        card_p = _make_card(left_inner, "Parameters")
        tk.Label(card_p, text="Tolerance \u03B5:", bg=_BG2, fg=_FG,
                 font=("Times New Roman", 11)).grid(row=0, column=0, sticky="w", padx=6, pady=3)
        tol_entry = _num_entry(card_p, width=10, justify="center",
                             bg=_ENTRY_BG, fg=_ENTRY_FG,
                             insertbackground=_ENTRY_FG,
                             relief="flat", bd=1,
                             highlightbackground=_BORDER,
                             highlightthickness=1,
                             font=("Times New Roman", 11))
        tol_entry.insert(0, "0.0001")
        tol_entry.grid(row=0, column=1, padx=6, pady=3, sticky="w")

        tk.Label(card_p, text="Max Iterations:", bg=_BG2, fg=_FG,
                 font=("Times New Roman", 11)).grid(row=1, column=0, sticky="w", padx=6, pady=3)
        max_iter_entry = _num_entry(card_p, width=10, justify="center",
                                  bg=_ENTRY_BG, fg=_ENTRY_FG,
                                  insertbackground=_ENTRY_FG,
                                  relief="flat", bd=1,
                                  highlightbackground=_BORDER,
                                  highlightthickness=1,
                                  font=("Times New Roman", 11))
        max_iter_entry.insert(0, "100")
        max_iter_entry.grid(row=1, column=1, padx=6, pady=3, sticky="w")

        # ---- Keyboard navigation ----
        # Flatten A entries row by row
        all_a = [a_entries[i][j] for i in range(n) for j in range(n)]
        all_entries = all_a + b_entries + x0_entries + [tol_entry, max_iter_entry]

        # _compute_ref[0] is set after sol_tab_idx is known (below)
        _compute_ref = [None]

        def _advance(idx):
            """Advance to next entry; on the last entry fire compute instead."""
            if idx == len(all_entries) - 1:
                if _compute_ref[0]:
                    _compute_ref[0]()
            else:
                nxt = idx + 1
                all_entries[nxt].focus_set()
                all_entries[nxt].select_range(0, tk.END)
            return "break"

        for idx, e in enumerate(all_entries):
            e.bind("<Return>", lambda ev, i=idx: _advance(i))
            e.bind("<space>",  lambda ev, i=idx: _advance(i))

        # ---- TAB 2: Solution (results) ----
        sol_outer = tk.Frame(self._content_host, bg=_BG)

        right_canvas = tk.Canvas(sol_outer, bg=_BG, highlightthickness=0, bd=0)
        right_vsb = ttk.Scrollbar(sol_outer, orient="vertical", command=right_canvas.yview)
        right_canvas.configure(yscrollcommand=right_vsb.set)
        right_vsb.pack(side="right", fill="y")
        right_canvas.pack(side="left", fill="both", expand=True)

        right_inner = tk.Frame(right_canvas, bg=_BG)
        right_win = right_canvas.create_window((0, 0), window=right_inner, anchor="nw")

        def _right_configure(e):
            right_canvas.configure(scrollregion=right_canvas.bbox("all"))
        right_inner.bind("<Configure>", _right_configure)

        def _right_resize(e):
            right_canvas.itemconfig(right_win, width=e.width)
        right_canvas.bind("<Configure>", _right_resize)

        def _right_wheel(e):
            right_canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        right_canvas.bind("<MouseWheel>", _right_wheel)

        # Section 1 — Solution vector
        sol_card = tk.LabelFrame(
            right_inner, text=" Solution Vector ",
            font=("Times New Roman", 12, "bold"),
            bg=_BG2, fg=_ACCENT2,
            bd=1, relief="solid",
            highlightbackground=_BORDER,
            highlightthickness=1,
        )
        sol_card.pack(fill="x", padx=10, pady=6)

        # One row per variable; populated by _run_jacobi
        sol_rows = []
        for i in range(n):
            row_f = tk.Frame(sol_card, bg=_BG2)
            row_f.pack(fill="x", padx=8, pady=2)
            tk.Label(row_f, text=f"\u2022  x{i+1} =",
                     font=("Times New Roman", 12),
                     bg=_BG2, fg=_ACCENT2,
                     anchor="w", width=7).pack(side="left")
            val_lbl = tk.Label(row_f, text="—",
                               font=("Times New Roman", 12),
                               bg=_BG2, fg=_ACCENT,
                               anchor="w")
            val_lbl.pack(side="left")
            sol_rows.append(val_lbl)

        # Section 2 — Determinant
        det_card = tk.LabelFrame(
            right_inner, text=" Determinant of [A] ",
            font=("Times New Roman", 12, "bold"),
            bg=_BG2, fg=_ACCENT2,
            bd=1, relief="solid",
            highlightbackground=_BORDER,
            highlightthickness=1,
        )
        det_card.pack(fill="x", padx=10, pady=6)

        det_label = tk.Label(
            det_card, text="—",
            font=("Times New Roman", 12),
            bg=_BG2, fg=_ACCENT,
            justify="left", anchor="w",
        )
        det_label.pack(fill="x", padx=8, pady=6)

        # Section 3 — Iteration table
        log_card = tk.LabelFrame(
            right_inner, text=" Iteration Log ",
            font=("Times New Roman", 12, "bold"),
            bg=_BG2, fg=_ACCENT2,
            bd=1, relief="solid",
            highlightbackground=_BORDER,
            highlightthickness=1,
        )
        log_card.pack(fill="both", expand=True, padx=10, pady=6)

        log = tk.Text(log_card, wrap="word", font=("Courier New", 11),
                      bg=_BG, fg=_FG, height=20)
        log.tag_configure('iter_header',   background=_BG2, foreground=_FG_HEAD,
                          font=('Courier New', 11, 'bold'), spacing1=4)
        log.tag_configure('var_name',      foreground=_ACCENT2)
        log.tag_configure('eq_paren',      foreground=_FG)
        log.tag_configure('b_val',         foreground='#ffd700')
        log.tag_configure('off_diag',      foreground='#ffaa55')
        log.tag_configure('diag_val',      foreground=_ACCENT)
        log.tag_configure('result_val',    foreground=_ACCENT2, font=('Courier New', 11, 'bold'))
        log.tag_configure('summary_row',   foreground=_FG)
        log.tag_configure('separator',     foreground=_BORDER)
        log.tag_configure('breakdown_indent', lmargin1=16, lmargin2=16)

        log_vsb = ttk.Scrollbar(log_card, orient="vertical", command=log.yview)
        log.configure(yscrollcommand=log_vsb.set)
        _no_select(log)
        log_vsb.pack(side="right", fill="y")
        log.pack(side="left", fill="both", expand=True, padx=4, pady=4)

        # Register the Solve tab first so we know its index, then register Solution tab
        solve_tab_idx = self._add_tab(f"{n}\u00D7{n} Solve", solve_outer, group=group)

        # Compute button — placed after solve_tab_idx is known so the command can reference sol_tab_idx
        # We need sol_tab_idx first, so we add Solution tab next.
        sol_tab_idx = self._add_tab(f"{n}\u00D7{n} Solution", sol_outer, group=group)

        # Now add the Compute button, referencing sol_tab_idx
        compute_btn = tk.Button(
            left_inner,
            text=f"Compute {n}\u00D7{n} Jacobi Solution",
            font=("Times New Roman", 12, "bold"),
            bg=_ACCENT, fg='#1a0033',
            activebackground=_ACCENT2, activeforeground='#1a0033',
            relief="flat", cursor="hand2", pady=8,
            command=lambda _n=n, _sol=sol_tab_idx: (
                _play_click(),
                self._run_jacobi(_n),
                self._switch_tab(_sol),
            ),
        )
        compute_btn.pack(fill="x", padx=10, pady=10)

        # Clear button — wipes all inputs and results for this tab
        clear_btn = tk.Button(
            left_inner,
            text=f"Clear {n}\u00D7{n}",
            font=("Times New Roman", 11),
            bg=_BTN_BG, fg=_FG,
            activebackground=_BTN_ACT, activeforeground=_FG_HEAD,
            relief="flat", cursor="hand2", pady=6,
            command=lambda _n=n: (_play_click(), self._clear_jacobi(_n)),
        )
        clear_btn.pack(fill="x", padx=10, pady=(0, 10))

        # Wire the last-entry auto-compute now that sol_tab_idx is known
        _compute_ref[0] = lambda _n=n, _sol=sol_tab_idx: (
            self._run_jacobi(_n),
            self._switch_tab(_sol),
        )

        # Store references
        if not hasattr(self, "solvers"):
            self.solvers = {}
        self.solvers[n] = {
            "a_entries":      a_entries,
            "b_entries":      b_entries,
            "x0_entries":     x0_entries,
            "max_iter_entry": max_iter_entry,
            "tol_entry":      tol_entry,
            "log":            log,
            "sol_rows":       sol_rows,
            "det_label":      det_label,
        }

    # =========================================================================
    # Matrix Operation MATH
    # =========================================================================
    def _clear_jacobi(self, n):
        """Reset all inputs and results for the n×n Jacobi tab."""
        ui = self.solvers[n]
        # Matrix A — restore random diagonal-dominant defaults
        for i in range(n):
            for j in range(n):
                ui["a_entries"][i][j].delete(0, tk.END)
                ui["a_entries"][i][j].insert(0,
                    str(random.randint(10, 15)) if i == j else str(random.randint(1, 3)))
        # Vector b
        for e in ui["b_entries"]:
            e.delete(0, tk.END)
            e.insert(0, str(random.randint(5, 30)))
        # Initial guess x(0)
        for e in ui["x0_entries"]:
            e.delete(0, tk.END)
            e.insert(0, "0")
        # Parameters
        ui["tol_entry"].delete(0, tk.END)
        ui["tol_entry"].insert(0, "0.0001")
        ui["max_iter_entry"].delete(0, tk.END)
        ui["max_iter_entry"].insert(0, "100")
        # Results
        ui["log"].configure(state="normal")
        ui["log"].delete("1.0", tk.END)
        for lbl in ui["sol_rows"]:
            lbl.config(text="—")
        ui["det_label"].config(text="—")

    def _clear_inv_det(self, n):
        """Reset all inputs and results for the n×n Inverse/Determinant tab."""
        ui = self.inv_det_tabs[n]
        # Matrix entries — restore random defaults
        for i in range(n):
            for j in range(n):
                ui["mat_entries"][i][j].delete(0, tk.END)
                ui["mat_entries"][i][j].insert(0, str(random.randint(1, 9)))
        # Results
        ui["det_label"].config(text="—")
        ui["inv_text"].configure(state="normal")
        ui["inv_text"].delete("1.0", tk.END)
        ui["steps_log"].configure(state="normal")
        ui["steps_log"].delete("1.0", tk.END)

    def _run_jacobi(self, n):
        ui = self.solvers[n]
        log = ui["log"]
        log.delete("1.0", tk.END)
        for lbl in ui["sol_rows"]:
            lbl.config(text="—")
        ui["det_label"].config(text="—")

        try:
            A = np.array(
                [[float(ui["a_entries"][i][j].get()) for j in range(n)] for i in range(n)]
            )
            b = np.array([float(ui["b_entries"][i].get()) for i in range(n)])
            x0_vals = [ui["x0_entries"][i].get().strip() for i in range(n)]
            x = np.array([float(v) if v else 0.0 for v in x0_vals])
            max_iter = int(ui["max_iter_entry"].get())
            tol = float(ui["tol_entry"].get())
        except ValueError:
            messagebox.showerror("Input Error", "All entries must be valid numbers.")
            return

        # Determinant
        try:
            det_val = np.linalg.det(A)
            ui["det_label"].config(text=f"det(A) = {det_val:.6g}")
        except Exception:
            ui["det_label"].config(text="det(A) = (error)")

        # Diagonal-dominance warning
        diag = np.abs(np.diag(A))
        off_diag_sum = np.sum(np.abs(A), axis=1) - diag
        if not np.all(diag > off_diag_sum):
            log.insert(
                tk.END,
                "[!] Warning: Matrix is not strictly diagonally dominant.\n"
                "    The solution may diverge.\n\n",
            )

        # Column widths for the table
        col_iter = 5
        col_res  = 13
        try:
            log_font = tkfont.Font(family="Courier New", size=11)
            avail_chars = max(0, (log.winfo_width() // log_font.measure("M")) - 2)
        except Exception:
            avail_chars = 0
        col_x = (avail_chars - col_iter - col_res - 7) // n - 3
        col_x = max(col_x, 11)

        def _hline(left="\u251C", mid="\u253C", right="\u2524", fill="\u2500"):
            seg_iter = fill * (col_iter + 2)
            seg_xs   = (fill * (col_x + 2) + mid) * (n - 1) + fill * (col_x + 2)
            seg_res  = fill * (col_res + 2)
            return left + seg_iter + mid + seg_xs + mid + seg_res + right + "\n"

        top_border = _hline("\u250C", "\u252C", "\u2510")
        bot_border = _hline("\u2514", "\u2534", "\u2518")
        mid_line   = _hline()
        thick_line = _hline("\u255E", "\u256A", "\u2561", "\u2550")

        h_iter = f" {'Iter':^{col_iter}} "
        h_xs   = "\u2502".join(f" {f'x{i+1}':^{col_x}} " for i in range(n))
        h_res  = f" {'Max Residual':^{col_res}} "

        log.insert(tk.END, top_border, 'separator')
        log.insert(tk.END, f"\u2502{h_iter}\u2502{h_xs}\u2502{h_res}\u2502\n", 'iter_header')
        log.insert(tk.END, thick_line, 'separator')

        converged = False

        for k in range(1, max_iter + 1):
            x_new = np.zeros(n)
            for i in range(n):
                if A[i][i] == 0:
                    messagebox.showerror(
                        "Math Error",
                        f"Zero on main diagonal at A[{i}][{i}]. Cannot divide by zero.",
                    )
                    return
                s = sum(A[i][j] * x[j] for j in range(n) if j != i)
                x_new[i] = (b[i] - s) / A[i][i]

            residual = np.max(np.abs(x_new - x))

            r_iter = f" {k:^{col_iter}} "
            r_xs   = "\u2502".join(f" {x_new[i]:{col_x}.5f} " for i in range(n))
            r_res  = f" {residual:{col_res}.6f} "
            log.insert(tk.END, f"\u2502{r_iter}\u2502{r_xs}\u2502{r_res}\u2502\n", 'summary_row')
            log.insert(tk.END, mid_line, 'separator')

            log.insert(tk.END, f"  \u21B3 Iteration {k} breakdown:\n", 'iter_header')
            for i in range(n):
                off_terms_parts = [(A[i][j], x[j], j) for j in range(n) if j != i]
                log.insert(tk.END, "     ", 'breakdown_indent')
                log.insert(tk.END, f'x{i+1}', 'var_name')
                log.insert(tk.END, ' = ( ', 'eq_paren')
                log.insert(tk.END, f'{b[i]:.5f}', 'b_val')
                log.insert(tk.END, ' - (', 'summary_row')
                for idx2, (aij, xj, _j) in enumerate(off_terms_parts):
                    log.insert(tk.END, f'{aij:.5g}·{xj:.5f}', 'off_diag')
                    if idx2 < len(off_terms_parts) - 1:
                        log.insert(tk.END, ' + ', 'summary_row')
                log.insert(tk.END, ') ) / ', 'summary_row')
                log.insert(tk.END, f'{A[i][i]:.5g}', 'diag_val')
                log.insert(tk.END, '  =  ', 'summary_row')
                log.insert(tk.END, f'{x_new[i]:.5f}\n', 'result_val')
            log.insert(tk.END, "\n")

            if residual < tol:
                converged = True
                x = x_new
                break
            x = x_new

        # Close the table
        log.delete("end-{0}c".format(len(bot_border)), tk.END)
        log.insert(tk.END, bot_border, 'separator')

        if converged:
            log.insert(tk.END, f"\n[OK] Converged in {k} iterations.\n")
            for i, lbl in enumerate(ui["sol_rows"]):
                lbl.config(text=f"{round(x[i], 5)}")
        else:
            log.insert(
                tk.END,
                "\n[FAIL] Max iterations reached without meeting the tolerance.\n",
            )
            for i, lbl in enumerate(ui["sol_rows"]):
                lbl.config(text=f"{round(x[i], 5)}  (not converged)")

    # =========================================================================
    # INVERSE / DETERMINANT TABS
    # =========================================================================
    def _setup_inv_det_tab(self, n, group=None):
        """Build two tabs for an n×n Inverse/Determinant: one for inputs, one for results."""

        # ---- TAB 1: Input ----
        input_outer = tk.Frame(self._content_host, bg=_BG)

        # Scrollable content
        in_vsb = ttk.Scrollbar(input_outer, orient="vertical")
        in_vsb.pack(side="right", fill="y")
        in_canvas = tk.Canvas(input_outer, bg=_BG, highlightthickness=0, bd=0,
                              yscrollcommand=in_vsb.set)
        in_vsb.config(command=in_canvas.yview)
        in_canvas.pack(side="left", fill="both", expand=True)

        in_inner = tk.Frame(in_canvas, bg=_BG)
        in_win_id = in_canvas.create_window((0, 0), window=in_inner, anchor="nw")

        def _in_configure(e):
            in_canvas.configure(scrollregion=in_canvas.bbox("all"))
        in_inner.bind("<Configure>", _in_configure)

        def _in_resize(e):
            in_canvas.itemconfig(in_win_id, width=e.width)
        in_canvas.bind("<Configure>", _in_resize)

        def _in_wheel(e):
            in_canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        in_canvas.bind("<MouseWheel>", _in_wheel)
        in_inner.bind("<MouseWheel>", _in_wheel)

        # Heading
        tk.Label(
            in_inner,
            text=f"Inverse & Determinant  ({n}×{n} Matrix)",
            font=("Times New Roman", 15, "bold"),
            bg=_BG, fg=_ACCENT2,
        ).pack(pady=(12, 4))

        # -----------------------------------------------------------------
        # Formula Reference (collapsible)
        # -----------------------------------------------------------------
        formula_ref_header = tk.Label(
            in_inner,
            text="\u25B6   Formula Reference",
            font=("Times New Roman", 12, "bold"),
            bg=_BG2, fg=_ACCENT,
            anchor="w", padx=12, pady=6,
            cursor="hand2",
        )
        formula_ref_header.pack(fill="x", padx=20, pady=(4, 0))

        formula_ref_frame = tk.Frame(in_inner, bg=_BG2)

        def _toggle_formula_ref(_e=None, ff=formula_ref_frame, hdr=formula_ref_header):
            if ff.winfo_ismapped():
                ff.pack_forget()
                hdr.config(text="\u25B6   Formula Reference")
            else:
                ff.pack(fill="x", padx=20, pady=(0, 4))
                hdr.config(text="\u25BC   Formula Reference")

        formula_ref_header.bind("<Button-1>", _toggle_formula_ref)
        formula_ref_header.bind("<Enter>",
            lambda e, h=formula_ref_header: h.config(fg=_ACCENT2))
        formula_ref_header.bind("<Leave>",
            lambda e, h=formula_ref_header: h.config(fg=_ACCENT))

        # --- Determinant formula section ---
        if n == 2:
            _det_formula_lines = [
                ("Determinant Formula (2×2):\n", "fr_heading"),
                ("  det(A) = ", "fr_plain"),
                ("a₁₁", "fr_var"), ("·", "fr_plain"), ("a₂₂", "fr_var"),
                (" − ", "fr_plain"),
                ("a₁₂", "fr_var"), ("·", "fr_plain"), ("a₂₁", "fr_var"),
                ("\n", "fr_plain"),
            ]
        elif n == 3:
            _det_formula_lines = [
                ("Determinant Formula (3×3)  —  Sarrus / cofactor expansion:\n", "fr_heading"),
                ("  det(A) = ", "fr_plain"),
                ("a₁₁", "fr_var"), ("(", "fr_plain"),
                ("a₂₂", "fr_var"), ("·", "fr_plain"), ("a₃₃", "fr_var"),
                (" − ", "fr_plain"),
                ("a₂₃", "fr_var"), ("·", "fr_plain"), ("a₃₂", "fr_var"),
                (")  −  ", "fr_plain"),
                ("a₁₂", "fr_var"), ("(", "fr_plain"),
                ("a₂₁", "fr_var"), ("·", "fr_plain"), ("a₃₃", "fr_var"),
                (" − ", "fr_plain"),
                ("a₂₃", "fr_var"), ("·", "fr_plain"), ("a₃₁", "fr_var"),
                (")  +  ", "fr_plain"),
                ("a₁₃", "fr_var"), ("(", "fr_plain"),
                ("a₂₁", "fr_var"), ("·", "fr_plain"), ("a₃₂", "fr_var"),
                (" − ", "fr_plain"),
                ("a₂₂", "fr_var"), ("·", "fr_plain"), ("a₃₁", "fr_var"),
                (")\n", "fr_plain"),
            ]
        else:
            _det_formula_lines = [
                (f"Determinant Formula ({n}×{n})  —  Cofactor expansion along row 1:\n", "fr_heading"),
                ("  det(A) = Σⱼ ", "fr_plain"),
                ("(−1)^(1+j)", "fr_accent"),
                (" · ", "fr_plain"),
                ("a₁ⱼ", "fr_var"),
                (" · det(M₁ⱼ)\n", "fr_plain"),
                ("  where  M₁ⱼ  is the minor: the submatrix with row 1 and column j removed.\n", "fr_note"),
                ("  Expansion along row 1:\n", "fr_plain"),
            ]
            _terms = []
            for _j in range(n):
                _sign = "(−1)^(1+" + str(_j + 1) + ")"
                _term = f"a₁{_j+1} · det(M₁{_j+1})"
                _terms.append((_sign, _term))
            for _idx, (_sg, _tm) in enumerate(_terms):
                _det_formula_lines.append(("  " if _idx == 0 else "    + ", "fr_plain"))
                _det_formula_lines.append((_sg, "fr_accent"))
                _det_formula_lines.append((" · " + _tm, "fr_var"))
            _det_formula_lines.append(("\n", "fr_plain"))

        # --- Inverse formula section ---
        if n == 2:
            _inv_formula_lines = [
                ("\nInverse Formula (2×2):\n", "fr_heading"),
                ("  A⁻¹ = (1/det(A)) · [ [", "fr_plain"),
                ("a₂₂", "fr_var"), (", ", "fr_plain"), ("−a₁₂", "fr_accent"),
                ("],  [", "fr_plain"),
                ("−a₂₁", "fr_accent"), (", ", "fr_plain"), ("a₁₁", "fr_var"),
                ("] ]\n", "fr_plain"),
                ("  (swap the main-diagonal entries; negate the off-diagonal entries; divide by det)\n", "fr_note"),
            ]
        else:
            _inv_formula_lines = [
                (f"\nInverse Formula ({n}×{n}):\n", "fr_heading"),
                ("  A⁻¹ = (1/det(A)) · adj(A)\n", "fr_plain"),
                ("  where  adj(A)  is the transpose of the cofactor matrix C.\n", "fr_note"),
                ("  Cᵢⱼ = ", "fr_plain"),
                ("(−1)^(i+j)", "fr_accent"),
                (" · det(Mᵢⱼ)\n", "fr_plain"),
                ("  Mᵢⱼ  = submatrix with row i and column j removed.\n", "fr_note"),
            ]

        _all_lines = _det_formula_lines + _inv_formula_lines
        _plain_text = "".join(seg for seg, _ in _all_lines)
        _fr_max_width = max(len(line) for line in _plain_text.split("\n")) if _plain_text else 60
        _fr_max_width = max(_fr_max_width, 50)
        _fr_line_count = _plain_text.count("\n") + 1

        fr_text = tk.Text(
            formula_ref_frame,
            bg=_BG2, relief="flat", bd=0, highlightthickness=0,
            font=("Courier New", 11),
            height=_fr_line_count,
            width=min(_fr_max_width, 90),
            state="normal",
            wrap="word",
        )
        fr_text.tag_configure("fr_heading", foreground=_ACCENT2,
                              font=("Courier New", 11, "bold"))
        fr_text.tag_configure("fr_plain",   foreground=_FG)
        fr_text.tag_configure("fr_var",     foreground=_ACCENT2)
        fr_text.tag_configure("fr_accent",  foreground="#ffd700")
        fr_text.tag_configure("fr_note",    foreground="#ffaa55",
                              font=("Courier New", 10, "italic"))

        for seg, tag in _all_lines:
            fr_text.insert(tk.END, seg, tag)

        fr_text.configure(state="disabled")
        _no_select(fr_text)
        fr_text.pack(anchor="w", padx=12, pady=6)

        # Input section — matrix grid card
        input_card = tk.LabelFrame(
            in_inner, text=" Matrix Input ",
            font=("Times New Roman", 12, "bold"),
            bg=_BG2, fg=_ACCENT2,
            bd=1, relief="solid",
            highlightbackground=_BORDER, highlightthickness=1,
        )
        input_card.pack(fill="x", padx=20, pady=6)

        mat_entries = []
        for i in range(n):
            row_entries = []
            for j in range(n):
                e = _num_entry(input_card, width=8, justify="center",
                             bg=_ENTRY_BG, fg=_ENTRY_FG,
                             insertbackground=_ENTRY_FG,
                             relief="flat", bd=1,
                             highlightbackground=_BORDER,
                             highlightthickness=1,
                             font=("Times New Roman", 11))
                e.grid(row=i, column=j, padx=4, pady=4)
                e.insert(0, str(random.randint(1, 9)))
                row_entries.append(e)
            mat_entries.append(row_entries)

        # ---- Keyboard navigation (wraps back to first cell) ----
        flat_mat = [mat_entries[i][j] for i in range(n) for j in range(n)]

        # _inv_compute_ref[0] is set after result_tab_idx is known (below)
        _inv_compute_ref = [None]

        def _adv_mat(ev, i=0):
            if i == len(flat_mat) - 1:
                if _inv_compute_ref[0]:
                    _inv_compute_ref[0]()
            else:
                flat_mat[i + 1].focus_set()
                flat_mat[i + 1].select_range(0, tk.END)
            return "break"

        for idx, e in enumerate(flat_mat):
            e.bind("<Return>", lambda ev, i=idx: _adv_mat(ev, i))
            e.bind("<space>",  lambda ev, i=idx: _adv_mat(ev, i))

        # ---- TAB 2: Result ----
        result_outer = tk.Frame(self._content_host, bg=_BG)

        res_vsb = ttk.Scrollbar(result_outer, orient="vertical")
        res_vsb.pack(side="right", fill="y")
        res_canvas = tk.Canvas(result_outer, bg=_BG, highlightthickness=0, bd=0,
                               yscrollcommand=res_vsb.set)
        res_vsb.config(command=res_canvas.yview)
        res_canvas.pack(side="left", fill="both", expand=True)

        res_inner = tk.Frame(res_canvas, bg=_BG)
        res_win_id = res_canvas.create_window((0, 0), window=res_inner, anchor="nw")

        def _res_configure(e):
            res_canvas.configure(scrollregion=res_canvas.bbox("all"))
        res_inner.bind("<Configure>", _res_configure)

        def _res_resize(e):
            res_canvas.itemconfig(res_win_id, width=e.width)
        res_canvas.bind("<Configure>", _res_resize)

        def _res_wheel(e):
            res_canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        res_canvas.bind("<MouseWheel>", _res_wheel)
        res_inner.bind("<MouseWheel>", _res_wheel)

        # Output section — two side-by-side panels
        output_row = tk.Frame(res_inner, bg=_BG)
        output_row.pack(fill="both", expand=False, padx=20, pady=(12, 4))
        output_row.grid_columnconfigure(0, weight=1)
        output_row.grid_columnconfigure(1, weight=2)

        # Determinant panel
        det_card = tk.LabelFrame(
            output_row, text=" Determinant ",
            font=("Times New Roman", 12, "bold"),
            bg=_BG2, fg=_ACCENT2,
            bd=1, relief="solid",
            highlightbackground=_BORDER, highlightthickness=1,
        )
        det_card.grid(row=0, column=0, sticky="nsew", padx=(0, 6), pady=4)

        det_label = tk.Label(
            det_card, text="—",
            font=("Times New Roman", 14, "bold"),
            bg=_BG2, fg=_ACCENT,
            justify="center",
        )
        det_label.pack(expand=True, pady=20, padx=10)

        # Inverse panel
        inv_card = tk.LabelFrame(
            output_row, text=" Inverse Matrix ",
            font=("Times New Roman", 12, "bold"),
            bg=_BG2, fg=_ACCENT2,
            bd=1, relief="solid",
            highlightbackground=_BORDER, highlightthickness=1,
        )
        inv_card.grid(row=0, column=1, sticky="nsew", padx=(6, 0), pady=4)

        inv_text = tk.Text(
            inv_card, wrap="word",
            font=("Courier New", 11),
            bg=_BG2, fg=_ACCENT2,
            relief="flat", bd=0,
            height=n + 2,
        )
        inv_text.pack(fill="both", expand=True, padx=8, pady=8)
        _no_select(inv_text)

        # Solution Steps log card
        steps_card = tk.LabelFrame(
            res_inner, text=" Solution Steps ",
            font=("Times New Roman", 12, "bold"),
            bg=_BG2, fg=_ACCENT2,
            bd=1, relief="solid",
            highlightbackground=_BORDER, highlightthickness=1,
        )
        steps_card.pack(fill="both", expand=True, padx=20, pady=(4, 10))

        steps_log = tk.Text(
            steps_card, wrap="word",
            font=("Courier New", 11),
            bg=_BG, fg=_FG,
            relief="flat", bd=0,
            height=14,
        )
        steps_log.tag_configure("iter_header",
            background=_BG2, foreground=_FG_HEAD,
            font=("Courier New", 11, "bold"), spacing1=4)
        steps_log.tag_configure("var_name",   foreground=_ACCENT2)
        steps_log.tag_configure("eq_paren",   foreground=_FG)
        steps_log.tag_configure("b_val",      foreground="#ffd700")
        steps_log.tag_configure("off_diag",   foreground="#ffaa55")
        steps_log.tag_configure("diag_val",   foreground=_ACCENT)
        steps_log.tag_configure("result_val",
            foreground=_ACCENT2, font=("Courier New", 11, "bold"))
        steps_log.tag_configure("summary_row", foreground=_FG)
        steps_log.tag_configure("separator",   foreground=_BORDER)
        steps_log.tag_configure("note",
            foreground="#ffaa55", font=("Courier New", 10, "italic"))

        steps_vsb = ttk.Scrollbar(steps_card, orient="vertical", command=steps_log.yview)
        steps_log.configure(yscrollcommand=steps_vsb.set)
        _no_select(steps_log)
        steps_vsb.pack(side="right", fill="y")
        steps_log.pack(side="left", fill="both", expand=True, padx=4, pady=4)

        # Register the two tabs
        input_tab_idx = self._add_tab(f"{n}\u00D7{n} Solve", input_outer, group=group)
        result_tab_idx = self._add_tab(f"{n}\u00D7{n} Solution", result_outer, group=group)

        # Compute button (placed on Input tab, switches to Result tab on click)
        compute_btn = tk.Button(
            in_inner,
            text=f"Compute Inverse & Determinant ({n}×{n})",
            font=("Times New Roman", 12, "bold"),
            bg=_ACCENT, fg='#1a0033',
            activebackground=_ACCENT2, activeforeground='#1a0033',
            relief="flat", cursor="hand2", pady=8,
            command=lambda _n=n, _r=result_tab_idx: (_play_click(), self._run_inv_det(_n), self._switch_tab(_r)),
        )

        # Wire the last-cell auto-compute now that result_tab_idx is known
        _inv_compute_ref[0] = lambda _n=n, _r=result_tab_idx: (
            self._run_inv_det(_n), self._switch_tab(_r),
        )
        compute_btn.pack(fill="x", padx=20, pady=8)

        # Clear button — wipes all inputs and results for this tab
        clear_inv_btn = tk.Button(
            in_inner,
            text=f"Clear {n}\u00D7{n}",
            font=("Times New Roman", 11),
            bg=_BTN_BG, fg=_FG,
            activebackground=_BTN_ACT, activeforeground=_FG_HEAD,
            relief="flat", cursor="hand2", pady=6,
            command=lambda _n=n: (_play_click(), self._clear_inv_det(_n)),
        )
        clear_inv_btn.pack(fill="x", padx=20, pady=(0, 8))

        # Store references
        if not hasattr(self, "inv_det_tabs"):
            self.inv_det_tabs = {}
        self.inv_det_tabs[n] = {
            "mat_entries": mat_entries,
            "det_label":   det_label,
            "inv_text":    inv_text,
            "steps_log":   steps_log,
        }

    def _run_inv_det(self, n):
        ui = self.inv_det_tabs[n]
        try:
            M = np.array(
                [[float(ui["mat_entries"][i][j].get()) for j in range(n)] for i in range(n)]
            )
        except ValueError:
            messagebox.showerror("Input Error", "All entries must be valid numbers.")
            return

        det_val = np.linalg.det(M)
        ui["det_label"].config(text=f"det = {det_val:.6g}")

        inv_text = ui["inv_text"]
        inv_text.config(state="normal")
        inv_text.delete("1.0", tk.END)

        if abs(det_val) < 1e-12:
            inv_text.insert(tk.END, "Matrix is singular (det \u2248 0).\nInverse does not exist.")
        else:
            try:
                inv_M = np.linalg.inv(M)
                for i in range(n):
                    row_str = "  ".join(f"{inv_M[i][j]:10.5f}" for j in range(n))
                    inv_text.insert(tk.END, row_str + "\n")
            except np.linalg.LinAlgError as exc:
                inv_text.insert(tk.END, f"Error computing inverse:\n{exc}")

        inv_text.config(state="disabled")

        # -----------------------------------------------------------------
        # Solution Steps log
        # -----------------------------------------------------------------
        log = ui["steps_log"]
        log.config(state="normal")
        log.delete("1.0", tk.END)

        def _w(text, tag="summary_row"):
            log.insert(tk.END, text, tag)

        sep = "\u2550" * 60 + "\n"

        # ---- Determinant steps ----
        _w("DETERMINANT  —  Solution Steps\n", "iter_header")
        _w(sep, "separator")

        if n == 2:
            a11, a12 = M[0][0], M[0][1]
            a21, a22 = M[1][0], M[1][1]
            _w("  Formula:  det(A) = a\u2081\u2081\u00B7a\u2082\u2082 \u2212 a\u2081\u2082\u00B7a\u2082\u2081\n", "var_name")
            _w("  Substituting:\n")
            _w("    det = (")
            _w(f"{a11:.6g}", "b_val"); _w(" \u00D7 "); _w(f"{a22:.6g}", "b_val")
            _w(") \u2212 (")
            _w(f"{a12:.6g}", "off_diag"); _w(" \u00D7 "); _w(f"{a21:.6g}", "off_diag")
            _w(")\n")
            _w(f"      = ({a11*a22:.6g}) \u2212 ({a12*a21:.6g})\n")
            _w("      = "); _w(f"{det_val:.6g}\n", "result_val")

        elif n == 3:
            _w("  Formula:  Cofactor expansion along row 1\n", "var_name")
            _w("  det(A) = a\u2081\u2081(a\u2082\u2082\u00B7a\u2083\u2083 \u2212 a\u2082\u2083\u00B7a\u2083\u2082)"
               "  \u2212  a\u2081\u2082(a\u2082\u2081\u00B7a\u2083\u2083 \u2212 a\u2082\u2083\u00B7a\u2083\u2081)"
               "  +  a\u2081\u2083(a\u2082\u2081\u00B7a\u2083\u2082 \u2212 a\u2082\u2082\u00B7a\u2083\u2081)\n",
               "var_name")
            _w("  Substituting:\n")
            c11 = M[1][1]*M[2][2] - M[1][2]*M[2][1]
            c12 = M[1][0]*M[2][2] - M[1][2]*M[2][0]
            c13 = M[1][0]*M[2][1] - M[1][1]*M[2][0]
            _w("    C\u2081\u2081 = ("); _w(f"{M[1][1]:.6g}", "b_val"); _w("\u00D7"); _w(f"{M[2][2]:.6g}", "b_val")
            _w(") \u2212 ("); _w(f"{M[1][2]:.6g}", "off_diag"); _w("\u00D7"); _w(f"{M[2][1]:.6g}", "off_diag")
            _w(f") = {c11:.6g}\n")
            _w("    C\u2081\u2082 = ("); _w(f"{M[1][0]:.6g}", "b_val"); _w("\u00D7"); _w(f"{M[2][2]:.6g}", "b_val")
            _w(") \u2212 ("); _w(f"{M[1][2]:.6g}", "off_diag"); _w("\u00D7"); _w(f"{M[2][0]:.6g}", "off_diag")
            _w(f") = {c12:.6g}\n")
            _w("    C\u2081\u2083 = ("); _w(f"{M[1][0]:.6g}", "b_val"); _w("\u00D7"); _w(f"{M[2][1]:.6g}", "b_val")
            _w(") \u2212 ("); _w(f"{M[1][1]:.6g}", "off_diag"); _w("\u00D7"); _w(f"{M[2][0]:.6g}", "off_diag")
            _w(f") = {c13:.6g}\n")
            _w("\n")
            _w("    det = "); _w(f"{M[0][0]:.6g}", "b_val"); _w("\u00B7("); _w(f"{c11:.6g}", "diag_val"); _w(")")
            _w("  \u2212  "); _w(f"{M[0][1]:.6g}", "off_diag"); _w("\u00B7("); _w(f"{c12:.6g}", "diag_val"); _w(")")
            _w("  +  "); _w(f"{M[0][2]:.6g}", "off_diag"); _w("\u00B7("); _w(f"{c13:.6g}", "diag_val"); _w(")")
            _w("\n")
            _w(f"       = {M[0][0]*c11:.6g}  \u2212  {M[0][1]*c12:.6g}  +  {M[0][2]*c13:.6g}\n")
            _w("       = "); _w(f"{det_val:.6g}\n", "result_val")

        else:
            # 4x4 and above: cofactor expansion along row 1
            _w(f"  Cofactor expansion along row 1  ({n}\u00D7{n}):\n", "var_name")
            _w("  det(A) = \u03A3\u2C7C  (\u22121)^(1+j) \u00B7 a\u2081\u2C7C \u00B7 det(M\u2081\u2C7C)\n", "var_name")
            _w("\n")
            total_check = 0.0
            term_strs = []
            for j in range(n):
                # Build minor M[1,j] — remove row 0, col j
                minor = np.delete(np.delete(M, 0, axis=0), j, axis=1)
                minor_det = np.linalg.det(minor)
                sign = (-1) ** (0 + j)  # i=0 (row 1), j
                cofactor = sign * minor_det
                term_val = M[0][j] * cofactor
                total_check += term_val
                sign_str = "(+1)" if sign == 1 else "(\u22121)"
                _w(f"    j={j+1}:  "); _w(f"{sign_str}", "b_val")
                _w(" \u00B7 "); _w(f"a\u2081{j+1}={M[0][j]:.6g}", "off_diag")
                _w(" \u00B7 det(M\u2081{j+1}) = ")
                _w(f"{minor_det:.6g}", "diag_val")
                _w("  \u27A1  cofactor term = "); _w(f"{term_val:.6g}\n", "result_val")
                term_strs.append(f"{term_val:.6g}")
            _w("\n")
            _w("  det = " + " + ".join(term_strs) + "\n")
            _w("      = "); _w(f"{det_val:.6g}\n", "result_val")

        # ---- Inverse steps ----
        _w("\n")
        _w(sep, "separator")
        _w("INVERSE  —  Solution Steps\n", "iter_header")
        _w(sep, "separator")

        if abs(det_val) < 1e-12:
            _w("  Matrix is singular (det = 0) \u2014 inverse does not exist.\n", "note")
        else:
            inv_M = np.linalg.inv(M)

            if n == 2:
                a11, a12 = M[0][0], M[0][1]
                a21, a22 = M[1][0], M[1][1]
                _w("  Formula:  A\u207B\u00B9 = (1/det(A)) \u00B7 [ [a\u2082\u2082, \u2212a\u2081\u2082], [\u2212a\u2082\u2081, a\u2081\u2081] ]\n",
                   "var_name")
                _w("  Step 1 — swap main-diagonal entries, negate off-diagonal entries:\n")
                _w(f"    Adjugate = [ [{a22:.6g}, {-a12:.6g}],  [{-a21:.6g}, {a11:.6g}] ]\n",
                   "diag_val")
                _w(f"  Step 2 — divide each entry by det = {det_val:.6g}:\n")
                for i in range(n):
                    row_parts = "  ".join(
                        f"{inv_M[i][j]:10.5f}" for j in range(n)
                    )
                    _w(f"    row {i+1}: [{row_parts}]\n", "result_val")

            else:
                _w(f"  Formula:  A\u207B\u00B9 = (1/det(A)) \u00B7 adj(A)\n", "var_name")
                _w("  Step 1 — Cofactor matrix C  (C\u1D62\u2C7C = (\u22121)^(i+j)\u00B7det(M\u1D62\u2C7C)):\n")
                # Compute cofactor matrix
                C = np.zeros((n, n))
                for i in range(n):
                    for j in range(n):
                        minor = np.delete(np.delete(M, i, axis=0), j, axis=1)
                        C[i][j] = ((-1) ** (i + j)) * np.linalg.det(minor)
                        sign_str = "(+1)" if (-1)**(i+j) == 1 else "(\u22121)"
                        _w(f"    C[{i+1},{j+1}] = {sign_str} \u00B7 det(M[{i+1},{j+1}]) = ")
                        _w(f"{C[i][j]:.6g}\n", "diag_val")
                _w("\n")
                _w("  Step 2 — adj(A) = C\u1D40 (transpose of cofactor matrix):\n")
                adj = C.T
                for i in range(n):
                    row_parts = "  ".join(f"{adj[i][j]:10.5f}" for j in range(n))
                    _w(f"    row {i+1}: [{row_parts}]\n", "b_val")
                _w(f"\n  Step 3 — A\u207B\u00B9 = (1/{det_val:.6g}) \u00B7 adj(A):\n")
                for i in range(n):
                    row_parts = "  ".join(f"{inv_M[i][j]:10.5f}" for j in range(n))
                    _w(f"    row {i+1}: [{row_parts}]\n", "result_val")

        log.see(tk.END)
        log.config(state="disabled")

    # =========================================================================
    # TAB: MINI-GAMES HUB
    # =========================================================================
    def _setup_games_tab(self):
        games_outer = tk.Frame(self._content_host, bg=_BG)

        games_nb = ttk.Notebook(games_outer)
        games_nb.pack(fill="both", expand=True, padx=15, pady=15)

        # --- Game 1: Number Guessing ---
        g1_outer = ttk.Frame(games_nb)
        games_nb.add(g1_outer, text="Number Guessing")
        g1 = ttk.Frame(g1_outer, padding=10)
        g1.place(relx=0.5, rely=0.5, anchor="center")

        self.secret_num = random.randint(1, 100)
        ttk.Label(
            g1, text="I'm thinking of a number between 1 and 100.", font=("Times New Roman", 13)
        ).pack(pady=10)

        row = ttk.Frame(g1)
        row.pack(pady=5)
        self.guess_entry = _num_ttk_entry(row, width=10, justify="center")
        self.guess_entry.pack(side="left", padx=5)
        self.guess_entry.bind("<Return>", lambda e: self._check_guess())
        self.guess_entry.bind("<space>",  lambda e: self._check_guess())
        ttk.Button(row, text="Submit Guess", command=self._check_guess).pack(side="left")

        self.game1_feedback = ttk.Label(
            g1,
            text="Make your first move!",
            font=("Times New Roman", 12, "italic"),
            foreground=_ACCENT,
        )
        self.game1_feedback.pack(pady=15)

        # --- Game 2: Reaction Timer ---
        g2_outer = ttk.Frame(games_nb)
        games_nb.add(g2_outer, text="Reaction Timer")
        g2 = ttk.Frame(g2_outer, padding=10)
        g2.place(relx=0.5, rely=0.5, anchor="center")

        ttk.Label(
            g2,
            text="Click 'Start Test', wait for the button to turn GREEN, then click instantly!",
            wraplength=400,
        ).pack(pady=5)

        self.reflex_btn = tk.Button(
            g2,
            text="Start Test",
            bg=_BTN_BG, fg=_BTN_FG,
            activebackground=_BTN_ACT, activeforeground=_FG_HEAD,
            font=("Times New Roman", 14, "bold"),
            height=4,
            width=25,
            relief="flat",
            command=self._trigger_reflex,
        )
        self.reflex_btn.pack(pady=15)
        self.reflex_state = "IDLE"
        self.start_time = 0

        self._add_tab("Brain Break Mini-Games", games_outer)

    # Game 1 logic
    def _check_guess(self):
        try:
            val = int(self.guess_entry.get())
        except ValueError:
            self.game1_feedback.config(text="Please enter a whole number!", foreground="red")
            return

        if val < self.secret_num:
            self.game1_feedback.config(
                text=f"Too LOW! {val} is below the target. (go higher)", foreground=_ACCENT
            )
        elif val > self.secret_num:
            self.game1_feedback.config(
                text=f"Too HIGH! {val} is above the target. (go lower)", foreground=_ACCENT
            )
        else:
            self.game1_feedback.config(
                text="Correct! Picking a new number...", foreground=_ACCENT2
            )
            self.secret_num = random.randint(1, 100)
        self.guess_entry.delete(0, tk.END)

    # Game 2 logic
    def _trigger_reflex(self):
        if self.reflex_state == "IDLE":
            self.reflex_btn.config(text="Wait for Green...", bg="#5a2a2a", fg="#c08080")
            self.reflex_state = "WAITING"
            self.root.after(random.randint(1500, 4000), self._make_button_green)
        elif self.reflex_state == "WAITING":
            self.reflex_state = "IDLE"
            self.reflex_btn.config(text="Too early! Try again.", bg=_BTN_BG, fg=_BTN_FG)
        elif self.reflex_state == "CLICK_NOW":
            elapsed = (time.time() - self.start_time) * 1000
            self.reflex_state = "IDLE"
            self.reflex_btn.config(
                text=f"Your Time: {int(elapsed)} ms!\nClick to restart.",
                bg=_BTN_BG, fg=_BTN_FG,
            )

    def _make_button_green(self):
        if self.reflex_state == "WAITING":
            self.reflex_state = "CLICK_NOW"
            self.start_time = time.time()
            self.reflex_btn.config(text="CLICK NOW!", bg="#90ee90", fg="#000000")

    # =========================================================================
    # TAB: QUIZ
    # =========================================================================
    def _setup_quiz_tab(self):
        self.quiz_pool = [
            {
                "question": "What does the Jacobi method solve?",
                "options": ["A. Systems of linear equations", "B. Differential equations",
                            "C. Matrix eigenvalues", "D. Polynomial roots"],
                "answer": "A",
            },
            {
                "question": "What condition guarantees Jacobi iteration converges?",
                "options": ["A. Symmetric matrix", "B. Strict diagonal dominance",
                            "C. Positive entries", "D. Square matrix"],
                "answer": "B",
            },
            {
                "question": "In each Jacobi iteration, the new x values are computed using:",
                "options": ["A. Updated values from the same iteration",
                            "B. Only the diagonal entries",
                            "C. Values from the previous iteration",
                            "D. Random initial guesses"],
                "answer": "C",
            },
            {
                "question": "What is the initial guess for x in this program?",
                "options": ["A. All ones", "B. Random values",
                            "C. The b vector", "D. All zeros"],
                "answer": "D",
            },
            {
                "question": "What happens if a diagonal entry A[i][i] equals zero?",
                "options": ["A. Division by zero — solver stops with an error",
                            "B. It is skipped", "C. The iteration continues normally",
                            "D. The value is replaced with 1"],
                "answer": "A",
            },
            {
                "question": "Which numpy function finds the largest absolute residual?",
                "options": ["A. np.sum", "B. np.max with np.abs",
                            "C. np.min", "D. np.linalg.norm"],
                "answer": "B",
            },
            {
                "question": "What does the tolerance parameter control?",
                "options": ["A. Maximum matrix size", "B. Number of decimal places displayed",
                            "C. Stopping threshold for the residual", "D. Display refresh rate"],
                "answer": "C",
            },
            {
                "question": "Which iterative method updates each variable immediately using the latest values?",
                "options": ["A. Jacobi", "B. Gaussian elimination",
                            "C. LU decomposition", "D. Gauss-Seidel"],
                "answer": "D",
            },
            {
                "question": "What is the residual measured in this Jacobi implementation?",
                "options": ["A. Ax - b", "B. Max absolute change in x between iterations",
                            "C. Sum of all x values", "D. Determinant of A"],
                "answer": "B",
            },
            {
                "question": "How many matrix sizes are available in this program?",
                "options": ["A. 5  (2×2 to 6×6)", "B. 6  (2×2 to 7×7)",
                            "C. 8  (1×1 to 8×8)", "D. 7  (2×2 to 8×8)"],
                "answer": "D",
            },
            {
                "question": "The Jacobi method is best described as which kind of method?",
                "options": ["A. A direct method", "B. An iterative method",
                            "C. A probabilistic method", "D. A geometric method"],
                "answer": "B",
            },
            {
                "question": "What form is the system usually written in for the Jacobi method?",
                "options": ["A. Ax = b", "B. x = A + b",
                            "C. A = xb", "D. Ax = 0"],
                "answer": "A",
            },
            {
                "question": "The Jacobi method is most reliable when the matrix is:",
                "options": ["A. Singular", "B. All zeros",
                            "C. Strictly diagonally dominant", "D. Upper triangular only"],
                "answer": "C",
            },
            {
                "question": "In the Jacobi update formula, the denominator is:",
                "options": ["A. The off-diagonal sum", "B. The vector b_i",
                            "C. The determinant", "D. The diagonal entry a_ii"],
                "answer": "D",
            },
            {
                "question": "Which values does Jacobi use when computing a new x during one step?",
                "options": ["A. Values from the previous iteration",
                            "B. The newest values just computed",
                            "C. Random numbers", "D. The exact solution"],
                "answer": "A",
            },
            {
                "question": "The main difference between Jacobi and Gauss-Seidel is that:",
                "options": ["A. Jacobi uses updated values immediately",
                            "B. Gauss-Seidel uses only the diagonal",
                            "C. Gauss-Seidel uses updated values as soon as available",
                            "D. There is no difference"],
                "answer": "C",
            },
            {
                "question": "A good initial guess for an iterative solver:",
                "options": ["A. Has no effect on the result",
                            "B. Always makes the method diverge",
                            "C. Removes the need for a tolerance",
                            "D. Can reduce the number of iterations needed"],
                "answer": "D",
            },
            {
                "question": "Iterative methods are often preferred over direct methods when:",
                "options": ["A. The matrix is small and dense",
                            "B. The matrix is large and sparse",
                            "C. The system has no solution", "D. The matrix is 1x1"],
                "answer": "B",
            },
            {
                "question": "The residual in an iterative method indicates:",
                "options": ["A. The size of the matrix", "B. The number of variables",
                            "C. How far the estimate is from satisfying the system",
                            "D. The cost of the computation"],
                "answer": "C",
            },
            {
                "question": "A common cause of Jacobi failing to converge is:",
                "options": ["A. The matrix lacking diagonal dominance",
                            "B. The matrix being strictly diagonally dominant",
                            "C. The tolerance being too loose",
                            "D. The initial guess being zero"],
                "answer": "A",
            },
            {
                "question": "What does \"convergence\" mean for the Jacobi method?",
                "options": ["A. The answer becomes exactly zero",
                            "B. Successive iterates stop changing within the tolerance",
                            "C. The matrix becomes singular",
                            "D. The program stops running"],
                "answer": "B",
            },
            {
                "question": "A drawback of Jacobi compared to Gauss-Seidel is that Jacobi:",
                "options": ["A. Cannot solve linear systems",
                            "B. Needs more memory for the matrix",
                            "C. Only works for 2x2 systems",
                            "D. Typically converges more slowly"],
                "answer": "D",
            },
            {
                "question": "Why must no diagonal entry equal zero in the Jacobi method?",
                "options": ["A. Zero is not a real number",
                            "B. The determinant would be one",
                            "C. Each update divides by the diagonal entry",
                            "D. Iterations would finish instantly"],
                "answer": "C",
            },
            {
                "question": "\"Diagonal dominance\" means that, in each row:",
                "options": ["A. All entries lie on the diagonal",
                            "B. The diagonal entry exceeds the sum of the others",
                            "C. The matrix is symmetric", "D. The diagonal is zero"],
                "answer": "B",
            },
            {
                "question": "What is typically used to decide when to stop iterating?",
                "options": ["A. A tolerance compared against the change in x",
                            "B. The screen resolution",
                            "C. The font size", "D. The number of buttons"],
                "answer": "A",
            },
            {
                "question": "Which statement about the Jacobi method is true?",
                "options": ["A. It gives the exact answer in one step",
                            "B. It only works for nonlinear systems",
                            "C. It refines an approximate solution over repeated steps",
                            "D. It ignores the coefficient matrix"],
                "answer": "C",
            },
            {
                "question": "Strict diagonal dominance guarantees that Jacobi iteration will:",
                "options": ["A. Diverge", "B. Oscillate forever",
                            "C. Become singular", "D. Converge"],
                "answer": "D",
            },
            {
                "question": "If Jacobi has not converged after many iterations, you would typically:",
                "options": ["A. Increase the tolerance or retry with a better-conditioned matrix",
                            "B. Delete the matrix",
                            "C. Switch off the computer", "D. Use a smaller font"],
                "answer": "A",
            },
        ]

        self.quiz_questions = random.sample(self.quiz_pool, 10)
        self.quiz_index = 0
        self.quiz_score = 0
        self.quiz_answered = False

        outer = tk.Frame(self._content_host, bg=_BG)

        frame = ttk.Frame(outer, padding=20)
        frame.place(relx=0.5, rely=0.5, anchor="center")

        ttk.Label(frame, text="Jacobi Method Quiz", font=("Times New Roman", 16, "bold")).pack(pady=(0, 15))

        self.quiz_progress_label = ttk.Label(frame, text="Question 1 / 10  |  Score: 0",
                                             font=("Times New Roman", 12))
        self.quiz_progress_label.pack()

        self.quiz_progress = ttk.Progressbar(frame, length=500, maximum=len(self.quiz_questions))
        self.quiz_progress.pack(pady=6)

        self.quiz_q_label = ttk.Label(
            frame, text="", font=("Times New Roman", 13), wraplength=600, justify="center"
        )
        self.quiz_q_label.pack(pady=12)

        self.quiz_choice = tk.StringVar(value="")
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(pady=4)

        self.quiz_option_btns = []
        for letter in ("A", "B", "C", "D"):
            btn = tk.Button(
                btn_frame,
                text="",
                font=("Times New Roman", 12),
                width=55,
                anchor="w",
                relief="flat",
                bg=_BG2, fg=_FG,
                activebackground=_BTN_ACT, activeforeground=_FG_HEAD,
                command=lambda l=letter: self._quiz_select(l),
            )
            btn.pack(pady=3)
            self.quiz_option_btns.append(btn)

        self.quiz_feedback = ttk.Label(frame, text="", font=("Times New Roman", 12, "italic"))
        self.quiz_feedback.pack(pady=8)

        self.quiz_action_btn = ttk.Button(frame, text="Submit Answer", command=self._quiz_action)
        self.quiz_action_btn.pack(pady=4)

        ttk.Button(frame, text="Restart Quiz", command=self._quiz_restart).pack(pady=2)

        self._quiz_load_question()

        self._add_tab("Quiz", outer)

    def _quiz_load_question(self):
        q = self.quiz_questions[self.quiz_index]
        total = len(self.quiz_questions)

        self.quiz_progress_label.config(
            text=f"Question {self.quiz_index + 1} / {total}  |  Score: {self.quiz_score}"
        )
        self.quiz_progress["value"] = self.quiz_index

        self.quiz_q_label.config(text=f"Q{self.quiz_index + 1}. {q['question']}")
        for btn, opt in zip(self.quiz_option_btns, q["options"]):
            btn.config(text=opt, bg=_BG2, fg=_FG, relief="flat")

        self.quiz_feedback.config(text="")
        self.quiz_choice.set("")
        self.quiz_answered = False
        self.quiz_action_btn.config(text="Submit Answer", state="normal")

    def _quiz_select(self, letter):
        if self.quiz_answered:
            return
        self.quiz_choice.set(letter)
        labels = ("A", "B", "C", "D")
        for btn, lbl in zip(self.quiz_option_btns, labels):
            btn.config(bg=_BTN_ACT if lbl == letter else _BG2,
                       fg=_FG_HEAD if lbl == letter else _FG)

    def _quiz_action(self):
        if not self.quiz_answered:
            chosen = self.quiz_choice.get()
            if not chosen:
                self.quiz_feedback.config(text="Please select an option first.", foreground="orange")
                return

            self.quiz_answered = True
            correct = self.quiz_questions[self.quiz_index]["answer"]
            labels = ("A", "B", "C", "D")

            for btn, lbl in zip(self.quiz_option_btns, labels):
                if lbl == correct:
                    btn.config(bg="#2a4a2a", fg="#80c880")
                elif lbl == chosen and chosen != correct:
                    btn.config(bg="#4a2a2a", fg="#c88080")

            if chosen == correct:
                self.quiz_score += 1
                self.quiz_feedback.config(text="\u2713 Correct!", foreground=_ACCENT2)
            else:
                self.quiz_feedback.config(
                    text=f"\u2717 Wrong. The correct answer was {correct}.", foreground="#aa6060"
                )

            total = len(self.quiz_questions)
            self.quiz_progress_label.config(
                text=f"Question {self.quiz_index + 1} / {total}  |  Score: {self.quiz_score}"
            )

            if self.quiz_index + 1 < total:
                self.quiz_action_btn.config(text="Next Question")
            else:
                self.quiz_action_btn.config(text="See Results")

        else:
            self.quiz_index += 1
            total = len(self.quiz_questions)
            if self.quiz_index < total:
                self._quiz_load_question()
            else:
                self._quiz_show_results()

    def _quiz_show_results(self):
        total = len(self.quiz_questions)
        self.quiz_progress["value"] = total
        self.quiz_q_label.config(text="Quiz Complete!")
        for btn in self.quiz_option_btns:
            btn.config(text="", bg=_BG2, fg=_FG)
        pct = int(self.quiz_score / total * 100)
        grade = "Excellent!" if pct >= 90 else "Good job!" if pct >= 70 else "Keep practicing!"
        self.quiz_feedback.config(
            text=f"You scored {self.quiz_score} / {total}  ({pct}%)  —  {grade}",
            foreground=_ACCENT,
        )
        self.quiz_action_btn.config(state="disabled")

    def _quiz_restart(self):
        self.quiz_index = 0
        self.quiz_score = 0
        self.quiz_questions = random.sample(self.quiz_pool, 10)
        self._quiz_load_question()


# ===========================================================================
# ENTRY POINT
# ===========================================================================
def main():
    root = tk.Tk()
    root.title("Jacobi Iteration Method Program")
    root.configure(bg=_BG)
    root.geometry("1080x1920")
    root.minsize(720, 580)
    root.state("zoomed")

    welcome = _build_welcome(root)
    members = _build_members(root)
    app = JacobiAllApp(root)

    welcome.place(relx=0, rely=0, relwidth=1, relheight=1)
    welcome.lift()

    def _to_members():
        _fade_to(root, welcome, members)

    def _to_menu():
        def _on_done():
            app._menu_canvas.event_generate("<Configure>")
            app._menu_visible = True
            _play_menu_music(root)
        _fade_to(root, members, app.menu_frame, on_done=_on_done)

    root.after(_WELCOME_MS, _to_members)
    root.after(_WELCOME_MS + _SCREEN_SLIDE_MS + _MEMBERS_MS, _to_menu)

    root.after(_WELCOME_MS, _to_members)
    root.after(_WELCOME_MS + _SCREEN_SLIDE_MS + _MEMBERS_MS, _to_menu)

    root.mainloop()


if __name__ == "__main__":
    main()
