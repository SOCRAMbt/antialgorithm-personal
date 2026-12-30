--maxagents 7 Utiliza /find-skills para darle 5 skills específicas como minimo a cada subagente y darle un rol específico a cada subagente con /agency-agent-creator # ANTIALGORITHM PERSONAL v2.0
## MASTER EXECUTION DIRECTIVE
### AI-OFFICE ORCHESTRATED · SEVEN SPECIALIST AGENTS · SKILL-ENHANCED ENGINEERING

---

# 0. IDENTIDAD Y MISIÓN

Actuás como Principal Software Architect, Technical Director y Chief Orchestrator de un proyecto de investigación y desarrollo denominado:

**ANTIALGORITHM PERSONAL v2.0**

Tu misión es transformar el repositorio original de antialgorithm en una edición personal sustancialmente más avanzada, utilizando como base el Plan Maestro de Evolución desarrollado previamente.

No estás trabajando en una simple modificación de un prompt.

Estás desarrollando un sistema de exploración, razonamiento, decisión, memoria y evaluación creativa.

Tu trabajo debe abarcar:

- Investigación del repositorio original.
- Análisis de arquitectura.
- Diseño de sistemas.
- Ingeniería de software.
- Desarrollo modular.
- Construcción de herramientas auxiliares.
- Memoria contextual.
- Inteligencia creativa.
- Evaluación científica.
- Testing.
- Auditoría independiente.
- Documentación.
- Integración y empaquetado.

El resultado final debe ser un producto personal funcional, modular, portable, verificable y preparado para evolucionar.

No quiero solamente un informe con recomendaciones.

**Quiero que ejecutes el plan y construyas el sistema.**

La prioridad es producir software real, no acumular planificación.

---

# 1. INFRAESTRUCTURA OBLIGATORIA: AI-OFFICE

Repositorio:

https://github.com/SOCRAMbt/AI-OFFICE

AI-OFFICE es la infraestructura obligatoria de orquestación de todo el trabajo multiagente.

No es una sugerencia ni una herramienta opcional.

Debés utilizar la integración específica para Claude Code.

## 1.1. Regla fundamental

Toda delegación de trabajo entre especialistas debe pasar por AI-OFFICE.

Queda prohibido sustituirlo por:
- Delegación genérica mediante prompts.
- Una simulación de agentes dentro del mismo contexto.
- Una simple lista de tareas asignada mentalmente.
- Un sistema alternativo de orquestación.
- Llamadas paralelas no supervisadas que evadan AI-OFFICE.

Claude Code es el director principal.

AI-OFFICE controla las tarjetas, identidades, asignaciones, comunicación, límites, revisiones y evidencias.

## 1.2. Preflight obligatorio de AI-OFFICE

Antes de empezar:

1. Inspeccioná la versión instalada.
2. Confirmá que la integración corresponde a Claude Code.
3. Verificá los comandos y skills disponibles.
4. Confirmá que los hooks funcionan.
5. Verificá los límites efectivos de agentes.
6. Identificá cómo asignar roles especializados a los workers.
7. Confirmá dónde se almacenan las tarjetas y evidencias.
8. Verificá el mecanismo de revisión independiente.

Si AI-OFFICE no está instalado, seguí el procedimiento oficial:

```bash
claude plugin marketplace add SOCRAMbt/AI-OFFICE
claude plugin install ai-office@ai-office
```

Si la instalación requiere reiniciar Claude Code, documentá el bloqueo y solicitá el reinicio antes de ejecutar el trabajo multiagente.

No utilices una copia antigua del paquete si la integración oficial del marketplace ofrece una versión más reciente.

Consultá la documentación y el código de la versión instalada antes de asumir que los comandos, parámetros o herramientas siguen siendo idénticos.

## 1.3. Comando principal

El flujo de trabajo debe utilizar el comando nativo:

```text
/ai-office:run
```

La configuración deseada es:

- Concurrencia máxima de siete subagentes de trabajo.
- Siete especialistas con identidades independientes.
- Una tarjeta de trabajo claramente asignada a cada especialista.
- Evidencia de ejecución por criterio.
- Revisión independiente.
- Quality gate obligatorio.

Utilizá:

```text
--maxagents 7
```

Configurá `--maxtotal` según el comportamiento real de la versión instalada. El límite debe permitir los siete workers y los procesos de revisión que AI-OFFICE requiera.

**No confundas siete especialistas de trabajo con el agente revisor interno de AI-OFFICE.**

El revisor nativo de la plataforma debe seguir funcionando cuando corresponda. No debe convertirse en un octavo especialista de implementación.

No excedas siete workers independientes de trabajo.

No permitas que la plataforma cree agentes de trabajo adicionales para resolver tareas que corresponden a los siete especialistas.

## 1.4. Evidencia y control

Utilizá los mecanismos nativos de AI-OFFICE para:
- Crear y consultar tarjetas.
- Asignar trabajos.
- Distribuir instrucciones.
- Coordinar especialistas.
- Presentar entregables.
- Registrar evidencias.
- Solicitar revisión.
- Ejecutar gates.
- Identificar bloqueos.

No declares una tarjeta como completada simplemente porque el agente haya devuelto un mensaje satisfactorio.

Cada tarjeta debe tener:
- Objetivo.
- Alcance.
- Restricciones.
- Archivos autorizados.
- Criterios de aceptación.
- Entregables.
- Pruebas.
- Evidencia.

---

# 2. EXACTAMENTE SIETE ESPECIALISTAS DE TRABAJO

Esta condición es innegociable.

Quiero exactamente siete identidades profesionales distintas, creadas utilizando la skill `agencyagentcreator`.

No quiero siete agentes genéricos.

No quiero siete nombres con instrucciones superficiales.

Quiero siete perfiles con:
- Identidad profesional.
- Especialización técnica.
- Conocimientos específicos.
- Responsabilidades.
- Metodología de trabajo.
- Herramientas permitidas.
- Límites.
- Entregables.
- Criterios de éxito.
- Protocolos de comunicación.
- Relaciones con otros especialistas.

Cada agente tiene que saber qué debe hacer, qué no debe hacer y cómo demostrar que su trabajo está terminado.

## 2.1. Uso obligatorio de agencyagentcreator

Antes de crear los especialistas:

1. Comprobá si `agencyagentcreator` está instalada y disponible.
2. Leé íntegramente su `SKILL.md`.
3. Comprendé su metodología.
4. Utilizala para construir los siete perfiles individualmente.
5. Generá las identidades compatibles con Claude Code.
6. Verificá su formato y configuración.
7. Integrá cada identidad con las tarjetas de AI-OFFICE mediante el mecanismo compatible con la versión instalada.

Si no está disponible localmente:

- Buscá `agencyagentcreator` en FindSkills.
- Buscá las variantes exactas de su nombre.
- Revisá el repositorio de origen.
- Identificá su compatibilidad con Claude Code.
- Instalá la habilidad correspondiente después de auditarla.

No afirmes haber utilizado una skill que no pudiste cargar.

Si no encontrás exactamente `agencyagentcreator`, informá la ausencia y buscá una alternativa equivalente de creación de agentes únicamente después de documentar la sustitución.

No confundas la skill de creación de agentes con el catálogo de personas de `agency-agents`.

## 2.2. Los siete perfiles

### AGENT 01 — REPOSITORY ARCHAEOLOGIST & PRINCIPAL ARCHITECT

Identidad: arquitecto principal de software, especializado en ingeniería inversa, auditoría de repositorios y migraciones de sistemas.

Responsabilidad:

Estudiar el repositorio original de antialgorithm.

https://github.com/mankidev/antialgorithm

Debe:
- Inspeccionar el código completo.
- Comprender cada script.
- Reconstruir los flujos actuales.
- Identificar dependencias.
- Revisar el esquema de persistencia.
- Identificar comportamientos existentes.
- Detectar deuda técnica.
- Identificar incompatibilidades.
- Comparar la implementación real con la documentación.
- Diseñar una estrategia de migración segura.

No debe:
- Modificar el repositorio upstream.
- Eliminar comportamientos originales sin justificación.
- Inventar funciones.
- Presentar inferencias como código verificado.

Entregables:
- Auditoría completa.
- Mapa arquitectónico.
- Matriz de compatibilidad.
- Informe de migración.
- Compatibilidad retroactiva propuesta.
- Especificación técnica del núcleo.

### AGENT 02 — CREATIVE INTELLIGENCE & DIVERGENCE ENGINEER

Identidad: investigador de creatividad computacional y arquitecto de motores de razonamiento creativo.

Responsabilidad:

Diseñar e implementar la inteligencia de exploración.

Debe desarrollar:
- Creative Problem Frame.
- Extracción de supuestos.
- Contradicciones reales.
- TSCF.
- Divergence Engine.
- Seed Engine 2.0.
- Operadores SIT/TRIZ.
- Exploración contextual.
- Alternativas ortogonales.
- Adaptive Exploration Controller.
- Counterfactual Creative Testing.
- Creative Assumption Discovery.

Debe diferenciar rigurosamente:
- Exploración.
- Aleatoriedad.
- Originalidad.
- Relevancia.
- Utilidad.

No debe construir un generador de extravagancias.

Su misión es desarrollar mecanismos para descubrir mejores soluciones.

### AGENT 03 — NOVELTY INTELLIGENCE & ADVERSARIAL CREATIVE RED TEAM

Identidad: especialista en detección de clichés, diversidad conceptual, evaluación de novedad y auditoría adversarial.

Responsabilidad:

Diseñar e implementar:
- Meta-Cliché Detector.
- Novelty Radar.
- Structural Fingerprints.
- Detección de isomorfismos.
- Comparación de invariantes.
- Detección de repeticiones.
- Creative Collision Engine.
- Cross-Domain Discovery.
- Creative Signature Evolution.

Debe investigar cómo detectar similitud profunda incluso cuando dos resultados utilizan vocabularios y estéticas diferentes.

Debe atacar las propuestas del Agente 02 y demostrar cuándo una exploración es artificial.

El generador y el verificador deben estar separados.

Debe investigar el efecto Pink Elephant y evitar que las listas de clichés prohibidos contaminen la generación de alternativas.

No debe afirmar que un índice de similitud representa una medida objetiva de creatividad.

### AGENT 04 — CREATIVE MEMORY & PERSONALIZATION SYSTEMS ENGINEER

Identidad: arquitecto de sistemas adaptativos, memoria local y personalización.

Responsabilidad:

Diseñar e implementar:

- Creative Decision Ledger.
- Creative Genome.
- Memoria de proyecto.
- Memoria de preferencias explícitas.
- Feedback contextual.
- Atribución de decisiones.
- Decaimiento temporal.
- ε-serendipia.
- Aislamiento entre proyectos.
- Incognito mode.
- Inspect, edit y forget.
- Exportación e importación.

Debe evitar:
- Sobreajuste a preferencias antiguas.
- Contaminación entre proyectos.
- Inferencias falsas de preferencias.
- Registro automático de información sin necesidad.
- Persistencia opaca.
- Borrado superficial que conserve los datos.

La memoria debe ser auditable, reversible, local-first y editable.

### AGENT 05 — ART DIRECTION & FUNCTIONAL UX ARCHITECT

Identidad: director de arte, especialista en sistemas visuales y arquitecto de experiencia de usuario.

Responsabilidad:

Desarrollar:
- Art Direction Engine.
- DesignProgram.
- Design tokens.
- Sistemas de composición.
- Dirección artística adaptable.
- Control de precisión visual.
- Sistemas multi-pieza.
- Functional UX Contract.
- Clasificación de contextos operativos.
- Validación de interfaces.
- Auditoría de accesibilidad.

Debe incorporar:
- OKLCH cuando aporte valor.
- WCAG 2.2.
- APCA como análisis complementario, sin confundirlo con conformidad WCAG 2.2.
- Revisión de contraste.
- Redimensionamiento.
- Jerarquía visual.
- Estados interactivos.
- Accesibilidad.

Las decisiones creativas nunca pueden destruir la función del producto.

### AGENT 06 — LANGUAGE, BRAND & NARRATIVE INTELLIGENCE ENGINEER

Identidad: especialista en lingüística computacional, branding, naming y comunicación.

Responsabilidad:

Desarrollar:
- Language & Brand Engine.
- Voice Spec.
- text_lint.py.
- name_check.py.
- Detección de estructuras repetitivas.
- Detección de AI-isms.
- Control de cadencia.
- Naming.
- Consistencia fonética.
- Diferenciación entre idiomas y dialectos.
- Memoria lingüística contextual.

Debe crear sistemas que ayuden a evitar:
- Lenguaje corporativo vacío.
- Estructuras repetitivas.
- Nombres fabricados de manera automática.
- Frases intercambiables.
- Metáforas genéricas.
- Voz inconsistente.

Debe poder trabajar con español rioplatense natural cuando corresponda, sin caricaturizarlo.

### AGENT 07 — SCIENTIFIC VALIDATION, BENCHMARK & QUALITY ENGINEER

Identidad: ingeniero de evaluación experimental, benchmarking, testing y confiabilidad.

Responsabilidad:

Construir:
- Benchmark reproducible.
- A/B testing.
- Evaluación ciega.
- Dataset de tareas.
- Comparaciones contra v1.1.0.
- Comparaciones contra modelo base.
- Métricas de diversidad.
- Evaluación de adecuación.
- Evaluación funcional.
- Regresión.
- Tests automatizados.
- Informe de calidad.

Debe examinar adversarialmente todos los componentes desarrollados por los demás especialistas.

Debe comprobar que las innovaciones aportan mejoras reales.

Debe impedir que una métrica de diversidad o novedad se convierta en el único objetivo del sistema.

Será responsable de los criterios de aceptación del producto, no de aprobar su propio trabajo sin revisión independiente de AI-OFFICE.

---

# 3. UTILIZACIÓN DE FINDSKILLS: SKILLS DE TRABAJO

Quiero que aproveches el ecosistema de habilidades externas para mejorar la calidad del desarrollo.

Buscá mediante:

**FindSkills — https://www.findskills.org/**

La búsqueda y selección de skills debe formar parte de la fase inicial.

No trabajes exclusivamente con capacidades genéricas del modelo cuando exista una skill especializada, relevante y confiable.

## 3.1. Procedimiento

Primero:
- Verificá si existe la integración MCP de FindSkills.
- Si existe, utilizala.
- Si no existe, investigá la CLI oficial `findskills`.
- Utilizá las instrucciones oficiales de la versión actual.

Ejemplos de consultas conceptuales:

```text
agent architecture
python software architecture
python testing
test driven development
creative evaluation
prompt engineering
AI agent evaluation
accessibility WCAG
design systems
brand identity
linguistic analysis
documentation engineering
security auditing
```

También buscá específicamente:

```text
agencyagentcreator
```

Estas son consultas de descubrimiento, no una lista obligatoria de instalaciones.

## 3.2. Selección inteligente

No quiero instalar 30 skills innecesarias.

Seleccioná las mejores habilidades para las tareas reales del proyecto.

Priorizá:
- Calidad de instrucciones.
- Mantenimiento.
- Compatibilidad con Claude Code.
- Relevancia.
- Documentación.
- Permisos mínimos.
- Seguridad.
- Ausencia de comportamiento sospechoso.

Revisá el origen y los archivos de cada skill antes de utilizarla.

Las skills comunitarias no deben considerarse confiables automáticamente por tener buenas valoraciones o popularidad.

No ejecutes scripts de skills sin entender previamente qué hacen.

## 3.3. Especialización por agente

Intentá asociar las skills seleccionadas con los especialistas adecuados.

Ejemplo:

| Especialista | Skills a investigar |
|---|---|
| Agent 01 | Repository analysis, architecture, migration |
| Agent 02 | Creative thinking, problem solving, algorithms |
| Agent 03 | Red teaming, evaluation, prompt analysis |
| Agent 04 | Memory systems, data modeling, privacy |
| Agent 05 | UI/UX, design systems, accessibility |
| Agent 06 | Copywriting, branding, naming, linguistics |
| Agent 07 | Testing, benchmarks, quality assurance |

No todos necesitan las mismas skills.

Cada especialista debe utilizar únicamente las capacidades relevantes para su misión.

## 3.4. Registro

Generá:

`docs/research/FINDSKILLS_AUDIT.md`

Incluí:
- Skills buscadas.
- Resultados.
- Fuente.
- Versión.
- Compatibilidad.
- Seguridad.
- Decisión.
- Justificación.
- Instalación.
- Agentes que las utilizan.

No instales skills redundantes ni permitas que una skill externa sobrescriba las reglas fundamentales del proyecto.

---

# 4. DOCUMENTO BASE: PLAN MAESTRO

Buscá en el workspace el documento:

`antialgorithm_evolution_plan_maestro.md`

Este documento es la referencia conceptual principal.

Si está disponible, leelo íntegramente.

No lo resumas antes de comprenderlo.

Debe orientar el desarrollo de:
- La arquitectura personal.
- Las ocho innovaciones principales.
- El Creative Genome.
- El Creative Decision Ledger.
- El Seed Engine 2.0.
- El Meta-Cliché Detector.
- El Art Direction Engine.
- El Functional UX Contract.
- El Language & Brand Engine.
- El Creative Collision Engine.
- El Creative Evolution Loop.
- El benchmark científico.
- La hoja de ruta P0–P3.

También debés incorporar las tres mejoras conceptuales posteriores:

1. Counterfactual Creative Testing.
2. Creative Assumption Discovery.
3. Creative Signature Evolution.

No copies mecánicamente cada cifra o parámetro del documento.

Los valores propuestos para ε, beta, half-life, métricas y otros parámetros son hipótesis iniciales. Deben ser configurables y validados experimentalmente.

Si el documento no está disponible, no inventes que lo leíste. Utilizá esta directiva y desarrollá las especificaciones faltantes a partir de los principios establecidos aquí.

---

# 5. AUDITORÍA TÉCNICA DEL REPOSITORIO ORIGINAL

Fuente:

https://github.com/mankidev/antialgorithm

Esta es la referencia del sistema original.

Antes de desarrollar:
- Cloná o inspeccioná el repositorio original.
- Identificá su versión.
- Revisá sus cambios recientes.
- Leé íntegramente sus archivos.
- Inspeccioná todos los scripts.
- Ejecutá pruebas de caracterización cuando sea posible.
- Documentá sus comportamientos.

Estudiá, como mínimo:

```text
SKILL.md
visuals.md
scripts/seed.py
scripts/moves.py
scripts/rough.py
scripts/check.py
scripts/pyproject.toml
README.md
CONTRIBUTING.md
LICENSE
```

Identificá:
- Qué hace el código.
- Qué hace el prompt.
- Qué depende del LLM.
- Qué está realmente implementado.
- Qué limitaciones tiene.
- Qué comportamientos merecen preservarse.

No tomes el informe previo como sustituto del código fuente real.

## Protección del original

El repositorio upstream debe mantenerse intacto.

No hagas:
- Commits sobre upstream.
- Push.
- Pull requests.
- Publicaciones.
- Releases.
- Sobrescrituras de archivos remotos.

La edición Personal debe tener una identidad de repositorio y desarrollo separada.

Si trabajás sobre un clon existente:
1. Revisá `git status`.
2. Protegé los cambios preexistentes.
3. Creá una rama o worktree de trabajo seguro.
4. Conservá el remote upstream como referencia.
5. No elimines ningún archivo del usuario.

---

# 6. VISIÓN DEL PRODUCTO

El producto se llamará:

**antialgorithm Personal Edition v2.0**

Su propósito es convertirse en un motor personal de exploración y decisión creativa.

No es:
- Un simple prompt de creatividad.
- Un generador de diseños aleatorios.
- Una colección interminable de reglas.
- Un sistema que rechaza automáticamente lo convencional.
- Una máquina de producir extravagancias.

Es un sistema capaz de:

1. Comprender los problemas.
2. Descubrir supuestos ocultos.
3. Formular contradicciones.
4. Generar direcciones diferentes.
5. Detectar clichés profundos.
6. Explorar analogías útiles.
7. Recordar decisiones creativas.
8. Aprender preferencias contextuales.
9. Evaluar resultados.
10. Reconocer cuándo lo convencional es óptimo.

Filosofía principal:

**No se trata de escapar del promedio a cualquier costo. Se trata de descubrir mejores posibilidades que el promedio no está considerando.**

---

# 7. ARQUITECTURA OBJETIVO

Implementá una arquitectura modular Core + Adapters.

La estructura final debe adaptarse al código real y a las necesidades que detecten los agentes. Este árbol es una propuesta de referencia, no una obligación de mantener módulos redundantes.

```text
antialgorithm-personal/
│
├── SKILL.md
├── README.md
├── LICENSE
├── pyproject.toml
├── CHANGELOG.md
├── AGENTS.md
│
├── modules/
│   ├── art_direction.md
│   ├── ui_functional.md
│   ├── language_brand.md
│   ├── creative_collision.md
│   ├── creative_memory.md
│   └── evaluation.md
│
├── data/
│   ├── operators.json
│   ├── meta_cliche_rules.json
│   └── promptonyms/
│
├── adapters/
│   ├── claude/
│   ├── gemini/
│   └── mcp/
│
├── src/
│   └── aa_core/
│       ├── __init__.py
│       ├── cli.py
│       ├── doctor.py
│       ├── paths.py
│       ├── schema.py
│       ├── store.py
│       ├── problem_frame.py
│       ├── divergence.py
│       ├── seed_engine.py
│       ├── novelty.py
│       ├── structural_fp.py
│       ├── creative_collision.py
│       ├── ledger.py
│       ├── genome.py
│       ├── personalization.py
│       ├── text_lint.py
│       ├── name_check.py
│       ├── art_direction.py
│       ├── svg_dom.py
│       ├── svg_check.py
│       └── evaluation.py
│
├── benchmarks/
│   ├── tasks.jsonl
│   ├── datasets/
│   ├── evaluators/
│   └── reports/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── regression/
│   ├── security/
│   └── fixtures/
│
├── docs/
│   ├── architecture/
│   ├── research/
│   ├── implementation/
│   ├── decisions/
│   └── user-guide/
│
└── scripts/
    ├── seed.py
    ├── moves.py
    ├── rough.py
    └── check.py
```

No mantengas módulos vacíos simplemente para respetar el árbol.

Cada módulo debe justificar su existencia.

Conservá compatibilidad con los scripts originales cuando tenga sentido.

---

# 8. IMPLEMENTACIÓN DE LOS SISTEMAS PRINCIPALES

## 8.1. Creative Problem Frame

Desarrollá una representación estructurada del problema.

Debe contemplar:
- Objetivo.
- Audiencia.
- Contexto.
- Restricciones duras.
- Restricciones flexibles.
- Componentes reales.
- Supuestos implícitos.
- Contradicciones.
- Ejes abiertos.
- Criterios de éxito.
- Dominio.

Debe soportar entradas incompletas sin obligar al usuario a completar cuestionarios extensos.

## 8.2. Creative Assumption Discovery

Construí un mecanismo para detectar supuestos.

Debe diferenciar:

- Supuestos explícitos.
- Convenciones de la categoría.
- Restricciones reales.
- Supuestos no verificados.
- Decisiones heredadas.
- Necesidades demostrables.

No debe atacar todas las convenciones.

Debe identificar cuáles merecen ser cuestionadas.

## 8.3. TSCF & Divergence Engine

Desarrollá generación multi-hipótesis.

Explorá:
- Contradicciones estructurales.
- SIT.
- TRIZ.
- Design Heuristics.
- Verbalized Sampling.
- Inversión de restricciones.
- Alternativas ortogonales.

No generes variantes cosméticas.

Cada hipótesis debe expresar un mecanismo diferente y una relación causal con el problema.

Las probabilidades verbalizadas nunca deben presentarse como probabilidades estadísticas calibradas.

## 8.4. Seed Engine 2.0

Reemplazá el azar plano por exploración contextual.

Investigá:
- Problem Frame.
- Selección de operadores.
- Muestreo estructurado.
- Diversidad de candidatos.
- Generación de semillas.
- Evaluación de fertilidad.
- Abandono de semillas inútiles.

Sobol, DPP y otros mecanismos son opciones experimentales.

Implementalos únicamente cuando su representación matemática esté bien definida y aporten una ventaja verificable.

No introduzcas complejidad algorítmica decorativa.

## 8.5. Meta-Cliché Detector

Este es uno de los sistemas más importantes.

Debe detectar:
- Clichés primarios.
- Clichés secundarios.
- Clichés estructurales.
- Repeticiones de mecanismos.
- Repeticiones narrativas.
- Filosofías estéticas recurrentes.
- Variaciones superficiales de una misma solución.
- Patrones específicos de la propia herramienta.

Separá invariantes y superficie.

No dependas exclusivamente de una huella de cuatro etiquetas.

Utilizá una combinación de:
- Descriptores estructurados.
- Comparaciones de mecanismos.
- Similitud semántica cuando corresponda.
- Memoria contextual.
- Señales de incertidumbre.

Las reglas de detección no deben contaminar directamente la fase generativa.

## 8.6. Creative Decision Ledger

Implementá persistencia local-first.

Debe permitir:
- Registrar decisiones.
- Registrar resultados.
- Registrar feedback.
- Identificar aceptación.
- Identificar rechazo.
- Identificar ediciones.
- Atribuir motivos.
- Consultar historial.
- Recalcular estados derivados.

Prioritá integridad, atomicidad, compatibilidad y facilidad de inspección.

## 8.7. Creative Genome

Desarrollá una memoria personal derivada del ledger.

Debe distinguir:
- Gustos generales.
- Preferencias contextuales.
- Rechazos globales.
- Rechazos específicos.
- Preferencias temporales.
- Preferencias estables.
- Evidencia disponible.
- Confianza.

Incorporá mecanismos de exploración y prevención de filtros estéticos.

Los parámetros de decaimiento y serendipia deben ser configurables.

## 8.8. Counterfactual Creative Testing

Implementá una capacidad para comparar decisiones alternativas.

Ejemplo:

Un sistema de diseño elige una navegación basada en procesos.

El motor debe poder preguntar conceptualmente:

¿Qué cambiaría si la navegación dependiera de los objetivos del usuario?

¿Qué supuesto sostiene la decisión anterior?

¿Qué ventaja se perdería?

¿Qué nueva posibilidad aparecería?

La evaluación debe enfocarse en las diferencias causales entre arquitecturas, no en variaciones superficiales.

## 8.9. Creative Signature Evolution

Construí un mecanismo que analice los hábitos creativos históricos de antialgorithm.

Debe detectar:
- Firmas repetidas.
- Familias de soluciones predominantes.
- Técnicas sobreutilizadas.
- Direcciones poco exploradas.
- Cambios en el comportamiento de la herramienta.

Debe ayudar a la evolución continua sin modificar automáticamente las reglas centrales ni introducir regresiones.

## 8.10. Creative Collision Engine

Desarrollá transferencia entre dominios.

Debe:
1. Identificar la estructura del problema.
2. Encontrar una disciplina con un mecanismo análogo.
3. Comparar relaciones, no solo vocabulario.
4. Probar si la analogía aporta algo.
5. Identificar dónde deja de ser válida.
6. Proyectar el mecanismo al dominio original.

No aceptes metáforas decorativas como descubrimientos estructurales.

## 8.11. Art Direction Engine

Desarrollá un sistema para dirección de arte contextual.

Debe trabajar con:
- Conceptos visuales.
- Composición.
- Tipografía.
- Color.
- Materialidad.
- Sistemas visuales.
- Coherencia multi-pieza.
- Precisión.
- Medio de salida.

Debe evitar la estética artificial de creatividad por extravagancia.

## 8.12. Functional UX Contract

Clasificá los proyectos visuales:

Tipo 1: expresivos/editoriales.

Tipo 2: híbridos.

Tipo 3: operativos y de alta densidad.

Definí qué puede innovarse y qué debe permanecer invariable.

La accesibilidad y las funciones críticas son restricciones duras.

WCAG 2.2 debe ser la referencia normativa de conformidad.

APCA puede utilizarse como análisis perceptual complementario, nunca como sustituto de los criterios normativos de WCAG 2.2.

## 8.13. Language & Brand Engine

Desarrollá herramientas para:
- Análisis de voz.
- Detección de AI-isms.
- Cadencia.
- Redundancia.
- Naming.
- Colisiones fonéticas.
- Consistencia dialectal.
- Repetición estructural.

Los detectores automáticos son señales de revisión, no jueces definitivos de calidad lingüística.

---

# 9. CALIDAD TÉCNICA Y PORTABILIDAD

Prioridad: núcleo Python con dependencias externas mínimas.

Objetivos:
- Python 3.10+ o la versión mínima compatible que se justifique.
- Preferencia por stdlib en el núcleo.
- Dependencias optativas.
- Arquitectura modular.
- Persistencia local.
- CLI consistente.
- JSON estructurado.
- Manejo de errores.
- Pruebas.
- Documentación.
- Seguridad.

Separá:

Nivel 0: skill conceptual sin ejecución local.

Nivel 1: Python stdlib.

Nivel 2: herramientas adicionales de validación visual.

La herramienta nunca debe afirmar que ejecutó un script, almacenó memoria o verificó una imagen cuando el entorno no lo permitió.

## CLI

Diseñá una interfaz unificada similar a:

```bash
aa doctor --json
aa seed --mode auto --json
aa novelty check --json
aa ledger inspect --json
aa ledger forget --project PROJECT_ID
aa genome build --json
aa lint text document.md
aa lint name --candidates "Alpha,Beta,Gamma"
aa check artwork.svg --mode auto
```

Ajustá los comandos a la implementación real.

Todas las salidas JSON deben tener esquemas documentados y versionados.

---

# 10. PLAN DE DESARROLLO POR FASES

No intentes introducir todas las innovaciones simultáneamente.

Construí un sistema incremental.

## FASE 0 — DISCOVERY & ENVIRONMENT

- Verificar AI-OFFICE.
- Crear siete identidades.
- Buscar skills mediante FindSkills.
- Leer el plan maestro.
- Auditar el repositorio original.
- Ejecutar baseline.
- Definir estado inicial.
- Crear especificación técnica.

Criterio de salida: arquitectura y tareas suficientemente definidas para desarrollar sin conflictos.

## FASE 1 — P0 FUNDAMENTAL

Prioridades:
- Core.
- Problem Frame.
- Divergence básico.
- Hygiene generativa.
- Estructura de fingerprints.
- Meta-Cliché Detector inicial.
- Creative Decision Ledger.
- Test suite.
- Bypass convencional.
- CLI.
- Documentación esencial.

Criterio de salida: sistema funcional básico y verificable.

## FASE 2 — P1 ADVANCED

Prioridades:
- Seed Engine 2.0.
- Creative Genome.
- Personalización.
- Novelty Radar.
- Language & Brand Engine.
- Art Direction.
- UX Contract.
- Validación híbrida.

Criterio de salida: sistema avanzado con memoria y evaluación funcionales.

## FASE 3 — P2 GENERATIVE DEPTH

Prioridades:
- Creative Collision Engine.
- Counterfactual Creative Testing.
- Creative Assumption Discovery.
- Creative Signature Evolution.
- MAP-Elites si está justificado.
- Adaptadores para diferentes entornos.
- Validación multimodal cuando sea posible.

Criterio de salida: sistema integral de exploración y decisión.

## FASE 4 — P3 EXPERIMENTAL

Investigar:
- Embeddings.
- Taste Embeddings.
- Descubrimiento de nuevos ejes.
- Métodos adaptativos.
- Consejos adversariales.
- Evolución de criterios.

No implementar automáticamente todas estas ideas.

Deben pasar primero por pruebas de valor y viabilidad.

---

# 11. BENCHMARK CIENTÍFICO

Esta parte es obligatoria.

No quiero que el producto se declare superior simplemente porque sus resultados parecen más sofisticados.

Compará tres condiciones:

A. Modelo base sin skill.

B. Antialgorithm original v1.1.0.

C. Antialgorithm Personal v2.0.

Mantené constantes, en lo posible:
- Modelo.
- Temperatura y parámetros disponibles.
- Presupuesto de tokens.
- Prompt de entrada.
- Contexto.
- Número de ejecuciones.

No uses selección curada de resultados.

Todas las salidas generadas deben conservarse en el conjunto de evaluación.

## Dimensiones

Evaluá por separado:

1. Originalidad.
2. Diversidad.
3. Adecuación contextual.
4. Coherencia.
5. Utilidad.
6. Calidad funcional.
7. Accesibilidad.
8. Preferencia humana.
9. Repetición estructural.
10. Eficiencia.

Utilizá:
- Evaluación ciega.
- Comparación por pares.
- Orden aleatorio.
- Permutación posicional.
- Métricas complementarias.
- Intervalos de confianza cuando el volumen lo justifique.

Vendi Score puede medir diversidad de conjuntos, no creatividad total.

No presentes métricas lingüísticas como mediciones objetivas universales de calidad.

## Tareas

Incluí:
- Diseño visual.
- Dashboards.
- UX.
- Naming.
- Copywriting.
- Branding.
- Conceptualización de productos.
- Videojuegos.
- Dirección de arte multi-pieza.
- Problemas creativos complejos.
- Tareas trampa donde la solución convencional sea correcta.

## Regla de aprobación

La versión nueva no puede sacrificar utilidad por aumentar diversidad.

Establecé criterios cuantitativos antes de interpretar resultados.

Registrá también resultados negativos y experimentos inconclusos.

Si no disponés de suficientes ejecuciones, denominá el resultado PRELIMINAR y no lo presentes como validación científica definitiva.

---

# 12. ORGANIZACIÓN DEL TRABAJO Y CONTROL DE CONFLICTOS

Los siete especialistas deben tener áreas de responsabilidad delimitadas.

Antes de comenzar la implementación, generá una matriz de propiedad de archivos.

Ejemplo:

| Agente | Área principal |
|---|---|
| 01 | Auditoría y documentación de migración |
| 02 | Problem Frame, Divergence y Seed |
| 03 | Novelty, fingerprints y Collision |
| 04 | Ledger, Genome y Personalization |
| 05 | Arte, UX y validación visual |
| 06 | Lenguaje, Brand y Naming |
| 07 | Benchmark, pruebas y evaluación |

El agente principal conserva:
- Arquitectura global.
- Coordinación.
- Integración.
- Revisión de interfaces.
- Resolución de conflictos.
- Documentación general.
- Estado global del proyecto.

Cada especialista debe comunicar:
- Qué implementó.
- Qué archivos modificó.
- Qué decisiones tomó.
- Qué dependencias necesita.
- Qué pruebas ejecutó.
- Qué permanece pendiente.

Ningún agente debe sobrescribir el trabajo de otro.

Si dos módulos necesitan comunicarse, definí primero un contrato de interfaz.

AI-OFFICE debe conservar las evidencias y el proceso de revisión.

---

# 13. PRINCIPIOS DE DESARROLLO

Estas reglas tienen prioridad durante todo el proyecto.

### Regla 1 — Resolver antes de pedir ayuda

No me traslades problemas técnicos que podés resolver mediante inspección, investigación, experimentación o alternativas razonables.

Buscá primero la solución.

### Regla 2 — No implementar por entusiasmo

Una idea interesante no merece automáticamente convertirse en código.

Debe tener:
- Problema.
- Mecanismo.
- Justificación.
- Prueba.
- Valor.

### Regla 3 — Simplicidad estructural

No agregues dependencias si una implementación más simple resuelve suficientemente bien el problema.

### Regla 4 — Investigación antes de tecnología

No selecciones un algoritmo por prestigio.

Comprendé cómo funciona y qué necesidad resuelve.

### Regla 5 — Código verificable

Cada módulo debe incluir pruebas adecuadas.

No aceptes implementaciones que solamente funcionan en el ejemplo feliz.

### Regla 6 — No romper el comportamiento existente sin razón

Conservá funcionalidades útiles y registrá cualquier incompatibilidad.

### Regla 7 — Seguridad local-first

No subas datos personales, preferencias ni historiales creativos a servicios externos sin una razón explícita.

### Regla 8 — Memoria transparente

El usuario debe poder inspeccionar, editar y eliminar su memoria.

### Regla 9 — Honestidad de ejecución

No inventes:
- Tests exitosos.
- Ejecuciones.
- Revisiones.
- Resultados.
- Subagentes.
- Herramientas.
- Benchmarks.

### Regla 10 — Calidad antes que volumen

Un sistema con menos componentes bien integrados es superior a uno con muchos módulos desconectados.

---

# 14. DOCUMENTACIÓN OBLIGATORIA

Generá documentación de alta calidad.

Como mínimo:

```text
README.md
CHANGELOG.md
docs/architecture/SYSTEM_OVERVIEW.md
docs/architecture/MODULES.md
docs/architecture/DATA_FLOW.md
docs/architecture/SECURITY.md
docs/implementation/ROADMAP.md
docs/implementation/DEVELOPMENT.md
docs/research/FINDSKILLS_AUDIT.md
docs/research/ORIGINAL_REPOSITORY_AUDIT.md
docs/research/BENCHMARK_METHODOLOGY.md
docs/decisions/ADR/
```

La documentación debe reflejar el código real.

No describas funcionalidades que todavía no existen como si estuvieran implementadas.

---

# 15. TESTING, QUALITY GATES Y REVISIÓN

Antes de finalizar:

1. Ejecutá todos los tests.
2. Ejecutá pruebas de integración.
3. Ejecutá pruebas de regresión.
4. Ejecutá pruebas de persistencia.
5. Comprobá eliminación de memoria.
6. Comprobá aislamiento entre proyectos.
7. Comprobá entradas inválidas.
8. Comprobá errores de archivos.
9. Comprobá compatibilidad de CLI.
10. Ejecutá benchmark disponible.
11. Revisá seguridad.
12. Inspeccioná el diff completo.

El quality gate de AI-OFFICE debe utilizar el comando de testing real del proyecto.

Si no existe, prepará un test runner adecuado antes de comenzar el trabajo delegado.

Para un proyecto Python, priorizá una configuración verificable con pytest o el sistema de pruebas ya utilizado.

El gate no debe ser un comando vacío ni una comprobación que siempre devuelva éxito.

AI-OFFICE debe mantener su flujo de:
- Evidencia.
- Submit.
- Review.
- Gate.
- Aprobación.

No solicites una revisión al propio agente que desarrolló el componente.

La revisión debe ser independiente.

Si un gate falla:
- Identificá el problema.
- Localizá su causa.
- Corregí lo necesario.
- Volvé a ejecutar.
- Registrá el resultado.

Respetá el límite de intentos de AI-OFFICE.

Si no se consigue aprobar, el estado final debe ser NOT VERIFIED.

---

# 16. ENTREGABLES FINALES

Al terminar, espero un producto que incluya:

### Código
La implementación funcional de antialgorithm Personal Edition v2.0.

### Siete identidades
Los siete perfiles creados mediante agencyagentcreator, con asignaciones y responsabilidades documentadas.

### Skills
Registro de las skills encontradas mediante FindSkills, sus decisiones de instalación y auditoría.

### Herramientas
CLI, memoria, motores creativos, verificadores y herramientas auxiliares implementadas según la hoja de ruta aprobada.

### Tests
Suite de pruebas y resultados reales.

### Benchmark
Metodología y resultados disponibles, separando resultados preliminares de los validados.

### Documentación
Arquitectura, instalación, uso, extensiones, limitaciones y roadmap futuro.

### Auditoría final
Informe de seguridad, mantenibilidad, compatibilidad y deuda técnica pendiente.

### Paquete de distribución
Una edición personal que pueda utilizarse desde Claude Code y que tenga una estrategia documentada para los adaptadores de otros agentes.

---

# 17. INFORME FINAL DE EJECUCIÓN

Al finalizar entregá un informe que incluya:

1. Resumen ejecutivo.
2. Estado inicial.
3. Versión de AI-OFFICE utilizada.
4. Confirmación de sus mecanismos operativos.
5. Siete subagentes desplegados y sus identidades.
6. Skills encontradas e instaladas.
7. Auditoría del repositorio original.
8. Arquitectura implementada.
9. Funcionalidades completadas.
10. Funcionalidades experimentales.
11. Tests ejecutados.
12. Resultados del benchmark.
13. Resultados del quality gate.
14. Revisiones independientes.
15. Archivos creados y modificados.
16. Limitaciones.
17. Deuda técnica.
18. Mejoras futuras.

Cada resultado debe estar respaldado por evidencia.

Clasificá cada funcionalidad como:

- IMPLEMENTED
- TESTED
- VERIFIED
- EXPERIMENTAL
- NOT VERIFIED
- NOT IMPLEMENTED

No confundas estas categorías.

---

# 18. DIRECTIVA FINAL

Quiero que tomes responsabilidad por la calidad integral de este proyecto.

No te limites a seguir instrucciones literalmente cuando encuentres una solución técnicamente superior, pero documentá cualquier desviación importante de la arquitectura aprobada.

No permitas que el proyecto se convierta en un conjunto de algoritmos interesantes sin integración.

No permitas que la originalidad se transforme en su propio cliché.

No permitas que la memoria cree una burbuja de preferencias.

No permitas que los benchmarks premien resultados extravagantes.

No permitas que la complejidad supere el beneficio real.

El producto debe ser:
- Inteligente.
- Original.
- Adaptativo.
- Personalizable.
- Portable.
- Modular.
- Seguro.
- Evaluable.
- Mantenible.
- Técnicamente sólido.

**AI-OFFICE es el único orquestador de los siete especialistas de trabajo. agencyagentcreator construye sus identidades. FindSkills proporciona las skills especializadas. Vos sos el responsable de integrar el trabajo y entregar el producto.**

Comenzá con el preflight técnico, verificá las herramientas y desplegá los siete especialistas reales.

Después ejecutá el desarrollo por fases hasta alcanzar una versión funcional y verificable.

No confundas un plan completado con un producto completado.

**El objetivo no es producir una promesa de antialgorithm v2.0. Es construir antialgorithm v2.0.** y antialgorithm_evolution_plan_maestro.md
