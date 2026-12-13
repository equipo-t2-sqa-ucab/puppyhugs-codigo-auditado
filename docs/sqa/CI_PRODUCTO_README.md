# Integración continua de PuppyHugsApp: evidencia del Equipo T2

**Estado:** propuesta de integración, preparada para revisión por PR. **Línea base preservada:** `4d8fe01b3e5cd40d1fc1ecf11cf6529d0a8af459`.

## Separación de responsabilidades

- `puppyhugs-codigo-auditado`: contiene el código bajo aseguramiento. Un `push` desencadena GitHub Actions. En esta propuesta solo se agregan pruebas, archivos de CI y normalizadores; **no se modifica producción**.
- `sqa-puppyhugs-t2`: conserva la especificación de pruebas, instrumentos, MCP, PACS e históricos. Los controles de seguridad del producto se consumen desde un SHA conocido (`SQA_SUITE_SHA` en el workflow), registrándose qué versión de cada instrumento se aplicó.
- La autoría y las correcciones del producto siguen siendo responsabilidad del equipo desarrollador. Las ramas de simulación no sustituyen una corrección autorizada ni reescriben el resultado histórico.

## Cuándo se ejecuta

`push`, `pull_request` y disparo manual (`workflow_dispatch`). En PR se evalúa el checkout del evento, que puede ser un commit de merge temporal. Se registran el `sut_sha` del checkout y el `sut_head_sha` de la rama de origen, además del tipo de evento, para deduplicar en Sheets/Looker. No se utiliza el SHA fijo del código auditado como sujeto permanente de prueba.

## Etapas del workflow `sqa-producto-ci.yml`

1. **`unitarias-java`:** 8 pruebas JUnit/Mockito/Bean Validation nuevas (3 ProductoService, 3 ClienteService y 2 DTO). Utilizan objetos de prueba sintéticos, dobles de Mockito y ninguna BD real. Ejecuta únicamente `*SqaTest`, sin reemplazar el smoke test preexistente `contextLoads`.
2. **`seguridad-estatica`:** 6 controles de inspección automatizada, usando el código **del push actual**, no la línea base fija. Los hallazgos antiguos pueden seguir siendo fallos reales.
3. **`seguridad-http`:** arranca Spring Boot en un runner temporal aislado, con base JSON de prueba, y ejecuta 2 casos HTTP seleccionados del piloto (uno sobre GET `/api/clientes`, otro login negativo). Se **excluye** el caso GET `/api/pagos`: ese controlador solo ofrece POST, y el HTTP 405 no demuestra ausencia de autenticación; el caso debe corregirse en el catálogo SQA antes de incorporarlo.
4. **`consolidar-evidencia`:** reúne reportes XML, genera `metrics_ci.csv` y `cases_ci.jsonl` y los publica como artefacto de la corrida, **aunque fallen los controles anteriores**.

**Importante:** la suite de José de 156 casos se conserva en `sqa-puppyhugs-t2`, pero **no se integra todavía al pipeline del producto**. Contiene pruebas con precondiciones de Angular/Backend, además de verificaciones de presencia de cadenas, y requiere revisión de pertinencia para no confundir `xfail`, falsos positivos y errores de entorno. Las seis pruebas MCP validan el ecosistema de agentes, no son pruebas unitarias del código Java del cliente.

## Qué se reporta y qué no

Por cada etapa: `sut_sha`, `sut_head_sha`, `event_name`, `sqa_suite_sha`, `workflow_run_id`, `run_attempt`, `status`, `total`, `passed`, `failed`, `error`, `skipped`, `xfail`, URL de corrida y marca de tiempo UTC. Por caso: nombre, clase, duración, resultado y metadatos de ejecución.

Los archivos se almacenan como **GitHub Actions artifacts**. La columna `status` diferencia reporte ausente (arranque o entorno), reportes inválidos e incumplimientos de pruebas. Un workflow rojo con resultados JUnit verificables no significa necesariamente error de CI; puede demostrar vulnerabilidades en el SUT.

**No está conectada todavía la publicación a Google Sheets o Looker Studio.** El siguiente paso es establecer un publicador con permisos mínimos que consulte los artifacts a través de GitHub API/`gh`, ingeste las filas en una hoja `Resultados_CI` y alimente Looker Studio con filtros por SHA, fecha, etapa y CS. MCP podrá exponer consultas/herramientas gobernadas, pero no sustituye al evento `push` ni al cálculo determinista de métricas.

## Endurecimiento de SonarQube para scripts de métricas

- `export_metrics.py` acepta únicamente la etapa permitida (`java-unitarias`, `seguridad-estatica`, `seguridad-http`) y un código de salida. Los patrones XML y sus destinos se eligen mediante tabla interna; **no** se reciben desde la línea de comandos.
- `merge_metrics.py` agrega exclusivamente las rutas fijas `input/unitarias`, `input/estatica` e `input/http`. No recibe carpetas externas ni sigue enlaces simbólicos.
- Las dependencias de pytest/requests y transitivas se fijan a versiones exactas en `scripts/sqa_ci/requirements-ci.txt`, instalándose únicamente wheels (`--only-binary=:all:`) sin resolver paquetes adicionales (`--no-deps`). Esto reduce la superficie de ataque. **Aún no se incluyen hashes de distribución**; el Quality Gate debe volver a verificarse en SonarQube.
- El control de versiones del producto y las evidencias históricas no se alteran. No marcar alertas como falsos positivos sin revisarlas.

## Reglas de seguridad y reproducibilidad

- No publicar `backend.log`, datos de `database/`, contraseñas, tokens ni respuestas completas de servicios; los artifacts contienen exclusivamente resultados de pruebas y métricas.
- Las contraseñas usadas en las pruebas unitarias son sintéticas y no crean usuarios reales.
- No activar secretos de Gemini u OpenRouter en el workflow de producto: aquí no se requieren; pertenecen al ecosistema agéntico bajo su propia gobernanza.
- Si el contrato o el equipo autor no autorizan cambios en la réplica, mantener el PR sin fusionar y ejecutar solo en la rama de demostración expresamente autorizada.
- Antes de una demostración de regresión, registrar las diferencias por SHA entre un commit base y uno experimental y conservar las dos corridas; no crear resultados ficticios ni modificar el histórico de hallazgos.

## Ejecutar las unitarias localmente

Desde la raíz del repositorio:

**Bash:**

```bash
mvn -B -ntp -f puppyhugs-backend/pom.xml '-Dtest=*SqaTest' test
```

**PowerShell:**

```powershell
mvn -B -ntp -f puppyhugs-backend/pom.xml '-Dtest=*SqaTest' test
```

Requisitos: JDK 21 y Maven. No ejecutar los `mvnw` sin revisar previamente la disponibilidad de su distribución en cada entorno.

## Referencias

- Repositorio SQA: https://github.com/equipo-t2-sqa-ucab/sqa-puppyhugs-t2
- Repositorio auditado: https://github.com/equipo-t2-sqa-ucab/puppyhugs-codigo-auditado
- PACS-T2-PH-02, secciones 7 y 9, y matriz de trazabilidad CS/HC.
