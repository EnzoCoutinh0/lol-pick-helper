"""
LoL Pick Helper - janela do programa.

Mostra a melhor escolha da sua lista de campeões durante a seleção.
Só sugere: quem escolhe e trava o campeão é você.
"""
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

import core
import opgg
import stats

LABEL2POS = {label: pos for pos, label in core.POSITIONS}
POS_LABELS = [label for _, label in core.POSITIONS]

# Paleta inspirada no cliente do LoL
BG = "#0A1428"
PANEL = "#0F1D33"
CARD = "#16243D"
LINE = "#2B3D5C"
GOLD = "#C8AA6E"
GOLD_HI = "#F0E6D2"
TEXT = "#E8E6E3"
MUTED = "#8B97AB"
GOOD = "#3DDC97"
BAD = "#FF5C6C"
WARN = "#F2C94C"

FONT = "Segoe UI"
SEMI = "Segoe UI Semibold"


def score_color(score):
    return GOOD if score >= 1 else BAD if score <= -1 else TEXT


def stars(n):
    n = max(0, min(5, int(n)))
    return "★" * n + "☆" * (5 - n)


def apply_theme(root):
    root.configure(bg=BG)
    st = ttk.Style(root)
    try:
        st.theme_use("clam")
    except tk.TclError:
        pass
    st.configure(".", background=BG, foreground=TEXT, fieldbackground=PANEL, bordercolor=LINE,
                 lightcolor=PANEL, darkcolor=PANEL, troughcolor=PANEL, font=(FONT, 10),
                 insertcolor=TEXT, selectbackground=GOLD, selectforeground=BG)
    st.configure("TFrame", background=BG)
    st.configure("TLabel", background=BG, foreground=TEXT)
    st.configure("Muted.TLabel", foreground=MUTED, font=(FONT, 9))
    st.configure("TLabelframe", background=BG, bordercolor=LINE, relief="solid", borderwidth=1)
    st.configure("TLabelframe.Label", background=BG, foreground=GOLD, font=(SEMI, 10))
    st.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(0, 0, 0, 0))
    st.configure("TNotebook.Tab", background=PANEL, foreground=MUTED, padding=(14, 8),
                 borderwidth=0, font=(SEMI, 10))
    st.map("TNotebook.Tab", background=[("selected", CARD)], foreground=[("selected", GOLD_HI)])
    st.configure("TButton", background=CARD, foreground=TEXT, bordercolor=LINE, padding=(12, 6),
                 focusthickness=0, focuscolor=CARD)
    st.map("TButton", background=[("disabled", PANEL), ("active", LINE)], foreground=[("disabled", MUTED)])
    st.configure("Gold.TButton", background=GOLD, foreground=BG, bordercolor=GOLD, font=(SEMI, 10),
                 focuscolor=GOLD)
    st.map("Gold.TButton", background=[("disabled", LINE), ("active", GOLD_HI)],
           foreground=[("disabled", MUTED)])
    st.configure("TEntry", fieldbackground=PANEL, foreground=TEXT, bordercolor=LINE, padding=5)
    st.configure("TCombobox", fieldbackground=PANEL, background=CARD, foreground=TEXT, arrowcolor=GOLD,
                 bordercolor=LINE, padding=4)
    st.map("TCombobox", fieldbackground=[("readonly", PANEL)], foreground=[("readonly", TEXT)],
           selectbackground=[("readonly", PANEL)], selectforeground=[("readonly", TEXT)])
    st.configure("TSpinbox", fieldbackground=PANEL, background=CARD, foreground=TEXT, arrowcolor=GOLD,
                 bordercolor=LINE, padding=4)
    st.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT, rowheight=30,
                 bordercolor=LINE, borderwidth=0)
    st.map("Treeview", background=[("selected", LINE)], foreground=[("selected", GOLD_HI)])
    st.configure("Treeview.Heading", background=CARD, foreground=GOLD, relief="flat", font=(SEMI, 9),
                 padding=(6, 5))
    st.map("Treeview.Heading", background=[("active", LINE)])
    st.configure("TCheckbutton", background=BG, foreground=TEXT, indicatorbackground=PANEL,
                 indicatorforeground=GOLD)
    st.map("TCheckbutton", background=[("active", BG)])
    st.configure("Horizontal.TProgressbar", background=GOLD, troughcolor=PANEL, bordercolor=LINE,
                 lightcolor=GOLD, darkcolor=GOLD)
    st.configure("Vertical.TScrollbar", background=CARD, troughcolor=PANEL, bordercolor=PANEL,
                 arrowcolor=GOLD)
    root.option_add("*TCombobox*Listbox.background", PANEL)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", GOLD)
    root.option_add("*TCombobox*Listbox.selectForeground", BG)
    root.option_add("*TCombobox*Listbox.font", (FONT, 10))


def dark_title_bar(root):
    """Barra de título escura no Windows 10/11."""
    if os.name != "nt":
        return
    try:
        import ctypes
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        value = ctypes.c_int(1)
        for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE (novo e antigo)
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(value),
                                                          ctypes.sizeof(value)) == 0:
                break
    except Exception:
        pass


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(core.APP_NAME)
        self.geometry("540x720")
        self.minsize(500, 640)

        self.cfg = core.load_config()
        self.id2name = core.load_champion_cache()
        self.champions = sorted(self.id2name.values())
        self.stats_db = stats.StatsDB()
        self.opgg = opgg.Provider(on_update=lambda: self.q.put(("opgg", None)))
        self.stats_thread = None
        self.stats_stop = threading.Event()
        self.stats_has_data = False
        self.session = None
        self.q = queue.Queue()
        self.stop = threading.Event()
        self.autocomplete_boxes = []
        self.icon_cache = {}

        apply_theme(self)
        self._build_ui()
        dark_title_bar(self)
        self.attributes("-topmost", bool(self.cfg.get("always_on_top", True)))
        self._refresh_pool()
        self._refresh_mu_champs()
        self._refresh_stats_summary()
        self._render()

        threading.Thread(
            target=core.watch_client,
            args=(self.q, lambda: self.cfg.get("install_dir", ""), self.stop),
            daemon=True,
        ).start()
        self.after(300, self._poll)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # --------------------------------------------------------------- ícones
    def _icon(self, name, size):
        """Ícone do campeão (do cliente do LoL), ou None se ainda não foi baixado."""
        cid = self._name2id().get(core.norm(name))
        key = (cid, size)
        if key in self.icon_cache:
            return self.icon_cache[key]
        img = None
        if cid is not None:
            path = os.path.join(core.icons_dir(), f"{cid}.png")
            if os.path.isfile(path):
                try:
                    full = tk.PhotoImage(file=path)
                    factor = max(1, round(full.width() / size))
                    img = full.subsample(factor) if factor > 1 else full
                except tk.TclError:
                    img = None
        self.icon_cache[key] = img
        return img

    def _name2id(self):
        return {core.norm(n): i for i, n in self.id2name.items()}

    def _icon_label(self, parent, name, size, bg):
        img = self._icon(name, size)
        if img is not None:
            lbl = tk.Label(parent, image=img, bg=bg, bd=0)
            lbl.image = img
            return lbl
        initials = "".join(w[0] for w in str(name).replace("'", " ").split()[:2]).upper() or "?"
        return tk.Label(parent, text=initials, bg=LINE, fg=GOLD_HI, font=(SEMI, max(8, size // 3)),
                        width=2 if size < 40 else 3, height=1 if size < 40 else 2)

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        header = tk.Frame(self, bg=BG)
        header.pack(fill="x", padx=16, pady=(14, 8))
        tk.Label(header, text="LOL PICK HELPER", bg=BG, fg=GOLD, font=(SEMI, 14)).pack(side="left")
        tk.Label(header, text=f"v{core.APP_VERSION}", bg=BG, fg=MUTED, font=(FONT, 9)).pack(
            side="left", padx=(6, 0), pady=(4, 0))
        self.status_var = tk.StringVar(value="Iniciando…")
        tk.Label(header, textvariable=self.status_var, bg=BG, fg=MUTED, font=(FONT, 9)).pack(side="right")
        self.status_dot = tk.Label(header, text="●", bg=BG, fg=WARN, font=(FONT, 11))
        self.status_dot.pack(side="right", padx=(0, 4))
        tk.Frame(self, bg=GOLD, height=1).pack(fill="x", padx=16)

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=12, pady=(10, 12))
        nb.add(self._build_live_tab(nb), text="Seleção")
        nb.add(self._build_pool_tab(nb), text="Campeões")
        nb.add(self._build_stats_tab(nb), text="Estatísticas")
        nb.add(self._build_mu_tab(nb), text="Ajuste manual")
        nb.add(self._build_settings_tab(nb), text="Ajustes")

    def _section_title(self, parent, text, bg=BG, pady=(14, 6)):
        tk.Label(parent, text=text.upper(), bg=bg, fg=GOLD, font=(SEMI, 9)).pack(anchor="w", pady=pady)

    def _build_live_tab(self, parent):
        f = tk.Frame(parent, bg=BG, padx=14, pady=8)

        info = tk.Frame(f, bg=PANEL, padx=12, pady=10)
        info.pack(fill="x", pady=(6, 0))
        info.columnconfigure(1, weight=1)
        self.pos_var = tk.StringVar()
        self.unavail_var = tk.StringVar()
        tk.Label(info, text="POSIÇÃO", bg=PANEL, fg=MUTED, font=(SEMI, 8)).grid(row=0, column=0, sticky="w")
        tk.Label(info, textvariable=self.pos_var, bg=PANEL, fg=GOLD_HI, font=(SEMI, 10)).grid(
            row=0, column=1, sticky="w", padx=(10, 0))
        tk.Label(info, text="INIMIGOS", bg=PANEL, fg=MUTED, font=(SEMI, 8)).grid(
            row=1, column=0, sticky="w", pady=(8, 0))
        self.enemy_chips = tk.Frame(info, bg=PANEL)
        self.enemy_chips.grid(row=1, column=1, sticky="w", padx=(10, 0), pady=(8, 0))
        tk.Label(info, text="FORA", bg=PANEL, fg=MUTED, font=(SEMI, 8)).grid(
            row=2, column=0, sticky="nw", pady=(8, 0))
        tk.Label(info, textvariable=self.unavail_var, bg=PANEL, fg=MUTED, font=(FONT, 9),
                 wraplength=380, justify="left").grid(row=2, column=1, sticky="w", padx=(10, 0), pady=(8, 0))

        self._section_title(f, "Melhor escolha")
        self.best_card = tk.Frame(f, bg=CARD, highlightbackground=GOLD, highlightthickness=1, padx=14, pady=12)
        self.best_card.pack(fill="x")
        self.best_icon_holder = tk.Frame(self.best_card, bg=CARD)
        self.best_icon_holder.pack(side="left", anchor="n")
        best_text = tk.Frame(self.best_card, bg=CARD)
        best_text.pack(side="left", fill="x", expand=True, padx=(14, 0))
        self.best_var = tk.StringVar()
        tk.Label(best_text, textvariable=self.best_var, bg=CARD, fg=GOLD_HI, font=(SEMI, 22)).pack(anchor="w")
        self.best_score = tk.Label(best_text, text="", bg=CARD, fg=TEXT, font=(SEMI, 11))
        self.best_score.pack(anchor="w")
        self.best_why = tk.StringVar()
        tk.Label(best_text, textvariable=self.best_why, bg=CARD, fg=MUTED, font=(FONT, 9),
                 justify="left", wraplength=340).pack(anchor="w", pady=(6, 0))

        self._section_title(f, "Alternativas")
        self.alt_box = tk.Frame(f, bg=BG)
        self.alt_box.pack(fill="both", expand=True)

        tk.Label(f, text="Só sugestão: quem escolhe e trava o campeão é você.", bg=BG, fg=MUTED,
                 font=(FONT, 8)).pack(anchor="w", side="bottom", pady=(8, 0))
        return f

    def _tree(self, parent, value_title, value_width):
        frame = ttk.Frame(parent)
        tree = ttk.Treeview(frame, columns=("shown", "raw"), displaycolumns=("shown",),
                            show="tree headings", height=10, selectmode="browse")
        tree.heading("#0", text="Campeão", anchor="w")
        tree.heading("shown", text=value_title)
        tree.column("#0", width=220, anchor="w")
        tree.column("shown", width=value_width, anchor="center")
        tree.tag_configure("good", foreground=GOOD)
        tree.tag_configure("bad", foreground=BAD)
        sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        return frame, tree

    def _build_pool_tab(self, parent):
        f = ttk.Frame(parent, padding=14)
        top = ttk.Frame(f)
        top.pack(fill="x")
        ttk.Label(top, text="Posição").pack(side="left")
        self.pool_pos = ttk.Combobox(top, values=POS_LABELS, state="readonly", width=10)
        self.pool_pos.set("Mid")
        self.pool_pos.pack(side="left", padx=8)
        self.pool_pos.bind("<<ComboboxSelected>>", lambda e: self._refresh_pool())
        self.pool_count = ttk.Label(top, style="Muted.TLabel")
        self.pool_count.pack(side="right")

        frame, self.pool_tree = self._tree(f, "Domínio", 140)
        frame.pack(fill="both", expand=True, pady=10)
        self.pool_tree.bind("<<TreeviewSelect>>", self._pool_selected)

        form = ttk.LabelFrame(f, text=" Adicionar ou editar ", padding=10)
        form.pack(fill="x")
        ttk.Label(form, text="Campeão").grid(row=0, column=0, sticky="w")
        ttk.Label(form, text="Domínio (1 a 5)").grid(row=0, column=1, sticky="w", padx=8)
        self.pool_champ = self._champion_box(form)
        self.pool_champ.grid(row=1, column=0, sticky="we", pady=(4, 0))
        self.pool_comfort = ttk.Spinbox(form, from_=1, to=5, width=5)
        self.pool_comfort.set(3)
        self.pool_comfort.grid(row=1, column=1, padx=8, pady=(4, 0), sticky="w")
        btns = ttk.Frame(form)
        btns.grid(row=2, column=0, columnspan=2, sticky="w", pady=(10, 0))
        ttk.Button(btns, text="Salvar", style="Gold.TButton", command=self._add_pool).pack(side="left")
        ttk.Button(btns, text="Remover", command=self._remove_pool).pack(side="left", padx=8)
        form.columnconfigure(0, weight=1)
        ttk.Label(f, text="1 = sei o básico · 5 = é meu main", style="Muted.TLabel").pack(anchor="w", pady=(8, 0))
        return f

    def _build_mu_tab(self, parent):
        f = ttk.Frame(parent, padding=14)
        top = ttk.Frame(f)
        top.pack(fill="x")
        ttk.Label(top, text="Meu campeão").pack(side="left")
        self.mu_me = ttk.Combobox(top, state="readonly", width=18)
        self.mu_me.pack(side="left", padx=8)
        self.mu_me.bind("<<ComboboxSelected>>", lambda e: self._refresh_mu())

        frame, self.mu_tree = self._tree(f, "Ajuste", 120)
        self.mu_tree.heading("#0", text="Contra", anchor="w")
        frame.pack(fill="both", expand=True, pady=10)
        self.mu_tree.bind("<<TreeviewSelect>>", self._mu_selected)

        form = ttk.LabelFrame(f, text=" Adicionar ou editar ", padding=10)
        form.pack(fill="x")
        ttk.Label(form, text="Inimigo").grid(row=0, column=0, sticky="w")
        ttk.Label(form, text="Ajuste (-3 a +3)").grid(row=0, column=1, sticky="w", padx=8)
        self.mu_enemy = self._champion_box(form)
        self.mu_enemy.grid(row=1, column=0, sticky="we", pady=(4, 0))
        self.mu_value = ttk.Spinbox(form, from_=-3, to=3, width=5)
        self.mu_value.set(0)
        self.mu_value.grid(row=1, column=1, padx=8, pady=(4, 0), sticky="w")
        btns = ttk.Frame(form)
        btns.grid(row=2, column=0, columnspan=2, sticky="w", pady=(10, 0))
        ttk.Button(btns, text="Salvar", style="Gold.TButton", command=self._add_mu).pack(side="left")
        ttk.Button(btns, text="Remover", command=self._remove_mu).pack(side="left", padx=8)
        form.columnconfigure(0, weight=1)
        ttk.Label(f, text="Opcional: corrige as estatísticas com a sua experiência.\n"
                          "-3 = perco muito · +3 = ganho fácil. Soma à nota das estatísticas.",
                  style="Muted.TLabel", justify="left").pack(anchor="w", pady=(8, 0))
        return f

    def _build_stats_tab(self, parent):
        f = ttk.Frame(parent, padding=14)

        acc = ttk.LabelFrame(f, text=" Conta Riot ", padding=10)
        acc.pack(fill="x")
        ttk.Label(acc, text="Chave da API").grid(row=0, column=0, columnspan=2, sticky="w")
        self.key_var = tk.StringVar(value=self.cfg.get("api_key", ""))
        ttk.Entry(acc, textvariable=self.key_var, show="•").grid(row=1, column=0, columnspan=2, sticky="we", pady=4)
        ttk.Button(acc, text="Pegar chave",
                   command=lambda: webbrowser.open("https://developer.riotgames.com/")).grid(
            row=1, column=2, padx=(8, 0))
        ttk.Label(acc, text="Grátis com a sua conta Riot. A chave de desenvolvimento vale 24 horas.",
                  style="Muted.TLabel").grid(row=2, column=0, columnspan=3, sticky="w")
        ttk.Label(acc, text="Região").grid(row=3, column=0, sticky="w", pady=(10, 0))
        ttk.Label(acc, text="Seu Riot ID (ex.: Nome#BR1)").grid(row=3, column=1, columnspan=2, sticky="w",
                                                                padx=(8, 0), pady=(10, 0))
        self.region_box = ttk.Combobox(acc, values=[r.upper() for r in stats.REGIONS], state="readonly", width=8)
        self.region_box.set(self.cfg.get("region", "br1").upper())
        self.region_box.grid(row=4, column=0, sticky="w", pady=(4, 0))
        self.riot_id_var = tk.StringVar(value=self.cfg.get("riot_id", ""))
        ttk.Entry(acc, textvariable=self.riot_id_var).grid(row=4, column=1, columnspan=2, sticky="we",
                                                           padx=(8, 0), pady=(4, 0))
        acc.columnconfigure(1, weight=1)

        col = ttk.LabelFrame(f, text=" Coleta de partidas ", padding=10)
        col.pack(fill="x", pady=(12, 0))
        row = ttk.Frame(col)
        row.pack(fill="x")
        ttk.Label(row, text="Elo").pack(side="left")
        self.sample_box = ttk.Combobox(row, values=list(stats.SAMPLES), state="readonly", width=24)
        self.sample_box.set(self.cfg.get("sample", "Challenger + Grão-Mestre"))
        self.sample_box.pack(side="left", padx=8)
        ttk.Label(row, text="Partidas").pack(side="left", padx=(8, 0))
        self.target_box = ttk.Spinbox(row, from_=100, to=50000, increment=500, width=7)
        self.target_box.set(self.cfg.get("collect_target", 1000))
        self.target_box.pack(side="left", padx=8)

        buttons = ttk.Frame(col)
        buttons.pack(fill="x", pady=(10, 0))
        self.collect_btn = ttk.Button(buttons, text="Baixar partidas", style="Gold.TButton",
                                      command=lambda: self._start_stats("collect"))
        self.collect_btn.pack(side="left")
        self.history_btn = ttk.Button(buttons, text="Importar meu histórico",
                                      command=lambda: self._start_stats("history"))
        self.history_btn.pack(side="left", padx=8)
        self.stop_btn = ttk.Button(buttons, text="Parar", command=lambda: self.stats_stop.set())
        self.stop_btn.pack(side="left")
        self.stop_btn.state(["disabled"])
        self.progress = ttk.Progressbar(col, maximum=100)
        self.progress.pack(fill="x", pady=(12, 4))
        self.stats_msg = tk.StringVar()
        ttk.Label(col, textvariable=self.stats_msg, wraplength=440).pack(anchor="w")

        db = ttk.LabelFrame(f, text=" Seu banco de partidas ", padding=10)
        db.pack(fill="x", pady=(12, 0))
        self.stats_summary = tk.StringVar()
        ttk.Label(db, textvariable=self.stats_summary, wraplength=440, justify="left").pack(anchor="w")
        ttk.Button(db, text="Apagar estatísticas", command=self._clear_stats).pack(anchor="w", pady=(8, 0))

        ttk.Label(f, text="Dá para coletar com o jogo fechado. Com a chave de desenvolvimento,\n"
                          "a Riot libera umas 50 partidas por minuto.",
                  style="Muted.TLabel", justify="left").pack(anchor="w", pady=(10, 0))
        return f

    def _build_settings_tab(self, parent):
        f = ttk.Frame(parent, padding=14)
        w = self.cfg.get("weights", {})

        weights = ttk.LabelFrame(f, text=" O que pesa mais na nota ", padding=10)
        weights.pack(fill="x")
        ttk.Label(weights, text="Seu domínio do campeão").grid(row=0, column=0, sticky="w", pady=4)
        self.w_comfort = ttk.Spinbox(weights, from_=0, to=5, increment=0.5, width=6)
        self.w_comfort.set(w.get("comfort", 1.0))
        self.w_comfort.grid(row=0, column=1, sticky="e")
        ttk.Label(weights, text="Matchups (estatísticas e ajustes)").grid(row=1, column=0, sticky="w", pady=4)
        self.w_matchup = ttk.Spinbox(weights, from_=0, to=5, increment=0.5, width=6)
        self.w_matchup.set(w.get("matchup", 1.0))
        self.w_matchup.grid(row=1, column=1, sticky="e")
        ttk.Label(weights, text="0 desliga o fator · 1 é o normal · 2 conta o dobro",
                  style="Muted.TLabel").grid(row=2, column=0, columnspan=2, sticky="w", pady=(4, 0))
        weights.columnconfigure(0, weight=1)

        client = ttk.LabelFrame(f, text=" Cliente do LoL ", padding=10)
        client.pack(fill="x", pady=(12, 0))
        ttk.Label(client, text="Pasta de instalação").grid(row=0, column=0, sticky="w")
        self.install_var = tk.StringVar(value=self.cfg.get("install_dir", ""))
        ttk.Entry(client, textvariable=self.install_var).grid(row=1, column=0, sticky="we", pady=4)
        ttk.Button(client, text="Procurar…", command=self._browse_install).grid(row=1, column=1, padx=(8, 0))
        ttk.Label(client, text="Deixe vazio para detectar sozinho.", style="Muted.TLabel").grid(
            row=2, column=0, columnspan=2, sticky="w")
        client.columnconfigure(0, weight=1)

        window = ttk.LabelFrame(f, text=" Janela ", padding=10)
        window.pack(fill="x", pady=(12, 0))
        self.topmost_var = tk.BooleanVar(value=bool(self.cfg.get("always_on_top", True)))
        ttk.Checkbutton(window, text="Manter por cima do jogo", variable=self.topmost_var).pack(anchor="w")

        buttons = ttk.Frame(f)
        buttons.pack(fill="x", pady=(14, 0))
        ttk.Button(buttons, text="Salvar ajustes", style="Gold.TButton", command=self._save_settings).pack(side="left")
        ttk.Button(buttons, text="Abrir pasta de dados", command=self._open_data_dir).pack(side="left", padx=8)
        return f

    def _champion_box(self, parent):
        box = ttk.Combobox(parent, values=self.champions, width=22)

        def filter_values(event):
            if event.keysym in ("Up", "Down", "Return", "Tab", "Escape"):
                return
            typed = core.norm(box.get())
            box["values"] = [c for c in self.champions if core.norm(c).startswith(typed)] if typed else self.champions

        box.bind("<KeyRelease>", filter_values)
        self.autocomplete_boxes.append(box)
        return box

    # ------------------------------------------------------- live updates
    def _set_status(self, text):
        self.status_var.set(text)
        color = GOOD if text.startswith(("Conectado", "Seleção")) else BAD if text.startswith("Sem") else WARN
        self.status_dot.configure(fg=color)

    def _poll(self):
        try:
            while True:
                kind, data = self.q.get_nowait()
                if kind == "status":
                    self._set_status(data)
                elif kind == "champions":
                    self.id2name = data
                    self.champions = sorted(data.values())
                    self.icon_cache.clear()
                    core.save_champion_cache(data)
                    for box in self.autocomplete_boxes:
                        box["values"] = self.champions
                elif kind == "opgg":
                    self._render()
                elif kind == "icons":
                    self.icon_cache.clear()
                    self._refresh_pool()
                    self._refresh_mu()
                    self._render()
                elif kind == "stats_progress":
                    done, total, text = data
                    self.progress["value"] = 100 * done / max(1, total)
                    self.stats_msg.set(text)
                elif kind in ("stats_done", "stats_error"):
                    self.stats_msg.set(data)
                    self._stats_busy(False)
                    self._refresh_stats_summary()
                    self._render()
                    if kind == "stats_error":
                        messagebox.showwarning(core.APP_NAME, data)
                elif kind == "session":
                    started = self.session is None and data is not None
                    self.session = data
                    self._render()
                    if started:  # seleção começou: traz a janela para frente
                        self.deiconify()
                        self.lift()
                        self.bell()
        except queue.Empty:
            pass
        if not self.stop.is_set():
            self.after(300, self._poll)

    def _chip(self, parent, name):
        chip = tk.Frame(parent, bg=LINE, padx=4, pady=2)
        self._icon_label(chip, name, 20, LINE).pack(side="left")
        tk.Label(chip, text=name, bg=LINE, fg=TEXT, font=(FONT, 9)).pack(side="left", padx=(4, 2))
        return chip

    def _set_best_icon(self, name):
        for w in self.best_icon_holder.winfo_children():
            w.destroy()
        if name:
            self._icon_label(self.best_icon_holder, name, 64, CARD).pack()

    def _render(self):
        for box in (self.enemy_chips, self.alt_box):
            for w in box.winfo_children():
                w.destroy()
        s = self.session
        if not s:
            self.pos_var.set("—")
            self.unavail_var.set("—")
            tk.Label(self.enemy_chips, text="—", bg=PANEL, fg=MUTED).pack(side="left")
            self.best_var.set("Aguardando")
            self.best_score.configure(text="a seleção de campeões começar", fg=MUTED)
            self.best_why.set("Deixe esta janela aberta. Quando a seleção começar, ela vem para a frente.")
            self._set_best_icon(None)
            return

        position = s["position"]
        unavailable = {core.norm(n) for n in s["enemies"] + s["allies"] + s["banned"]}
        not_owned = []
        if s.get("owned"):
            owned = {core.norm(n) for n in s["owned"]}
            for c in core.pool_champs(self.cfg, position):
                if core.norm(c["champ"]) not in owned:
                    unavailable.add(core.norm(c["champ"]))
                    not_owned.append(c["champ"])

        pos_text = core.POS_LABEL.get(position, "não definida")
        if not self.cfg["pool"].get(position):
            pos_text += "  (sem lista para ela: usando todos os seus campeões)"
        self.pos_var.set(pos_text)
        if s["enemies"]:
            for name in s["enemies"]:
                self._chip(self.enemy_chips, name).pack(side="left", padx=(0, 4))
        else:
            tk.Label(self.enemy_chips, text="nenhum travado ainda", bg=PANEL, fg=MUTED,
                     font=(FONT, 9)).pack(side="left")
        out = [f"{n} (aliado)" for n in s["allies"]] + [f"{n} (banido)" for n in s["banned"]] \
            + [f"{n} (não tem)" for n in not_owned]
        self.unavail_var.set(", ".join(out) or "—")

        results = core.recommend(self.cfg, position, s["enemies"], unavailable, self._stats_fn())
        if not results:
            self.best_var.set("—")
            self.best_score.configure(text="Nenhum campeão da sua lista está disponível.", fg=MUTED)
            self.best_why.set("Adicione mais campeões na aba Campeões.")
            self._set_best_icon(None)
            return

        score, champ, comfort, details, _parts = results[0]
        self.best_var.set(champ)
        self._set_best_icon(champ)
        self.best_score.configure(text=f"Vantagem estimada {score:+.1f}   ·   {stars(comfort)}",
                                  fg=score_color(score))
        self.best_why.set("\n".join(f"• {d}" for d in details) if details
                          else "Sem estatísticas para esse campeão ainda.")

        if len(results) == 1:
            tk.Label(self.alt_box, text="Nenhuma outra opção disponível.", bg=BG, fg=MUTED,
                     font=(FONT, 9)).pack(anchor="w")
        for score, champ, comfort, details, _parts in results[1:5]:
            row = tk.Frame(self.alt_box, bg=PANEL, padx=10, pady=6)
            row.pack(fill="x", pady=(0, 4))
            self._icon_label(row, champ, 32, PANEL).pack(side="left")
            text = tk.Frame(row, bg=PANEL)
            text.pack(side="left", fill="x", expand=True, padx=(10, 0))
            tk.Label(text, text=champ, bg=PANEL, fg=TEXT, font=(SEMI, 10)).pack(anchor="w")
            why = "; ".join(details[1:3] or details) or stars(comfort)
            tk.Label(text, text=why, bg=PANEL, fg=MUTED, font=(FONT, 8), wraplength=330,
                     justify="left").pack(anchor="w")
            tk.Label(row, text=f"{score:+.1f}", bg=PANEL, fg=score_color(score), font=(SEMI, 12)).pack(side="right")

    # --------------------------------------------------------- estatísticas
    def _stats_fn(self):
        names = {**self.stats_db.champ_names(), **self.id2name}
        name2id = {core.norm(n): i for i, n in names.items()}
        if self.cfg.get("stats_source", "opgg") == "opgg":
            by_pos = {pos: [name2id.get(core.norm(c["champ"])) for c in champs]
                      for pos, champs in self.cfg["pool"].items()}
            self.opgg.want(by_pos, self.cfg.get("riot_id", ""), self.cfg.get("region", "br1"))

            def from_opgg(champ, position, enemies):
                cid = name2id.get(core.norm(champ))
                if cid is None:
                    return 0.0, [], {}
                enemy_ids = [name2id[core.norm(e)] for e in enemies if core.norm(e) in name2id]
                pts, why, _g, parts = self.opgg.evaluate(cid, position, enemy_ids, names)
                return pts, why, parts
            return from_opgg
        if not self.stats_has_data:
            return None

        def fn(champ, position, enemies):
            cid = name2id.get(core.norm(champ))
            if cid is None:
                return 0.0, [], {}
            enemy_ids = [name2id[core.norm(e)] for e in enemies if core.norm(e) in name2id]
            pts, why, _games, parts = stats.evaluate(self.stats_db, cid, position, enemy_ids, names)
            return pts, why, parts
        return fn

    def _refresh_stats_summary(self):
        info = self.stats_db.summary()
        self.stats_has_data = info["total"] > 0 or info["mine"] > 0
        text = f"{info['total']} partidas de elo alto · {info['mine']} partidas suas"
        if info["versions"]:
            text += f"\nUsando os patches {', '.join(info['versions'])}"
        if info["total"] < 2000:
            text += "\nPara matchups confiáveis, junte pelo menos 2.000 partidas (dá para ir somando aos poucos)."
        self.stats_summary.set(text)

    def _stats_busy(self, busy):
        for b in (self.collect_btn, self.history_btn):
            b.state(["disabled"] if busy else ["!disabled"])
        self.stop_btn.state(["!disabled"] if busy else ["disabled"])

    def _store_stats_settings(self):
        self.cfg["api_key"] = self.key_var.get().strip()
        self.cfg["region"] = self.region_box.get().lower() or "br1"
        self.cfg["riot_id"] = self.riot_id_var.get().strip()
        self.cfg["sample"] = self.sample_box.get()
        try:
            self.cfg["collect_target"] = max(10, int(float(self.target_box.get())))
        except ValueError:
            self.cfg["collect_target"] = 1000
        self._save()

    def _start_stats(self, kind):
        if self.stats_thread and self.stats_thread.is_alive():
            return
        self._store_stats_settings()
        cfg = self.cfg
        if kind == "collect" and not cfg["api_key"]:
            messagebox.showinfo(core.APP_NAME,
                                "Para baixar partidas de elo alto você precisa de uma chave da API da Riot.\n\n"
                                "Clique em 'Pegar chave', entre com a sua conta Riot e copie a "
                                "'Development API Key' para cá.")
            return
        self.stats_stop = threading.Event()
        limits = cfg.get("rate_limits") or stats.DEV_KEY_LIMITS
        if kind == "collect":
            args = (self.q, self.stats_stop, cfg["api_key"], cfg["region"],
                    stats.SAMPLES.get(cfg["sample"], ["challenger", "grandmaster"]), cfg["collect_target"], limits)
            fn = stats.collect_high_elo
        else:
            args = (self.q, self.stats_stop, cfg["api_key"], cfg["region"], cfg["riot_id"],
                    cfg.get("install_dir", ""), limits)
            fn = stats.import_my_history
        self.progress["value"] = 0
        self.stats_msg.set("Começando…")
        self._stats_busy(True)
        self.stats_thread = threading.Thread(target=fn, args=args, daemon=True)
        self.stats_thread.start()

    def _clear_stats(self):
        if self.stats_thread and self.stats_thread.is_alive():
            messagebox.showinfo(core.APP_NAME, "Pare a coleta antes de apagar.")
            return
        if messagebox.askyesno(core.APP_NAME, "Apagar todas as partidas baixadas? Isso não pode ser desfeito."):
            self.stats_db.clear()
            self._refresh_stats_summary()
            self._render()

    # ------------------------------------------------------------ helpers
    def _resolve_name(self, text):
        raw = text.strip()
        if not raw:
            return None
        if self.champions:
            match = core.canonical(raw, self.champions)
            if match:
                return match
            if not messagebox.askyesno(core.APP_NAME,
                                       f"'{raw}' não foi reconhecido como campeão.\nAdicionar assim mesmo?"):
                return None
        return raw

    def _int_from(self, spin, low, high, label):
        try:
            value = int(float(spin.get()))
        except ValueError:
            messagebox.showwarning(core.APP_NAME, f"{label} precisa ser um número de {low} a {high}.")
            return None
        return max(low, min(high, value))

    def _save(self):
        try:
            core.save_config(self.cfg)
        except OSError as e:
            messagebox.showerror(core.APP_NAME, f"Não consegui salvar a configuração:\n{e}")
        self._render()

    def _tree_insert(self, tree, name, shown, raw, tag=()):
        img = self._icon(name, 20)
        kwargs = {"image": img} if img is not None else {}
        tree.insert("", "end", text=f"  {name}", values=(shown, raw), tags=tag, **kwargs)

    def _tree_selected(self, tree):
        sel = tree.selection()
        if not sel:
            return None, None
        return tree.item(sel[0], "text").strip(), tree.item(sel[0], "values")[1]

    # --------------------------------------------------------------- pool
    def _current_pool(self):
        return self.cfg["pool"].setdefault(LABEL2POS[self.pool_pos.get()], [])

    def _refresh_pool(self):
        for item in self.pool_tree.get_children():
            self.pool_tree.delete(item)
        pool = self._current_pool()
        for c in sorted(pool, key=lambda c: -float(c.get("comfort", 3))):
            comfort = int(float(c.get("comfort", 3)))
            self._tree_insert(self.pool_tree, c["champ"], stars(comfort), comfort)
        self.pool_count.configure(text=f"{len(pool)} campeões")

    def _pool_selected(self, _event=None):
        champ, comfort = self._tree_selected(self.pool_tree)
        if champ:
            self.pool_champ.set(champ)
            self.pool_comfort.set(comfort)

    def _add_pool(self):
        name = self._resolve_name(self.pool_champ.get())
        comfort = self._int_from(self.pool_comfort, 1, 5, "Domínio")
        if not name or comfort is None:
            return
        pool = self._current_pool()
        for c in pool:
            if core.norm(c["champ"]) == core.norm(name):
                c["champ"], c["comfort"] = name, comfort
                break
        else:
            pool.append({"champ": name, "comfort": comfort})
        self.pool_champ.set("")
        self._save()
        self._refresh_pool()
        self._refresh_mu_champs()

    def _remove_pool(self):
        champ, _ = self._tree_selected(self.pool_tree)
        if not champ:
            return
        pos = LABEL2POS[self.pool_pos.get()]
        self.cfg["pool"][pos] = [c for c in self._current_pool() if core.norm(c["champ"]) != core.norm(champ)]
        self._save()
        self._refresh_pool()
        self._refresh_mu_champs()

    # ----------------------------------------------------------- matchups
    def _refresh_mu_champs(self):
        names = sorted({c["champ"] for c in core.pool_champs(self.cfg)})
        self.mu_me["values"] = names
        if self.mu_me.get() not in names:
            self.mu_me.set(names[0] if names else "")
        self._refresh_mu()

    def _refresh_mu(self):
        for item in self.mu_tree.get_children():
            self.mu_tree.delete(item)
        _key, table = core.find_matchups(self.cfg, self.mu_me.get())
        for enemy, value in sorted(table.items(), key=lambda kv: -kv[1]):
            tag = ("good",) if value > 0 else ("bad",) if value < 0 else ()
            self._tree_insert(self.mu_tree, enemy, f"{value:+d}", value, tag)

    def _mu_selected(self, _event=None):
        enemy, value = self._tree_selected(self.mu_tree)
        if enemy:
            self.mu_enemy.set(enemy)
            self.mu_value.set(int(value))

    def _add_mu(self):
        me = self.mu_me.get()
        if not me:
            messagebox.showinfo(core.APP_NAME, "Adicione primeiro um campeão na aba 'Campeões'.")
            return
        enemy = self._resolve_name(self.mu_enemy.get())
        value = self._int_from(self.mu_value, -3, 3, "Ajuste")
        if not enemy or value is None:
            return
        key, table = core.find_matchups(self.cfg, me)
        if key is None:
            key, table = me, {}
            self.cfg["matchups"][key] = table
        for existing in list(table):
            if core.norm(existing) == core.norm(enemy):
                del table[existing]
        table[enemy] = value
        self.mu_enemy.set("")
        self._save()
        self._refresh_mu()

    def _remove_mu(self):
        enemy, _ = self._tree_selected(self.mu_tree)
        if not enemy:
            return
        _key, table = core.find_matchups(self.cfg, self.mu_me.get())
        table.pop(enemy, None)
        self._save()
        self._refresh_mu()

    # ----------------------------------------------------------- settings
    def _browse_install(self):
        path = filedialog.askdirectory(title="Pasta de instalação do League of Legends")
        if path:
            self.install_var.set(os.path.normpath(path))

    def _save_settings(self):
        try:
            wc, wm = float(self.w_comfort.get()), float(self.w_matchup.get())
        except ValueError:
            messagebox.showwarning(core.APP_NAME, "Os pesos precisam ser números.")
            return
        self.cfg["weights"] = {"comfort": max(0.0, wc), "matchup": max(0.0, wm)}
        self.cfg["install_dir"] = self.install_var.get().strip()
        self.cfg["always_on_top"] = bool(self.topmost_var.get())
        self.attributes("-topmost", self.cfg["always_on_top"])
        self._save()
        messagebox.showinfo(core.APP_NAME, "Ajustes salvos.")

    def _open_data_dir(self):
        path = core.data_dir()
        if os.name == "nt":
            os.startfile(path)
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", path])

    def _on_close(self):
        self.stop.set()
        self.stats_stop.set()
        self.stats_db.close()
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
