# SPEC: open-multi-agent

**Repository**: https://github.com/JackChen-me/open-multi-agent
**Package**: `@jackchen_me/open-multi-agent` v0.1.0
**License**: MIT

---

## 1. Feature Context

| Section | Fill In |
|---|---|
| Feature | open-multi-agent — Multi-Agent Orchestration Framework |
| Description (Goal / Scope) | Production-grade Node.js/TypeScript фреймворк для оркестрации команд AI-агентов. Агенты с разными ролями, инструментами и LLM-провайдерами выполняют координированные рабочие процессы. Фреймворк автоматически управляет планированием задач, разрешением зависимостей, межагентной коммуникацией и общей памятью. |
| Client | Разработчики AI-приложений (Node.js/TypeScript), которым нужна мульти-агентная оркестрация |
| Problem | Создание систем из нескольких AI-агентов требует ручного управления: планирование задач, разрешение зависимостей, коммуникация между агентами, управление памятью, параллелизм — всё это сложно и ненадёжно реализовывать с нуля |
| Solution | Единый фреймворк, где один агент планирует, другой реализует, третий ревьюит — а фреймворк автоматически управляет очерёдностью задач, зависимостями и коммуникацией. Поддержка Claude и OpenAI в одной команде. Работает в одном Node.js-процессе без внешних зависимостей. |
| Metrics | Количество параллельных агентов (до 5), количество параллельных tool-вызовов (до 4), поддержка 2 LLM-провайдеров (Anthropic + OpenAI), 4 стратегии планирования, 5 встроенных инструментов |

---

## 2. User Stories and Use Cases

### User Story 1: Запуск команды агентов для выполнения высокоуровневой цели

| Field | Fill In |
|---|---|
| Role | Разработчик AI-приложений |
| User Story ID | US-1 |
| User Story | As a разработчик, I want to задать высокоуровневую цель команде агентов, so that фреймворк автоматически декомпозирует задачу, распределит между агентами и вернёт итоговый результат |
| UX / User Flow | 1) Создать агентов с ролями (архитектор, разработчик, ревьюер) → 2) Объединить в Team → 3) Вызвать `orchestrator.runTeam(team, goal)` → 4) Координатор декомпозирует цель → 5) Задачи распределяются по агентам → 6) Результат агрегируется и возвращается |

#### Use Case (BDD) 1: Успешное выполнение командной задачи

| Field | Fill In |
|---|---|
| Use Case ID | UC-1.1 |
| Given | Создана команда из 3 агентов (architect, developer, reviewer) с назначенными системными промптами и инструментами |
| When | Вызван `orchestrator.runTeam(team, "Build a REST API for user management")` |
| Then | Координатор декомпозирует цель в задачи, каждый агент выполняет свою часть, результат агрегируется в единый ответ |
| Input | Team (список агентов + конфигурация), строка с целью (goal) |
| Output | Строка с агрегированным результатом выполнения всех задач |
| State | Все задачи в TaskQueue переходят в статус `completed`, SharedMemory содержит результаты каждого агента |

**Functional Requirements**

| Req ID | Requirement |
|---|---|
| FR-1 | Система должна автоматически создавать координатор-агента, который декомпозирует цель в структурированные задачи (JSON) |
| FR-2 | TaskQueue должен разрешать зависимости и разблокировать задачи по мере завершения предшественников |
| FR-3 | Scheduler должен назначать задачи агентам согласно выбранной стратегии (round-robin, least-busy, capability-match, dependency-first) |

**Non-Functional Requirements**

| Req ID | Requirement |
|---|---|
| NFR-1 | Параллельное выполнение агентов с контролем конкурентности (maxConcurrency, по умолчанию 5) через Semaphore |
| NFR-2 | Работа в одном Node.js процессе без subprocess-ов, пригодность для serverless-развёртывания |
| NFR-3 | Каскадный отказ: при провале задачи все транзитивные зависимые задачи автоматически помечаются failed |

#### Use Case (BDD) 2: Ошибка при выполнении задачи агентом

| Field | Fill In |
|---|---|
| Use Case ID | UC-1.2 |
| Given | Команда из 3 агентов, одна из задач зависит от другой |
| When | Агент-исполнитель завершает задачу с ошибкой (например, LLM вернул невалидный ответ или tool execution failed) |
| Then | TaskQueue помечает задачу как `failed`, вызывает `cascadeFailure()` для всех зависимых задач, оркестратор возвращает частичный результат с информацией об ошибке |
| Input | Team, goal |
| Output | Частичный результат + описание ошибки |
| State | Некоторые задачи в статусе `failed`, остальные — `completed` |

**Functional Requirements**

| Req ID | Requirement |
|---|---|
| FR-4 | `cascadeFailure()` должен рекурсивно пометить все транзитивно-зависимые задачи как `failed` |
| FR-5 | Ошибки tool execution никогда не бросают исключения — возвращаются как `ToolResult` с `isError: true`, чтобы LLM мог попытаться исправить |

**Non-Functional Requirements**

| Req ID | Requirement |
|---|---|
| NFR-4 | Полная изоляция ошибок: сбой одного агента не должен крашить процесс или влиять на других агентов, работающих над независимыми задачами |
| NFR-5 | Все события жизненного цикла задач (`task:ready`, `task:complete`, `task:failed`) должны эмитироваться для мониторинга |

---

### User Story 2: Определение явного пайплайна задач с зависимостями

| Field | Fill In |
|---|---|
| Role | Разработчик AI-приложений |
| User Story ID | US-2 |
| User Story | As a разработчик, I want to явно определить пайплайн задач с зависимостями, so that я могу контролировать порядок выполнения (design → implement → test + review параллельно) |
| UX / User Flow | 1) Определить массив задач с полями `title`, `description`, `assignedTo`, `dependencies` → 2) Вызвать `orchestrator.runTasks(team, tasks)` → 3) Задачи выполняются в топологическом порядке → 4) Зависимости разрешаются по title → 5) Результат возвращается |

#### Use Case (BDD) 1: Пайплайн с параллельными ветками

| Field | Fill In |
|---|---|
| Use Case ID | UC-2.1 |
| Given | 4 задачи: Design (без зависимостей), Implement (зависит от Design), Test и Review (обе зависят от Implement) |
| When | Вызван `orchestrator.runTasks(team, tasks)` |
| Then | Design выполняется первым, затем Implement, затем Test и Review запускаются параллельно |
| Input | Team, массив задач с dependencies (ссылки по title) |
| Output | Массив результатов выполнения всех задач |
| State | Все задачи `completed`, зависимости разрешены корректно |

**Functional Requirements**

| Req ID | Requirement |
|---|---|
| FR-6 | Зависимости между задачами должны разрешаться по `title`, конвертироваться в внутренние task ID |
| FR-7 | `getTaskDependencyOrder()` должен выполнять топологическую сортировку через алгоритм Кана |
| FR-8 | `validateTaskDependencies()` должен обнаруживать циклические зависимости через DFS-раскраску |

**Non-Functional Requirements**

| Req ID | Requirement |
|---|---|
| NFR-6 | Параллельные ветки пайплайна должны выполняться одновременно (не последовательно) |
| NFR-7 | TaskQueue должен быть event-driven: разблокировка зависимых задач происходит по событию, а не по polling |

#### Use Case (BDD) 2: Пайплайн с циклической зависимостью

| Field | Fill In |
|---|---|
| Use Case ID | UC-2.2 |
| Given | Задачи A → B → C → A (циклическая зависимость) |
| When | Вызван `orchestrator.runTasks(team, tasks)` |
| Then | `validateTaskDependencies()` обнаруживает цикл и выбрасывает ошибку до начала выполнения |
| Input | Team, массив задач с циклическими dependencies |
| Output | Ошибка валидации с описанием цикла |
| State | Ни одна задача не начата |

**Functional Requirements**

| Req ID | Requirement |
|---|---|
| FR-9 | Валидация зависимостей должна выполняться до добавления задач в очередь |
| FR-10 | Сообщение об ошибке должно указывать на конкретный цикл |

**Non-Functional Requirements**

| Req ID | Requirement |
|---|---|
| NFR-8 | Валидация должна выполняться за O(V+E) — линейное время от количества задач и зависимостей |
| NFR-9 | Fail-fast: никакие ресурсы (LLM-вызовы, агенты) не должны быть задействованы до прохождения валидации |

---

### User Story 3: Использование разных LLM-провайдеров в одной команде

| Field | Fill In |
|---|---|
| Role | Разработчик AI-приложений |
| User Story ID | US-3 |
| User Story | As a разработчик, I want to использовать Claude и GPT агентов в одной команде, so that я могу выбирать оптимальную модель для каждой роли (например, Claude для анализа, GPT для генерации кода) |
| UX / User Flow | 1) Создать агентов с разными `provider` и `model` → 2) Добавить в одну команду → 3) Запустить задачу → 4) Каждый агент общается со своим LLM-провайдером |

#### Use Case (BDD) 1: Мульти-модельная команда с кастомными инструментами

| Field | Fill In |
|---|---|
| Use Case ID | UC-3.1 |
| Given | Команда из 2 агентов: Claude (provider: anthropic, model: claude-sonnet-4-20250514) и GPT (provider: openai, model: gpt-4o), каждому назначены кастомные инструменты через `defineTool()` |
| When | Вызван `orchestrator.runTeam(team, goal)` |
| Then | Каждый агент использует свой LLM-адаптер, инструменты выполняются корректно, результаты агрегируются |
| Input | Team с агентами разных провайдеров, goal |
| Output | Агрегированный результат |
| State | SharedMemory содержит результаты от обоих агентов в их namespace-ах |

**Functional Requirements**

| Req ID | Requirement |
|---|---|
| FR-11 | LLM-адаптеры должны загружаться лениво (lazy import) — SDK загружается только для используемого провайдера |
| FR-12 | `defineTool()` должен принимать Zod-схему и конвертировать её в JSON Schema через `zodToJsonSchema()` для передачи в LLM API |

**Non-Functional Requirements**

| Req ID | Requirement |
|---|---|
| NFR-10 | Отсутствие зависимости от неиспользуемого SDK: если используется только Anthropic, OpenAI SDK не должен загружаться (и наоборот) |
| NFR-11 | Оба адаптера должны поддерживать `chat()` (синхронный) и `stream()` (async generator) методы с единым интерфейсом |

---

## 3. Architecture / Solution

### 3.1 Client Side

| Area | Fill In |
|---|---|
| Client Type | Node.js/TypeScript library (npm-пакет `@jackchen_me/open-multi-agent`). Используется как программный SDK — импортируется в код приложения. Может быть интегрирован в любой клиент: CLI, Web API, Telegram bot, Slack bot и т.д. |
| User Entry Points | 1) `new OpenMultiAgent(config)` — создание оркестратора. 2) `orchestrator.runTeam(team, goal)` — запуск команды с целью. 3) `orchestrator.runTasks(team, tasks)` — запуск явного пайплайна задач. 4) `agent.run(prompt)` / `agent.stream(prompt)` — одиночный агент. |
| Main Screens / Commands | Нет UI. API-методы: `runTeam()`, `runTasks()`, `agent.run()`, `agent.stream()`, `team.addAgent()`, `team.broadcast()`, `defineTool()` |
| Input / Output Format | **Input**: строки (goal/prompt), конфигурационные объекты (TypeScript interfaces). **Output**: строки (результат агента), события прогресса через callback `onProgress` |

### 3.2 Backend Services

| Area | Fill In |
|---|---|
| Service Name | open-multi-agent (single-process library) |
| Responsibility | Оркестрация мульти-агентных рабочих процессов: декомпозиция целей, планирование задач, управление агентами, межагентная коммуникация, tool execution |
| Business Logic | **Coordinator Pattern**: координатор-агент декомпозирует цель → TaskQueue управляет зависимостями → Scheduler назначает задачи → AgentRunner выполняет agentic loop (LLM → tools → repeat) → результаты агрегируются |
| API / Contract | TypeScript API (не HTTP). Ключевые классы: `OpenMultiAgent`, `Team`, `Agent`, `TaskQueue`, `MessageBus`, `SharedMemory`, `ToolRegistry` |
| Request Schema | `RunTeamInput: { team: Team, goal: string }`, `RunTasksInput: { team: Team, tasks: TaskConfig[] }`, `AgentRunInput: { prompt: string }` |
| Response Schema | `RunTeamOutput: string` (агрегированный результат), `AgentRunOutput: string` (ответ агента), `StreamOutput: AsyncGenerator<ContentBlock>` |
| Error Handling | **Tool errors**: никогда не бросают исключения, возвращают `ToolResult { isError: true, content }` для самокоррекции LLM. **Task errors**: `cascadeFailure()` помечает зависимые задачи. **LLM errors**: пробрасываются через adapter. |

### 3.3 Data Architecture and Flows

| Area | Fill In |
|---|---|
| Main Entities (ER) | **Agent** (name, model, provider, systemPrompt, tools, maxTurns), **Task** (id, title, description, status, assignedTo, dependencies, result), **Team** (name, agents, messagebus, taskqueue, sharedmemory), **Message** (from, to, content, timestamp, read), **ToolResult** (toolUseId, content, isError), **ContentBlock** (type: text/tool_use/tool_result) |
| Relationships (ER) | Team 1→N Agent, Team 1→1 MessageBus, Team 1→1 TaskQueue, Team 1→1 SharedMemory, Task N→N Task (dependencies), Agent 1→N Tool (whitelist), Message N→1 Agent (from), Message N→1 Agent (to) |
| Data Flow (DFD) | `Goal → Coordinator Agent → [Decomposed Tasks] → TaskQueue → Scheduler → AgentPool → Agent → AgentRunner → LLM Adapter → LLM API → Response → ToolExecutor (if tool_use) → Tool → ToolResult → AgentRunner (loop) → TaskResult → TaskQueue (unblock dependents) → SharedMemory → Final Aggregation` |
| Input Sources | 1) Пользовательский код (goal string, task configs). 2) LLM API responses (Anthropic/OpenAI). 3) Tool execution results (bash, file ops, grep). 4) SharedMemory (inter-agent state). |

### 3.4 Infrastructure

| Area | Fill In |
|---|---|
| Required Hardware / Resources | Node.js >= 18.0.0, npm/yarn/pnpm |
| Runtime Dependencies | `@anthropic-ai/sdk` ^0.52.0 (опционально, для Claude), `openai` ^4.73.0 (опционально, для GPT), `zod` ^3.23.0 (валидация схем) |
| Dev Dependencies | `typescript` ^5.6.0, `vitest` ^2.1.0 |
| Environment Variables | `ANTHROPIC_API_KEY` — для Claude моделей, `OPENAI_API_KEY` — для GPT моделей |
| Deployment | Одно-процессный Node.js. Подходит для: AWS Lambda, Docker-контейнеры, bare-metal. Нет внешних сервисов (БД, очереди, Redis). |
| Build | `tsc` (TypeScript compiler), ESM-модули |
| Concurrency Controls | `Semaphore` (hand-rolled): AgentPool max 5 параллельных агентов, ToolExecutor max 4 параллельных tool-вызова |

---

## Ключевые компоненты системы

```
Orchestrator (точка входа верхнего уровня)
  │
  ├── Team (именованная группа агентов + messaging + task queue + shared memory)
  │     ├── AgentPool (реестр агентов с контролем конкурентности)
  │     │     └── Agent (stateful обёртка с историей разговора)
  │     │           └── AgentRunner (core agentic loop: LLM → tool → repeat)
  │     ├── MessageBus (pub/sub коммуникация между агентами)
  │     ├── TaskQueue (очередь задач с разрешением зависимостей)
  │     └── SharedMemory (key-value хранилище с namespace-ами)
  │
  ├── Scheduler (4 стратегии назначения задач агентам)
  ├── ToolRegistry + ToolExecutor (управление и параллельное выполнение инструментов)
  └── LLM Adapters (Anthropic, OpenAI — lazy-loaded)
```

### Файловая карта

| Файл | Назначение |
|---|---|
| `src/index.ts` | Публичный API — реэкспортирует всё |
| `src/types.ts` | Все TypeScript интерфейсы и типы |
| `src/orchestrator/orchestrator.ts` | Класс `OpenMultiAgent` — coordinator pattern, выполнение team/task |
| `src/orchestrator/scheduler.ts` | 4 стратегии планирования |
| `src/agent/agent.ts` | Класс `Agent` — stateful обёртка с историей |
| `src/agent/runner.ts` | `AgentRunner` — core agentic loop |
| `src/agent/pool.ts` | `AgentPool` — параллельное управление агентами |
| `src/team/team.ts` | `Team` — хаб координации |
| `src/team/messaging.ts` | `MessageBus` — inter-agent messaging |
| `src/task/task.ts` | Утилиты задач (фабрика, топологическая сортировка, валидация) |
| `src/task/queue.ts` | `TaskQueue` — event-driven очередь с зависимостями |
| `src/llm/adapter.ts` | Фабрика адаптеров с lazy loading |
| `src/llm/anthropic.ts` | Адаптер Anthropic/Claude |
| `src/llm/openai.ts` | Адаптер OpenAI/GPT |
| `src/memory/store.ts` | `InMemoryStore` — key-value хранилище |
| `src/memory/shared.ts` | `SharedMemory` — namespace-обёртка |
| `src/tool/framework.ts` | `defineTool()`, `ToolRegistry`, `zodToJsonSchema()` |
| `src/tool/executor.ts` | `ToolExecutor` — параллельное выполнение с валидацией |
| `src/tool/built-in/bash.ts` | Shell-команды (30s timeout) |
| `src/tool/built-in/file-read.ts` | Чтение файлов |
| `src/tool/built-in/file-write.ts` | Запись файлов |
| `src/tool/built-in/file-edit.ts` | Точечное редактирование файлов |
| `src/tool/built-in/grep.ts` | Поиск по тексту |
| `src/utils/semaphore.ts` | Counting semaphore для контроля конкурентности |

### Стратегии планирования (Scheduler)

| Стратегия | Алгоритм |
|---|---|
| **round-robin** | Циклический перебор агентов |
| **least-busy** | Назначение агенту с наименьшим числом активных задач |
| **capability-match** | Скоринг по совпадению ключевых слов задачи и systemPrompt/name агента |
| **dependency-first** (default) | Приоритет задачам на критическом пути (наибольшее число заблокированных зависимых через BFS), затем round-robin внутри уровней |

### Встроенные инструменты (5 шт.)

| Инструмент | Назначение |
|---|---|
| `bash` | Выполнение shell-команд (30s timeout, поддержка abort) |
| `file_read` | Чтение файлов с номерами строк, offset/limit |
| `file_write` | Запись файлов на диск |
| `file_edit` | Точечная замена строк с проверкой уникальности |
| `grep` | Поиск текста по файлам |

---

## 4. Work Plan

### Mapping: Use Case → Tasks

| Use Case | Task ID | Task | Dependencies | DoD | Subtasks |
|---|---|---|---|---|---|
| UC-1.1 | T-1 | Реализация Coordinator Pattern (декомпозиция цели в задачи) | — | Координатор создаёт задачи из цели, задачи попадают в TaskQueue | ST-1, ST-2, ST-3 |
| UC-1.2 | T-2 | Реализация каскадного отказа и обработки ошибок | T-1 | При сбое задачи все зависимые помечаются `failed`, ошибки tool execution не крашат процесс | ST-4, ST-5 |
| UC-2.1 | T-3 | Реализация явного пайплайна задач с зависимостями | T-1 | Задачи выполняются в топологическом порядке, параллельные ветки — одновременно | ST-6, ST-7, ST-8 |
| UC-2.2 | T-4 | Валидация зависимостей (обнаружение циклов) | T-3 | Циклические зависимости обнаруживаются до начала выполнения | ST-9, ST-10 |
| UC-3.1 | T-5 | Поддержка мульти-провайдерных команд | T-1 | Claude и GPT агенты работают в одной команде | ST-11, ST-12 |

---

## 5. Detailed Task Breakdown

### Task 1

| Field | Fill In |
|---|---|
| Task ID | T-1 |
| Related Use Case | UC-1.1 |
| Task Description | Реализация Coordinator Pattern: оркестратор создаёт временного координатор-агента, который декомпозирует высокоуровневую цель в структурированные задачи, добавляет их в TaskQueue, Scheduler назначает агентам, результаты агрегируются |
| Dependencies | — |
| DoD | `runTeam(team, goal)` принимает цель, возвращает агрегированный результат; все задачи в TaskQueue переходят в `completed` |

**Subtasks**

| Subtask ID | Description | Dependencies | Acceptance Criteria |
|---|---|---|---|
| ST-1 | Реализация `OpenMultiAgent.runTeam()` — создание координатор-агента, формирование промпта для декомпозиции, парсинг JSON-ответа в задачи | — | Координатор возвращает валидный JSON со списком задач |
| ST-2 | Реализация `Scheduler` — 4 стратегии назначения задач (round-robin, least-busy, capability-match, dependency-first) | ST-1 | Каждая стратегия корректно распределяет задачи по агентам |
| ST-3 | Реализация `AgentPool.runParallel()` — параллельное выполнение агентов с контролем конкурентности через Semaphore | ST-1 | До 5 агентов работают параллельно, Semaphore корректно блокирует при превышении лимита |

### Task 2

| Field | Fill In |
|---|---|
| Task ID | T-2 |
| Related Use Case | UC-1.2 |
| Task Description | Реализация каскадного отказа: при сбое задачи `cascadeFailure()` рекурсивно помечает зависимые задачи; ошибки tool execution оборачиваются в `ToolResult { isError: true }` |
| Dependencies | T-1 |
| DoD | Сбой одной задачи корректно каскадируется; tool errors не бросают исключения |

**Subtasks**

| Subtask ID | Description | Dependencies | Acceptance Criteria |
|---|---|---|---|
| ST-4 | Реализация `TaskQueue.cascadeFailure()` — рекурсивная пометка зависимых задач как `failed` | — | При сбое задачи A все транзитивно зависимые задачи (B→C→D) помечены `failed` |
| ST-5 | Реализация error isolation в `ToolExecutor` — перехват всех ошибок (unknown tool, validation, execution) и возврат как `ToolResult` | — | Никакие tool errors не бросают исключений, LLM получает описание ошибки и может попытаться исправить |

### Task 3

| Field | Fill In |
|---|---|
| Task ID | T-3 |
| Related Use Case | UC-2.1 |
| Task Description | Реализация явного пайплайна: `runTasks()` принимает массив задач с dependencies, разрешает по title, выполняет в топологическом порядке |
| Dependencies | T-1 |
| DoD | Пайплайн design→implement→(test+review) выполняется корректно, параллельные ветки запускаются одновременно |

**Subtasks**

| Subtask ID | Description | Dependencies | Acceptance Criteria |
|---|---|---|---|
| ST-6 | Реализация `OpenMultiAgent.runTasks()` — парсинг задач, разрешение зависимостей по title в task ID | — | Dependencies по title корректно конвертируются в ID |
| ST-7 | Реализация `getTaskDependencyOrder()` — топологическая сортировка через алгоритм Кана | ST-6 | Задачи возвращаются в корректном топологическом порядке |
| ST-8 | Реализация event-driven разблокировки в `TaskQueue` — `unblockDependents()` при завершении задачи | ST-6 | Зависимые задачи автоматически переходят из `blocked` в `pending` при завершении предшественника |

### Task 4

| Field | Fill In |
|---|---|
| Task ID | T-4 |
| Related Use Case | UC-2.2 |
| Task Description | Валидация зависимостей задач: обнаружение циклов через DFS-раскраску до начала выполнения |
| Dependencies | T-3 |
| DoD | Циклические зависимости обнаруживаются, выбрасывается ошибка с описанием цикла |

**Subtasks**

| Subtask ID | Description | Dependencies | Acceptance Criteria |
|---|---|---|---|
| ST-9 | Реализация `validateTaskDependencies()` — DFS-раскраска (white/gray/black) для обнаружения back-edges | — | Цикл A→B→C→A обнаруживается, ошибка содержит информацию о цикле |
| ST-10 | Интеграция валидации в `runTasks()` — вызов до добавления задач в очередь (fail-fast) | ST-9 | При невалидных зависимостях никакие LLM-вызовы не выполняются |

### Task 5

| Field | Fill In |
|---|---|
| Task ID | T-5 |
| Related Use Case | UC-3.1 |
| Task Description | Поддержка мульти-провайдерных команд: lazy-loaded LLM адаптеры, `defineTool()` с Zod→JSON Schema конвертацией |
| Dependencies | T-1 |
| DoD | Claude и GPT агенты корректно работают в одной команде, инструменты с Zod-схемами передаются в оба API |

**Subtasks**

| Subtask ID | Description | Dependencies | Acceptance Criteria |
|---|---|---|---|
| ST-11 | Реализация `AnthropicAdapter` и `OpenAIAdapter` с lazy import — единый интерфейс `chat()` и `stream()` | — | Каждый адаптер загружает SDK только при первом использовании, оба поддерживают streaming |
| ST-12 | Реализация `zodToJsonSchema()` — конвертация Zod-схем (primitives, literals, enums, arrays, objects, optionals, unions, intersections, defaults) в JSON Schema для LLM API | — | Все поддерживаемые Zod-типы корректно конвертируются, `defineTool()` принимает Zod-схему и регистрирует tool |
