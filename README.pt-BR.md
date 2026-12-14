# <img src=".claude-plugin/icon.png" width="36" height="36" alt=""> Specforge

[![Tests](https://github.com/kdkrkwhr/specforge/actions/workflows/test.yml/badge.svg)](https://github.com/kdkrkwhr/specforge/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/kdkrkwhr/specforge)](https://github.com/kdkrkwhr/specforge/releases/latest)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Instalar pelo Skills.sh](https://img.shields.io/badge/Skills.sh-Install-24292f)](https://www.skills.sh/kdkrkwhr/specforge/specforge)

[English](README.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [Español](README.es.md) · **Português (Brasil)**

**Transforme um pedido como “adicione reembolsos” em uma especificação de tarefa que seu agente de programação possa conferir com o conteúdo do repositório.**
O Specforge analisa o código e a documentação e orienta o agente na redação da especificação com um modelo em Markdown.
Antes da implementação, o verificador aponta caminhos inexistentes, instruções para editar arquivos protegidos e lacunas nos critérios de aceitação.

[Instalação](#início-rápido) · [Escrever uma especificação](#de-um-pedido-a-uma-especificação) · [Testar a verificação](#reproduzir-a-demonstração) · [Modo persistente do GPT-6.3 Astra e metas do Claude Code](#metas-para-tarefas-de-longa-duração) · [CLI](#referência-da-cli)

![O agente identifica a documentação e os recursos protegidos de um projeto Unity antes de verificar a especificação.](docs/specforge-demo-en.gif)

*Demonstração com um projeto Unity. Consulte a [versão mais recente](https://github.com/kdkrkwhr/specforge/releases/latest) para conferir a versão disponível.*

## Início rápido

Escolha um método de instalação. O analisador e o verificador usam apenas a biblioteca padrão do Python 3.10 ou superior.

**Claude Code** · Em uma sessão da versão 2.1.275 ou superior, use um único comando para adicionar o marketplace e instalar o plugin. [Guia de instalação](https://code.claude.com/docs/en/plugins/install#add-a-marketplace-and-install-in-one-command)

```text
/plugin install specforge --marketplace kdkrkwhr/specforge
```

**Codex CLI** · No chat do Codex, passe a URL do diretório da skill para o instalador.

```text
$skill-installer install https://github.com/kdkrkwhr/specforge/tree/main/skills/specforge
```

**Skills CLI** · Você precisa do Node.js e do npx. Abra o terminal na raiz do projeto, execute o comando e selecione os agentes quando solicitado.

```bash
npx skills add kdkrkwhr/specforge
```

Para adicionar regras do Cursor ou instalar a skill diretamente, use os [instaladores incluídos](#instaladores-incluídos).
Se a lista de skills não for atualizada, abra uma nova sessão no repositório de destino.

### Peça uma especificação ao agente

| Agente | Exemplo para colar no chat |
| --- | --- |
| Plugin do Claude Code | `/specforge:specforge Escreva uma especificação para implementar reembolsos. Verifique o documento no modo estrito antes de entregá-lo.` |
| Codex CLI | `$specforge Escreva uma especificação de reembolso. Cite o código que calcula o saldo e inclua um teste para uma segunda tentativa de reembolso.` |
| Regra de projeto do Cursor | `@specforge Escreva uma especificação de reembolso. Liste os arquivos que podem ser alterados e o comando que comprova o resultado.` |

Para que o verificador reconheça os títulos em português, mantenha os termos `Objective`, `Scope`, `Assumptions`, `Target Files` e `Done Criteria` entre parênteses nos títulos das respectivas seções. Por exemplo, use `Critérios de aceitação (Done Criteria)`.

### De um pedido a uma especificação

No exemplo, o saldo de cada conta é a soma dos lançamentos. Ao ler o código, o agente propõe fazer lançamentos de estorno para preservar o registro da transferência original.
A hipótese de aceitar apenas reembolsos integrais fica pendente de confirmação antes da implementação. [Leia a especificação de reembolso em inglês](examples/sample_zero_doc_output.md).

![O agente transforma o pedido de reembolso em refund.md com fontes, premissas, arquivos de destino e um teste de reembolso duplicado.](docs/draft-en.gif)

### Localize a origem dos requisitos na documentação

Ao incluir um motivo de cancelamento de pedido, é preciso manter a compatibilidade da API e respeitar a restrição de cancelamento após o envio.
O agente cita o `AGENTS.md` e o guia de arquitetura e define testes para pedidos sem motivo informado e pedidos já enviados.
[Leia a especificação de cancelamento em inglês](examples/sample_wiki_output.md).

![O agente consulta as regras de compatibilidade e o prazo de cancelamento para definir um campo opcional e um teste de HTTP 409.](docs/sources-en.gif)

## Metas para tarefas de longa duração

O [arquivo de metas para reembolsos](examples/sample_autonomous_goal.md) começa com três testes existentes. Cada etapa acrescenta um caso.
O arquivo descreve o que verificar a cada etapa e quando o agente deve parar.

![O agente escreve um GOAL.md com metas de quatro, cinco e seis testes aprovados e condições explícitas de parada.](docs/goal-en.gif)

### GPT-6.3 Astra Persistent Mode (`/goal`)

Use o [modelo de metas](skills/specforge/templates/autonomous_goal.md) para definir as etapas, as verificações de conclusão, os arquivos permitidos e as condições de parada.
Em clientes compatíveis do Codex, `/goal` e `/persistent` ativam o modo persistente com o GPT-6.3 Astra. [Guia da OpenAI](https://learn.chatgpt.com/docs/long-running-work?surface=app)

Primeiro, peça ao `$specforge` que escreva o `GOAL.md` e o verifique no modo estrito. Revise o arquivo e envie a instrução abaixo no projeto de destino.

```text
/goal Siga o GOAL.md. Execute as verificações de cada etapa e registre os resultados. Pare e apresente um relatório assim que atingir a meta, encontrar um impedimento, acumular duas tentativas sem progresso ou completar 24 horas de trabalho.
```

### Trabalho autônomo com o Claude Code

Peça ao `/specforge:specforge` que prepare o arquivo de metas. No Claude Code, use `/goal` para definir a condição de conclusão. O exemplo estabelece um limite de 24 horas nas instruções. [Comandos do Claude Code](https://code.claude.com/docs/en/commands)

```text
/goal Siga o GOAL.md até que os seis testes do livro contábil passem e os critérios de reembolso sejam atendidos. Respeite os limites de tempo e de arquivos. Apresente a saída da última execução dos testes.
```

## Reproduzir a demonstração

![O verificador identifica services.py na linha 60. A correção para service.py muda o resultado de FAIL 88/100 para PASS 100/100.](docs/verify-refund.gif)

Execute os comandos abaixo em um diretório vazio. O repositório já inclui os projetos de exemplo necessários para a demonstração.

```bash
git clone https://github.com/kdkrkwhr/specforge.git
cd specforge
python skills/specforge/scripts/scan_context.py --target tests/fixtures/zero_doc_py
python -c "import shutil; shutil.copyfile('examples/sample_zero_doc_output.md', 'refund.md')"
python skills/specforge/scripts/verify_spec.py --spec refund.md --target tests/fixtures/zero_doc_py --strict
```

1. Na tabela **Target Files** de `refund.md`, troque apenas uma ocorrência de `src/ledger/service.py` por `src/ledger/services.py`.
2. Execute o último comando novamente. O resultado será `FAIL`, com pontuação de `88/100` e um aviso de que o caminho da linha 60 não existe.
3. Remova o `s` extra e repita a verificação. Das 31 referências, 27 correspondem a arquivos existentes e 4 têm a marca `[NEW]`. A pontuação volta a `100/100`.

A pontuação se refere à especificação escrita. Depois de implementar a mudança, o agente ainda precisa executar os testes e informar os resultados.

## Como escolher um modelo

A [skill](skills/specforge/SKILL.md) identifica as tecnologias, a estrutura de diretórios, a documentação, as restrições de edição e os comandos de verificação. Ela registra as divergências entre código e documentação para que você possa resolvê-las antes da implementação.

| Fontes disponíveis | Como escrever a especificação |
| --- | --- |
| `ZERO_DOC` | Descreva o comportamento com base no [código e nos testes](skills/specforge/templates/zero_doc_spec.md). Liste as premissas e como verificá-las. [Exemplo em Python](examples/sample_zero_doc_output.md) |
| `REPO_DOCS` | Cite os caminhos dos arquivos e os títulos das seções no [modelo baseado em documentação](skills/specforge/templates/wiki_grounded_spec.md). [Exemplo de cancelamento em TypeScript](examples/sample_wiki_output.md) |
| `EXTERNAL_SSOT` | Identifique a URL e a revisão da wiki para cada requisito. Aponte as divergências em relação ao código atual. |
| Várias etapas | Use o [modelo de metas](skills/specforge/templates/autonomous_goal.md) com as mesmas fontes, um limite de tempo ou de tentativas e uma verificação por etapa. |

## Trabalhar com vários projetos

Peça ao agente que analise a raiz do repositório e indique o diretório de trabalho de cada verificação. Experimente com os projetos de exemplo a partir da raiz da cópia local do Specforge.

```bash
python skills/specforge/scripts/scan_context.py --target tests/fixtures
```

| Diretório de trabalho | Exemplo de comando | O que verifica |
| --- | --- | --- |
| `zero_doc_py` | `python -m unittest discover -s tests -v` | Cálculo do saldo e transferências |
| `repo_docs_node` | `npm test` | Testes de pedidos, com as dependências de desenvolvimento do projeto instaladas |

O campo **Run from** indica o diretório de trabalho relativo à pasta analisada. No JSON, o campo correspondente é `verification.commands[].cwd`.
Use a mesma base nos caminhos da especificação, inclusive em referências como `zero_doc_py/src/ledger/service.py:1`. Confira os comandos sugeridos antes de executá-los.

O analisador identifica até 32 pastas de projeto nos dois primeiros níveis de diretórios, respeitando `--max-depth` e o limite da listagem.
Ele reconhece arquivos de projeto de Python, Node, Go, Rust, Java, .NET e Unity. Para estruturas mais profundas ou outras tecnologias, analise diretamente a pasta relevante e consulte as instruções de compilação e a configuração de CI.

### Pulo duplo no Unity

A [especificação](examples/sample_unity_output.md) permite dois pulos antes de o jogador voltar ao chão.
A [implementação e o teste em Play Mode](examples/unity) também cobrem o contato com uma parede e uma nova sequência de pulos após a aterrissagem.
Para verificar a especificação na raiz do repositório, você só precisa do Python.

```bash
python skills/specforge/scripts/verify_spec.py --spec examples/sample_unity_output.md --target tests/fixtures/unity_project --strict
```

Para executar o teste opcional de física, defina `UNITY_EDITOR` com o caminho completo do executável do editor do Unity com licença ativa e execute `python examples/unity/run_checks.py`.
O programa cria um projeto temporário e espera a mensagem `JumpChecks PASS 7/7`. Adicione `--before` para reproduzir a falha que permite o terceiro pulo.
O projeto de exemplo registra a versão 2022.3.16f1. O teste separado em Play Mode foi executado na versão 6000.3.30f1.

## Instaladores incluídos

Escolha o escopo da instalação a partir da raiz da cópia local do Specforge. Substitua o caminho de exemplo por um diretório existente.

| Escopo ou ação | macOS / Linux | Windows PowerShell |
| --- | --- | --- |
| Usuário atual | `./install.sh` | `.\install.ps1` |
| Projeto e regra do Cursor | `./install.sh --project ../my-app` | `.\install.ps1 -Project ..\my-app` |
| Visualizar as alterações | Acrescente `--dry-run` | Acrescente `-DryRun` |
| Desinstalar no mesmo escopo | Acrescente `--uninstall` | Acrescente `-Uninstall` |
| Mostrar a versão | `./install.sh --version` | `.\install.ps1 -Version` |

Os instaladores copiam o [diretório da skill](skills/specforge) para `.claude/skills/specforge`, `.agents/skills/specforge` e, por compatibilidade com versões anteriores, `.codex/skills/specforge` na raiz selecionada.
A instalação no projeto também cria `.cursor/rules/specforge.mdc` com `alwaysApply: false`.
Ao instalar a skill diretamente no Claude Code pelo script, use `/specforge` para chamá-la.

## Referência da CLI

A análise inclui os IDs e as datas dos commits recentes. O campo `subject` do JSON contém uma string vazia.

Execute os comandos na raiz do repositório. As duas ferramentas aceitam `--format markdown` (padrão), `--format json`, `--version` e `--help`.
Se o seu sistema usa `python3` para executar o Python 3.10 ou superior, substitua `python` por `python3`.

```bash
python skills/specforge/scripts/scan_context.py --target tests/fixtures/unity_project --max-depth 3 --format json
python skills/specforge/scripts/verify_spec.py --spec examples/sample_autonomous_goal.md --target tests/fixtures/zero_doc_py --strict
```

| Ferramenta | Argumentos e códigos de saída |
| --- | --- |
| [scan_context.py](skills/specforge/scripts/scan_context.py) | Exige `--target`. A opção `--max-depth` define a profundidade da árvore de 0 a 12, com valor padrão 3. Retorna 0 em caso de sucesso, mesmo com avisos, e 1 se o destino for inválido. |
| [verify_spec.py](skills/specforge/scripts/verify_spec.py) | Exige `--spec` e `--target`. Retorna 0 se a verificação passar, 1 se falhar e 2 em caso de erro de uso. Com `--strict`, os avisos também causam falha. |

<details>
<summary>O que o verificador analisa</summary>

| Verificação | Problema identificado |
| --- | --- |
| `path-existence` | O caminho não existe no projeto de destino e não tem a marca `[NEW]`. |
| `protected-files` | As instruções pedem a edição direta de um recurso do motor ou de um arquivo de bloqueio de dependências. |
| `done-criteria` | Faltam critérios de aceitação ou os critérios são insuficientes para verificar o resultado. |
| `verification-commands` | Falta um comando reconhecido, como `pytest`, `npm test` ou `Unity -batchmode`. |
| `vagueness` | Termos como “TBD” ou “as needed” deixam decisões em aberto. |
| `placeholders` | Ainda há campos do modelo que não foram preenchidos. |
| `structure` | Falta uma seção de objetivo, escopo, premissas ou arquivos de destino. |

</details>

## Desenvolvimento

Execute `python -m unittest discover -s tests -v` na raiz do repositório.
A [integração contínua](.github/workflows/test.yml) testa o Python 3.10 e 3.12 no Ubuntu, Windows e macOS, confere a instalação com Bash ou PowerShell e verifica os exemplos no modo estrito.

[MIT](LICENSE) © 2026 kdkrkwhr
