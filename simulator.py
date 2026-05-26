from models import Instruction, InstructionError

class PipelineSimulator:
    """
    Clase principal encargada de simular el comportamiento del 
    pipeline de 5 etapas (IF, ID, EX, MEM, WB).
    """
    def __init__(self):
        self.instructions = []
        self.current_cycle = 0

    def parse_and_load(self, text_lines: list) -> list:
        parsed_instructions = []
        errors = []
        
        for i, line in enumerate(text_lines):
            line_str = line.strip()
            if not line_str:
                continue 
                
            try:
                inst = Instruction(line_str, line_num=i+1)
                parsed_instructions.append(inst)
            except InstructionError as e:
                errors.append(str(e))
                
        if not errors:
            self.instructions = parsed_instructions
            self.current_cycle = 0
            
        return errors

    def load_instructions(self, instructions: list):
        self.instructions = instructions
        self.current_cycle = 0

    def simulate_pipeline(self, forwarding_on: bool, single_memory: bool = False) -> dict:
        """
        Simula el pipeline resolviendo hazards dinámicamente.
        Inserta STALLs si es necesario según el estado del forwarding.
        También soporta detección de hazard estructural por memoria única.
        """
        hazards_log = []
        matrix = []
        schedules = []
        
        # Estas variables rastrean en qué ciclo está disponible cada etapa
        # para manejar interlocks estructurales (ej. si I2 está estancada en ID, I3 no puede entrar a ID)
        free_IF = 1
        free_ID = 1
        free_EX = 1
        free_MEM = 1
        free_WB = 1
        
        for i, curr_inst in enumerate(self.instructions):
            sched = {}
            if i == 0:
                sched["IF"] = 1
                sched["ID"] = 2
                sched["EX"] = 3
                sched["MEM"] = 4
                sched["WB"] = 5
                schedules.append(sched)
                
                free_IF = 2
                free_ID = 3
                free_EX = 4
                free_MEM = 5
                free_WB = 6
                
                matrix.append(["IF", "ID", "EX", "MEM", "WB"])
                continue
                
            prev_sched = schedules[i-1]
            original_if_cycle = max(free_IF, prev_sched["IF"] + 1)
            if_cycle = original_if_cycle
            
            hazard_messages = []
            
            # Hazard Estructural (Memoria única)
            if single_memory:
                while True:
                    conflict = False
                    for j in range(i-1, -1, -1):
                        p_inst = self.instructions[j]
                        p_sched = schedules[j]
                        # Solo LOAD/STORE acceden a la memoria de datos en MEM
                        if p_inst.type in ["LOAD", "STORE"]:
                            if p_sched["MEM"] == if_cycle:
                                msg = f"Hazard estructural: conflicto entre IF (inst {curr_inst.line_num}) y MEM (inst {p_inst.line_num}) por memoria en ciclo {if_cycle}."
                                if msg not in hazard_messages:
                                    hazard_messages.append(msg)
                                if_cycle += 1
                                conflict = True
                                break
                    if not conflict:
                        break
                        
            sched["IF"] = if_cycle
            sched["ID"] = max(free_ID, sched["IF"] + 1)
            
            required_ex_cycle = sched["ID"] + 1
            used_forwarding = False
            
            # Hazard de control
            if curr_inst.opcode == "beq":
                control_ex_cycle = sched["ID"] + 2
                if required_ex_cycle < control_ex_cycle:
                    required_ex_cycle = control_ex_cycle
                hazard_messages.append(
                    f"Hazard de control detectado en inst {curr_inst.line_num}: beq. Se inserta 1 stall por resolución de salto."
                )
            
            for src in curr_inst.sources:
                if src == "r0": continue
                
                for j in range(i-1, -1, -1):
                    prev_inst = self.instructions[j]
                    if prev_inst.type in ["R", "LOAD"] and prev_inst.dest == src:
                        p_sched = schedules[j]
                        
                        # Si el productor ya escribió (o está escribiendo) en el banco de registros
                        # durante o antes del ciclo ID actual, el banco de registros resuelve la dependencia
                        # (escribe en la primera mitad del ciclo, lee en la segunda). ¡No hay hazard activo!
                        if p_sched["WB"] <= sched["ID"]:
                            break
                            
                        ready_cycle = 0
                        msg = ""
                        
                        if forwarding_on:
                            if prev_inst.type == "LOAD":
                                ready_cycle = p_sched["MEM"] + 1
                                if ready_cycle > (sched["ID"] + 1):
                                    msg = f"Hazard RAW: inst {curr_inst.line_num} usa {src} de inst {prev_inst.line_num} (lw). Solución: Forwarding + 1 STALL."
                                else:
                                    msg = f"Hazard RAW: inst {curr_inst.line_num} usa {src} de inst {prev_inst.line_num} (lw). Solución: Forwarding."
                                used_forwarding = True
                            else:
                                ready_cycle = p_sched["EX"] + 1
                                msg = f"Hazard RAW: inst {curr_inst.line_num} usa {src} de inst {prev_inst.line_num} (ALU). Solución: Forwarding aplicado."
                                used_forwarding = True
                        else:
                            ready_cycle = p_sched["WB"] + 1
                            stalls_needed = ready_cycle - (sched["ID"] + 1)
                            if stalls_needed > 0:
                                msg = f"Hazard RAW: inst {curr_inst.line_num} usa {src} de inst {prev_inst.line_num}. Solución: {stalls_needed} STALL(s) insertados."
                            else:
                                msg = f"Hazard RAW: inst {curr_inst.line_num} usa {src} de inst {prev_inst.line_num}. Solución: Resuelto sin stalls."
                                
                        if ready_cycle > required_ex_cycle:
                            required_ex_cycle = ready_cycle
                            
                        if msg and msg not in hazard_messages:
                            hazard_messages.append(msg)
                            
                        break # Ya procesamos el productor más reciente para este registro
                        
            hazards_log.extend(hazard_messages)
            
            sched["EX"] = max(free_EX, required_ex_cycle)
            sched["MEM"] = max(free_MEM, sched["EX"] + 1)
            sched["WB"] = max(free_WB, sched["MEM"] + 1)
            
            free_IF = sched["IF"] + 1
            free_ID = sched["EX"] # Libera ID una vez que avanza a EX
            free_EX = sched["EX"] + 1
            free_MEM = sched["MEM"] + 1
            free_WB = sched["WB"] + 1
            
            schedules.append(sched)
            
            # Construir fila
            row = [""] * (original_if_cycle - 1)
            # Stalls antes de IF por hazard estructural
            for _ in range(sched["IF"] - original_if_cycle):
                row.append("STALL")
            row.append("IF")
            for _ in range(sched["ID"] - sched["IF"] - 1):
                row.append("STALL")
            row.append("ID")
            for _ in range(sched["EX"] - sched["ID"] - 1):
                row.append("STALL")
            row.append("EX/FWD" if used_forwarding else "EX")
            for _ in range(sched["MEM"] - sched["EX"] - 1):
                row.append("STALL")
            row.append("MEM")
            for _ in range(sched["WB"] - sched["MEM"] - 1):
                row.append("STALL")
            row.append("WB")
            
            matrix.append(row)
            
        total_cycles = schedules[-1]["WB"] if schedules else 0
        self.current_cycle = total_cycles
        
        # Rellenar filas hasta el total de ciclos
        for r in matrix:
            if len(r) < total_cycles:
                r.extend([""] * (total_cycles - len(r)))
                
        return {
            "matrix": matrix,
            "total_cycles": total_cycles,
            "num_instructions": len(self.instructions),
            "hazards_log": hazards_log
        }

    def reset(self):
        """
        Reinicia el estado del simulador.
        """
        self.instructions = []
        self.current_cycle = 0

if __name__ == "__main__":
    sim = PipelineSimulator()
    example_lines = [
        "add r1, r2, r3",
        "sub r4, r1, r5",
        "lw r6, 100(r2)"
    ]
    
    sim.parse_and_load(example_lines)
    res = sim.simulate_pipeline(forwarding_on=True)
    print("Con Forwarding:", res["total_cycles"], "ciclos")
    for r in res["matrix"]:
        print(r)
