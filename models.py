import re

class InstructionError(Exception):
    """Excepción personalizada para errores de parseo de instrucciones."""
    pass

class Instruction:
    """
    Representa una instrucción parseada a ser simulada en el pipeline.
    """
    def __init__(self, text: str, line_num: int = 0):
        self.raw_text = text.strip()
        self.line_num = line_num
        self.opcode = None
        self.type = None
        self.dest = None
        self.sources = []
        self.offset = None
        self.label = None
        
        if self.raw_text:
            self._parse()

    def _parse(self):
        # 3. Convertir todo a minúsculas
        text = self.raw_text.lower()
        
        # Para manejar espacios opcionales alrededor de paréntesis en load/store (ej. 100 ( r2 ))
        text = text.replace('(', ' ( ').replace(')', ' ) ')
        
        # Separar por espacios o comas
        tokens = [t.strip() for t in re.split(r'[\s,]+', text) if t.strip()]
        if not tokens:
            raise InstructionError(f"Línea {self.line_num}: Instrucción vacía o formato inválido.")
            
        self.opcode = tokens[0]
        
        # 4. Validar formato de registros
        def validate_reg(reg):
            if not re.match(r'^r([0-9]|[1-2][0-9]|3[0-1])$', reg):
                raise InstructionError(f"Línea {self.line_num}: Registro inválido '{reg}'. Debe ser r0-r31.")
            return reg
            
        if self.opcode in ['add', 'sub', 'and', 'or']:
            # 5. Tipo R: add/sub/and/or rD, rS, rT
            if len(tokens) != 4:
                raise InstructionError(f"Línea {self.line_num}: '{self.opcode}' requiere 3 registros (ej. {self.opcode} r1, r2, r3).")
            self.type = "R"
            self.dest = validate_reg(tokens[1])
            self.sources = [validate_reg(tokens[2]), validate_reg(tokens[3])]
            
        elif self.opcode == 'lw':
            # 6. Tipo LOAD: lw rD, offset(rS) -> tokens: lw, rD, offset, (, rS, )
            if len(tokens) < 6 or tokens[3] != '(' or tokens[5] != ')':
                raise InstructionError(f"Línea {self.line_num}: 'lw' requiere formato 'lw rD, offset(rS)'.")
            self.type = "LOAD"
            self.dest = validate_reg(tokens[1])
            
            try:
                self.offset = int(tokens[2])
            except ValueError:
                raise InstructionError(f"Línea {self.line_num}: Offset inválido '{tokens[2]}'. Debe ser un número.")
                
            self.sources = [validate_reg(tokens[4])]
            
        elif self.opcode == 'sw':
            # 7. Tipo STORE: sw rS, offset(rB) -> tokens: sw, rS, offset, (, rB, )
            if len(tokens) < 6 or tokens[3] != '(' or tokens[5] != ')':
                raise InstructionError(f"Línea {self.line_num}: 'sw' requiere formato 'sw rS, offset(rB)'.")
            self.type = "STORE"
            self.dest = None
            
            r_s = validate_reg(tokens[1])
            try:
                self.offset = int(tokens[2])
            except ValueError:
                raise InstructionError(f"Línea {self.line_num}: Offset inválido '{tokens[2]}'. Debe ser un número.")
                
            r_b = validate_reg(tokens[4])
            
            self.sources = [r_s, r_b]
            
        elif self.opcode == 'beq':
            # 8. Tipo BRANCH: beq rS, rT, label
            if len(tokens) != 4:
                raise InstructionError(f"Línea {self.line_num}: 'beq' requiere formato 'beq rS, rT, label'.")
            self.type = "BRANCH"
            self.dest = None
            self.sources = [validate_reg(tokens[1]), validate_reg(tokens[2])]
            self.label = tokens[3]
        else:
            raise InstructionError(f"Línea {self.line_num}: Opcode desconocido '{self.opcode}'.")

    def __str__(self):
        return self.raw_text
