"""Palabras para los títulos de Dark Saint Beats (docs/research/dark-trap-competencia.md).

La primera vuelta usa el nombre real de cada beat; desde la segunda, una palabra de este banco.
"""

# Primero las 18 de los títulos 13-30 aprobados, después el resto de las palabras nuevas.
BANK = (
    'SIEGE', 'VANTA', 'OMEN', 'CURFEW', 'PHANTOM', 'LOCKDOWN', 'VENOM', 'RIOT', 'FALLOUT',
    'HOSTILE', 'MENACE', 'ECLIPSE', 'BLACKLIST', 'VENDETTA', 'TRENCHES', 'REAPER', 'ZERO HOUR',
    'DEAD END',
    'ASHES', 'RUTHLESS', 'NOCTURNE', 'GRIM', 'SMOKE', 'VOID', 'RAZOR', 'DUSK', 'WARNING',
    'SAVAGE', 'HUNTED', 'SIRENS', 'FROST', 'TUNNEL', 'ALLEY', 'MIDNIGHT', 'DREAD', 'OUTLAW',
    'TOXIC', 'SHADOW', 'CHAINS', 'VAULT', 'STATIC', 'PURGE', 'RAID', 'BLOCKED', 'SILENCE',
    'NUMB', 'COLDEST', 'WRAITH', 'LURK', 'ARMORED',
)

# Nombres que en los títulos aprobados van con el formato «DARK TRAP TYPE BEAT» primero.
DARK_FIRST = frozenset((
    'DISTRICT AFTER DARK', 'UNDERPASS WARNING', 'BLACKOUT PROTOCOL', 'MENACE', 'ECLIPSE',
    'BLACKLIST', 'VENDETTA', 'TRENCHES', 'REAPER', 'ZERO HOUR', 'DEAD END',
))
