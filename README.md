# Simulador de Pipeline de 5 Etapas

## Descripción del Proyecto
Este proyecto es un simulador educativo interactivo de un procesador con pipeline de 5 etapas, desarrollado puramente en Python. Su objetivo es demostrar visualmente cómo fluyen las instrucciones a través del procesador ciclo a ciclo, y cómo se resuelven las complicaciones lógicas (hazards) inherentes a esta arquitectura a través de inserción de retardos (stalls) y adelantamiento de datos (forwarding).

## ¿Qué es un Pipeline?
El "pipelining" (o segmentación de cauce) es una técnica de diseño en la arquitectura de computadores que permite que múltiples instrucciones se superpongan en la ejecución. Funciona como una línea de ensamblaje: mientras una instrucción está ejecutándose, la siguiente ya está siendo decodificada, y la posterior está siendo leída. Esto incrementa enormemente el rendimiento general (throughput).

## Las 5 Etapas del Pipeline
1. **IF (Instruction Fetch)**: Búsqueda de la instrucción en la memoria.
2. **ID (Instruction Decode)**: Decodificación de la instrucción y lectura de los registros fuente.
3. **EX (Execute)**: Ejecución de la operación (cálculos matemáticos en la ALU o cálculo de direcciones).
4. **MEM (Memory Access)**: Lectura o escritura de datos (usado por operaciones como `lw` y `sw`).
5. **WB (Write Back)**: Escritura del resultado matemático o de memoria de vuelta en los registros.

## Hazards (Riesgos) del Pipeline
Cuando las instrucciones se solapan, pueden surgir dependencias llamadas **hazards**, que obligan al procesador a detener una etapa temporalmente (insertando "STALLs").
- **Hazards de Datos (RAW - Read After Write)**: Ocurren cuando una instrucción necesita leer un dato que todavía está siendo procesado por una instrucción previa.
- **Hazards de Control**: Ocurren debido a los saltos condicionales (ej. `beq`). El pipeline no sabe con certeza si debe saltar o continuar hasta que se evalúe la condición, obligando a pausar la carga de nuevas instrucciones.
- **Hazards Estructurales**: Suceden cuando dos etapas intentan utilizar un mismo recurso físico (por ejemplo, si el sistema tuviera una sola memoria en lugar de memorias separadas para datos e instrucciones).

## Forwarding (Adelantamiento de Datos)
Es una optimización de hardware diseñada para reducir los stalls por hazards de datos. En lugar de detener el pipeline esperando que el dato llegue hasta la etapa final (WB), los resultados recién calculados por la ALU (en EX) o leídos de memoria (en MEM) se "adelantan" directamente hacia la etapa EX de la siguiente instrucción.

## Cómo ejecutar en Windows
El proyecto no requiere librerías externas, funciona completamente con las bibliotecas estándar de Python.
1. Abre tu consola de comandos (CMD o PowerShell).
2. Navega a la carpeta principal del proyecto.
3. Ejecuta el archivo principal:
```bash
python main.py
```

## Modelo simplificado usado en el simulador
- **Pipeline de 5 etapas:** IF, ID, EX, MEM, WB.
- El simulador es puramente didáctico, no ejecuta cálculos ni almacena valores reales.
- Las instrucciones de salto (`beq`) generan **1 stall de control** para ilustrar la penalización en hardware, sin embargo, el simulador continúa su ejecución secuencialmente sin cambiar el PC real.
- Cuando se habilita **Memoria única**, el conflicto estructural (IF vs MEM) solo se activa si la instrucción que actualmente ocupa la etapa MEM realmente hace uso del bus de memoria (ej. `lw` o `sw`).
- Si se activa el soporte de **Forwarding**, además de evitar stalls innecesarios al detectar dependencias RAW superadas, la celda receptora se marca visualmente como **EX/FWD** en la interfaz para mayor claridad del flujo de datos.

## Ejemplos de Instrucciones Soportadas
El simulador acepta un subconjunto didáctico de lenguaje ensamblador MIPS:
- **Aritméticas/Lógicas:** `add rD, rS, rT`, `sub rD, rS, rT`, `and rD, rS, rT`, `or rD, rS, rT`
- **Carga de Memoria:** `lw rD, offset(rS)`
- **Escritura en Memoria:** `sw rS, offset(rB)`
- **Saltos (Branches):** `beq rS, rT, etiqueta`

*(Nota: Los registros deben usar la sintaxis desde `r0` hasta `r31` y no son sensibles a mayúsculas).*

## Limitaciones del Simulador
- El propósito del simulador es **100% pedagógico y visual** para estudiar el _scheduling_ (tiempos y ciclos) del procesador.
- No almacena valores numéricos reales en los registros ni simula las posiciones de memoria.
- Las instrucciones condicionales (`beq`) asumen un flujo lineal en este modelo, demostrando el ciclo de retardo sin saltar líneas reales de código.
