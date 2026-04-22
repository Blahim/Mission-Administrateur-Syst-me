#!/usr/bin/env python3
"""
AdminSys Manager — Interface Graphique Expert
Cross-platform (Windows / Linux / macOS)
Dépendances : pip install customtkinter matplotlib psutil
"""

import os, sys, platform, socket, datetime, threading, queue, time, subprocess, tarfile
import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk
import psutil
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.patches as mpatches

# ═══════════════════════════════════════════════════════════════════════════════
# CONFIGURATION GLOBALE
# ═══════════════════════════════════════════════════════════════════════════════
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

IS_WINDOWS = platform.system() == "Windows"

COLORS = {
    "bg":        "#0d1117",
    "sidebar":   "#161b22",
    "card":      "#21262d",
    "card2":     "#1c2128",
    "border":    "#30363d",
    "accent":    "#58a6ff",
    "accent2":   "#3fb950",
    "accent3":   "#f78166",
    "accent4":   "#d2a679",
    "text":      "#e6edf3",
    "text_dim":  "#8b949e",
    "warning":   "#d29922",
    "danger":    "#f85149",
    "success":   "#3fb950",
    "chart_bg":  "#161b22",
    "chart_grid":"#21262d",
}

FONT_TITLE  = ("Segoe UI", 20, "bold")   if IS_WINDOWS else ("SF Pro Display", 20, "bold")
FONT_HEAD   = ("Segoe UI", 13, "bold")   if IS_WINDOWS else ("SF Pro Text", 13, "bold")
FONT_BODY   = ("Segoe UI", 11)           if IS_WINDOWS else ("SF Pro Text", 11)
FONT_MONO   = ("Consolas", 10)           if IS_WINDOWS else ("Menlo", 10)
FONT_SMALL  = ("Segoe UI", 9)            if IS_WINDOWS else ("SF Pro Text", 9)
FONT_BIG    = ("Segoe UI", 28, "bold")   if IS_WINDOWS else ("SF Pro Display", 28, "bold")

# ═══════════════════════════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════════════════════════
def bytes_hr(n):
    for u in ["o","Ko","Mo","Go","To"]:
        if abs(n) < 1024: return f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} Po"

def run_cmd(cmd, shell=True):
    try:
        r = subprocess.run(cmd, shell=shell, capture_output=True, text=True, timeout=8)
        return r.stdout.strip()
    except Exception:
        return ""

def color_pct(p):
    if p >= 85: return COLORS["danger"]
    if p >= 60: return COLORS["warning"]
    return COLORS["success"]

# ═══════════════════════════════════════════════════════════════════════════════
# COMPOSANTS RÉUTILISABLES
# ═══════════════════════════════════════════════════════════════════════════════
class Card(ctk.CTkFrame):
    def __init__(self, master, **kw):
        super().__init__(master,
            fg_color=COLORS["card"],
            corner_radius=10,
            border_width=1,
            border_color=COLORS["border"],
            **kw)

class SectionLabel(ctk.CTkLabel):
    def __init__(self, master, text, **kw):
        super().__init__(master, text=f"  {text}",
            font=FONT_HEAD,
            text_color=COLORS["accent"],
            anchor="w", **kw)

class ValueRow(ctk.CTkFrame):
    def __init__(self, master, label, value, color=None, **kw):
        super().__init__(master, fg_color="transparent", **kw)
        self.columnconfigure(1, weight=1)
        ctk.CTkLabel(self, text=label, font=FONT_BODY,
            text_color=COLORS["text_dim"], anchor="w", width=200
        ).grid(row=0, column=0, sticky="w", padx=(12,6))
        self.val_label = ctk.CTkLabel(self, text=str(value), font=FONT_MONO,
            text_color=color or COLORS["text"], anchor="w")
        self.val_label.grid(row=0, column=1, sticky="w")

    def update(self, value, color=None):
        self.val_label.configure(text=str(value),
            text_color=color or COLORS["text"])

class GaugeBar(ctk.CTkFrame):
    """Barre de progression avec label et valeur."""
    def __init__(self, master, label, value=0, **kw):
        super().__init__(master, fg_color="transparent", **kw)
        self.columnconfigure(1, weight=1)
        self.lbl = ctk.CTkLabel(self, text=label, font=FONT_BODY,
            text_color=COLORS["text_dim"], width=130, anchor="w")
        self.lbl.grid(row=0, column=0, padx=(12,8))
        self.bar = ctk.CTkProgressBar(self, height=14, corner_radius=6)
        self.bar.grid(row=0, column=1, sticky="ew", padx=(0,8))
        self.pct_lbl = ctk.CTkLabel(self, text="0.0%", font=FONT_MONO,
            text_color=COLORS["text"], width=58)
        self.pct_lbl.grid(row=0, column=2, padx=(0,12))
        self.set(value)

    def set(self, pct):
        clamped = max(0.0, min(100.0, pct))
        self.bar.set(clamped / 100)
        self.bar.configure(progress_color=color_pct(clamped))
        self.pct_lbl.configure(text=f"{clamped:.1f}%",
            text_color=color_pct(clamped))

# ═══════════════════════════════════════════════════════════════════════════════
# PANNEAU — INFORMATIONS SYSTÈME
# ═══════════════════════════════════════════════════════════════════════════════
class SystemPanel(ctk.CTkScrollableFrame):
    def __init__(self, master, **kw):
        super().__init__(master, fg_color="transparent", **kw)
        self._rows = {}
        self._build()
        self.refresh()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)

        # ── Carte OS ─────────────────────────────────────────────────────────
        os_card = Card(self)
        os_card.grid(row=0, column=0, padx=(0,6), pady=6, sticky="nsew")
        SectionLabel(os_card, "🖥  Système d'exploitation").pack(anchor="w", padx=4, pady=(10,4))
        self._separator(os_card)
        for key in ["OS","Distribution","Version","Architecture","Processeur","Build"]:
            r = ValueRow(os_card, key, "—")
            r.pack(fill="x", pady=1)
            self._rows[key] = r
        ctk.CTkFrame(os_card, height=8, fg_color="transparent").pack()

        # ── Carte Identité ────────────────────────────────────────────────────
        id_card = Card(self)
        id_card.grid(row=0, column=1, padx=(6,0), pady=6, sticky="nsew")
        SectionLabel(id_card, "🏷  Identité & Réseau").pack(anchor="w", padx=4, pady=(10,4))
        self._separator(id_card)
        for key in ["Hostname","FQDN","IP locale","IP publique","Interface"]:
            r = ValueRow(id_card, key, "—")
            r.pack(fill="x", pady=1)
            self._rows[key] = r
        ctk.CTkFrame(id_card, height=8, fg_color="transparent").pack()

        # ── Carte Uptime ──────────────────────────────────────────────────────
        up_card = Card(self)
        up_card.grid(row=1, column=0, padx=(0,6), pady=6, sticky="nsew")
        SectionLabel(up_card, "⏱  Temps de fonctionnement").pack(anchor="w", padx=4, pady=(10,4))
        self._separator(up_card)
        for key in ["Uptime","Démarré le","Heure actuelle"]:
            r = ValueRow(up_card, key, "—")
            r.pack(fill="x", pady=1)
            self._rows[key] = r
        ctk.CTkFrame(up_card, height=8, fg_color="transparent").pack()

        # ── Carte Python ──────────────────────────────────────────────────────
        py_card = Card(self)
        py_card.grid(row=1, column=1, padx=(6,0), pady=6, sticky="nsew")
        SectionLabel(py_card, "🐍  Environnement Python").pack(anchor="w", padx=4, pady=(10,4))
        self._separator(py_card)
        for key in ["Version Python","Exécutable","psutil","Plateforme"]:
            r = ValueRow(py_card, key, "—")
            r.pack(fill="x", pady=1)
            self._rows[key] = r
        ctk.CTkFrame(py_card, height=8, fg_color="transparent").pack()

        # ── Bouton Rafraîchir ─────────────────────────────────────────────────
        ctk.CTkButton(self, text="↺  Rafraîchir", font=FONT_HEAD,
            fg_color=COLORS["accent"], hover_color="#1f6feb",
            command=self.refresh, height=36
        ).grid(row=2, column=0, columnspan=2, pady=12, padx=4)

    def _separator(self, parent):
        ctk.CTkFrame(parent, height=1, fg_color=COLORS["border"]).pack(
            fill="x", padx=12, pady=(0,6))

    def refresh(self):
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        data = {}
        data["OS"]           = platform.system()
        data["Version"]      = platform.version()[:55]
        data["Architecture"] = platform.machine()
        data["Processeur"]   = platform.processor()[:45] or "N/A"

        # Distribution
        if IS_WINDOWS:
            try:
                import winreg
                k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                    r"SOFTWARE\Microsoft\Windows NT\CurrentVersion")
                data["Distribution"] = winreg.QueryValueEx(k,"ProductName")[0]
                data["Build"]        = "Build " + winreg.QueryValueEx(k,"CurrentBuildNumber")[0]
            except Exception:
                data["Distribution"] = platform.version()[:40]
                data["Build"]        = platform.release()
        else:
            dist = run_cmd("lsb_release -ds 2>/dev/null || grep PRETTY_NAME /etc/os-release 2>/dev/null | cut -d'\"' -f2")
            data["Distribution"] = dist or "Linux"
            data["Build"]        = run_cmd("uname -r") or platform.release()

        # Réseau
        data["Hostname"]  = socket.gethostname()
        try: data["FQDN"] = socket.getfqdn()
        except: data["FQDN"] = "N/A"

        addrs = psutil.net_if_addrs()
        stats = psutil.net_if_stats()
        ip_local = iface_name = "N/A"
        for iface, addr_list in addrs.items():
            if iface in ("lo","Loopback Pseudo-Interface 1"): continue
            st = stats.get(iface)
            if st and not st.isup: continue
            for a in addr_list:
                if a.family == socket.AF_INET:
                    ip_local   = a.address
                    iface_name = iface
                    break
            if ip_local != "N/A": break
        data["IP locale"]  = ip_local
        data["Interface"]  = iface_name
        data["IP publique"]= "N/A (accès réseau limité)"

        # Uptime
        boot_ts  = psutil.boot_time()
        uptime_s = int(time.time() - boot_ts)
        d=uptime_s//86400; h=(uptime_s%86400)//3600; m=(uptime_s%3600)//60; s=uptime_s%60
        data["Uptime"]        = f"{d}j {h:02d}h {m:02d}m {s:02d}s"
        data["Démarré le"]    = datetime.datetime.fromtimestamp(boot_ts).strftime("%Y-%m-%d  %H:%M:%S")
        data["Heure actuelle"]= datetime.datetime.now().strftime("%Y-%m-%d  %H:%M:%S")

        # Python
        data["Version Python"] = sys.version.split()[0]
        data["Exécutable"]     = sys.executable[:50]
        data["psutil"]         = psutil.__version__
        data["Plateforme"]     = f"{platform.system()} {platform.release()} ({platform.machine()})"

        self.after(0, self._apply, data)

    def _apply(self, data):
        colors = {
            "Hostname": COLORS["accent"],
            "IP locale": COLORS["accent2"],
            "Uptime":   COLORS["accent2"],
        }
        for key, row in self._rows.items():
            val = data.get(key, "N/A")
            row.update(val, colors.get(key))

# ═══════════════════════════════════════════════════════════════════════════════
# PANNEAU — SURVEILLANCE (Graphiques temps réel)
# ═══════════════════════════════════════════════════════════════════════════════
class MonitorPanel(ctk.CTkFrame):
    HISTORY = 60   # secondes d'historique

    def __init__(self, master, **kw):
        super().__init__(master, fg_color="transparent", **kw)
        self._cpu_hist = [0.0] * self.HISTORY
        self._ram_hist = [0.0] * self.HISTORY
        self._running  = True
        self._q        = queue.Queue()
        self._build()
        self._start_collector()
        self._poll_queue()

    def _build(self):
        self.columnconfigure(0, weight=3)
        self.columnconfigure(1, weight=2)
        self.rowconfigure(1, weight=1)

        # ── Jauges rapides (top) ──────────────────────────────────────────────
        gauges = Card(self)
        gauges.grid(row=0, column=0, columnspan=2, padx=4, pady=(4,6), sticky="ew")
        gauges.columnconfigure((0,1,2,3), weight=1)

        metrics = [
            ("CPU",   "cpu",  "%"),
            ("RAM",   "ram",  "%"),
            ("SWAP",  "swap", "%"),
            ("Disque","disk", "%"),
        ]
        self._metric_vals  = {}
        self._metric_bars  = {}
        self._metric_subtxt= {}
        for i, (label, key, unit) in enumerate(metrics):
            f = ctk.CTkFrame(gauges, fg_color=COLORS["card2"], corner_radius=8)
            f.grid(row=0, column=i, padx=6, pady=8, sticky="ew")
            ctk.CTkLabel(f, text=label, font=FONT_SMALL,
                text_color=COLORS["text_dim"]).pack(pady=(8,0))
            self._metric_vals[key] = ctk.CTkLabel(f, text="—", font=FONT_BIG,
                text_color=COLORS["accent"])
            self._metric_vals[key].pack()
            pb = ctk.CTkProgressBar(f, height=8, corner_radius=4)
            pb.set(0); pb.pack(fill="x", padx=12, pady=(2,4))
            self._metric_bars[key] = pb
            sub = ctk.CTkLabel(f, text="", font=FONT_SMALL,
                text_color=COLORS["text_dim"])
            sub.pack(pady=(0,8))
            self._metric_subtxt[key] = sub

        # ── Graphiques CPU + RAM ──────────────────────────────────────────────
        chart_card = Card(self)
        chart_card.grid(row=1, column=0, padx=(4,3), pady=0, sticky="nsew")
        SectionLabel(chart_card, "📈  Historique CPU & RAM (60s)").pack(
            anchor="w", padx=4, pady=(8,4))

        fig = Figure(figsize=(6, 3.2), facecolor=COLORS["chart_bg"])
        fig.subplots_adjust(left=0.08, right=0.97, top=0.92, bottom=0.14, hspace=0.4)
        self._ax_cpu = fig.add_subplot(2,1,1)
        self._ax_ram = fig.add_subplot(2,1,2)
        for ax, label, color in [
            (self._ax_cpu, "CPU %", COLORS["accent"]),
            (self._ax_ram, "RAM %", COLORS["accent2"]),
        ]:
            ax.set_facecolor(COLORS["chart_bg"])
            ax.tick_params(colors=COLORS["text_dim"], labelsize=7)
            for spine in ax.spines.values():
                spine.set_color(COLORS["border"])
            ax.set_ylim(0, 100)
            ax.set_xlim(0, self.HISTORY)
            ax.set_ylabel(label, color=COLORS["text_dim"], fontsize=7)
            ax.grid(True, color=COLORS["chart_grid"], linewidth=0.5, alpha=0.7)
            ax.set_xticks([0,15,30,45,60])
            ax.set_xticklabels(["-60s","-45s","-30s","-15s","now"])

        self._line_cpu, = self._ax_cpu.plot(
            range(self.HISTORY), self._cpu_hist,
            color=COLORS["accent"], linewidth=1.5)
        self._fill_cpu = self._ax_cpu.fill_between(
            range(self.HISTORY), self._cpu_hist,
            color=COLORS["accent"], alpha=0.15)
        self._line_ram, = self._ax_ram.plot(
            range(self.HISTORY), self._ram_hist,
            color=COLORS["accent2"], linewidth=1.5)
        self._fill_ram = self._ax_ram.fill_between(
            range(self.HISTORY), self._ram_hist,
            color=COLORS["accent2"], alpha=0.15)

        canvas = FigureCanvasTkAgg(fig, master=chart_card)
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=8, pady=(0,8))
        self._fig    = fig
        self._canvas = canvas

        # ── Tableau des processus ─────────────────────────────────────────────
        proc_card = Card(self)
        proc_card.grid(row=1, column=1, padx=(3,4), pady=0, sticky="nsew")
        SectionLabel(proc_card, "⚙  Top Processus").pack(anchor="w", padx=4, pady=(8,4))

        # En-tête
        hdr = ctk.CTkFrame(proc_card, fg_color=COLORS["card2"], corner_radius=6)
        hdr.pack(fill="x", padx=8, pady=(0,2))
        hdr.columnconfigure(1, weight=1)
        for col, (txt, w) in enumerate([("PID",52),("Nom",0),("CPU%",52),("MEM%",52)]):
            ctk.CTkLabel(hdr, text=txt, font=FONT_SMALL,
                text_color=COLORS["text_dim"], width=w, anchor="w"
            ).grid(row=0, column=col, padx=4, pady=3, sticky="ew")

        # Corps
        self._proc_frame = ctk.CTkScrollableFrame(
            proc_card, fg_color="transparent", height=260)
        self._proc_frame.pack(fill="both", expand=True, padx=8, pady=(0,8))
        self._proc_rows = []

        # Disques
        disk_card = Card(self)
        disk_card.grid(row=2, column=0, columnspan=2, padx=4, pady=(6,4), sticky="ew")
        SectionLabel(disk_card, "💾  Partitions disque").pack(
            anchor="w", padx=4, pady=(8,4))
        self._disk_frame = ctk.CTkFrame(disk_card, fg_color="transparent")
        self._disk_frame.pack(fill="x", padx=8, pady=(0,10))
        self._disk_bars = {}

    # ── Collecte de données (thread séparé) ───────────────────────────────────
    def _start_collector(self):
        def collect():
            # Init CPU counters
            psutil.cpu_percent(interval=None)
            for p in psutil.process_iter(["pid","name","username","cpu_percent","memory_percent"]):
                try: p.info
                except Exception: pass

            while self._running:
                try:
                    cpu  = psutil.cpu_percent(interval=1)
                    vm   = psutil.virtual_memory()
                    sw   = psutil.swap_memory()
                    net  = psutil.net_io_counters()

                    # Disques
                    disks = {}
                    for part in psutil.disk_partitions(all=False):
                        try:
                            u = psutil.disk_usage(part.mountpoint)
                            disks[part.mountpoint] = u
                        except PermissionError:
                            pass

                    # Processus
                    procs = []
                    for p in psutil.process_iter(["pid","name","username",
                                                   "cpu_percent","memory_percent"]):
                        try: procs.append(dict(p.info))
                        except Exception: pass
                    procs.sort(key=lambda x: x.get("cpu_percent") or 0, reverse=True)

                    self._q.put({
                        "cpu": cpu, "ram": vm.percent,
                        "ram_used": vm.used, "ram_total": vm.total,
                        "swap": sw.percent, "swap_total": sw.total,
                        "disks": disks, "procs": procs[:12],
                    })
                except Exception:
                    time.sleep(2)

        threading.Thread(target=collect, daemon=True).start()

    def _poll_queue(self):
        try:
            while True:
                data = self._q.get_nowait()
                self._update_ui(data)
        except queue.Empty:
            pass
        if self._running:
            self.after(500, self._poll_queue)

    def _update_ui(self, d):
        cpu = d["cpu"]; ram = d["ram"]; sw = d["swap"]
        disk_pct = max((v.percent for v in d["disks"].values()), default=0)

        # Jauges
        for key, pct, sub in [
            ("cpu",  cpu, f"{psutil.cpu_count()} cœurs"),
            ("ram",  ram, f"{bytes_hr(d['ram_used'])} / {bytes_hr(d['ram_total'])}"),
            ("swap", sw,  f"Swap {'active' if d['swap_total']>0 else 'off'}"),
            ("disk", disk_pct, "partition max"),
        ]:
            c = color_pct(pct)
            self._metric_vals[key].configure(text=f"{pct:.0f}%", text_color=c)
            self._metric_bars[key].set(pct/100)
            self._metric_bars[key].configure(progress_color=c)
            self._metric_subtxt[key].configure(text=sub)

        # Graphiques
        self._cpu_hist.pop(0); self._cpu_hist.append(cpu)
        self._ram_hist.pop(0); self._ram_hist.append(ram)
        x = list(range(self.HISTORY))

        self._line_cpu.set_ydata(self._cpu_hist)
        self._line_ram.set_ydata(self._ram_hist)

        # Refaire le fill_between
        self._fill_cpu.remove()
        self._fill_ram.remove()
        self._fill_cpu = self._ax_cpu.fill_between(
            x, self._cpu_hist, color=COLORS["accent"], alpha=0.15)
        self._fill_ram = self._ax_ram.fill_between(
            x, self._ram_hist, color=COLORS["accent2"], alpha=0.15)
        self._canvas.draw_idle()

        # Disques
        for w in self._disk_frame.winfo_children():
            w.destroy()
        for i, (mount, usage) in enumerate(list(d["disks"].items())[:5]):
            self._disk_frame.columnconfigure(i, weight=1)
            f = ctk.CTkFrame(self._disk_frame, fg_color=COLORS["card2"], corner_radius=6)
            f.grid(row=0, column=i, padx=4, pady=2, sticky="ew")
            ctk.CTkLabel(f, text=mount[:18], font=FONT_SMALL,
                text_color=COLORS["text_dim"]).pack(pady=(6,0), padx=8, anchor="w")
            pb = ctk.CTkProgressBar(f, height=10, corner_radius=4)
            pb.set(usage.percent/100)
            pb.configure(progress_color=color_pct(usage.percent))
            pb.pack(fill="x", padx=8, pady=2)
            ctk.CTkLabel(f, text=f"{usage.percent:.0f}%  {bytes_hr(usage.free)} libre",
                font=FONT_SMALL, text_color=color_pct(usage.percent)
            ).pack(pady=(0,6), padx=8, anchor="w")

        # Processus
        for w in self._proc_frame.winfo_children():
            w.destroy()
        for p in d["procs"]:
            cpu_p  = p.get("cpu_percent") or 0.0
            mem_p  = p.get("memory_percent") or 0.0
            name   = (p.get("name") or "?")[:22]
            pid    = p.get("pid", 0)
            row = ctk.CTkFrame(self._proc_frame, fg_color="transparent",
                               corner_radius=4)
            row.pack(fill="x", pady=1)
            row.columnconfigure(1, weight=1)
            clr = color_pct(cpu_p) if cpu_p > 10 else COLORS["text"]
            for col, (txt, w, c) in enumerate([
                (str(pid),   52, COLORS["text_dim"]),
                (name,        0, COLORS["text"]),
                (f"{cpu_p:.1f}%", 52, clr),
                (f"{mem_p:.1f}%", 52, COLORS["text_dim"]),
            ]):
                ctk.CTkLabel(row, text=txt, font=FONT_MONO,
                    text_color=c, width=w, anchor="w"
                ).grid(row=0, column=col, padx=4, pady=2, sticky="ew")

    def destroy(self):
        self._running = False
        super().destroy()

# ═══════════════════════════════════════════════════════════════════════════════
# PANNEAU — GESTION UTILISATEURS
# ═══════════════════════════════════════════════════════════════════════════════
class UsersPanel(ctk.CTkFrame):
    def __init__(self, master, **kw):
        super().__init__(master, fg_color="transparent", **kw)
        self._build()
        self.refresh()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)

        # ── Formulaire actions ────────────────────────────────────────────────
        form_card = Card(self)
        form_card.grid(row=0, column=0, padx=(4,3), pady=4, sticky="ew")
        SectionLabel(form_card, "👤  Gérer un utilisateur").pack(
            anchor="w", padx=4, pady=(10,4))
        ctk.CTkFrame(form_card, height=1, fg_color=COLORS["border"]).pack(
            fill="x", padx=12, pady=(0,8))

        form = ctk.CTkFrame(form_card, fg_color="transparent")
        form.pack(fill="x", padx=12)
        form.columnconfigure(1, weight=1)

        ctk.CTkLabel(form, text="Nom d'utilisateur", font=FONT_BODY,
            text_color=COLORS["text_dim"]).grid(row=0, column=0, pady=4, sticky="w")
        self._user_entry = ctk.CTkEntry(form, placeholder_text="ex: alice",
            font=FONT_MONO, height=32)
        self._user_entry.grid(row=0, column=1, padx=(8,0), pady=4, sticky="ew")

        ctk.CTkLabel(form, text="Mot de passe (Windows)", font=FONT_BODY,
            text_color=COLORS["text_dim"]).grid(row=1, column=0, pady=4, sticky="w")
        self._pwd_entry = ctk.CTkEntry(form, placeholder_text="(optionnel)",
            font=FONT_MONO, height=32, show="●")
        self._pwd_entry.grid(row=1, column=1, padx=(8,0), pady=4, sticky="ew")

        btns = ctk.CTkFrame(form_card, fg_color="transparent")
        btns.pack(fill="x", padx=12, pady=10)
        for text, cmd, color in [
            ("🔍 Vérifier",   self._check_user,   COLORS["accent"]),
            ("➕ Créer",      self._add_user,     COLORS["accent2"]),
            ("🗑 Supprimer",  self._del_user,     COLORS["danger"]),
        ]:
            ctk.CTkButton(btns, text=text, font=FONT_BODY,
                fg_color=color, hover_color=color, height=32,
                command=cmd
            ).pack(side="left", padx=4)

        # ── Info utilisateur ──────────────────────────────────────────────────
        info_card = Card(self)
        info_card.grid(row=0, column=1, padx=(3,4), pady=4, sticky="ew")
        SectionLabel(info_card, "ℹ  Informations").pack(
            anchor="w", padx=4, pady=(10,4))
        ctk.CTkFrame(info_card, height=1, fg_color=COLORS["border"]).pack(
            fill="x", padx=12, pady=(0,8))
        self._info_box = ctk.CTkTextbox(info_card, font=FONT_MONO,
            fg_color=COLORS["card2"], text_color=COLORS["text"],
            height=130, state="disabled")
        self._info_box.pack(fill="both", expand=True, padx=12, pady=(0,12))

        # ── Liste utilisateurs ────────────────────────────────────────────────
        list_card = Card(self)
        list_card.grid(row=1, column=0, columnspan=2, padx=4, pady=(0,4), sticky="nsew")
        hdr = ctk.CTkFrame(list_card, fg_color="transparent")
        hdr.pack(fill="x", padx=4, pady=(10,4))
        SectionLabel(hdr, "📋  Liste des utilisateurs du système").pack(side="left")
        ctk.CTkButton(hdr, text="↺ Rafraîchir", font=FONT_SMALL,
            fg_color=COLORS["accent"], height=26, width=90,
            command=self.refresh
        ).pack(side="right", padx=8)

        self._user_list = ctk.CTkScrollableFrame(
            list_card, fg_color="transparent", height=220)
        self._user_list.pack(fill="both", expand=True, padx=8, pady=(0,8))

    def _set_info(self, text):
        self._info_box.configure(state="normal")
        self._info_box.delete("1.0", "end")
        self._info_box.insert("1.0", text)
        self._info_box.configure(state="disabled")

    def _check_user(self):
        username = self._user_entry.get().strip()
        if not username:
            self._set_info("⚠  Entrez un nom d'utilisateur."); return
        if IS_WINDOWS:
            out = run_cmd(f'net user "{username}"')
            if any(k in out for k in ["Nom complet","Full Name","User name","Nom d'utilisateur"]):
                self._set_info(out)
            else:
                self._set_info(f"✘  L'utilisateur '{username}' n'existe pas.")
        else:
            import pwd, grp
            try:
                e = pwd.getpwnam(username)
                g = grp.getgrgid(e.pw_gid)
                self._set_info(
                    f"✔  Utilisateur trouvé\n\n"
                    f"Nom      : {e.pw_name}\n"
                    f"UID      : {e.pw_uid}\n"
                    f"GID      : {e.pw_gid}\n"
                    f"Groupe   : {g.gr_name}\n"
                    f"Rép.     : {e.pw_dir}\n"
                    f"Shell    : {e.pw_shell}\n"
                    f"Info     : {e.pw_gecos or '—'}"
                )
            except KeyError:
                self._set_info(f"✘  L'utilisateur '{username}' n'existe pas.")

    def _add_user(self):
        username = self._user_entry.get().strip()
        if not username:
            messagebox.showwarning("Attention","Entrez un nom d'utilisateur."); return
        if not messagebox.askyesno("Confirmation",f"Créer l'utilisateur '{username}' ?"):
            return
        if IS_WINDOWS:
            pwd_val = self._pwd_entry.get().strip()
            cmd = f'net user "{username}" "{pwd_val}" /add' if pwd_val else f'net user "{username}" /add'
        else:
            cmd = f"useradd -m '{username}'"
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if r.returncode == 0:
            messagebox.showinfo("Succès", f"Utilisateur '{username}' créé.")
            self.refresh()
        else:
            messagebox.showerror("Erreur",
                r.stderr.strip() or r.stdout.strip() or
                "Droits administrateur requis.")

    def _del_user(self):
        username = self._user_entry.get().strip()
        if not username:
            messagebox.showwarning("Attention","Entrez un nom d'utilisateur."); return
        if not messagebox.askyesno("Confirmation",
            f"⚠  Supprimer définitivement '{username}' ?", icon="warning"):
            return
        cmd = f'net user "{username}" /delete' if IS_WINDOWS else f"userdel -r '{username}'"
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if r.returncode == 0:
            messagebox.showinfo("Succès", f"Utilisateur '{username}' supprimé.")
            self.refresh()
        else:
            messagebox.showerror("Erreur",
                r.stderr.strip() or r.stdout.strip() or
                "Droits administrateur requis.")

    def refresh(self):
        for w in self._user_list.winfo_children():
            w.destroy()
        threading.Thread(target=self._fetch_users, daemon=True).start()

    def _fetch_users(self):
        users = []
        if IS_WINDOWS:
            out = run_cmd("net user")
            for line in out.split("\n"):
                line = line.strip()
                if line and not any(x in line for x in
                    ["Comptes d","User accounts","---","La commande","The command",
                     "exécutée","completed","successfully"]):
                    users.extend([(u, "—", "—", "Windows") for u in line.split()])
        else:
            import pwd
            for e in pwd.getpwall():
                if e.pw_uid >= 1000 and e.pw_name != "nobody":
                    users.append((e.pw_name, str(e.pw_uid), str(e.pw_gid), e.pw_shell))
        self.after(0, self._populate_list, users)

    def _populate_list(self, users):
        # En-tête
        hdr = ctk.CTkFrame(self._user_list, fg_color=COLORS["card2"], corner_radius=6)
        hdr.pack(fill="x", pady=(0,2))
        hdr.columnconfigure(0, weight=1)
        for col, (txt, w) in enumerate([
            ("Utilisateur",120),("UID",60),("GID",60),("Shell/Type",0)
        ]):
            ctk.CTkLabel(hdr, text=txt, font=FONT_SMALL,
                text_color=COLORS["text_dim"], width=w, anchor="w"
            ).grid(row=0, column=col, padx=8, pady=3, sticky="ew")

        for i, (name, uid, gid, shell) in enumerate(users):
            bg = COLORS["card2"] if i%2==0 else "transparent"
            row = ctk.CTkFrame(self._user_list, fg_color=bg, corner_radius=4)
            row.pack(fill="x", pady=1)
            row.columnconfigure(0, weight=1)
            for col, (txt, w, c) in enumerate([
                (name,  120, COLORS["accent"]),
                (uid,    60, COLORS["text"]),
                (gid,    60, COLORS["text_dim"]),
                (shell[:38], 0, COLORS["text_dim"]),
            ]):
                ctk.CTkLabel(row, text=txt, font=FONT_MONO,
                    text_color=c, width=w, anchor="w"
                ).grid(row=0, column=col, padx=8, pady=3, sticky="ew")

# ═══════════════════════════════════════════════════════════════════════════════
# PANNEAU — SAUVEGARDE
# ═══════════════════════════════════════════════════════════════════════════════
class BackupPanel(ctk.CTkFrame):
    def __init__(self, master, **kw):
        super().__init__(master, fg_color="transparent", **kw)
        if IS_WINDOWS:
            self._dest = os.path.join(os.path.expanduser("~"), "AdminSys_Backups")
        else:
            self._dest = os.path.expanduser("~/AdminSys_Backups")
        self._build()
        self._list_backups()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)

        # ── Formulaire sauvegarde ─────────────────────────────────────────────
        form_card = Card(self)
        form_card.grid(row=0, column=0, padx=(4,3), pady=4, sticky="ew")
        SectionLabel(form_card, "💾  Nouvelle sauvegarde").pack(
            anchor="w", padx=4, pady=(10,4))
        ctk.CTkFrame(form_card, height=1, fg_color=COLORS["border"]).pack(
            fill="x", padx=12, pady=(0,8))

        f = ctk.CTkFrame(form_card, fg_color="transparent")
        f.pack(fill="x", padx=12)
        f.columnconfigure(1, weight=1)

        # Source
        ctk.CTkLabel(f, text="Dossier source", font=FONT_BODY,
            text_color=COLORS["text_dim"]).grid(row=0, column=0, pady=4, sticky="w")
        src_row = ctk.CTkFrame(f, fg_color="transparent")
        src_row.grid(row=0, column=1, padx=(8,0), pady=4, sticky="ew")
        src_row.columnconfigure(0, weight=1)
        self._src_entry = ctk.CTkEntry(src_row, font=FONT_MONO,
            placeholder_text="Chemin du dossier...", height=32)
        self._src_entry.grid(row=0, column=0, sticky="ew", padx=(0,4))
        ctk.CTkButton(src_row, text="📂", width=36, height=32,
            command=self._browse_src).grid(row=0, column=1)

        # Destination
        ctk.CTkLabel(f, text="Destination", font=FONT_BODY,
            text_color=COLORS["text_dim"]).grid(row=1, column=0, pady=4, sticky="w")
        dst_row = ctk.CTkFrame(f, fg_color="transparent")
        dst_row.grid(row=1, column=1, padx=(8,0), pady=4, sticky="ew")
        dst_row.columnconfigure(0, weight=1)
        self._dst_entry = ctk.CTkEntry(dst_row, font=FONT_MONO, height=32)
        self._dst_entry.insert(0, self._dest)
        self._dst_entry.grid(row=0, column=0, sticky="ew", padx=(0,4))
        ctk.CTkButton(dst_row, text="📂", width=36, height=32,
            command=self._browse_dst).grid(row=0, column=1)

        ctk.CTkButton(form_card, text="▶  Lancer la sauvegarde",
            font=FONT_HEAD, fg_color=COLORS["accent2"],
            hover_color="#238636", height=36,
            command=self._do_backup
        ).pack(padx=12, pady=8, fill="x")

        # Barre de progression
        self._prog_var = ctk.DoubleVar(value=0)
        self._prog     = ctk.CTkProgressBar(form_card, height=10,
            corner_radius=4, variable=self._prog_var)
        self._prog.pack(fill="x", padx=12, pady=(0,4))
        self._status_lbl = ctk.CTkLabel(form_card, text="En attente...",
            font=FONT_SMALL, text_color=COLORS["text_dim"])
        self._status_lbl.pack(padx=12, pady=(0,10), anchor="w")

        # ── Restauration ─────────────────────────────────────────────────────
        rst_card = Card(self)
        rst_card.grid(row=0, column=1, padx=(3,4), pady=4, sticky="ew")
        SectionLabel(rst_card, "♻  Restaurer une sauvegarde").pack(
            anchor="w", padx=4, pady=(10,4))
        ctk.CTkFrame(rst_card, height=1, fg_color=COLORS["border"]).pack(
            fill="x", padx=12, pady=(0,8))
        g = ctk.CTkFrame(rst_card, fg_color="transparent")
        g.pack(fill="x", padx=12)
        g.columnconfigure(1, weight=1)

        ctk.CTkLabel(g, text="Archive .tar.gz", font=FONT_BODY,
            text_color=COLORS["text_dim"]).grid(row=0, column=0, pady=4, sticky="w")
        ar_row = ctk.CTkFrame(g, fg_color="transparent")
        ar_row.grid(row=0, column=1, padx=(8,0), pady=4, sticky="ew")
        ar_row.columnconfigure(0, weight=1)
        self._arc_entry = ctk.CTkEntry(ar_row, font=FONT_MONO,
            placeholder_text="Chemin archive...", height=32)
        self._arc_entry.grid(row=0, column=0, sticky="ew", padx=(0,4))
        ctk.CTkButton(ar_row, text="📂", width=36, height=32,
            command=self._browse_arc).grid(row=0, column=1)

        ctk.CTkLabel(g, text="Destination restore", font=FONT_BODY,
            text_color=COLORS["text_dim"]).grid(row=1, column=0, pady=4, sticky="w")
        rd_row = ctk.CTkFrame(g, fg_color="transparent")
        rd_row.grid(row=1, column=1, padx=(8,0), pady=4, sticky="ew")
        rd_row.columnconfigure(0, weight=1)
        self._rdst_entry = ctk.CTkEntry(rd_row, font=FONT_MONO,
            placeholder_text="Dossier de restauration...", height=32)
        self._rdst_entry.grid(row=0, column=0, sticky="ew", padx=(0,4))
        ctk.CTkButton(rd_row, text="📂", width=36, height=32,
            command=self._browse_rdst).grid(row=0, column=1)

        ctk.CTkButton(rst_card, text="♻  Restaurer",
            font=FONT_HEAD, fg_color=COLORS["accent4"],
            height=36, command=self._do_restore
        ).pack(padx=12, pady=8, fill="x")
        ctk.CTkFrame(rst_card, height=4, fg_color="transparent").pack()

        # ── Liste des sauvegardes ─────────────────────────────────────────────
        lst_card = Card(self)
        lst_card.grid(row=1, column=0, columnspan=2, padx=4, pady=(0,4), sticky="nsew")
        hdr = ctk.CTkFrame(lst_card, fg_color="transparent")
        hdr.pack(fill="x", padx=4, pady=(10,4))
        SectionLabel(hdr, "📦  Archives existantes").pack(side="left")
        ctk.CTkButton(hdr, text="↺", font=FONT_BODY, width=36, height=26,
            fg_color=COLORS["accent"], command=self._list_backups
        ).pack(side="right", padx=8)
        self._backup_list = ctk.CTkScrollableFrame(
            lst_card, fg_color="transparent", height=180)
        self._backup_list.pack(fill="both", expand=True, padx=8, pady=(0,8))

    def _browse_src(self):
        d = filedialog.askdirectory()
        if d: self._src_entry.delete(0,"end"); self._src_entry.insert(0,d)

    def _browse_dst(self):
        d = filedialog.askdirectory()
        if d: self._dst_entry.delete(0,"end"); self._dst_entry.insert(0,d)

    def _browse_arc(self):
        f = filedialog.askopenfilename(filetypes=[("Archives","*.tar.gz")])
        if f: self._arc_entry.delete(0,"end"); self._arc_entry.insert(0,f)

    def _browse_rdst(self):
        d = filedialog.askdirectory()
        if d: self._rdst_entry.delete(0,"end"); self._rdst_entry.insert(0,d)

    def _do_backup(self):
        src  = self._src_entry.get().strip().strip('"')
        dest = self._dst_entry.get().strip().strip('"')
        if not src or not os.path.isdir(src):
            messagebox.showerror("Erreur", f"Dossier source invalide : '{src}'"); return
        threading.Thread(target=self._backup_thread, args=(src,dest), daemon=True).start()

    def _backup_thread(self, src, dest):
        self.after(0, self._status_lbl.configure, {"text":"⟳ Calcul en cours..."})
        self.after(0, self._prog_var.set, 0)
        try:
            os.makedirs(dest, exist_ok=True)
            files = [(os.path.join(dp,f)) for dp,_,fn in os.walk(src) for f in fn]
            total = len(files) or 1
            ts   = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            name = os.path.basename(src.rstrip("/\\"))
            arc  = os.path.join(dest, f"backup_{name}_{ts}.tar.gz")
            with tarfile.open(arc, "w:gz") as tar:
                for i, fp in enumerate(files, 1):
                    try: tar.add(fp, arcname=os.path.relpath(fp, os.path.dirname(src)))
                    except Exception: pass
                    pct = i / total
                    self.after(0, self._prog_var.set, pct)
                    self.after(0, self._status_lbl.configure,
                        {"text": f"⟳ {i}/{total} fichiers... {pct*100:.0f}%"})
            sz = os.path.getsize(arc)
            self.after(0, self._status_lbl.configure,
                {"text": f"✔  Sauvegarde terminée — {bytes_hr(sz)}",
                 "text_color": COLORS["success"]})
            self.after(0, self._list_backups)
        except Exception as e:
            self.after(0, self._status_lbl.configure,
                {"text": f"✘  Erreur : {e}", "text_color": COLORS["danger"]})

    def _do_restore(self):
        arc  = self._arc_entry.get().strip().strip('"')
        dest = self._rdst_entry.get().strip().strip('"') or \
               os.path.join(os.path.expanduser("~"), "AdminSys_Restore")
        if not arc or not os.path.exists(arc):
            messagebox.showerror("Erreur","Archive introuvable."); return
        threading.Thread(target=self._restore_thread, args=(arc,dest), daemon=True).start()

    def _restore_thread(self, arc, dest):
        try:
            os.makedirs(dest, exist_ok=True)
            with tarfile.open(arc, "r:gz") as tar:
                tar.extractall(dest)
            self.after(0, messagebox.showinfo, "Succès", f"Restauré dans '{dest}'.")
        except Exception as e:
            self.after(0, messagebox.showerror, "Erreur", str(e))

    def _list_backups(self):
        for w in self._backup_list.winfo_children():
            w.destroy()
        dest = self._dst_entry.get().strip() if hasattr(self,"_dst_entry") else self._dest
        if not os.path.isdir(dest):
            ctk.CTkLabel(self._backup_list, text="Aucune sauvegarde trouvée.",
                font=FONT_BODY, text_color=COLORS["text_dim"]
            ).pack(pady=8); return
        archives = sorted(
            [f for f in os.listdir(dest) if f.endswith(".tar.gz")], reverse=True)
        if not archives:
            ctk.CTkLabel(self._backup_list, text="Aucune archive trouvée.",
                font=FONT_BODY, text_color=COLORS["text_dim"]
            ).pack(pady=8); return
        hdr = ctk.CTkFrame(self._backup_list, fg_color=COLORS["card2"], corner_radius=6)
        hdr.pack(fill="x", pady=(0,2))
        hdr.columnconfigure(0, weight=1)
        for col, (txt, w) in enumerate([("Nom archive",0),("Taille",80),("Date",140)]):
            ctk.CTkLabel(hdr, text=txt, font=FONT_SMALL,
                text_color=COLORS["text_dim"], width=w, anchor="w"
            ).grid(row=0, column=col, padx=8, pady=3, sticky="ew")
        for i, a in enumerate(archives):
            full  = os.path.join(dest, a)
            sz    = os.path.getsize(full)
            mtime = datetime.datetime.fromtimestamp(os.path.getmtime(full))
            bg = COLORS["card2"] if i%2==0 else "transparent"
            row = ctk.CTkFrame(self._backup_list, fg_color=bg, corner_radius=4)
            row.pack(fill="x", pady=1)
            row.columnconfigure(0, weight=1)
            for col, (txt, w, c) in enumerate([
                (a[:55],          0, COLORS["text"]),
                (bytes_hr(sz),   80, COLORS["accent4"]),
                (mtime.strftime("%Y-%m-%d %H:%M"), 140, COLORS["text_dim"]),
            ]):
                ctk.CTkLabel(row, text=txt, font=FONT_MONO,
                    text_color=c, width=w, anchor="w"
                ).grid(row=0, column=col, padx=8, pady=3, sticky="ew")

# ═══════════════════════════════════════════════════════════════════════════════
# PANNEAU — SÉCURITÉ
# ═══════════════════════════════════════════════════════════════════════════════
class SecurityPanel(ctk.CTkScrollableFrame):
    def __init__(self, master, **kw):
        super().__init__(master, fg_color="transparent", **kw)
        self._build()
        self.refresh()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)

        # ── Sessions actives ──────────────────────────────────────────────────
        sess_card = Card(self)
        sess_card.grid(row=0, column=0, padx=(4,3), pady=4, sticky="nsew")
        hdr = ctk.CTkFrame(sess_card, fg_color="transparent")
        hdr.pack(fill="x", padx=4, pady=(10,4))
        SectionLabel(hdr, "🟢  Sessions actives").pack(side="left")
        self._sessions_box = ctk.CTkTextbox(sess_card, font=FONT_MONO,
            fg_color=COLORS["card2"], text_color=COLORS["text"],
            height=160, state="disabled")
        self._sessions_box.pack(fill="both", expand=True, padx=12, pady=(0,12))

        # ── Connexions réseau ─────────────────────────────────────────────────
        net_card = Card(self)
        net_card.grid(row=0, column=1, padx=(3,4), pady=4, sticky="nsew")
        SectionLabel(net_card, "🔌  Ports en écoute (LISTEN)").pack(
            anchor="w", padx=4, pady=(10,4))
        self._ports_box = ctk.CTkTextbox(net_card, font=FONT_MONO,
            fg_color=COLORS["card2"], text_color=COLORS["text"],
            height=160, state="disabled")
        self._ports_box.pack(fill="both", expand=True, padx=12, pady=(0,12))

        # ── Tentatives échouées ───────────────────────────────────────────────
        fail_card = Card(self)
        fail_card.grid(row=1, column=0, padx=(4,3), pady=4, sticky="nsew")
        SectionLabel(fail_card, "⚠  Tentatives de connexion échouées").pack(
            anchor="w", padx=4, pady=(10,4))
        self._fail_box = ctk.CTkTextbox(fail_card, font=FONT_MONO,
            fg_color=COLORS["card2"], text_color=COLORS["text"],
            height=160, state="disabled")
        self._fail_box.pack(fill="both", expand=True, padx=12, pady=(0,12))

        # ── Processus suspects ────────────────────────────────────────────────
        proc_card = Card(self)
        proc_card.grid(row=1, column=1, padx=(3,4), pady=4, sticky="nsew")
        SectionLabel(proc_card, "🔴  Processus à haute charge (> 80% CPU)").pack(
            anchor="w", padx=4, pady=(10,4))
        self._susp_box = ctk.CTkTextbox(proc_card, font=FONT_MONO,
            fg_color=COLORS["card2"], text_color=COLORS["text"],
            height=160, state="disabled")
        self._susp_box.pack(fill="both", expand=True, padx=12, pady=(0,12))

        # ── Bouton rafraîchir ─────────────────────────────────────────────────
        ctk.CTkButton(self, text="↺  Rafraîchir la sécurité",
            font=FONT_HEAD, fg_color=COLORS["accent"],
            height=36, command=self.refresh
        ).grid(row=2, column=0, columnspan=2, pady=8, padx=4)

    def _set_box(self, box, text):
        box.configure(state="normal")
        box.delete("1.0","end")
        box.insert("1.0", text)
        box.configure(state="disabled")

    def refresh(self):
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        # Sessions
        sess_lines = []
        try:
            users = psutil.users()
            if users:
                sess_lines.append(f"{'Utilisateur':<16} {'Terminal':<12} {'Depuis':<20} Hôte")
                sess_lines.append("─"*60)
                for u in users:
                    since = datetime.datetime.fromtimestamp(u.started).strftime("%Y-%m-%d %H:%M")
                    sess_lines.append(f"{u.name:<16} {(u.terminal or '—'):<12} {since:<20} {u.host or 'local'}")
            else:
                sess_lines.append("Aucune session active détectée.")
        except Exception as e:
            sess_lines.append(f"Erreur : {e}")

        # Ports
        ports_lines = []
        try:
            conns = psutil.net_connections(kind="inet")
            listen = [c for c in conns if c.status == "LISTEN"]
            ports_lines.append(f"{'Port':>8}  {'Adresse':<24} {'PID':>7}  Processus")
            ports_lines.append("─"*56)
            seen = set()
            for c in sorted(listen, key=lambda x: x.laddr.port if x.laddr else 0)[:20]:
                if c.laddr and c.laddr.port not in seen:
                    seen.add(c.laddr.port)
                    try:    pname = psutil.Process(c.pid).name() if c.pid else "—"
                    except: pname = "—"
                    addr = f"{c.laddr.ip}:{c.laddr.port}"
                    ports_lines.append(f"{c.laddr.port:>8}  {addr:<24} {c.pid or 0:>7}  {pname}")
            if not listen:
                ports_lines.append("Aucun port en écoute.")
        except psutil.AccessDenied:
            ports_lines.append("Accès refusé — relancez en administrateur.")
        except Exception as e:
            ports_lines.append(f"Erreur : {e}")

        # Tentatives
        fail_lines = []
        if IS_WINDOWS:
            ps_cmd = (
                "Get-WinEvent -LogName Security -MaxEvents 15 "
                "-FilterXPath '*[System[EventID=4625]]' "
                "| Select-Object TimeCreated,"
                "@{N='U';E={$_.Properties[5].Value}},"
                "@{N='IP';E={$_.Properties[19].Value}} "
                "| Format-Table -AutoSize"
            )
            out = run_cmd(["powershell","-NoProfile","-Command",ps_cmd], shell=False)
            fail_lines.append(out if out and len(out.strip())>10
                else "✔  Aucune tentative récente\n(EventID 4625 — droits admin requis)")
        else:
            found = False
            for src in [
                "journalctl -u ssh --since='24h ago' --no-pager 2>/dev/null | grep -i 'fail\\|invalid' | tail -10",
                "grep -i 'failed\\|invalid' /var/log/auth.log 2>/dev/null | tail -10",
                "grep -i 'failed\\|invalid' /var/log/secure 2>/dev/null | tail -10",
            ]:
                out = run_cmd(src)
                if out: fail_lines.append(out); found=True; break
            if not found:
                fail_lines.append("✔  Aucune tentative détectée\n(ou logs inaccessibles)")

        # Suspects
        susp_lines = []
        psutil.cpu_percent(interval=None)
        time.sleep(0.8)
        suspects = []
        for p in psutil.process_iter(["pid","name","username","cpu_percent"]):
            try:
                if (p.info.get("cpu_percent") or 0) > 80:
                    suspects.append(p.info)
            except Exception:
                pass
        if suspects:
            susp_lines.append(f"{'PID':>7}  {'Nom':<25} {'CPU%':>8}  Utilisateur")
            susp_lines.append("─"*56)
            for p in suspects:
                susp_lines.append(
                    f"{p.get('pid',0):>7}  {(p.get('name') or '?'):<25}"
                    f" {p.get('cpu_percent',0):>7.1f}%  {p.get('username','?')}")
        else:
            susp_lines.append("✔  Aucun processus suspect (CPU > 80%)")

        self.after(0, self._apply,
            "\n".join(sess_lines), "\n".join(ports_lines),
            "\n".join(fail_lines), "\n".join(susp_lines))

    def _apply(self, sess, ports, fail, susp):
        self._set_box(self._sessions_box, sess)
        self._set_box(self._ports_box,    ports)
        self._set_box(self._fail_box,     fail)
        self._set_box(self._susp_box,     susp)

# ═══════════════════════════════════════════════════════════════════════════════
# APPLICATION PRINCIPALE
# ═══════════════════════════════════════════════════════════════════════════════
class AdminSysApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("AdminSys Manager")
        self.geometry("1280x800")
        self.minsize(1000, 680)
        self.configure(fg_color=COLORS["bg"])
        self._active_panel = None
        self._panels       = {}
        self._nav_btns     = {}
        self._build_layout()
        self._nav("system")
        self._tick_clock()

    # ── Mise en page globale ──────────────────────────────────────────────────
    def _build_layout(self):
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)

        # Header
        self._build_header()

        # Sidebar
        self._build_sidebar()

        # Contenu principal
        self._main = ctk.CTkFrame(self, fg_color=COLORS["bg"])
        self._main.grid(row=1, column=1, sticky="nsew", padx=(0,8), pady=(0,6))
        self._main.columnconfigure(0, weight=1)
        self._main.rowconfigure(0, weight=1)

        # Status bar
        self._build_statusbar()

    def _build_header(self):
        hdr = ctk.CTkFrame(self, fg_color=COLORS["sidebar"],
            corner_radius=0, height=58,
            border_width=0)
        hdr.grid(row=0, column=0, columnspan=2, sticky="ew")
        hdr.columnconfigure(1, weight=1)
        hdr.grid_propagate(False)

        # Logo + titre
        logo = ctk.CTkFrame(hdr, fg_color="transparent")
        logo.grid(row=0, column=0, padx=16, pady=8)
        ctk.CTkLabel(logo, text="⚙", font=("Segoe UI Emoji",24),
            text_color=COLORS["accent"]).pack(side="left", padx=(0,8))
        ctk.CTkLabel(logo, text="AdminSys Manager",
            font=FONT_TITLE, text_color=COLORS["text"]
        ).pack(side="left")

        # Infos rapides
        info = ctk.CTkFrame(hdr, fg_color="transparent")
        info.grid(row=0, column=1, padx=16)
        self._hdr_host = ctk.CTkLabel(info,
            text=f"🖥  {socket.gethostname()}", font=FONT_BODY,
            text_color=COLORS["text_dim"])
        self._hdr_host.pack(side="left", padx=12)
        self._hdr_os = ctk.CTkLabel(info,
            text=f"{'🪟' if IS_WINDOWS else '🐧'}  {platform.system()} {platform.release()}",
            font=FONT_BODY, text_color=COLORS["text_dim"])
        self._hdr_os.pack(side="left", padx=12)

        # Horloge
        self._clock_lbl = ctk.CTkLabel(hdr, text="",
            font=FONT_MONO, text_color=COLORS["accent"])
        self._clock_lbl.grid(row=0, column=2, padx=16)

        # Séparateur bas
        ctk.CTkFrame(self, height=1, fg_color=COLORS["border"]
        ).grid(row=0, column=0, columnspan=2, sticky="ews")

    def _build_sidebar(self):
        sb = ctk.CTkFrame(self, fg_color=COLORS["sidebar"],
            corner_radius=0, width=200)
        sb.grid(row=1, column=0, sticky="nsew", pady=(1,0))
        sb.grid_propagate(False)
        sb.columnconfigure(0, weight=1)

        ctk.CTkLabel(sb, text="NAVIGATION", font=FONT_SMALL,
            text_color=COLORS["text_dim"]
        ).pack(anchor="w", padx=16, pady=(16,6))

        nav_items = [
            ("system",   "🖥",  "Système"),
            ("monitor",  "📊",  "Performances"),
            ("users",    "👤",  "Utilisateurs"),
            ("backup",   "💾",  "Sauvegarde"),
            ("security", "🔒",  "Sécurité"),
        ]
        for key, icon, label in nav_items:
            btn = ctk.CTkButton(sb,
                text=f"  {icon}  {label}",
                anchor="w", font=FONT_BODY,
                fg_color="transparent",
                hover_color=COLORS["card"],
                text_color=COLORS["text_dim"],
                height=40, corner_radius=8,
                command=lambda k=key: self._nav(k)
            )
            btn.pack(fill="x", padx=8, pady=2)
            self._nav_btns[key] = btn

        # Séparateur
        ctk.CTkFrame(sb, height=1, fg_color=COLORS["border"]
        ).pack(fill="x", padx=16, pady=16)

        # Infos bas de sidebar
        ctk.CTkLabel(sb, text="Python " + sys.version.split()[0],
            font=FONT_SMALL, text_color=COLORS["text_dim"]
        ).pack(anchor="w", padx=16)
        ctk.CTkLabel(sb, text="psutil " + psutil.__version__,
            font=FONT_SMALL, text_color=COLORS["text_dim"]
        ).pack(anchor="w", padx=16, pady=(2,0))

        # Mode sombre / clair
        ctk.CTkFrame(sb, height=1, fg_color=COLORS["border"]
        ).pack(fill="x", padx=16, pady=12)
        ctk.CTkLabel(sb, text="Thème", font=FONT_SMALL,
            text_color=COLORS["text_dim"]
        ).pack(anchor="w", padx=16)
        self._theme_sw = ctk.CTkSwitch(sb, text="Mode sombre",
            font=FONT_SMALL, text_color=COLORS["text_dim"],
            command=self._toggle_theme)
        self._theme_sw.pack(anchor="w", padx=16, pady=4)
        self._theme_sw.select()

        # Quitter
        ctk.CTkButton(sb, text="✖  Quitter",
            anchor="w", font=FONT_BODY,
            fg_color="transparent",
            hover_color=COLORS["danger"],
            text_color=COLORS["danger"],
            height=36, corner_radius=8,
            command=self._quit
        ).pack(fill="x", padx=8, pady=8, side="bottom")

    def _build_statusbar(self):
        sb = ctk.CTkFrame(self, fg_color=COLORS["sidebar"],
            corner_radius=0, height=28)
        sb.grid(row=2, column=0, columnspan=2, sticky="ew")
        sb.grid_propagate(False)
        sb.columnconfigure(1, weight=1)
        self._status_main = ctk.CTkLabel(sb,
            text="✔  Prêt", font=FONT_SMALL,
            text_color=COLORS["success"])
        self._status_main.grid(row=0, column=0, padx=12, pady=4, sticky="w")
        self._status_right = ctk.CTkLabel(sb, text="", font=FONT_SMALL,
            text_color=COLORS["text_dim"])
        self._status_right.grid(row=0, column=2, padx=12, sticky="e")

    # ── Navigation ────────────────────────────────────────────────────────────
    def _nav(self, key):
        # Désactiver l'ancien bouton
        for k, btn in self._nav_btns.items():
            btn.configure(
                fg_color=COLORS["accent"] if k==key else "transparent",
                text_color=COLORS["text"]  if k==key else COLORS["text_dim"],
                font=(FONT_BODY[0], FONT_BODY[1],
                      "bold" if k==key else "normal"),
            )

        # Cacher l'ancien panel
        if self._active_panel and self._active_panel.winfo_exists():
            self._active_panel.grid_forget()

        # Créer ou réafficher le panel
        if key not in self._panels or not self._panels[key].winfo_exists():
            panel_cls = {
                "system":   SystemPanel,
                "monitor":  MonitorPanel,
                "users":    UsersPanel,
                "backup":   BackupPanel,
                "security": SecurityPanel,
            }[key]
            self._panels[key] = panel_cls(self._main)

        self._panels[key].grid(row=0, column=0, sticky="nsew")
        self._active_panel = self._panels[key]
        labels = {"system":"Système","monitor":"Performances",
                  "users":"Utilisateurs","backup":"Sauvegarde","security":"Sécurité"}
        self._status_main.configure(text=f"  Module : {labels[key]}")
        self._status_right.configure(
            text=f"Mis à jour : {datetime.datetime.now().strftime('%H:%M:%S')}")

    def _tick_clock(self):
        now = datetime.datetime.now().strftime("%Y-%m-%d  %H:%M:%S")
        self._clock_lbl.configure(text=f"🕐  {now}")
        self.after(1000, self._tick_clock)

    def _toggle_theme(self):
        if self._theme_sw.get():
            ctk.set_appearance_mode("dark")
        else:
            ctk.set_appearance_mode("light")

    def _quit(self):
        if messagebox.askyesno("Quitter","Fermer AdminSys Manager ?"):
            self.destroy()

# ═══════════════════════════════════════════════════════════════════════════════
# POINT D'ENTRÉE
# ═══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    app = AdminSysApp()
    app.mainloop()
