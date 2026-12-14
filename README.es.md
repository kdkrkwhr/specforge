# <img src=".claude-plugin/icon.png" width="36" height="36" alt=""> Specforge

[![Tests](https://github.com/kdkrkwhr/specforge/actions/workflows/test.yml/badge.svg)](https://github.com/kdkrkwhr/specforge/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/kdkrkwhr/specforge)](https://github.com/kdkrkwhr/specforge/releases/latest)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Instalar desde Skills.sh](https://img.shields.io/badge/Skills.sh-Install-24292f)](https://www.skills.sh/kdkrkwhr/specforge/specforge)

[English](README.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · **Español** · [Português (Brasil)](README.pt-BR.md)

**Convierte una petición como «añade reembolsos» en una especificación que tu agente de programación pueda contrastar con el repositorio.**
Specforge analiza el código y la documentación y guía al agente para que redacte la especificación con una plantilla de Markdown.
Antes de implementar los cambios, el verificador detecta rutas inexistentes, instrucciones para editar archivos protegidos y lagunas en los criterios de aceptación.

[Instalación](#inicio-rápido) · [Redactar una especificación](#de-una-petición-a-una-especificación) · [Probar el verificador](#reproducir-la-demostración) · [Modo persistente de GPT-6.3 Astra y objetivos de Claude Code](#objetivos-de-larga-duración) · [CLI](#referencia-de-la-cli)

![El agente identifica la documentación y los recursos protegidos de un proyecto de Unity antes de verificar la especificación.](docs/specforge-demo-en.gif)

*Demostración con un proyecto de Unity. Consulta la [última versión publicada](https://github.com/kdkrkwhr/specforge/releases/latest) para saber qué versión está disponible.*

## Inicio rápido

Elige un método de instalación. El analizador y el verificador solo necesitan la biblioteca estándar de Python 3.10 o posterior.

**Claude Code** · En una sesión de la versión 2.1.275 o posterior, añade el catálogo e instala el complemento con un solo comando. [Guía de instalación](https://code.claude.com/docs/en/plugins/install#add-a-marketplace-and-install-in-one-command)

```text
/plugin install specforge --marketplace kdkrkwhr/specforge
```

**Codex CLI** · En el chat de Codex, pasa al instalador la URL del directorio de la habilidad.

```text
$skill-installer install https://github.com/kdkrkwhr/specforge/tree/main/skills/specforge
```

**Skills CLI** · Necesitas Node.js y npx. Ejecuta el comando en una terminal desde la raíz del proyecto y elige los agentes cuando se te solicite.

```bash
npx skills add kdkrkwhr/specforge
```

Para añadir reglas de Cursor o instalar la habilidad directamente, usa los [instaladores incluidos](#instaladores-incluidos).
Si la lista de habilidades no se actualiza, inicia otra sesión en el repositorio de destino.

### Pide una especificación a tu agente

| Agente | Ejemplo para pegar en el chat |
| --- | --- |
| Complemento de Claude Code | `/specforge:specforge Redacta una especificación para añadir reembolsos. Verifícala en modo estricto antes de entregarla.` |
| Codex CLI | `$specforge Escribe una especificación para los reembolsos. Cita el código que calcula el saldo e incluye una prueba para un segundo intento de reembolso.` |
| Regla de proyecto de Cursor | `@specforge Redacta una especificación de reembolsos. Enumera los archivos que se pueden modificar y el comando para comprobar el resultado.` |

Para que el verificador reconozca los encabezados en español, conserva entre paréntesis las etiquetas `Objective`, `Scope`, `Assumptions`, `Target Files` y `Done Criteria`. Por ejemplo, usa `Criterios de aceptación (Done Criteria)`.

### De una petición a una especificación

En el ejemplo, el saldo se calcula sumando los movimientos de una cuenta. Tras leer el código, el agente propone registrar movimientos compensatorios para conservar la transferencia original.
Deja pendiente de confirmación si solo se admitirán reembolsos totales. [Lee la especificación de reembolsos en inglés](examples/sample_zero_doc_output.md).

![El agente genera refund.md con las fuentes, los supuestos, los archivos de destino y una prueba para detectar reembolsos duplicados.](docs/draft-en.gif)

### Rastrear los requisitos hasta la documentación

Al añadir un motivo de cancelación a los pedidos hay que respetar la compatibilidad de la API y las restricciones que se aplican tras el envío.
El agente cita `AGENTS.md` y la guía de arquitectura, y define pruebas para pedidos sin motivo de cancelación y pedidos ya enviados. [Lee la especificación de cancelaciones en inglés](examples/sample_wiki_output.md).

![El agente consulta las reglas de compatibilidad y el plazo de cancelación para definir un campo opcional y una prueba de HTTP 409.](docs/sources-en.gif)

## Objetivos de larga duración

El [objetivo de reembolsos](examples/sample_autonomous_goal.md) parte de tres pruebas existentes. Cada etapa añade un caso.
El archivo indica qué comprobar en cada etapa y cuándo debe detenerse el agente.

![El agente redacta GOAL.md con metas de cuatro, cinco y seis pruebas superadas y condiciones explícitas de parada.](docs/goal-en.gif)

### GPT-6.3 Astra Persistent Mode (`/goal`)

Usa la [plantilla de objetivos](skills/specforge/templates/autonomous_goal.md) para indicar las etapas, los controles de cada una, los archivos permitidos y las condiciones de parada.
En los clientes de Codex compatibles, `/goal` y `/persistent` activan el modo persistente de GPT-6.3 Astra. [Guía de OpenAI](https://learn.chatgpt.com/docs/long-running-work?surface=app)

Primero pide a `$specforge` que redacte `GOAL.md` y lo verifique en modo estricto. Revisa el archivo y envía esta instrucción desde el proyecto de destino.

```text
/goal Sigue GOAL.md. Ejecuta las comprobaciones de cada etapa y registra los resultados. Detente e informa en cuanto alcances el objetivo, encuentres un bloqueo, acumules dos intentos sin avances o transcurran 24 horas.
```

### Trabajo autónomo con Claude Code

Pide a `/specforge:specforge` que prepare el objetivo. En Claude Code, usa `/goal` para indicar la condición de finalización. El ejemplo fija un límite de 24 horas en las instrucciones. [Comandos de Claude Code](https://code.claude.com/docs/en/commands)

```text
/goal Sigue GOAL.md hasta que pasen las seis pruebas del libro contable y se cumplan los criterios de reembolso. Respeta los límites de tiempo y de archivos. Incluye la salida de la última ejecución de las pruebas.
```

## Reproducir la demostración

![El verificador detecta services.py en la línea 60. Al corregirlo a service.py, el resultado cambia de FAIL 88/100 a PASS 100/100.](docs/verify-refund.gif)

Ejecuta estos comandos en un directorio vacío. El repositorio incluye los proyectos de ejemplo que se necesitan para la demostración.

```bash
git clone https://github.com/kdkrkwhr/specforge.git
cd specforge
python skills/specforge/scripts/scan_context.py --target tests/fixtures/zero_doc_py
python -c "import shutil; shutil.copyfile('examples/sample_zero_doc_output.md', 'refund.md')"
python skills/specforge/scripts/verify_spec.py --spec refund.md --target tests/fixtures/zero_doc_py --strict
```

1. En la tabla **Target Files** de `refund.md`, cambia una sola aparición de `src/ledger/service.py` por `src/ledger/services.py`.
2. Vuelve a ejecutar el último comando. Verás `FAIL`, una puntuación de `88/100` y la ruta inexistente en la línea 60.
3. Quita la `s` sobrante y repite la verificación. De las 31 referencias, 27 corresponden a archivos existentes y 4 llevan la marca `[NEW]`. La puntuación vuelve a `100/100`.

La puntuación corresponde a la especificación escrita. Después de implementar los cambios, el agente debe ejecutar las pruebas e informar de los resultados.

## Cómo elegir una plantilla

La [habilidad](skills/specforge/SKILL.md) analiza las tecnologías del proyecto, la estructura de directorios, la documentación, las restricciones de edición y los comandos de verificación. Registra las discrepancias entre el código y la documentación para que puedas resolverlas antes de empezar.

| Fuentes disponibles | Cómo redactar la especificación |
| --- | --- |
| `ZERO_DOC` | Describe el comportamiento a partir del [código y las pruebas](skills/specforge/templates/zero_doc_spec.md). Enumera los supuestos y cómo comprobarlos. [Ejemplo en Python](examples/sample_zero_doc_output.md) |
| `REPO_DOCS` | Cita las rutas y los encabezados en la [plantilla basada en documentación](skills/specforge/templates/wiki_grounded_spec.md). [Ejemplo de cancelación en TypeScript](examples/sample_wiki_output.md) |
| `EXTERNAL_SSOT` | Cita la URL y la revisión de la wiki para cada requisito. Señala las discrepancias con el código actual. |
| Varias etapas | Usa la [plantilla de objetivos](skills/specforge/templates/autonomous_goal.md) con las mismas fuentes, un límite de tiempo o de intentos y una comprobación por etapa. |

## Trabajar con varios proyectos

Pide al agente que analice la raíz del repositorio e indique el directorio de trabajo de cada comprobación. Puedes probarlo desde la raíz de la copia local de Specforge.

```bash
python skills/specforge/scripts/scan_context.py --target tests/fixtures
```

| Directorio de trabajo | Comando de ejemplo | Qué comprueba |
| --- | --- | --- |
| `zero_doc_py` | `python -m unittest discover -s tests -v` | El cálculo de saldos y las transferencias |
| `repo_docs_node` | `npm test` | Los pedidos, con las dependencias de desarrollo del proyecto instaladas |

**Run from** indica el directorio de trabajo relativo a la carpeta analizada. En JSON aparece como `verification.commands[].cwd`.
Usa la misma base para las rutas de la especificación, incluidas referencias como `zero_doc_py/src/ledger/service.py:1`. Revisa los comandos sugeridos antes de ejecutarlos.

El analizador detecta hasta 32 carpetas de proyecto en los dos primeros niveles, dentro de los límites de `--max-depth` y del listado de directorios.
Reconoce archivos de proyecto de Python, Node, Go, Rust, Java, .NET y Unity. Para proyectos más anidados o con otras tecnologías, analiza directamente la carpeta correspondiente y consulta sus instrucciones de compilación y su configuración de CI.

### Doble salto en Unity

La [especificación](examples/sample_unity_output.md) permite dos saltos antes de volver a tocar el suelo.
La [implementación y la prueba en Play Mode](examples/unity) cubren el contacto con una pared y los saltos después de aterrizar. Para verificar la especificación desde la raíz del repositorio solo necesitas Python.

```bash
python skills/specforge/scripts/verify_spec.py --spec examples/sample_unity_output.md --target tests/fixtures/unity_project --strict
```

Para ejecutar la prueba opcional de física, asigna a `UNITY_EDITOR` la ruta completa del ejecutable de un editor de Unity con licencia activa y ejecuta `python examples/unity/run_checks.py`.
Se crea un proyecto temporal y se espera el mensaje `JumpChecks PASS 7/7`. Añade `--before` para reproducir el fallo que permite un tercer salto.
El proyecto de ejemplo indica la versión 2022.3.16f1. La prueba independiente en Play Mode se ejecutó con la 6000.3.30f1.

## Instaladores incluidos

Elige el ámbito de instalación desde la raíz de la copia local de Specforge. Sustituye la ruta de ejemplo por un directorio existente.

| Ámbito o acción | macOS / Linux | Windows PowerShell |
| --- | --- | --- |
| Usuario actual | `./install.sh` | `.\install.ps1` |
| Proyecto y regla de Cursor | `./install.sh --project ../my-app` | `.\install.ps1 -Project ..\my-app` |
| Vista previa de los cambios | Añade `--dry-run` | Añade `-DryRun` |
| Desinstalar en el mismo ámbito | Añade `--uninstall` | Añade `-Uninstall` |
| Mostrar la versión | `./install.sh --version` | `.\install.ps1 -Version` |

Los instaladores copian el [directorio de la habilidad](skills/specforge) en `.claude/skills/specforge`, `.agents/skills/specforge` y, por compatibilidad, `.codex/skills/specforge` bajo la raíz elegida.
La instalación en un proyecto también crea `.cursor/rules/specforge.mdc` con `alwaysApply: false`.
Si instalas la habilidad directamente en Claude Code con el script, usa `/specforge` para invocarla.

## Referencia de la CLI

El análisis incluye los identificadores y las fechas de los últimos commits. El campo `subject` del JSON contiene una cadena vacía.

Ejecuta los comandos desde la raíz del repositorio. Las dos herramientas admiten `--format markdown` (predeterminado), `--format json`, `--version` y `--help`.
Si en tu sistema Python 3.10 o posterior se ejecuta con `python3`, sustituye `python` por `python3`.

```bash
python skills/specforge/scripts/scan_context.py --target tests/fixtures/unity_project --max-depth 3 --format json
python skills/specforge/scripts/verify_spec.py --spec examples/sample_autonomous_goal.md --target tests/fixtures/zero_doc_py --strict
```

| Herramienta | Argumentos y códigos de salida |
| --- | --- |
| [scan_context.py](skills/specforge/scripts/scan_context.py) | Requiere `--target`. `--max-depth` controla la profundidad del árbol de 0 a 12, con 3 como valor predeterminado. Devuelve 0 si termina correctamente, incluso con advertencias, y 1 si el destino no es válido. |
| [verify_spec.py](skills/specforge/scripts/verify_spec.py) | Requiere `--spec` y `--target`. Devuelve 0 si pasa, 1 si falla la verificación y 2 si hay un error de uso. Con `--strict`, las advertencias también provocan un fallo. |

<details>
<summary>Qué comprueba el verificador</summary>

| Comprobación | Problema detectado |
| --- | --- |
| `path-existence` | La ruta no existe en el proyecto de destino y no lleva la marca `[NEW]`. |
| `protected-files` | Se pide editar directamente un recurso del motor o un archivo de bloqueo de dependencias. |
| `done-criteria` | Los criterios de aceptación faltan o no permiten comprobar el resultado. |
| `verification-commands` | Falta un comando reconocido, como `pytest`, `npm test` o `Unity -batchmode`. |
| `vagueness` | Expresiones como «TBD» o «as needed» dejan decisiones pendientes. |
| `placeholders` | Quedan marcadores de la plantilla sin completar. |
| `structure` | Falta una sección de objetivos, alcance, supuestos o archivos de destino. |

</details>

## Desarrollo

Ejecuta `python -m unittest discover -s tests -v` desde la raíz del repositorio.
La [integración continua](.github/workflows/test.yml) prueba Python 3.10 y 3.12 en Ubuntu, Windows y macOS, comprueba la instalación con Bash o PowerShell y valida los ejemplos en modo estricto.

[MIT](LICENSE) © 2026 kdkrkwhr
