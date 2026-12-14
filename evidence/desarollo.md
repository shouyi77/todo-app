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

Resultados que aparecen expresamente: 
- Paso 1: 102 tests superados.
- Suite local en `develop`: 174 tests superados.
- Aceptación CLI local A-01--A-11 y A-13--A-21: 37 comprobaciones, 0 fallos.
- Docker no estaba disponible durante el primer intento. Tras instalarlo, la verificación Docker se completó: `pytest` en contenedor (174 tests, v1.0.0) y aceptación A-01–A-21 con A-12 incluida (36 checks, 0 fallos).
- Release `v1.0.0`: acreditada (merge `3efaf02` en `main`, tag `v1.0.0`).
- v1.1 (`delete`, RF-25): implementada en `feature/delete-task` (`d0bcfb1`) y publicada como `v1.1.0` (merge `14b5651` en `main`). Verificada con 182 tests en local y en Docker, y A-22 en local (39 checks) y en Docker (30 checks), 0 fallos.
- Publicación remota: el repositorio remoto contiene los tags `v1.0.0` y `v1.1.0` y las ramas `main` y `develop`.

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

**Estado final:** la verificación Docker se completó después. `docker run --rm todo-app pytest`: 174 passed (`evidence/03-release/v1.0.0-docker-pytest.txt`). Aceptación en Docker A-01–A-21 + CMD, incluida A-12: 36 checks, 0 fallos (`evidence/03-release/v1.0.0-acceptance-docker.txt`).

### Paso 7 — Release v1.0.0

**Rama:** `release/1.0.0` (commit `9ecbbe5`, solo añade evidencias de Docker). Merge en `main` (`3efaf02`, tag `v1.0.0`) y en `develop` (`bda6f9e`).

**Resultados:** 174 tests en Docker y aceptación A-01–A-21 en Docker, 0 fallos (`evidence/03-release/`).

### Paso 8 — v1.1: `delete <id>` (RF-25)

**Ramas:** `feature/delete-task` (`d0bcfb1` implementación y tests, `a3731ba` evidencias locales), integrada en `develop` (`a4a5845`); `release/1.1.0` (`60c3165`, evidencias Docker), mergeada en `main` (`14b5651`, tag `v1.1.0`) y en `develop` (`da45b05`).

**Resultados:** 182 tests en local y en Docker; A-22 en local (39 checks, A-01–A-11 y A-13–A-22) y en Docker (30 checks, A-01–A-22 + CMD), 0 fallos (`evidence/04-v1.1/`).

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

  `release/1.0.0 → main`	`3efaf02 (tag v1.0.0)`	release v1.0.0
  
  `release/1.0.0 → develop`	`bda6f9e`	vuelta a develop
  
  `feature/delete-task`	`a4a5845`	RF-25 y tests
  
  `release/1.1.0 → main`	`14b5651 (tag v1.1.0)`	release v1.1.0
  
  `release/1.1.0 → develop`	`da45b05`	vuelta a develop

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

  Paso 6 (reintento)	    pytest en Docker	      174 passed

  Paso 6 (reintento)	    Aceptación Docker A-01–A-21 + CMD	36 checks, 0 fallos

  v1.1	pytest local	182 passed
  
  v1.1	pytest en Docker	182 passed
  
  v1.1	Aceptación local A-01–A-11, A-13–A-22	39 checks, 0 fallos
  
  v1.1	Aceptación Docker A-01–A-22 + CMD	30 checks, 0 fallos
  
  -----------------------------------------------------------------------

## 5. Limitaciones y cuestiones que deben quedar documentadas

1.  **Versión de Python:** las pruebas locales iniciales se ejecutaron
    con Python 3.13.1, mientras que los requisitos especificaban Python
    3.12. Las ejecuciones en Docker usan Python 3.12.
2.  **Docker:** El primer intento falló por falta de Docker; se repitió
    y se completó (ver Paso 6)
4.  **Independencia de los tests:** parte de los tests se escribieron
    junto con la implementación; superar esos tests no demuestra por sí
    solo cobertura exhaustiva de todos los requisitos.
5.  **Aceptación:** la suite local indicada cubre A-01--A-11 y
    A-13--A-21. A-12 quedó verificada en Docker.
6. **Recuentos no comparables:** los checks de aceptación en Docker son 36 (v1.0.0) y 30 (v1.1), porque son scripts distintos que agrupan las comprobaciones de otra forma. No miden la misma cosa.
7. **Codificación:** los ficheros `evidence/04-v1.1/v1.1-pytest-local.txt` y `v1.1-acceptance-local.txt` están en UTF-16, por lo que algunos editores los muestran ilegibles.

## 6. Conclusión

La evidencia disponible muestra un desarrollo incremental, modular y
acompañado de pruebas: configuración del proyecto, modelos,
almacenamiento, servicio, importación/exportación, CLI, integración de
ramas feature y preparación de Docker. También conserva limitaciones
reales, como la falta inicial de Docker y la diferencia entre la versión
local de Python y la versión objetivo.

La trazabilidad queda cerrada: las releases `v1.0.0` y `v1.1.0`, la implementación de `delete` y la verificación Docker están respaldadas por commits, tags y archivos de salida en `evidence/`.
