# Base histórica de proyectos del sector energía — Chile, ene-2021 a oct-2026

Elaborada por Energy and Transport con los 70 "Reportes de proyectos en Construcción e Inversión en el Sector Energía"
del Ministerio de Energía. Toda la base se reconstruye desde los PDF, de forma determinística.

## Qué hay

| Carpeta / archivo | Contenido |
| --- | --- |
| `salidas/Base_Proyectos_Energia_Chile_2021-2026.xlsx` | Excel principal: Tablero (fórmulas), Proyectos, Demoras, Control de calidad, Decisiones, Cuadre, Snapshots |
| `salidas/demoras/` | Gráficos D1–D8 (demoras) y CSV del análisis |
| `salidas/historia/` | Gráficos H1–H5 (historia de almacenamiento, proyectado vs real, meta móvil, capacidad anunciada vs real) |
| `salidas/solar_eolica/` | E1–E4: evolución solar y eólica, prometido vs real, proyección solar por certeza (Monte Carlo) |
| `salidas/pelp_vs_realidad/` | F: generación histórica + PELP E2/N2 vs lo que permite la cartera real (solar, eólica, resumen 2026) |
| `salidas/licitaciones/` | Licitaciones de suministro: base de contratos vigentes, precios ITD, escenarios de tarifa, chequeo vs SPEC, 7 gráficos y 10 tarjetas |
| `referencias/` | Láminas SPEC 19-nov-2026 (validación externa) |
| `datos_externos/` | Excel PELP 2028-2032 (histórico + E2/N2); si existe, el pipeline arma la comparación |
| `salidas/v1_oct25-oct26/` | Entrega anterior (base oct-25 a oct-26, mapas y gráficos 01–11) |
| `db/` | Base v2 en CSV y SQLite (`base_energia_chile_v2.sqlite`) + caché de tablas extraídas + historia digitalizada |
| `scripts/` | Pipeline completo (Python) |
| `reportes_pdf/` | Aquí se dejan los PDF del Ministerio (los 70 originales van en el zip aparte) |

Tablas de la base: `snapshots` (proyecto × mes × tabla, con página), `proyectos` (maestro con hitos y atrasos),
`cod_historial` (cada cambio de fecha), `kpis_mensuales` (lámina Resumen), `cuadre_kpis`, `control_calidad`,
`decisiones`, `vinculos_continuidad`, `fusiones`, `totales_tabla`.

## Actualizar cada mes

```
pip install -r requirements.txt        # una vez (requiere además pdftoppm / pdftotext: poppler-utils)
# 1) dejar el PDF nuevo en reportes_pdf/ con su nombre original de energia.gob.cl
python scripts/actualizar_v2.py        # ~1 minuto con caché
# 2) abrir el Excel y filtrar Control_calidad por el mes nuevo y severidad 'alta'
```

## Definiciones

- Atraso de interconexión = primer mes "en pruebas" − fecha estimada de interconexión publicada la primera vez que el
  proyecto figura en construcción. Para los que siguen esperando con fecha vencida: atraso mínimo censurado y
  estimación Kaplan-Meier.
- Meses en pruebas = mes como nuevo en operación − mes de entrada a pruebas.
- BESS por proyecto desde mar-2024 (antes el reporte no los listaba aparte).
- Coordenadas: centroide de la comuna (cartografía BCN). Para coordenadas exactas, completar `db/coordenadas_manual.csv`
  (proyecto_id, nombre, lat, lon, fuente) con datos de CEN Infotécnica o SEA.

## Reglas de tratamiento de datos

Las 22 reglas (D01–D22) con su justificación están en la hoja `Decisiones` y en `db/decisiones.csv`; cada una se puede
cambiar en `scripts/build_db_v2.py`. Las más importantes: reclasificación de BESS en tablas de generación (D04),
identidad de proyectos y cambios de nombre (D06, D13), proyectos divididos en etapas que heredan la fecha original (D15),
nombres reutilizados (D21) y resumen desactualizado en la fuente (D20).
