# Evidencias del desarrollo --- HPI Agents Practice

**Proyecto:** Todo CLI\
**Fuente:** historial de ejecución de Antigravity facilitado en la
conversación.\
**Finalidad:** resumir la trazabilidad del trabajo y distinguir
resultados confirmados de verificaciones aún no acreditadas.

> Este resumen no sustituye a las evidencias primarias (salidas de
> comandos, tests, diffs, commits y archivos de `evidence/`). No se
> atribuyen resultados que no aparecen en el historial.

## 1. Resumen ejecutivo

El historial acredita el desarrollo incremental de los pasos 0 a 6:
esqueleto, modelos y errores, almacenamiento, servicio,
importación/exportación, CLI y preparación de Docker. Las ramas
`feature/*` de la versión inicial se integraron en `develop`.

Resultados que aparecen expresamente: - Paso 1: 102 tests superados. -
Suite local en `develop`: 174 tests superados. - Aceptación CLI local
A-01--A-11 y A-13--A-21: 37 comprobaciones, 0 fallos. - Docker no estaba
disponible durante el primer intento. Posteriormente, el usuario indicó
que ya estaba instalado y Antigravity reanudó la construcción y las
pruebas Docker. - El historial recibido termina durante esa segunda
verificación Docker: no incluye su salida final.

Este historial tampoco acredita por sí solo las releases `v1.0.0` y
`v1.1.0`, la implementación de RF-25 ni el `push` al repositorio remoto.
Esas tareas solo deben marcarse como terminadas si se aportan sus
commits, tags y resultados correspondientes.

## 2. Evidencias por paso

### Paso 0 --- Esqueleto del proyecto

**Rama:** `feature/skeleton`

**Commits registrados:** - `e28d041` ---
`chore: add pyproject.toml and .gitignore` - `08409a8` ---
`feat(skeleton): add todo package entry point and tests directory`

**Cambios:** configuración inicial de `pyproject.toml`, `.gitignore`,
estructura `src/todo`, archivos `__init__.py` y `__main__.py`, y
directorio `tests`.

**Comprobaciones:** instalación editable del paquete completada y
`python -m todo` terminó con código 0. `pytest` encontró cero tests y
devolvió el código 5 (`no tests ran`), resultado esperable en el
esqueleto inicial y que no debe describirse como una suite superada.

### Paso 1 --- Errores y modelos

**Rama:** `feature/models`

**Commits registrados:** - `bb99317` ---
`feat(models): add error hierarchy, Task model, and unit tests` -
`f737052` --- `docs(evidence): record Step 0 and Step 1 evidence`

**Cambios:** jerarquía de errores (`TodoError`, `ValidationError`,
`TaskNotFoundError`, `ImportError_`, `ExportError`, `DataFileError`);
modelo `Task`; validadores de ID, título, descripción, prioridad, fecha
y estado; serialización y deserialización.

**Resultados:** 102 tests superados en la ejecución detallada y 102 en
una segunda ejecución.

**Limitaciones anotadas:** todavía no estaban implementados CLI,
almacenamiento ni servicio; las pruebas locales usaban Python 3.13.1
frente al Python 3.12 especificado; quedaba por confirmar el tratamiento
de claves opcionales omitidas en JSON. También se reconoció que los
tests se habían escrito junto con el código, por lo que no constituyen
una validación independiente completa.

### Paso 2 --- Almacenamiento

Se integró `feature/models` en `develop` y se implementaron
`storage.py`, `StoreData`, el protocolo `Storage`, `JsonFileStorage` y
`test_storage.py`. El historial registra la ejecución de pytest y la
creación de `step-02-storage.md`. El fragmento no muestra el número
exacto de tests de esta fase.

### Paso 3 --- Servicio

Se implementaron las operaciones del servicio para añadir, editar,
completar y listar tareas, junto con sus pruebas. El historial
identifica `step-03-service.md`, `step-03-pytest.txt` y
`step-03-diff.patch`. El resultado íntegro de pytest de esta fase no
aparece en el fragmento.

### Paso 4 --- Importación y exportación

Se implementaron `TaskService.export_tasks` y
`TaskService.import_tasks`, con pruebas en `test_import_export.py`. El
historial identifica `step-04-import-export.md`, `step-04-pytest.txt` y
`step-04-diff.patch`. No se muestra el número exacto de tests de esta
fase.

### Paso 5 --- CLI

Se implementaron `cli.py`, el punto de entrada `python -m todo` y
`test_cli.py`.

**Resultados consolidados posteriores en `develop`:** - Suite completa
local: 174 tests superados. - Aceptación local A-01--A-11 y A-13--A-21:
37 comprobaciones, 0 fallos.

El historial identifica `step-05-acceptance-local.txt`,
`step-05-pytest.txt`, `step-05-diff.patch` y `step-05-cli.md`.

### Paso 6 --- Docker y documentación

Se creó el `Dockerfile` y el `README.md`, y la rama `feature/docker` se
integró en `develop`.

**Primer intento:** Docker no estaba disponible.
`docker build -t todo-app .` falló con `CommandNotFoundException`;
tampoco estaba disponible WSL. Por tanto, en ese momento quedaron sin
verificar la ejecución de pytest en contenedor, A-12 (persistencia con
volumen nombrado) y A-01--A-21 dentro de Docker. La limitación se
documentó en `step-06-docker-attempt.txt` y `step-06-docker.md`.

**Reintento posterior:** el usuario indicó que Docker ya estaba
instalado. Antigravity comprobó la versión, localizó la ruta de Docker
Desktop, informó de que la imagen se había construido e inició
`docker run --rm todo-app pytest -v` y las comprobaciones A-01--A-21,
incluida A-12.

**Estado según el historial recibido:** el fragmento termina mientras se
ejecutaban esas comprobaciones. No se incluye la salida final, por lo
que no se debe afirmar que la verificación Docker terminó correctamente
hasta revisar los archivos de salida reales.

## 3. GitFlow y commits registrados

El historial registra las siguientes integraciones `--no-ff` en
`develop`:

  ---------------------------------------------------------------------------
  Rama                      Commit de merge         Contenido
  ------------------------- ----------------------- -------------------------
  `feature/models`          `7bcf06b`               `errors.py`, `models.py`
                                                    y tests

  `feature/storage`         `9f7134b`               almacenamiento y tests

  `feature/service`         `674fd64`               servicio y tests

  `feature/import-export`   `ac3a046`               importación/exportación y
                                                    tests

  `feature/cli`             `2992076`               CLI, punto de entrada y
                                                    tests

  `feature/docker`          `fd0857d`               Dockerfile y README
  ---------------------------------------------------------------------------

El historial señala que el árbol de trabajo quedó limpio en `fd0857d`.
Estos datos acreditan las integraciones de las ramas feature de la
versión inicial en `develop`; no prueban por sí solos las releases
posteriores ni la publicación en GitHub.

## 4. Tabla consolidada de verificaciones

  -----------------------------------------------------------------------
  Fase                    Comprobación            Resultado registrado
  ----------------------- ----------------------- -----------------------
  Paso 0                  `python -m todo`        Código de salida 0

  Paso 0                  `pytest`                0 tests; código 5

  Paso 1                  Tests de modelos y      102 passed
                          errores                 

  Pasos 0--6              Suite local en          174 passed
                          `develop`               

  Paso 5                  Aceptación CLI local    37 checks, 0 failures

  Paso 6                  Primer intento Docker   Bloqueado: Docker no
                                                  disponible

  Paso 6                  Reintento Docker        Lanzado; salida final
                                                  no incluida en el
                                                  historial
  -----------------------------------------------------------------------

## 5. Limitaciones y cuestiones que deben quedar documentadas

1.  **Versión de Python:** las pruebas locales iniciales se ejecutaron
    con Python 3.13.1, mientras que los requisitos especificaban Python
    3.12.
2.  **Docker:** el primer intento no pudo ejecutarse. Después se reanudó
    la verificación, pero falta incorporar la salida final del
    reintento.
3.  **Independencia de los tests:** parte de los tests se escribieron
    junto con la implementación; superar esos tests no demuestra por sí
    solo cobertura exhaustiva de todos los requisitos.
4.  **Aceptación:** la suite local indicada cubre A-01--A-11 y
    A-13--A-21. A-12 se reservó para la comprobación de persistencia
    Docker.
5.  **Releases posteriores:** este resumen no da por acreditadas
    `v1.0.0`, RF-25, `v1.1.0` ni su publicación remota, porque no
    aparecen confirmadas en el historial proporcionado.

## 6. Archivos de evidencia primaria que el historial identifica

Comprobad que existen realmente en el repositorio y conservadlos junto
con este resumen:

-   `evidence/02-steps/step-00-skeleton.md`
-   `evidence/02-steps/step-01-models.md`
-   `evidence/02-steps/step-01-pytest.txt`
-   `evidence/02-steps/step-01-diff.patch`
-   `evidence/02-steps/step-02-storage.md`
-   `evidence/02-steps/step-02-pytest.txt`
-   `evidence/02-steps/step-02-diff.patch`
-   `evidence/02-steps/step-03-service.md`
-   `evidence/02-steps/step-03-pytest.txt`
-   `evidence/02-steps/step-03-diff.patch`
-   `evidence/02-steps/step-04-import-export.md`
-   `evidence/02-steps/step-04-pytest.txt`
-   `evidence/02-steps/step-04-diff.patch`
-   `evidence/02-steps/step-05-cli.md`
-   `evidence/02-steps/step-05-pytest.txt`
-   `evidence/02-steps/step-05-acceptance-local.txt`
-   `evidence/02-steps/step-05-diff.patch`
-   `evidence/02-steps/step-06-docker.md`
-   `evidence/02-steps/step-06-pytest.txt`
-   `evidence/02-steps/step-06-diff.patch`
-   `evidence/02-steps/step-06-docker-attempt.txt`

Los nombres se han extraído del historial facilitado. Verificad su
presencia y contenido antes de entregar.

## 7. Conclusión

La evidencia disponible muestra un desarrollo incremental, modular y
acompañado de pruebas: configuración del proyecto, modelos,
almacenamiento, servicio, importación/exportación, CLI, integración de
ramas feature y preparación de Docker. También conserva limitaciones
reales, como la falta inicial de Docker y la diferencia entre la versión
local de Python y la versión objetivo.

Para cerrar la trazabilidad, incorporad la salida final de la
verificación Docker posterior a su instalación y las evidencias de
cualquier release o funcionalidad posterior que se haya completado. No
presentéis como terminada ninguna tarea que no esté respaldada por
commits, tags, resultados de comandos o archivos verificables.
