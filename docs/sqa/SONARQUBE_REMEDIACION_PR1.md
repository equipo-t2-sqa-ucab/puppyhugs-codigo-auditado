# Remediación de alertas introducidas por CI/SQA — PR #1

**Ámbito:** infraestructura SQA agregada a `javier/ci/pipeline-producto-sqa` en `puppyhugs-codigo-auditado`.
No se modifica ningún archivo `puppyhugs-backend/src/main`, `puppyhugs-frontend/` ni `database/`.
La línea base histórica `4d8fe01b3e5cd40d1fc1ecf11cf6529d0a8af459` permanece accesible.

## Qué alertó SonarQube

- Riesgos de traversal por argumentos de CLI que determinaban patrones y directorios en `scripts/sqa_ci/export_metrics.py` y `merge_metrics.py`. Las alertas aparecen repetidas en distintos sinks/líneas y deben revisarse como casos, no como 15 vulnerabilidades distintas.
- Instalación de paquetes Python sin bloqueo explícito de versiones en el workflow.

## Cambios defensivos

1. El exportador admite únicamente la etapa `java-unitarias`, `seguridad-estatica` o `seguridad-http`; las rutas XML y de salida son constantes definidas por el código.
2. El agregador lee exclusivamente `input/{unitarias,estatica,http}` y publica en `reportes-consolidados/`; no recibe rutas por parámetros.
3. Se rechazan rutas que atraviesen enlaces simbólicos o queden fuera del directorio esperado, así como reportes mayores que el límite.
4. Se fija el conjunto completo usado por pytest/requests para Python 3.12 en `requirements-ci.txt`, con instalaciones solo de wheels y sin resolución transitiva dinámica. Pendiente de evaluar un bloqueo con hashes SHA-256 por distribución.
5. Se registra `sut_head_sha` y `event_name` junto al `sut_sha` para no duplicar métricas por eventos push y pull_request.
6. Se actualizan actions/checkout, setup-java y setup-python a versiones compatibles con Node.js 24; conservar la verificación de ejecución en GitHub Actions.
7. No se altera la detección de seis incumplimientos estáticos ni la prueba HTTP que identifica la exposición de `/api/clientes`.

## Validación previa a GitHub

- Los scripts se compilaron sintácticamente con Python.
- Los normalizadores produjeron métricas y casos para tres etapas de prueba.
- Un intento de suministrar argumentos de ruta no permitidos fue rechazado.
- La estructura del workflow YAML fue analizada.
- FALTAN: nueva corrida de Actions, reanálisis de SonarQube Cloud, revisión de los 2 avisos de análisis y confirmación de que el Quality Gate de código nuevo acepta las mejoras.

## Instalación en la rama existente

```bash
git switch javier/ci/pipeline-producto-sqa
git pull --ff-only
unzip -o ~/Downloads/SQA_T2_Correccion_SonarQube_PR1.zip -d .
python3 -m py_compile scripts/sqa_ci/export_metrics.py scripts/sqa_ci/merge_metrics.py
git diff --check
git add .github/workflows/sqa-producto-ci.yml scripts/sqa_ci/ docs/sqa/
git diff --cached --stat
git commit -m "fix(ci): endurecer rutas de metricas y fijar dependencias"
git push
```

Verificar PR: https://github.com/equipo-t2-sqa-ucab/puppyhugs-codigo-auditado/pull/1

**No fusionar hasta revisar el nuevo análisis de SonarQube**. Los defectos históricos del producto aún generarán jobs rojos y deberán quedar reflejados en el dictamen.
