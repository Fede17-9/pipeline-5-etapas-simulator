import tkinter as tk
from tkinter import ttk, messagebox
import examples
from simulator import PipelineSimulator

class PipelineGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Simulador de Pipeline de 5 Etapas")
        self.root.geometry("1100x750")
        
        # Tema mejorado para un look más moderno y presentable
        style = ttk.Style()
        if "clam" in style.theme_names():
            style.theme_use("clam")

        self.simulator = PipelineSimulator()
        self._create_widgets()

    def _create_widgets(self):
        # ---- HEADER ----
        header_frame = tk.Frame(self.root, bg="#2c3e50", pady=15)
        header_frame.pack(fill=tk.X)
        
        lbl_title = tk.Label(header_frame, text="Simulador de Pipeline de 5 Etapas", font=("Helvetica", 18, "bold"), bg="#2c3e50", fg="white")
        lbl_title.pack()
        
        lbl_subtitle = tk.Label(header_frame, text="IF → ID → EX → MEM → WB con detección de hazards", font=("Helvetica", 12), bg="#2c3e50", fg="#bdc3c7")
        lbl_subtitle.pack()
        
        lbl_note = tk.Label(header_frame, text="Sintaxis soportada: MIPS simplificado con registros r0-r31.", font=("Helvetica", 10, "italic"), bg="#2c3e50", fg="#7f8c8d")
        lbl_note.pack(pady=(5, 0))

        # ---- PANEL CENTRAL DIVIDIDO ----
        main_paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_paned.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # -- PANEL IZQUIERDO --
        left_frame = tk.Frame(main_paned, width=320)
        main_paned.add(left_frame, weight=1)

        lbl_inst = tk.Label(left_frame, text="Instrucciones (MIPS):", font=("Helvetica", 11, "bold"))
        lbl_inst.pack(anchor=tk.W, pady=(0, 5))

        self.text_area = tk.Text(left_frame, height=12, width=35, font=("Consolas", 11))
        self.text_area.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        # Configuraciones
        opts_frame = tk.LabelFrame(left_frame, text="Configuración", font=("Helvetica", 10, "bold"), padx=5, pady=5)
        opts_frame.pack(fill=tk.X, pady=(0, 10))

        self.forwarding_var = tk.BooleanVar(value=True)
        chk_fwd = tk.Checkbutton(opts_frame, text="Activar forwarding", variable=self.forwarding_var, font=("Helvetica", 10))
        chk_fwd.pack(anchor=tk.W)
        
        self.single_mem_var = tk.BooleanVar(value=False)
        chk_mem = tk.Checkbutton(opts_frame, text="Memoria única", variable=self.single_mem_var, font=("Helvetica", 10))
        chk_mem.pack(anchor=tk.W)

        # Botones Principales
        btn_action_frame = tk.Frame(left_frame)
        btn_action_frame.pack(fill=tk.X, pady=(0, 10))
        
        btn_simular = tk.Button(btn_action_frame, text="Simular Pipeline", font=("Helvetica", 11, "bold"), bg="#27ae60", fg="white", command=self.simulate)
        btn_simular.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

        btn_limpiar = tk.Button(btn_action_frame, text="Limpiar", font=("Helvetica", 11), bg="#e74c3c", fg="white", command=self.clear)
        btn_limpiar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))

        # Botones de Ejemplos
        ex_frame = tk.LabelFrame(left_frame, text="Cargar Ejemplos", font=("Helvetica", 10, "bold"), padx=5, pady=5)
        ex_frame.pack(fill=tk.X)

        tk.Button(ex_frame, text="Cargar ejemplo básico", font=("Helvetica", 9), command=lambda: self.load_example(examples.EXAMPLE_BASIC)).pack(fill=tk.X, pady=2)
        tk.Button(ex_frame, text="Cargar ejemplo con hazard de datos", font=("Helvetica", 9), command=lambda: self.load_example(examples.EXAMPLE_DATA_HAZARD)).pack(fill=tk.X, pady=2)
        tk.Button(ex_frame, text="Cargar ejemplo con branch", font=("Helvetica", 9), command=lambda: self.load_example(examples.EXAMPLE_BRANCH)).pack(fill=tk.X, pady=2)
        tk.Button(ex_frame, text="Cargar ejemplo estructural", font=("Helvetica", 9), command=lambda: self.load_example(examples.EXAMPLE_STRUCTURAL)).pack(fill=tk.X, pady=2)
        tk.Button(ex_frame, text="Cargar ejemplo completo", font=("Helvetica", 9), command=lambda: self.load_example(examples.EXAMPLE_COMPLETE)).pack(fill=tk.X, pady=2)

        # -- PANEL DERECHO --
        right_frame = tk.Frame(main_paned)
        main_paned.add(right_frame, weight=3)
        
        # Leyenda
        legend_frame = tk.Frame(right_frame)
        legend_frame.pack(fill=tk.X, pady=(0, 10))
        
        tk.Label(legend_frame, text="Leyenda:", font=("Helvetica", 10, "bold")).pack(side=tk.LEFT, padx=(0, 10))
        
        colors = [
            ("IF", "#add8e6"), ("ID", "#ffffe0"), ("EX", "#ffd8b1"), 
            ("MEM", "#e6e6fa"), ("WB", "#90ee90"), ("STALL", "#ffcccb"), 
            ("EX/FWD", "#ffd8b1")
        ]
        for name, col in colors:
            lbl = tk.Label(legend_frame, text=name, bg=col, borderwidth=1, relief="solid", width=10)
            lbl.pack(side=tk.LEFT, padx=2)

        # Tabla (Canvas)
        lbl_table = tk.Label(right_frame, text="Diagrama de Ejecución:", font=("Helvetica", 11, "bold"))
        lbl_table.pack(anchor=tk.W)

        table_container = tk.Frame(right_frame)
        table_container.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(table_container, bg="white", highlightthickness=1, highlightbackground="#ccc")
        scroll_y = ttk.Scrollbar(table_container, orient="vertical", command=self.canvas.yview)
        scroll_x = ttk.Scrollbar(table_container, orient="horizontal", command=self.canvas.xview)
        
        self.inner_frame = tk.Frame(self.canvas, bg="white")
        self.canvas_window = self.canvas.create_window((0, 0), window=self.inner_frame, anchor="nw")
        
        self.canvas.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.inner_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))

        # ---- PANEL INFERIOR: Modelo y Reporte ----
        bottom_frame = tk.Frame(self.root, padx=10, pady=5)
        bottom_frame.pack(fill=tk.BOTH, expand=True)

        model_frame = tk.LabelFrame(bottom_frame, text="Modelo asumido", font=("Helvetica", 10, "bold"), padx=5, pady=5)
        model_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

        model_text = (
            "• Pipeline de 5 etapas: IF, ID, EX, MEM, WB.\n"
            "• Simulador didáctico (no ejecuta valores reales).\n"
            "• beq genera 1 stall de control sin cambiar el PC.\n"
            "• Memoria única: conflicto IF/MEM solo si lw/sw usa MEM.\n"
            "• Forwarding se registra y evita stalls cuando corresponde."
        )
        lbl_model = tk.Label(model_frame, text=model_text, font=("Helvetica", 9), justify=tk.LEFT, anchor=tk.NW)
        lbl_model.pack(fill=tk.BOTH, expand=True)

        report_frame = tk.Frame(bottom_frame)
        report_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        lbl_hazards = tk.Label(report_frame, text="Reporte de Hazards y Mensajes del Sistema:", font=("Helvetica", 11, "bold"))
        lbl_hazards.pack(anchor=tk.W)

        self.hazard_area = tk.Text(report_frame, height=7, state=tk.DISABLED, bg="#fffdf0", font=("Consolas", 10))
        self.hazard_area.pack(fill=tk.BOTH, expand=True)
        
        self.log_message("Sistema inicializado exitosamente. Esperando instrucciones...")

    def load_example(self, text):
        self.text_area.delete("1.0", tk.END)
        self.text_area.insert("1.0", text)
        self.log_message(f"Se ha cargado un nuevo ejemplo de instrucciones.")

    def simulate(self):
        text_content = self.text_area.get("1.0", tk.END)
        lines = text_content.split('\n')
        
        if not text_content.strip():
            self.log_message("Error: No hay instrucciones para simular.")
            return
            
        errors = self.simulator.parse_and_load(lines)
        if errors:
            error_msg = "\n".join(errors)
            self.log_message(f"Errores de sintaxis:\n{error_msg}")
            messagebox.showerror("Error de parsing", f"Se encontraron errores en el ensamblador:\n\n{error_msg}")
            return
            
        fwd_on = self.forwarding_var.get()
        single_mem_on = self.single_mem_var.get()
        sim_result = self.simulator.simulate_pipeline(fwd_on, single_mem_on)
        
        # Reportar en el panel inferior
        self.hazard_area.config(state=tk.NORMAL)
        self.hazard_area.delete("1.0", tk.END)
        
        mode_fwd = "Activado" if fwd_on else "Desactivado"
        mode_mem = "Mem Única" if single_mem_on else "Arquitectura Harvard (Mem. Separadas)"
        
        self.hazard_area.insert(tk.END, f"=== REPORTE DE EJECUCIÓN ===\n")
        self.hazard_area.insert(tk.END, f"Modo Forwarding: {mode_fwd} | Modelo Memoria: {mode_mem}\n")
        self.hazard_area.insert(tk.END, f"Total de instrucciones: {sim_result['num_instructions']} | Ciclos invertidos: {sim_result['total_cycles']}\n\n")
        
        if sim_result["hazards_log"]:
            self.hazard_area.insert(tk.END, ">>> INCIDENCIAS DURANTE LA EJECUCIÓN:\n")
            for h in sim_result["hazards_log"]:
                self.hazard_area.insert(tk.END, "  * " + h + "\n")
        else:
            self.hazard_area.insert(tk.END, ">>> Ejecución óptima. No se detectaron hazards ni conflictos en el pipeline.\n")
            
        self.hazard_area.config(state=tk.DISABLED)

        # Dibujar tabla visual
        self._draw_table(sim_result["matrix"], sim_result["total_cycles"])

    def _draw_table(self, matrix, total_cycles):
        for widget in self.inner_frame.winfo_children():
            widget.destroy()
            
        if not matrix:
            return
            
        color_map = {
            "IF": "#add8e6",
            "ID": "#ffffe0",
            "EX": "#ffd8b1",
            "EX/FWD": "#ffd8b1",
            "MEM": "#e6e6fa",
            "WB": "#90ee90",
            "STALL": "#ffcccb", 
            "": "#ffffff"
        }
        
        header_font = ("Helvetica", 10, "bold")
        cell_font = ("Helvetica", 10)
        
        lbl_inst = tk.Label(self.inner_frame, text="Instrucción", borderwidth=1, relief="solid", bg="#d3d3d3", font=header_font, width=25, padx=5, pady=2)
        lbl_inst.grid(row=0, column=0, sticky="nsew")
        
        for c in range(1, total_cycles + 1):
            lbl_c = tk.Label(self.inner_frame, text=f"C{c}", borderwidth=1, relief="solid", bg="#d3d3d3", font=header_font, width=5, pady=2)
            lbl_c.grid(row=0, column=c, sticky="nsew")
            
        for i, row_data in enumerate(matrix):
            inst_text = self.simulator.instructions[i].raw_text
            lbl_text = tk.Label(self.inner_frame, text=inst_text, borderwidth=1, relief="solid", bg="white", font=cell_font, anchor="w", padx=5)
            lbl_text.grid(row=i+1, column=0, sticky="nsew")
            
            for j, stage in enumerate(row_data):
                bg_color = color_map.get(stage, "white")
                lbl_stage = tk.Label(self.inner_frame, text=stage, borderwidth=1, relief="solid", bg=bg_color, font=cell_font)
                lbl_stage.grid(row=i+1, column=j+1, sticky="nsew")

    def clear(self):
        self.text_area.delete("1.0", tk.END)
        self.simulator.reset()
        
        for widget in self.inner_frame.winfo_children():
            widget.destroy()
            
        self.hazard_area.config(state=tk.NORMAL)
        self.hazard_area.delete("1.0", tk.END)
        self.hazard_area.config(state=tk.DISABLED)
        
        self.log_message("Entorno de trabajo limpiado. Listo para nueva simulación.")

    def log_message(self, message: str):
        self.hazard_area.config(state=tk.NORMAL)
        self.hazard_area.insert(tk.END, message + "\n")
        self.hazard_area.see(tk.END)
        self.hazard_area.config(state=tk.DISABLED)
