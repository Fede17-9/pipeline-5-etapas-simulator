# 🖥️ Explicación Completa: Simulador de Pipeline de 5 Etapas

## ¿Qué hace este proyecto?

Este proyecto **simula visualmente** cómo un procesador moderno ejecuta instrucciones usando una técnica llamada **pipeline** (segmentación de cauce). Es una herramienta **educativa** — no ejecuta cálculos reales, sino que muestra el *tiempo* que tarda cada instrucción en pasar por las distintas etapas del procesador.

----

## 📚 TEORÍA: Lo que necesitas saber para sustentar

### ¿Qué es el Pipeline?

Imagínalo como una **línea de ensamblaje de una fábrica**. En lugar de esperar que el auto número 1 esté 100% terminado para arrancar el auto número 2, cada estación de trabajo opera en paralelo:

- Estación 1 empieza el auto #2 mientras estación 2 trabaja en el auto #1
- Estación 1 empieza el auto #3 mientras estación 2 trabaja en el #2 y estación 3 en el #1

Así funciona el pipeline de un procesador: **múltiples instrucciones se solapan en el tiempo**, cada una en una etapa diferente del procesador simultáneamente. Esto aumenta enormemente el **rendimiento (throughput)**.

### Las 5 Etapas del Pipeline (las columnas de la tabla)

| Etapa | Nombre completo | ¿Qué hace? | Color en la tabla |
|-------|----------------|-------------|-------------------|
| **IF** | Instruction Fetch | Busca la instrucción en la memoria de instrucciones | Azul claro |
| **ID** | Instruction Decode | Decodifica la instrucción y lee los registros necesarios | Amarillo claro |
| **EX** | Execute | La ALU realiza la operación (suma, resta, etc.) o calcula la dirección de memoria | Naranja claro |
| **MEM** | Memory Access | Accede a la memoria de datos (solo `lw` y `sw` la usan realmente) | Lavanda |
| **WB** | Write Back | Escribe el resultado de vuelta en el registro destino | Verde claro |

**Sin pipeline:** una instrucción tarda 5 ciclos, y la siguiente no empieza hasta que la anterior termina. 10 instrucciones = 50 ciclos.

**Con pipeline:** a partir del ciclo 5, todas las instrucciones están solapadas. 10 instrucciones ≈ 14 ciclos.

### ¿Qué es un STALL? (la celda roja)

Un **STALL** es una burbuja de vacío que se inserta en el pipeline para resolver un conflicto. Es como decirle a una instrucción "espera, el dato que necesitas todavía no está listo". La instrucción queda congelada en su etapa actual un ciclo extra.

### Los 3 tipos de Hazards (conflictos) que simula el proyecto

#### 1. Hazard RAW (Read After Write) — *Hazard de Datos*
Es el más común. Ocurre cuando la **instrucción B necesita leer un dato que la instrucción A todavía no ha terminado de calcular**.

**Ejemplo:**
```
add r1, r2, r3   ← Instrucción A: calcula y guarda en r1
sub r4, r1, r5   ← Instrucción B: necesita leer r1, pero A no lo ha escrito aún!
```
La instrucción B necesita que A llegue a WB (ciclo 5) para leer r1, pero B llega a ID en el ciclo 3. Hay un conflicto.

**Sin forwarding:** se insertan STALLs para esperar que A llegue a WB.

**Con forwarding:** el resultado de A se "adelanta" directamente desde EX o MEM hacia EX de B, sin esperar WB. Se muestra como `EX/FWD` en la tabla.

#### 2. Hazard de Control — *causado por `beq`*
Cuando el procesador llega a un salto condicional (`beq`), no sabe si va a saltar o no hasta que evalúa la condición en EX. Mientras tanto, ya empezó a traer las siguientes instrucciones... que quizás no deberían ejecutarse.

**Solución en este simulador:** se inserta **1 STALL automático** cuando hay un `beq`.

#### 3. Hazard Estructural — *activado por "Memoria única"*
Ocurre cuando dos etapas del pipeline necesitan **el mismo recurso físico** al mismo tiempo. 

En la mayoría de los procesadores modernos hay dos memorias separadas: una para instrucciones (la usa IF) y otra para datos (la usan `lw`/`sw` en MEM). 

Si activas la opción **"Memoria única"** en el simulador, simulas tener *solo una memoria* compartida. Entonces puede pasar que IF de instrucción #3 quiera acceder a la memoria en el mismo ciclo que MEM de instrucción #1 (un `lw`). Conflicto → STALL.

### Forwarding (Adelantamiento de datos)

Es una técnica de hardware que agrega **caminos de datos extra** (bypass paths) para llevar el resultado de una etapa intermedia directamente a donde se necesita, sin esperar que llegue al final.

- **ALU forwarding (EX→EX):** el resultado de EX está disponible en el siguiente ciclo para la instrucción siguiente. **Sin stalls.**
- **Load-use forwarding (MEM→EX):** el dato cargado por `lw` sale de MEM y va directo a EX de la siguiente instrucción. Requiere **1 stall** porque hay un ciclo de diferencia.

---

## 📁 ARCHIVOS: Análisis detallado de cada uno

### 1. `requirements.txt` — Dependencias del proyecto
```
# Este proyecto utiliza únicamente librerías de la biblioteca estándar de Python.
# No se requieren instalaciones de librerías de terceros.
```
Este archivo está **vacío de dependencias** porque todo el proyecto usa solo librerías que vienen incluidas con Python: `tkinter`, `re`. No necesitas instalar nada con `pip`.

---

### 2. `main.py` — Punto de entrada (el archivo que ejecutas)

```python
import tkinter as tk
from gui import PipelineGUI

def main():
    root = tk.Tk()        # Crea la ventana principal de la aplicación
    app = PipelineGUI(root)  # Le entrega la ventana a la clase que dibuja la GUI
    root.mainloop()       # Inicia el bucle de eventos (mantiene la ventana abierta)

if __name__ == "__main__":
    main()
```

**¿Qué hace?** Es extremadamente simple. Solo:
1. Crea la ventana de tkinter (`tk.Tk()`)
2. Le pasa esa ventana a `PipelineGUI` que construye todo el contenido visual
3. `mainloop()` es el bucle infinito que mantiene la ventana activa y responde a clicks

**`if __name__ == "__main__"`:** Esta condición significa *"ejecuta `main()` solo si este archivo es el que se corrió directamente"*, no si fue importado desde otro archivo.

---

### 3. `models.py` — El "analizador" de instrucciones

Este archivo define **cómo se representan y validan las instrucciones** antes de simular.

#### Clase `InstructionError`
```python
class InstructionError(Exception):
    pass
```
Una excepción personalizada. Cuando el usuario escribe una instrucción con sintaxis incorrecta, se lanza este error con un mensaje descriptivo.

#### Clase `Instruction`
Es el objeto que representa una sola instrucción parseada (analizada). Sus atributos son:

| Atributo | ¿Qué guarda? | Ejemplo (`add r1, r2, r3`) |
|----------|-------------|---------------------------|
| `raw_text` | El texto original de la instrucción | `"add r1, r2, r3"` |
| `line_num` | En qué línea del código fuente está | `1` |
| `opcode` | El nombre de la instrucción | `"add"` |
| `type` | El tipo de instrucción | `"R"` |
| `dest` | El registro destino | `"r1"` |
| `sources` | Lista de registros fuente | `["r2", "r3"]` |
| `offset` | El número de offset (solo `lw`/`sw`) | `100` (en `lw r1, 100(r2)`) |
| `label` | La etiqueta de salto (solo `beq`) | `"loop"` (en `beq r1, r2, loop`) |

#### Método `_parse()` — El corazón de `models.py`

Este método toma el texto crudo y lo convierte en datos estructurados. Pasos:

1. **Convierte a minúsculas:** `"ADD R1, R2, R3"` → `"add r1, r2, r3"`
2. **Separa paréntesis con espacios:** `"100(r2)"` → `"100 ( r2 )"` para facilitar el análisis
3. **Divide en tokens (piezas):** `"add r1 r2 r3"` → `["add", "r1", "r2", "r3"]`
4. **Valida el registro:** la función `validate_reg()` verifica que el registro sea de `r0` a `r31` usando expresión regular
5. **Detecta el tipo y extrae datos:**

```
Tipo R (add/sub/and/or):  NECESITA exactamente 4 tokens: [opcode, dest, src1, src2]
Tipo LOAD (lw):           NECESITA 6 tokens: [lw, rD, offset, (, rS, )]
Tipo STORE (sw):          NECESITA 6 tokens: [sw, rS, offset, (, rB, )]
Tipo BRANCH (beq):        NECESITA 4 tokens: [beq, rS, rT, etiqueta]
```

---

### 4. `simulator.py` — El motor de simulación

Este es el **cerebro del proyecto**. La clase `PipelineSimulator` calcula en qué ciclo pasa cada instrucción por cada etapa.

#### Método `parse_and_load(text_lines)`
Recibe las líneas de texto del cuadro de instrucciones, las parsea una a una con `Instruction()`, y si no hay errores, carga las instrucciones en el simulador.

#### Método `simulate_pipeline(forwarding_on, single_memory)` — El algoritmo principal

Este método es el más complejo. Vamos paso a paso:

**Variables de control:**
```python
free_IF = 1   # El ciclo más temprano en que IF está libre
free_ID = 1   # El ciclo más temprano en que ID está libre
free_EX = 1   # ... y así sucesivamente
free_MEM = 1
free_WB = 1
```
Estas variables rastrean cuándo cada etapa queda disponible (para que dos instrucciones no usen la misma etapa al mismo tiempo).

**Primera instrucción (i=0):** siempre empieza en ciclo 1:
```
IF=1, ID=2, EX=3, MEM=4, WB=5
```

**Para cada instrucción siguiente (i>0), el algoritmo hace:**

**Paso 1 — ¿Cuándo puede hacer IF?**
```python
if_cycle = max(free_IF, prev_sched["IF"] + 1)
```
Tiene que esperar a que (a) IF esté libre Y (b) la instrucción anterior ya haya pasado por IF.

**Paso 2 — Hazard Estructural (si `single_memory=True`):**
Si hay un `lw` o `sw` anterior cuya etapa MEM coincide exactamente con el ciclo IF de la instrucción actual → hay conflicto → se incrementa `if_cycle` un ciclo.

**Paso 3 — Hazard de Control (`beq`):**
```python
if curr_inst.opcode == "beq":
    required_ex_cycle = sched["ID"] + 2  # En vez de ID+1, fuerza ID+2 (1 stall)
```
El `beq` siempre agrega 1 ciclo de espera antes de EX.

**Paso 4 — Hazard RAW (detección de dependencias de datos):**
Para cada registro fuente de la instrucción actual (`curr_inst.sources`), el algoritmo busca hacia atrás si alguna instrucción anterior escribió en ese registro:

```python
for src in curr_inst.sources:
    for j in range(i-1, -1, -1):   # Busca de la más reciente hacia atrás
        prev_inst = self.instructions[j]
        if prev_inst.dest == src:   # ¡Encontró al productor!
            # Calcular cuándo está disponible el dato...
```

- **Si ya escribió (WB ≤ ID actual):** no hay hazard, el banco de registros ya tiene el dato.
- **Con forwarding + ALU (no `lw`):** el dato sale de EX del productor → `ready_cycle = EX_productor + 1`
- **Con forwarding + `lw`:** el dato sale de MEM del productor → `ready_cycle = MEM_productor + 1`. Si esto es mayor que EX del consumidor, se necesita **1 stall**.
- **Sin forwarding:** hay que esperar hasta WB del productor → `ready_cycle = WB_productor + 1` → múltiples STALLs.

**Paso 5 — Calcular los ciclos finales:**
```python
sched["EX"]  = max(free_EX,  required_ex_cycle)
sched["MEM"] = max(free_MEM, sched["EX"] + 1)
sched["WB"]  = max(free_WB,  sched["MEM"] + 1)
```

**Paso 6 — Construir la fila de la matriz:**
```
[  ,  ,  , IF, STALL, ID, STALL, EX/FWD, MEM, WB]
```
Las celdas vacías antes de IF son simplemente espacios en blanco (la instrucción no ha entrado aún).

**Resultado devuelto:**
```python
{
    "matrix": [[...], [...], ...],  # Tabla completa con etapas y STALLs
    "total_cycles": 12,             # Ciclos totales de ejecución
    "num_instructions": 4,          # Cuántas instrucciones se procesaron
    "hazards_log": ["Hazard RAW: ..."]  # Lista de mensajes de hazards
}
```

---

### 5. `gui.py` — La interfaz gráfica (lo que el usuario ve)

Este archivo construye toda la interfaz visual usando **tkinter**. La pantalla tiene 3 zonas:

#### Zona 1: Header (barra superior oscura)
Muestra el título del programa y la nota de sintaxis soportada.

#### Zona 2: Panel central dividido (la parte más importante)
Se divide en 2 columnas usando `PanedWindow` (panel separable con el mouse):

**Panel izquierdo:**
- `Text widget` — Cuadro de texto donde el usuario escribe las instrucciones MIPS
- `Checkbutton "Activar forwarding"` — Variable booleana `forwarding_var`
- `Checkbutton "Memoria única"` — Variable booleana `single_mem_var`
- Botón **"Simular Pipeline"** → llama a `self.simulate()`
- Botón **"Limpiar"** → llama a `self.clear()`
- 5 botones para cargar ejemplos predefinidos de `examples.py`

**Panel derecho:**
- Leyenda de colores (qué color corresponde a qué etapa)
- `Canvas` con scrollbars horizontal y vertical — aquí se dibuja la tabla del pipeline

#### Zona 3: Panel inferior
- **"Modelo asumido":** explica las reglas del simulador
- **"Reporte de Hazards":** área de texto donde aparecen los mensajes de lo que ocurrió en la simulación

#### Método `simulate()` — El flujo al presionar "Simular Pipeline":
1. Lee el texto del cuadro de instrucciones
2. Llama a `simulator.parse_and_load()` para parsear
3. Si hay errores, los muestra con `messagebox.showerror()`
4. Si no hay errores, llama a `simulator.simulate_pipeline()` con la configuración actual
5. Escribe el reporte en el área inferior
6. Llama a `_draw_table()` para dibujar la tabla visual

#### Método `_draw_table(matrix, total_cycles)`:
- Limpia cualquier tabla anterior
- Dibuja la primera fila de encabezados: `Instrucción | C1 | C2 | C3 | ... | CN`
- Para cada instrucción, dibuja su fila con las etapas coloreadas

**Mapa de colores:**
```python
"IF"     → #add8e6  (azul claro)
"ID"     → #ffffe0  (amarillo claro)
"EX"     → #ffd8b1  (naranja claro)
"EX/FWD" → #ffd8b1  (igual que EX)
"MEM"    → #e6e6fa  (lavanda)
"WB"     → #90ee90  (verde claro)
"STALL"  → #ffcccb  (rojo claro)
""       → #ffffff  (blanco / vacío)
```

---

### 6. `examples.py` — Ejemplos predefinidos

Define 5 strings con instrucciones listas para cargar en la GUI:

| Constante | Descripción | Instrucciones |
|-----------|-------------|---------------|
| `EXAMPLE_BASIC` | Sin hazards | 3 `add` independientes |
| `EXAMPLE_DATA_HAZARD` | Hazard RAW | `add r1` seguido de `sub r4, r1` y `lw r6, 100(r1)` |
| `EXAMPLE_BRANCH` | Hazard de control | `add` luego `beq r1` |
| `EXAMPLE_STRUCTURAL` | Hazard estructural | `lw`, `lw`, `add`, `sw` |
| `EXAMPLE_COMPLETE` | Todos los hazards | Mezcla de `lw`, `add`, `sw`, `beq`, `sub` |

---

### 7. `README.md` — Documentación del proyecto

Explica todo lo anterior en texto: qué es el pipeline, las 5 etapas, los hazards, el forwarding, cómo ejecutar el programa, y las limitaciones.

---

## 🗂️ Arquitectura: Cómo se conectan los archivos

```
main.py
  └── importa → gui.py (PipelineGUI)
                  └── importa → simulator.py (PipelineSimulator)
                  |               └── importa → models.py (Instruction, InstructionError)
                  └── importa → examples.py (EXAMPLE_BASIC, etc.)
```

**Flujo de datos:**
```
Usuario escribe instrucciones
        ↓
gui.py lee el texto y llama a simulator.parse_and_load()
        ↓
simulator.py crea objetos Instruction (de models.py) para cada línea
        ↓
gui.py llama a simulator.simulate_pipeline()
        ↓
simulator.py devuelve un diccionario con la matriz, total de ciclos y hazards
        ↓
gui.py dibuja la tabla coloreada y escribe el reporte
```

---

## ▶️ Cómo correr el proyecto

### Requisitos previos
- Python 3.x instalado (tkinter viene incluido en la instalación estándar de Python en Windows)
- No necesitas instalar nada más (requirements.txt está vacío de dependencias)

### Pasos para ejecutar

1. **Abre PowerShell o CMD**

2. **Navega a la carpeta del proyecto:**
```powershell
cd "C:\Users\Usuario\Documents\Sena\bitacoras y formatos\UTP\7th semestre\Arqui Compu\final_project_07_py_tk_final\final_project_07_py_tk\pipeline_5_etapas_simulator"
```

3. **Ejecuta el programa:**
```powershell
python main.py
```

### ¿Qué pasa si `tkinter` no está disponible?
En Windows con instalación estándar de Python, tkinter siempre viene incluido. Si da error, verifica que Python esté instalado correctamente.

---

## 🎮 Cómo usar la aplicación

### Paso a paso para simular:

1. **Escribe instrucciones** en el cuadro de texto izquierdo. Usa la sintaxis MIPS simplificada:
   ```
   add r1, r2, r3
   sub r4, r1, r5
   lw r6, 100(r2)
   add r7, r6, r8
   ```

2. **Configura las opciones:**
   - ✅ **Activar forwarding** (activado por defecto) → menos STALLs
   - ☐ **Memoria única** → activa detección de hazards estructurales

3. **Presiona "Simular Pipeline"** → aparece la tabla

4. **Lee la tabla:** cada fila es una instrucción, cada columna es un ciclo de reloj. Las celdas coloreadas muestran en qué etapa está la instrucción en ese ciclo.

5. **Lee el reporte inferior** → explica exactamente qué hazards se detectaron y cómo se resolvieron.

6. **Usa los botones de ejemplos** para cargar escenarios predefinidos y entender los diferentes tipos de hazards.

### Instrucciones válidas

| Instrucción | Formato | Ejemplo |
|-------------|---------|---------|
| Suma | `add rD, rS, rT` | `add r1, r2, r3` |
| Resta | `sub rD, rS, rT` | `sub r4, r1, r5` |
| AND lógico | `and rD, rS, rT` | `and r1, r2, r3` |
| OR lógico | `or rD, rS, rT` | `or r1, r2, r3` |
| Load (cargar de memoria) | `lw rD, offset(rS)` | `lw r6, 100(r2)` |
| Store (guardar en memoria) | `sw rS, offset(rB)` | `sw r5, 8(r6)` |
| Branch (salto condicional) | `beq rS, rT, etiqueta` | `beq r1, r4, loop` |

**Registros:** `r0` a `r31` (no son case-sensitive: `R1` = `r1`)

---

## 💡 Preguntas frecuentes de sustentación

**¿Por qué se usa el pipeline?** Para aumentar el throughput (instrucciones por ciclo) del procesador. Sin pipeline, cada instrucción bloquea todas las demás.

**¿Qué es un ciclo de reloj?** Es el "latido" del procesador. Cada flanco del reloj, las instrucciones avanzan una etapa.

**¿Por qué hay STALLs con `lw` aunque haya forwarding?** Porque el dato de `lw` solo está disponible al final de la etapa MEM, que es un ciclo *después* de EX del productor. La instrucción consumidora ya está en EX cuando el dato sale de MEM → imposible adelantarlo sin perder un ciclo.

**¿Qué es la arquitectura Harvard?** Es cuando hay memorias *separadas* para instrucciones y datos. Evita los hazards estructurales. La arquitectura von Neumann tiene *una sola* memoria para todo.

**¿Por qué `r0` nunca causa hazard?** En MIPS, `r0` es un registro especial que siempre vale 0 y no puede ser modificado. El simulador ignora dependencias sobre `r0`.

**¿Por qué el simulador no ejecuta los cálculos reales?** Es un simulador de *scheduling* (planificación temporal), no de ejecución. Su propósito es mostrar los tiempos de ejecución y los conflictos, no los valores numéricos en los registros.
