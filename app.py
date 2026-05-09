"""
app.py  —  Simulador de Cola de Impresion
Layout: barra de config ARRIBA, visor de cola CENTRO, log/metricas ABAJO
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time

from models import PrintTask, Printer, generate_random_tasks
from simulation import Simulation, SimulationResult

# ── Paleta ──────────────────────────────────────────────────
BG       = "#F7F2E8"   # crema fondo
BG2      = "#EDE4D0"   # crema medio
BG3      = "#DDD0B3"   # crema oscuro
PANEL    = "#3B2A1A"   # café muy oscuro (paneles laterales/header)
PANEL2   = "#5C3D22"   # café medio
GOLD     = "#C8922A"   # dorado
GOLD2    = "#E8B84B"   # dorado claro
GREEN    = "#3A7D44"   # verde bosque
ORANGE   = "#C05C1A"   # naranja tostado
RED      = "#9B2828"   # rojo vino
TEXT_D   = "#1C1008"   # texto oscuro
TEXT_L   = "#F5EDDC"   # texto claro (sobre fondos oscuros)
TEXT_MID = "#6B4C2A"   # texto medio

FN   = ("Segoe UI", 9)
FNB  = ("Segoe UI", 9, "bold")
FNL  = ("Segoe UI", 11, "bold")
FNT  = ("Segoe UI", 13, "bold")
MONO = ("Courier New", 9)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Simulador — Cola de Impresion")
        self.geometry("1150x760")
        self.minsize(980, 640)
        self.configure(bg=BG)
        self.resizable(True, True)

        self._running = False
        self._manual_tasks: list = []
        self._sim_thread = None

        self._build_ui()

    # ── UI principal ─────────────────────────────────────────

    def _build_ui(self):
        # 1) Header
        self._build_header()
        # 2) Barra de configuracion (horizontal, debajo del header)
        self._build_config_bar()
        # 3) Cuerpo: visor de cola (izq) + log (der)
        self._build_body()
        # 4) Barra de metricas inferior
        self._build_metrics_bar()

    # ── Header ───────────────────────────────────────────────

    def _build_header(self):
        hdr = tk.Frame(self, bg=PANEL, pady=0)
        hdr.pack(fill="x")

        # icono impresora
        c = tk.Canvas(hdr, width=44, height=44, bg=PANEL, highlightthickness=0)
        c.pack(side="left", padx=14, pady=8)
        c.create_rectangle(5, 14, 39, 30, fill=PANEL2, outline=GOLD2, width=1)
        c.create_rectangle(11, 5, 33, 15, fill=BG3,    outline=GOLD2, width=1)
        c.create_rectangle(11, 26, 33, 38, fill=BG2,   outline=GOLD2, width=1)
        c.create_oval(30, 17, 37, 24, fill=GOLD2, outline="")

        left_hdr = tk.Frame(hdr, bg=PANEL)
        left_hdr.pack(side="left")
        tk.Label(left_hdr, text="Simulador de Cola de Impresion",
                 font=FNT, bg=PANEL, fg=GOLD2).pack(anchor="w")
        tk.Label(left_hdr, text="Estructura de Datos: Queue (Lista Enlazada)  |  Python + Tkinter",
                 font=("Segoe UI", 8, "italic"), bg=PANEL, fg=TEXT_MID).pack(anchor="w")

        # indicadores en el header
        ind = tk.Frame(hdr, bg=PANEL)
        ind.pack(side="right", padx=16)
        self.ind_time   = hdr_indicator(ind, "Tiempo", "-- s", 0)
        self.ind_status = hdr_indicator(ind, "Impresora", "LIBRE", 1, GREEN)
        self.ind_queue  = hdr_indicator(ind, "En Cola", "0", 2, GOLD)
        self.ind_done   = hdr_indicator(ind, "Procesados", "0", 3, ORANGE)

        tk.Frame(self, bg=GOLD, height=3).pack(fill="x")

    # ── Barra de configuracion (horizontal) ──────────────────

    def _build_config_bar(self):
        bar = tk.Frame(self, bg=BG2, pady=6)
        bar.pack(fill="x")
        tk.Frame(bar, bg=BG3, width=1).pack(side="left", fill="y", padx=0)

        # grupo 1: parametros
        grp1 = tk.LabelFrame(bar, text=" Parametros ", font=FNB,
                              bg=BG2, fg=PANEL, bd=1, relief="groove",
                              labelanchor="n")
        grp1.pack(side="left", padx=8, pady=2, fill="y")

        row1 = tk.Frame(grp1, bg=BG2)
        row1.pack(fill="x", padx=6, pady=2)
        self.var_seconds = cfg_field(row1, "Duracion (s):", "150", 7)
        self.var_ppm     = cfg_field(row1, "Pag/min:", "15", 5)
        self.var_prob    = cfg_field(row1, "Prob llegada:", "0.30", 5)

        row2 = tk.Frame(grp1, bg=BG2)
        row2.pack(fill="x", padx=6, pady=2)
        self.var_minp = cfg_field(row2, "Pag min:", "1", 4)
        self.var_maxp = cfg_field(row2, "Pag max:", "25", 4)
        self.var_seed = cfg_field(row2, "Semilla:", "", 6)

        # grupo 2: velocidad
        grp2 = tk.LabelFrame(bar, text=" Velocidad ", font=FNB,
                              bg=BG2, fg=PANEL, bd=1, relief="groove",
                              labelanchor="n")
        grp2.pack(side="left", padx=4, pady=2, fill="y")

        self.var_speed = tk.DoubleVar(value=10.0)
        spd_inner = tk.Frame(grp2, bg=BG2)
        spd_inner.pack(padx=6, pady=4)
        for txt, val, col in [("x1 Real", 1.0, PANEL2),
                               ("x10",    10.0, GOLD),
                               ("x50",    50.0, ORANGE),
                               ("Inst.",   0.0, RED)]:
            tk.Radiobutton(spd_inner, text=txt, variable=self.var_speed, value=val,
                           bg=BG2, fg=PANEL, selectcolor=GOLD2,
                           activebackground=BG2, font=FN,
                           indicatoron=0, width=6, pady=3,
                           relief="flat", bd=1,
                           selectimage="").pack(side="left", padx=2)

        # grupo 3: trabajo manual
        grp3 = tk.LabelFrame(bar, text=" Trabajo Manual ", font=FNB,
                              bg=BG2, fg=PANEL, bd=1, relief="groove",
                              labelanchor="n")
        grp3.pack(side="left", padx=4, pady=2, fill="y")

        m_inner = tk.Frame(grp3, bg=BG2)
        m_inner.pack(padx=6, pady=4)
        self.var_mpages = cfg_field(m_inner, "Pag:", "8", 4)
        self.var_marr   = cfg_field(m_inner, "Llegada(s):", "0", 5)
        tk.Button(m_inner, text="+ Agregar", command=self._add_manual,
                  bg=PANEL2, fg=TEXT_L, font=FNB, relief="flat",
                  cursor="hand2", padx=6, pady=3).pack(side="left", padx=4)
        tk.Button(m_inner, text="Limpiar", command=self._clear_manual,
                  bg=BG3, fg=PANEL, font=FN, relief="flat",
                  cursor="hand2", padx=6, pady=3).pack(side="left")

        # lista manual compacta
        self.lbl_manual_count = tk.Label(grp3, text="Sin trabajos manuales",
                                         font=("Segoe UI", 8, "italic"),
                                         bg=BG2, fg=TEXT_MID)
        self.lbl_manual_count.pack(padx=6, pady=(0, 4))

        # grupo 4: acciones
        grp4 = tk.Frame(bar, bg=BG2)
        grp4.pack(side="right", padx=12, pady=2)

        tk.Button(grp4, text="  ▶  INICIAR  ", command=self._start_sim,
                  bg=GREEN, fg="white", font=("Segoe UI", 11, "bold"),
                  relief="flat", cursor="hand2", pady=8, padx=8).pack(pady=2)
        tk.Button(grp4, text="  ⏹  Detener  ", command=self._stop_sim,
                  bg=RED, fg="white", font=FNB,
                  relief="flat", cursor="hand2", pady=5, padx=8).pack(pady=2)

        tk.Frame(self, bg=BG3, height=2).pack(fill="x")

    # ── Cuerpo ───────────────────────────────────────────────

    def _build_body(self):
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=0, pady=0)
        body.columnconfigure(0, weight=0)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        # Panel izquierdo: visor visual de la cola
        left = tk.Frame(body, bg=PANEL, width=220)
        left.grid(row=0, column=0, sticky="nsew")
        left.pack_propagate(False)
        self._build_queue_panel(left)

        # Panel derecho: notebook log/tabla
        right = tk.Frame(body, bg=BG)
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(0, weight=1)
        right.columnconfigure(0, weight=1)
        self._build_log_panel(right)

    # ── Panel visual de la cola (izquierda) ──────────────────

    def _build_queue_panel(self, parent):
        tk.Label(parent, text="ESTADO EN VIVO",
                 font=("Segoe UI", 8, "bold"), bg=PANEL, fg=GOLD2,
                 pady=8).pack(fill="x")
        tk.Frame(parent, bg=GOLD, height=1).pack(fill="x")

        # impresora
        tk.Label(parent, text="IMPRESORA",
                 font=("Segoe UI", 8), bg=PANEL, fg=TEXT_MID, pady=4).pack()
        self.printer_canvas = tk.Canvas(parent, width=160, height=80,
                                        bg=PANEL, highlightthickness=0)
        self.printer_canvas.pack(pady=4)
        self._draw_printer(idle=True, label="LIBRE")

        tk.Frame(parent, bg=PANEL2, height=1).pack(fill="x", padx=16, pady=4)

        # cola
        tk.Label(parent, text="COLA (FIFO)",
                 font=("Segoe UI", 8), bg=PANEL, fg=TEXT_MID).pack()
        self.lbl_queue_size = tk.Label(parent, text="0 trabajos",
                                       font=FNB, bg=PANEL, fg=GOLD2)
        self.lbl_queue_size.pack()

        q_scroll_frame = tk.Frame(parent, bg=PANEL)
        q_scroll_frame.pack(fill="both", expand=True, padx=8, pady=6)
        self.queue_canvas = tk.Canvas(q_scroll_frame, bg=PANEL,
                                      highlightthickness=0)
        q_sb = tk.Scrollbar(q_scroll_frame, orient="vertical",
                             command=self.queue_canvas.yview,
                             bg=PANEL2, troughcolor=PANEL)
        self.queue_frame = tk.Frame(self.queue_canvas, bg=PANEL)
        self.queue_frame.bind("<Configure>",
            lambda e: self.queue_canvas.configure(
                scrollregion=self.queue_canvas.bbox("all")))
        self.queue_canvas.create_window((0, 0), window=self.queue_frame, anchor="nw")
        self.queue_canvas.configure(yscrollcommand=q_sb.set)
        self.queue_canvas.pack(side="left", fill="both", expand=True)
        q_sb.pack(side="right", fill="y")

        # tarjeta de trabajo actual
        tk.Frame(parent, bg=GOLD, height=1).pack(fill="x")
        tk.Label(parent, text="IMPRIMIENDO",
                 font=("Segoe UI", 8), bg=PANEL, fg=TEXT_MID, pady=4).pack()
        self.lbl_current = tk.Label(parent, text="—",
                                    font=FNL, bg=PANEL, fg=GOLD2,
                                    wraplength=180)
        self.lbl_current.pack(padx=8, pady=(0, 8))

    def _draw_printer(self, idle=True, label="LIBRE", pages=None):
        c = self.printer_canvas
        c.delete("all")
        body_col = PANEL2 if idle else GOLD
        led_col  = GREEN  if idle else ORANGE
        c.create_rectangle(20, 25, 140, 65, fill=body_col,
                            outline=GOLD2, width=1)
        c.create_rectangle(35, 10, 125, 28, fill=BG3,
                            outline=GOLD2, width=1)
        c.create_rectangle(35, 55, 125, 72, fill=BG2,
                            outline=GOLD2, width=1)
        c.create_oval(120, 30, 132, 42, fill=led_col, outline="")
        txt = label if not pages else f"{label}\n{pages} pag"
        c.create_text(80, 44, text=txt, fill=TEXT_L,
                      font=("Segoe UI", 8, "bold"), justify="center")

    # ── Panel de log/tabla (derecha) ─────────────────────────

    def _build_log_panel(self, parent):
        nb = ttk.Notebook(parent)
        nb.pack(fill="both", expand=True)
        _style_notebook()

        # Tab Log
        log_f = tk.Frame(nb, bg="#FFFDF6")
        nb.add(log_f, text="  📋  Registro de Eventos  ")
        log_f.rowconfigure(0, weight=1)
        log_f.columnconfigure(0, weight=1)
        self.log_text = tk.Text(log_f, bg="#FFFDF6", fg=TEXT_D, font=MONO,
                                state="disabled", bd=0, wrap="word",
                                padx=12, pady=8, spacing1=3,
                                insertbackground=TEXT_D)
        self.log_text.grid(row=0, column=0, sticky="nsew")
        sb = tk.Scrollbar(log_f, command=self.log_text.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.log_text["yscrollcommand"] = sb.set
        self.log_text.tag_config("hdr",    foreground=PANEL,  font=("Courier New", 9, "bold"))
        self.log_text.tag_config("arrive", foreground=GOLD)
        self.log_text.tag_config("start",  foreground=ORANGE)
        self.log_text.tag_config("done",   foreground=GREEN)
        self.log_text.tag_config("dim",    foreground="#999")

        # Tab Tabla
        tbl_f = tk.Frame(nb, bg=BG)
        nb.add(tbl_f, text="  📑  Tabla de Trabajos  ")
        self._build_table(tbl_f)

        # Tab Metricas
        met_f = tk.Frame(nb, bg=BG2)
        nb.add(met_f, text="  📊  Metricas Finales  ")
        self.metrics_text = tk.Text(met_f, bg=BG2, fg=TEXT_D,
                                    font=("Courier New", 11),
                                    state="disabled", bd=0,
                                    padx=18, pady=14)
        self.metrics_text.pack(fill="both", expand=True)

    def _build_table(self, parent):
        cols = ("ID", "Paginas", "Llegada (s)", "Inicio (s)",
                "Fin (s)", "Espera (s)", "Impresion (s)")
        self.tree = ttk.Treeview(parent, columns=cols,
                                  show="headings", selectmode="browse")
        _style_tree()
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120, anchor="center", minwidth=80)
        vsb = tk.Scrollbar(parent, orient="vertical", command=self.tree.yview)
        vsb.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(fill="both", expand=True)

    # ── Barra de metricas inferior ───────────────────────────

    def _build_metrics_bar(self):
        tk.Frame(self, bg=BG3, height=2).pack(fill="x")
        bar = tk.Frame(self, bg=PANEL, pady=5)
        bar.pack(fill="x")
        self.lbl_statusbar = tk.Label(bar,
            text="  Listo — configure los parametros arriba y presione INICIAR",
            font=("Segoe UI", 8, "italic"), bg=PANEL, fg=TEXT_MID, padx=12)
        self.lbl_statusbar.pack(side="left")

        # mini-metricas al final
        self.lbl_avg  = metric_badge(bar, "Espera prom.", "—")
        self.lbl_maxw = metric_badge(bar, "Max espera",   "—")
        self.lbl_maxq = metric_badge(bar, "Max cola",     "—")

    # ── Acciones ─────────────────────────────────────────────

    def _add_manual(self):
        try:
            pages = int(self.var_mpages.get())
            arr   = int(self.var_marr.get())
            task  = PrintTask(pages=pages, arrival=arr)
            self._manual_tasks.append(task)
            n = len(self._manual_tasks)
            self.lbl_manual_count.config(
                text=f"{n} trabajo{'s' if n != 1 else ''} manual{'es' if n != 1 else ''}")
        except ValueError as e:
            messagebox.showerror("Valor invalido", str(e))

    def _clear_manual(self):
        self._manual_tasks.clear()
        self.lbl_manual_count.config(text="Sin trabajos manuales")

    def _start_sim(self):
        if self._running:
            messagebox.showwarning("En progreso", "Ya hay una simulacion en curso.")
            return
        # Parsear cada campo por separado para mejor diagnostico
        try:
            seconds = int(self.var_seconds.get())
        except ValueError:
            messagebox.showerror("Error", "Duracion debe ser un numero entero."); return
        try:
            ppm = int(self.var_ppm.get())
        except ValueError:
            messagebox.showerror("Error", "Pag/min debe ser un numero entero."); return
        try:
            prob = float(self.var_prob.get())
        except ValueError:
            messagebox.showerror("Error", "Probabilidad debe ser un numero (ej: 0.30)."); return
        try:
            minp = int(self.var_minp.get())
            maxp = int(self.var_maxp.get())
        except ValueError:
            messagebox.showerror("Error", "Paginas min/max deben ser enteros."); return

        # Semilla: campo OPCIONAL — si esta vacio es None, si tiene valor debe ser entero
        seed_raw = self.var_seed.get().strip()
        if seed_raw == "":
            seed = None
        else:
            try:
                seed = int(seed_raw)
            except ValueError:
                messagebox.showerror("Error",
                    f"La semilla debe ser un numero entero (o dejar vacio).\n"
                    f"Valor recibido: '{seed_raw}'")
                return

        # Validaciones logicas
        if seconds < 1:
            messagebox.showerror("Error", "Duracion debe ser >= 1."); return
        if ppm < 1:
            messagebox.showerror("Error", "Velocidad debe ser >= 1 pag/min."); return
        if not (0 < prob <= 1):
            messagebox.showerror("Error", "Probabilidad debe estar entre 0 y 1."); return
        if minp < 1 or minp > maxp:
            messagebox.showerror("Error", "Rango de paginas invalido."); return

        self._clear_ui()
        self._log("─" * 50 + "\n", "hdr")
        seed_txt = str(seed) if seed is not None else "aleatoria"
        self._log(f" Simulacion: {seconds}s | {ppm} ppm | prob={prob} | semilla={seed_txt}\n", "hdr")
        self._log("─" * 50 + "\n", "hdr")

        random_tasks = generate_random_tasks(seconds, prob, minp, maxp, seed)
        all_tasks = random_tasks + self._manual_tasks

        if not all_tasks:
            messagebox.showinfo("Sin trabajos",
                "No se generaron trabajos.\n"
                "Sube la probabilidad o agrega trabajos manuales.")
            return

        self._log(f" Trabajos a procesar: {len(all_tasks)}\n\n", "dim")
        self._set_status(f"Simulando {seconds}s con {len(all_tasks)} trabajos...")

        printer = Printer(pages_per_minute=ppm, name="Impresora Principal")
        speed   = self.var_speed.get()
        sim     = Simulation(all_tasks, printer, seconds)
        self._running = True
        self._sim_thread = threading.Thread(
            target=self._run_sim, args=(sim, speed), daemon=True)
        self._sim_thread.start()

    def _stop_sim(self):
        self._running = False
        self._set_status("Simulacion detenida por el usuario.")

    def _run_sim(self, sim, speed):
        sleep_ps = (1.0 / speed) if speed > 0 else 0.0

        def on_tick(second, q_snap, events):
            if not self._running:
                return
            task = sim.printer.current_task()
            st   = f"{task.task_id}" if task else "LIBRE"
            st_c = ORANGE if task else GREEN
            pages_txt = f"{task.pages} pag" if task else None

            self.after(0, self.ind_time.config,   {"text": f"{second} s"})
            self.after(0, self.ind_status.config,  {"text": st, "fg": st_c})
            self.after(0, self.ind_queue.config,   {"text": str(len(q_snap))})
            self.after(0, self.lbl_queue_size.config,
                       {"text": f"{len(q_snap)} trabajo{'s' if len(q_snap)!=1 else ''}"})
            self.after(0, self._draw_printer, not bool(task), st, pages_txt)
            self.after(0, self.lbl_current.config,
                       {"text": f"{task.task_id}\n{task.pages} pag." if task else "—"})
            self.after(0, self._update_queue_visual, q_snap)

            for ev in events:
                tag = ("arrive" if "Llegó" in ev or "Llego" in ev
                       else "done" if "Terminado" in ev
                       else "start")
                self.after(0, self._log, ev + "\n", tag)

            if sleep_ps > 0:
                time.sleep(sleep_ps)

        result = sim.run(progress_callback=on_tick if sleep_ps > 0 else None)

        if self._running:
            self.after(0, self._show_results, result)
        else:
            self.after(0, self._log, "\n [ Detenido ]\n", "dim")
        self._running = False

    def _update_queue_visual(self, q_snap):
        for w in self.queue_frame.winfo_children():
            w.destroy()
        for i, tid in enumerate(q_snap[:12]):  # max 12 visibles
            color = GOLD2 if i == 0 else BG3
            fg    = PANEL if i == 0 else TEXT_MID
            tk.Label(self.queue_frame, text=f"  {i+1}. {tid}  ",
                     font=MONO, bg=color, fg=fg,
                     relief="flat", pady=2).pack(fill="x", pady=1, padx=4)
        if len(q_snap) > 12:
            tk.Label(self.queue_frame,
                     text=f"  ... +{len(q_snap)-12} mas",
                     font=MONO, bg=PANEL, fg=TEXT_MID).pack()

    # ── Resultados ───────────────────────────────────────────

    def _show_results(self, result):
        self.ind_done.config(text=str(result.total_jobs))
        self.ind_status.config(text="LIBRE", fg=GREEN)
        self.ind_queue.config(text="0")
        self.lbl_queue_size.config(text="0 trabajos")
        self.lbl_current.config(text="—")
        self._draw_printer(idle=True, label="LIBRE")
        self._update_queue_visual([])

        # badges inferiores
        mw = result.max_wait_task
        self.lbl_avg.config( text=f"Espera prom.  {result.avg_wait_time:.1f}s")
        self.lbl_maxw.config(text=f"Max espera  {mw.wait_time}s ({mw.task_id})" if mw else "Max espera  —")
        self.lbl_maxq.config(text=f"Max cola  {result.max_queue_size}")

        # metricas
        self.metrics_text.config(state="normal")
        self.metrics_text.delete("1.0", "end")
        self.metrics_text.insert("end", result.summary())
        self.metrics_text.config(state="disabled")

        # tabla
        for r in self.tree.get_children():
            self.tree.delete(r)
        for t in result.processed:
            self.tree.insert("", "end", values=(
                t.task_id, t.pages, t.arrival,
                t.start, t.end, t.wait_time, t.processing_time))

        self._log("\n" + result.summary() + "\n", "dim")
        self._set_status(
            f"Completado — {result.total_jobs} trabajos | "
            f"espera prom. {result.avg_wait_time:.1f}s | "
            f"max cola: {result.max_queue_size}")

    # ── Utilidades ───────────────────────────────────────────

    def _log(self, msg, tag="dim"):
        self.log_text.config(state="normal")
        self.log_text.insert("end", msg, tag)
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def _set_status(self, msg):
        self.lbl_statusbar.config(text=f"  {msg}")

    def _clear_ui(self):
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.config(state="disabled")
        self.metrics_text.config(state="normal")
        self.metrics_text.delete("1.0", "end")
        self.metrics_text.config(state="disabled")
        for r in self.tree.get_children():
            self.tree.delete(r)
        self.ind_time.config(text="-- s")
        self.ind_done.config(text="0")
        self.ind_queue.config(text="0")
        self.ind_status.config(text="LIBRE", fg=GREEN)
        self.lbl_queue_size.config(text="0 trabajos")
        self.lbl_current.config(text="—")
        self._update_queue_visual([])
        self._draw_printer(idle=True, label="LIBRE")
        self.lbl_avg.config(text="Espera prom.  —")
        self.lbl_maxw.config(text="Max espera  —")
        self.lbl_maxq.config(text="Max cola  —")


# ── Helpers globales ─────────────────────────────────────────

def cfg_field(parent, label, default, width=8):
    var = tk.StringVar(value=default)
    tk.Label(parent, text=label, font=("Segoe UI", 8), bg=parent["bg"],
             fg=TEXT_MID).pack(side="left", padx=(4, 1))
    tk.Entry(parent, textvariable=var, width=width, font=MONO,
             bg=BG, fg=TEXT_D, bd=1, relief="solid",
             insertbackground=TEXT_D,
             highlightthickness=1,
             highlightcolor=GOLD,
             highlightbackground=BG3).pack(side="left", padx=(0, 6), ipady=2)
    return var

def hdr_indicator(parent, label, value, col, fg=None):
    if fg is None:
        fg = TEXT_L
    frame = tk.Frame(parent, bg=PANEL2, padx=12, pady=4)
    frame.grid(row=0, column=col, padx=4)
    tk.Label(frame, text=label, font=("Segoe UI", 7, "italic"),
             bg=PANEL2, fg=TEXT_MID).pack()
    lbl = tk.Label(frame, text=value, font=("Segoe UI", 11, "bold"),
                   bg=PANEL2, fg=fg)
    lbl.pack()
    return lbl

def metric_badge(parent, label, value):
    f = tk.Frame(parent, bg=PANEL2, padx=10, pady=3)
    f.pack(side="right", padx=6)
    lbl = tk.Label(f, text=f"{label}  {value}",
                   font=("Segoe UI", 8), bg=PANEL2, fg=GOLD2)
    lbl.pack()
    return lbl

def _style_notebook():
    s = ttk.Style()
    s.theme_use("default")
    s.configure("TNotebook",      background=BG2, borderwidth=0)
    s.configure("TNotebook.Tab",  background=BG3, foreground=TEXT_MID,
                padding=[12, 5],  font=("Segoe UI", 9))
    s.map("TNotebook.Tab",
          background=[("selected", BG)],
          foreground=[("selected", PANEL)])

def _style_tree():
    s = ttk.Style()
    s.configure("Treeview",         background=BG, foreground=TEXT_D,
                fieldbackground=BG, font=MONO, rowheight=22)
    s.configure("Treeview.Heading", background=PANEL, foreground=TEXT_L,
                font=("Segoe UI", 9, "bold"))
    s.map("Treeview",
          background=[("selected", GOLD)],
          foreground=[("selected", PANEL)])


if __name__ == "__main__":
    app = App()
    app.mainloop()
