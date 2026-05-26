# Ejemplos de instrucciones para probar el simulador.

EXAMPLE_BASIC = """add r1, r2, r3
add r4, r5, r6
add r7, r8, r9
"""

EXAMPLE_DATA_HAZARD = """add r1, r2, r3
sub r4, r1, r5
lw r6, 100(r1)
add r7, r6, r8
"""

EXAMPLE_BRANCH = """add r1, r2, r3
beq r1, r4, loop
sub r5, r6, r7
"""

EXAMPLE_STRUCTURAL = """lw r1, 0(r2)
lw r3, 4(r4)
add r5, r1, r3
sw r5, 8(r6)
"""

EXAMPLE_COMPLETE = """lw r1, 100(r2)
add r3, r1, r4
sw r3, 200(r5)
beq r3, r6, exit
sub r7, r8, r9
"""

EXAMPLE_INSTRUCTIONS = EXAMPLE_BASIC
