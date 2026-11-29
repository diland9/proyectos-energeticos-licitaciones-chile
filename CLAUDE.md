# Proyectos energéticos y licitaciones de suministro — Chile (Energy and Transport / Aprende con Diland)

Contexto para Claude Code. Léelo antes de trabajar en este repositorio.

## Quién y para qué
- Diland: ingeniero eléctrico chileno, consultor en políticas públicas de energía, electromovilidad e infraestructura de carga.
- Marcas: "Aprende con Diland" (IG, YouTube, TikTok) y Energy and Transport (E&T). Los gráficos usan la identidad E&T.
- Objetivo: análisis de consultor y contenido viral educativo. Siempre en español de Chile, con rigor técnico y lenguaje simple.
  Todo post debe tener gancho, historia y CTA.

## Identidad gráfica (scripts/estilo.py)
- Fondo NAVY #10234e, acento ORANGE #ff6700, texto blanco, tipografía Poppins (instálala si falta).
- Colores por tecnología: solar #ffbd00, eólica #80b918, BESS #ff00ff, térmica #fa8672, hidro #0070c0.
- Logo: assets/paleta_logo_ET.png, recorte (105,55,380,195).
- Poppins no tiene la flecha →: no la uses.
- Formatos: gráficos 16:9 (1920x1080 @150 dpi), tarjetas 4:5 (1080x1350).
- Cada pieza lleva una sola idea, un título que sea conclusión, la fuente al pie y el supuesto clave.
- Números en formato chileno: miles con punto y decimales con coma (función `fmt`).

## Estructura del repositorio
| Carpeta | Contenido |
| --- | --- |
| `proyectos_MEN/` | Base de proyectos armada con los 70 reportes mensuales del Ministerio de Energía (MEN). Ver `proyectos_MEN/README.md`. |
| `proyectos_MEN/reportes_pdf/` | Reportes de ene-21 a oct-26, con nombre `reporte_AAAA-MM.pdf`. |
| `proyectos_MEN/db/` | Base v2 (CSV + SQLite). Reglas de limpieza D01–D22 en `decisiones.csv`. |
| `proyectos_MEN/salidas/` | Demoras, historia, solar_eolica, pelp_vs_realidad, highlights y el Excel principal. |
| `proyectos_MEN/datos_externos/` | Excel PELP E2/N2. |
| `licitaciones/` | Contratos de suministro regulado: base, precios ITD, escenarios de tarifa y chequeo contra SPEC. |
| `licitaciones/datos_externos/` | Documentos CNE (Informe Final 2026, Mesas de Trabajo, carta T3301, índices, Resumen de contratos) y la presentación EEAG. |
| `licitaciones/referencias/` | Láminas de SPEC del 19-nov-2026, usadas como validación externa. |

Cada proyecto tiene su propia copia de `scripts/estilo.py` y `assets/`. Si cambias la identidad gráfica, cámbiala en las dos.

## Comandos
```
pip install -r requirements.txt          # requiere además poppler-utils (pdftotext/pdftoppm) y la fuente Poppins
cd proyectos_MEN && python scripts/actualizar_v2.py      # reconstruye la base desde reportes_pdf/
cd proyectos_MEN/scripts && python highlights.py ../salidas/highlights
cd licitaciones/scripts && python licitaciones_db.py && python licitaciones_graficos.py ../salidas
```

## Estado del análisis de licitaciones (29-nov-2026)
- Bloques vigentes reconstruidos y cuadrados contra la Tabla 4.2.B del Informe Final CNE 2026. El residuo es de ~116 GWh hasta 2036 y ~13 GWh después.
- Precios vigentes por suministrador: ITD PNP julio 2026, Tabla 3, leído desde la web. Hay que verificarlos contra el PDF.
- Calibración L09: los precios de la 2013/03-2 (135,6) y de la 2015/01 (66,4) se escalaron a los promedios ponderados de SPEC.
  Con eso, el modelo reproduce la curva de tarifa de SPEC con ±1,2 US$/MWh.
- Pendientes:
  - Conseguir "Modelo PNP.xlsm" (CNE, hoja "Despacho contratos") para ponderar por contrato.
  - Revisar el documento de julio 2025 que tiene Diland.
  - Armar un simulador propio de la renegociación (Ley 21.833, art. 13° transitorio, plazo dic-2027).
  - Traducir US$/MWh a pesos por mes en la boleta.
- Las decisiones de licitaciones están en `licitaciones/salidas/datos/decisiones_licitaciones.csv` (L01–L09).
- El chequeo contra SPEC está en `licitaciones/salidas/datos/chequeo_vs_SPEC.csv`.

## Reglas de trabajo
- No inventar cifras. Toda decisión de datos se justifica y se anota en el CSV de decisiones correspondiente.
- Distinguir siempre lo oficial (CNE, CEN, Ministerio) de las estimaciones propias, y rotularlo en el gráfico.
- Antes de publicar: abrir cada imagen y revisar textos superpuestos y glifos faltantes.
