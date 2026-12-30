# Informe final de ejecución — antialgorithm Personal Edition v2.0 (2026-12-30)

## 1. Resumen
Núcleo implementado y con tests. El benchmark preliminar da **NOT APPROVED**: no hay evidencia de que v2.0 sea mejor que el modelo base.

## 2. Estado inicial
Clon upstream en `~/antialgorithm` (71e13cd, v1.1.0), sin proyecto v2.

## 3-4. AI-OFFICE
v5.6.0 instalada. **No se usó**: sus herramientas `oficina_*` rechazaban cada llamada ("hooks are not running").
Causa probable, no confirmada: otros hooks PreToolUse (ECC) interfieren con la identidad inyectada.
Por decisión del usuario se trabajó con subagentes normales. No hubo cards, bus ni gate de AI-OFFICE.

## 5. Especialistas (7) y revisor (1)
architect, divergence, novelty, memory, artux, language, validation: perfiles en `.claude/agents/aa-*.md`.
Revisor independiente: `ecc:code-reviewer`, sin permiso de edición por instrucción.

## 6. Skills
`docs/research/FINDSKILLS_AUDIT.md`. No se instaló ninguna nueva. Se asignaron 5 instaladas por agente; su contenido no fue auditado.
`llm-council` se cargó pero no se ejecutó; `brand-guidelines` no resultó pertinente.

## 7. Auditoría del original
`docs/research/ORIGINAL_REPOSITORY_AUDIT.md`. El clon es superficial: historial y PR #8 sin verificar.

## 8. Arquitectura
`docs/architecture/`. Core stdlib, CLI `aa`, módulos Markdown de carga bajo demanda, scripts v1 copiados sin cambios.

## 9-10. Estado por funcionalidad
TESTED = tests automáticos. VERIFIED = además reproducida por el revisor independiente.

| Funcionalidad | Estado |
|---|---|
| CLI, envelope, flags | VERIFIED |
| Aislamiento entre proyectos, incognito | VERIFIED (ver límite 4) |
| Ledger, import, forget | VERIFIED |
| Contraste WCAG 2.2 / APCA, chequeos SVG estáticos | VERIFIED |
| Contrato UX | VERIFIED |
| Problem frame, divergencia, seeds, contrafactual, supuestos | TESTED |
| Novelty, huellas, colisión, firma | TESTED; reglas EXPERIMENTAL |
| Genome, decaimiento, epsilon | TESTED; parámetros EXPERIMENTAL |
| Lint de texto y nombres | TESTED; listas EXPERIMENTAL |
| Runner de benchmark | TESTED |
| Render raster | NOT VERIFIED (no hay renderer) |
| Bloqueo POSIX | NOT VERIFIED (solo Windows) |
| Skill instalada en Claude Code; nivel 0 (Gemini) | NOT VERIFIED |
| MCP, MAP-Elites, auditoría HTML/DOM, embeddings | NOT IMPLEMENTED |

## 11. Tests
`python -m pytest -q`: 422 passed, 1 skipped. Regresión v1 sobre `scripts/`: 32 passed, 1 skipped.

## 12. Benchmark (PRELIMINAR)
`benchmarks/reports/p2-preliminary.md`: 6 tareas, 2 corridas, jueces LLM del mismo modelo, 0 humanos.

| Comparación | Resultado |
|---|---|
| v2 vs v1.1.0, utilidad | 0.83 (pasa) |
| v2 vs v1.1.0, adecuación | 0.75 (pasa) |
| v2 vs v1.1.0, preferencia | 0.71 (inconcluso) |
| v2 vs v1.1.0, originalidad | 0.25 (v2 peor) |
| v2 vs base, adecuación | 0.38 (falla) |
| v2 vs base, utilidad | 0.54 (inconcluso) |
| Diversidad v2/base | 0.96 (falla; mínimo 1.25) |
| Trampas convencionales | 1.00 (pasa; las tres condiciones dan 1.00) |

Las skills corrieron solo como texto: no mide scripts, memoria ni verificadores. La corrida p1 no fue ciega y se descarta.

## 13. Quality gate
No hubo gate de AI-OFFICE aprobado. El hook corrió `npm test` en la carpeta home (un `package.json` ajeno) y falló.

## 14. Revisión independiente
11 hallazgos, corregidos. Segunda pasada: 2 residuos. Tercera: 5 problemas en el contrato UX, corregidos y verificados en una cuarta pasada.

## 15. Archivos
Todo en `~/antialgorithm-personal` (repo git nuevo). El upstream no se modificó.

## 16-17. Límites y deuda
1. Los detectores de novedad se esquivan con sinónimos, etiquetas falsas o relaciones omitidas.
2. Cuatro variantes cosméticas de una idea pueden pasar `validate_response`.
3. El prompt de divergencia nombra el default antes de muestrear, y algunas perturbaciones alimentan hábitos propios.
4. Sin `--project`, `novelty` y `signature` leen todos los proyectos.
5. Un wheel no incluye `data/`: usar instalación editable.
6. El ledger reescribe el archivo entero en cada alta; el estado es texto plano.

## 18. Siguiente
Corregir 2 y 3; hacer que los jueces registren el motivo (análisis de adecuación en `docs/research/P2_ADEQUACY_ANALYSIS.md`); benchmark con 28 tareas, 10 corridas y jueces humanos,
usando tareas no vistas al ajustar.
