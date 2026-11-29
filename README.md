# Proyectos energéticos y licitaciones de suministro – Chile

**Energy and Transport · Aprende con Diland**

Repositorio de análisis del sector eléctrico chileno, en dos partes:

1. **`proyectos_MEN/`**: base histórica de proyectos de generación, almacenamiento y transmisión, construida desde los 70 reportes mensuales del Ministerio de Energía (ene-2021 a oct-2026). Incluye:
   - demoras y atrasos (Kaplan-Meier);
   - historia del almacenamiento;
   - evolución solar y eólica;
   - PELP vs realidad;
   - 18 tarjetas de highlights.
2. **`licitaciones/`**: contratos de suministro regulado (licitaciones CNE). Incluye:
   - contratos vigentes y hasta cuándo;
   - los contratos más caros;
   - la brecha de energía por licitar;
   - escenarios de tarifa validados contra SPEC (19-nov-2026);
   - el sobreprecio de la licitación 2013/03-2 y la Ley 21.833.

Toda decisión de tratamiento de datos está documentada en los CSV `decisiones*.csv`. Contexto completo para Claude Code en [`CLAUDE.md`](CLAUDE.md).

## Uso rápido
```
pip install -r requirements.txt
cd licitaciones/scripts && python licitaciones_db.py && python licitaciones_graficos.py ../salidas
cd proyectos_MEN && python scripts/actualizar_v2.py
```
