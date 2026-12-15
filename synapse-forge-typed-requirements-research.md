# Typed Requirement Blocks для Scoped Specification в Synapse Forge

> Temporary research file — not authoritative framework instructions.

Дата проверки: 5 декабря 2026 года. Статус: исследование для обсуждения, не утверждённая архитектура.

Основание: задание из `deep-research-report.md`, актуальные локальные документы `C:/Users/motio/Documents/ai_pdlc`, первичные внешние источники. Репозиторий не изменялся; зависимости и движки не устанавливались. Возможности внешних инструментов проверены по спецификациям, исходникам, тестам и документации, а не собственным запуском всех реализаций. Рекомендации и правила ниже — инженерные предложения; ожидаемый выигрыш для агентов — гипотеза до сравнительного эксперимента. «Не удалось подтвердить» означает предел исследования, а не доказанное отсутствие возможности.

## 1. Executive Summary

Рекомендуется один контракт Scoped Specification с небольшим набором представлений и расширениями по необходимости. Каноническим владельцем является определение в документе, а не язык или файловое расширение. Нативная модель может быть частью этого определения либо принадлежать другому документу, на который спецификация ссылается.

- **Minimal Core:** структурированное отдельное требование и измеримое ограничение; общий механизм ссылок на канонические элементы и нативные артефакты. Первое допускает нечисловые проверяемые критерии. EARS — способ формулировки, ссылка — способ хранения/связывания; это не равноправные семантические типы.
- **Расчёты:** существующий язык выражений предпочтительнее собственного DSL. FEEL — первый кандидат для бизнес-расчётов; включение в обязательную поставку нужно подтвердить пилотом. Валюта, точность, округление, единицы и исходные данные требуют явного контракта.
- **Extended Set:** DMN для решений; CEL для типизированных предикатов; существующие policy languages; ссылки на модели состояний; OpenSLO для SLO; FRET/TLA+ для критичных временных свойств; OSCAL для формализованных compliance-процессов.
- **Не рекомендуется:** собственный универсальный rule engine; обязательный DMN для каждого условия; перевод всех таблиц в EARS; Mermaid/PlantUML/DOT как единственная нормативная модель поведения; обязательная формализация всей brownfield-документации до начала любой работы.
- **Детерминированность:** схема проверяет структуру, движок — определённую семантику языка. Полнота бизнес-смысла, соответствие источнику и классификация произвольного текста не становятся детерминированными от наличия YAML.
- **Конкурентное преимущество:** шаблоны легко воспроизводимы через настройки OpenSpec/Spec Kit. Возможное преимущество — проверенные конвертеры, нативные валидаторы, правила ownership, источник → требование → тест → изменение и удобные проверки в закрытом контуре. Эффективность пока не доказана.
- **Покрытие 80–90% проектов:** не удалось подтвердить. Без определённой выборки проектов этот процент нельзя обоснованно обещать.

### Проверка актуального репозитория

Изучены Documentation Ideas, Template Rules, Working File Layout, workflow, DESCRIPTION, README и текущий контракт Use Case. Проинвентаризированы файлы вне `.git`; просмотрены схемы, проверки и состояние каталогов реализации.

| Наблюдение | Следствие для исследования |
| --- | --- |
| [Documentation Ideas](C:/Users/motio/Documents/ai_pdlc/documentation_ideas.md:54) уже предусматривает условия, параметры, формулы, таблицы решений | Требуется конкретизация контрактов и проверок, а не новый принцип |
| Единственный предметный пакет в `templates/` — `use-case`, версия 0.3.0; есть отдельный старый `meta-example` | Пакета Scoped Specification, его схемы и checks пока нет |
| `tooling/` содержит `.gitkeep`; операции Use Case объявлены в checks, общего исполнителя нет | Нельзя описывать L0–L3 pipeline как уже работающий продукт |
| Domain Model владеет состояниями/переходами/структурными инвариантами; Data Schema, Interface Contract, Navigation и UI имеют собственные обязанности | Scoped Specification не должна поглощать эти определения |
| Утверждённые определения хранятся в репозитории проекта; `projection/` — восстанавливаемое представление, `workspace/` — долговечные предложения и evidence | Изменение проекции само по себе не утверждает новое требование и не должно теряться при rebuild |
| [Template Rules](C:/Users/motio/Documents/ai_pdlc/templates/TEMPLATE-RULES.md:24) требует JSON Schema; Ideas разрешает нативные контракты | Нужно согласовать оболочку JSON Schema и дополнительные нативные валидаторы, не подменять XSD JSON Schema |
| DESCRIPTION помещает AC в spec и говорит об executable failing tests; Template Rules помещает AC в User Story, Ideas допускает test/analysis/inspection/demonstration | До реализации уточнить терминологию: AC остаются в Story, спецификация хранит нормативные требования и способы проверки; не все NFR проверяются Gherkin |
| Общая семья Scoped Specification упоминает structures/interfaces, хотя специализированные owners уже определены | Это не разрешение на дублирование: выбирать специализированного владельца раньше представления |

Свежих отдельных ADR, новых пакетов спецификаций или работающих нативных adapters в рассмотренном дереве не найдено. `meta-example` не использовался как нормативный контракт.

## 2. Design Principles

1. **Owner first.** Сначала определить, кто владеет смыслом, затем выбрать сериализацию. Формат не меняет ответственность документа.
2. **Одно определение.** Один ID и одно нормативное содержание; остальные представления того же содержания — ссылки или воспроизводимые views. Дополняющие ракурсы и пояснения допустимы.
3. **Сохранение существующего контракта.** Поддерживаемый утверждённый нативный формат сохранять, если он выражает нужный смысл. Не переписывать legacy-модель только ради унификации расширений.
4. **Native format when suitable.** Использовать нативную модель, когда её семантика соответствует задаче и есть подходящая реализация. Открытость формата сама по себе не оправдывает сложность.
5. **Проверки имеют границы.** Успешный parse, schema, execution, model checking и одобрение бизнеса — разные результаты.
6. **Git-native.** Стабильные ID, детерминированная сериализация, закреплённые версии, локально доступные зависимости. XML пригоден для Git, но требует аккуратных diff/merge и сохранения ID.
7. **Читаемость.** Людям — таблица/формула/диаграмма из канонических данных; агентам — компактные элементы и точные зависимости, а не весь набор форматов сразу.
8. **Progressive complexity.** Отсутствие необходимости не создаёт пустой блок. Риск увеличивает глубину проверки, а не автоматически число используемых языков.
9. **Brownfield fidelity.** Наблюдаемое поведение отделять от утверждённого и предлагаемого. Ошибку в коде нельзя автоматически превратить в требование.
10. **Детерминированная среда.** Для исполняемых блоков фиксировать входы, версии языка/движка, расширения и ресурсы; не разрешать произвольные сетевые вызовы и исполняемые вставки из исходных документов.

## 3. Requirement Representation Landscape

Это карта кандидатов, а не перечень обязательных зависимостей.

| Семантика | Исследованные механизмы | Предварительная позиция |
| --- | --- | --- |
| Отдельное обязательство | EARS; структурированное controlled-language требование | Core, EARS опционален |
| Комбинации условий, truth/lookup tables, приоритеты | DMN; собственные YAML/JSON таблицы; rule engines | DMN по необходимости; свой engine не вводить |
| Формулы, derived values, scoring, aggregation | FEEL; CEL; JSON Logic; MathML; OpenMath; LaTeX | FEEL — кандидат; остальные по предметной потребности |
| Инварианты и ограничения | JSON Schema; CEL; OCL; SHACL | Сначала существующий Data/Domain owner |
| Доступ и политики | OPA/Rego; Cedar; Casbin; XACML | Extended, преимущественно native references |
| Жизненные циклы | SCXML; UML/XMI; XState; transition tables | Domain/Navigation owner; не общий новый блок по умолчанию |
| Временные свойства | FRET/FRETish; TLA+; календарные правила RFC 5545 | Extended; простые пределы — измеримое ограничение |
| Процессы и последовательности | BPMN; UML activities/interactions | Существующий сценарный/процессный owner либо решение Human Gate |
| Характеристики качества | SEI quality scenarios; metric/threshold/context; OpenSLO | Измеримые ограничения в Core; OpenSLO при SLO |
| Телеметрия | OpenMetrics/PromQL | Определение/измерение метрики, не замена NFR |
| Compliance | OSCAL; ссылки на версии нормативных требований | Extended, не доказательство юридического соответствия |
| Визуализация | Mermaid; PlantUML; Graphviz DOT | Derived view |

Truth table, lookup table, параметризованное правило, scoring и priority rule не требуют самостоятельного типа документа. Это разные применения таблицы, выражения либо policy-модели. Event-condition-action также не является отдельным универсальным стандартом: важно, описывает ли он наблюдаемую реакцию, доменный переход или исполняемый workflow.

## 4. Detailed Candidate Analysis

Карточки разделяют семантический контракт и реализацию. Конкретные лицензии и проверенные версии реализаций сведены в разделе 12, правила L0–L4 — в разделе 8. Для каждого кандидата эти разделы являются частью карточки. Стоимость указана сравнительно: низкая — обычная схема/парсер; средняя — отдельный язык и adapter; высокая — модель, solver либо runtime. Это оценка, не измеренные трудозатраты.

### 4.1. EARS и текстовые шаблоны

- **Назначение:** отдельное обязательство с явными условиями и реакцией. Пять основных паттернов: безусловный; событие `When`; состояние `While`; опциональная возможность `Where`; нежелательное событие `If…Then`. Комбинации допустимы. Это промышленная практика, не ISO/OMG-стандарт. [Автор EARS](https://alistairmavin.com/ears/).
- **Хранение/owner:** текст либо выделенные части формулировки в YAML/JSON записи Scoped Specification; для actor–system interaction owner остаётся Use Case. Для числовой функции, таблицы комбинаций и полного жизненного цикла разворачивание в фразы обычно не нужно. Авторы описывают рост текста при таком разворачивании. [BIG EARS](https://doi.org/10.1109/RE.2010.39).
- **Проверки:** наличие обязательных частей и допустимого паттерна можно проверять без NLP, если части уже структурированы. Смысл условий, эквивалентность фраз и полнота — L4. Общепринятый нормативный parser/grammar/schema с полной семантикой EARS не удалось подтвердить. Собственный regex не следует выдавать за такой стандарт.
- **Практичность:** низкая стоимость; полезен Greenfield и восстановленным текстовым требованиям mobile/web/backend. Непригоден как единственная формализация сложных расчётов. RTEMS демонстрирует генерацию EARS из структурированных pre/postconditions и transition maps. [RTEMS](https://docs.rtems.org/docs/main/eng/req/howto.html#action-requirements).
- **Лицензии/доступность:** авторское описание доступно для чтения; универсальную открытую лицензию на его копирование/адаптацию не удалось подтвердить. Использование паттернов и распространение текста публикации — разные вопросы. Не копировать пособие в пакет. EARS не требует сервиса или runtime; централизованного mature OSS semantic validator не найдено.

### 4.2. Простые YAML/JSON condition-action, truth и lookup tables

- **Назначение:** конечные перечислимые соответствия входов и результатов. Таблица компактнее повторяющихся фраз; owner — Scoped Specification либо существующий канонический справочник данных.
- **Контракт:** YAML/JSON — только сериализация. Match, приоритет, wildcard, missing/null, отсутствие совпадения, тип сравнения, множественный результат и порядок строк необходимо определить самим. JSON Schema этого не устанавливает.
- **Проверки:** при конечных явно заданных доменах и завершающемся evaluator возможны перебор, поиск дубликатов, конфликтов и отсутствующих комбинаций, если хватает вычислительных ресурсов. Для неограниченных доменов или выражений вне поддерживаемого анализатором профиля полноту обещать нельзя. Бизнес-полнота и правильный default остаются L4.
- **Применимость:** Greenfield/Brownfield любых доменов; стоимость низкая только у действительно ограниченного lookup. Расширение до собственного rule engine — высокий риск. Стандарта и готового validator именно предлагаемой таблицы Synapse нет; новый контракт потребует собственной схемы и checks. Предпочтение между этим вариантом и ограниченным DMN должно решаться пилотом, не предположением, что YAML автоматически проще.

### 4.3. DMN

- **Назначение:** комбинации условий → решения, зависимости решений, приоритеты, несколько результатов и агрегации. DMN не является workflow действий. Owner бизнес-решения может быть Scoped Specification; типы входов ссылаются на Domain/Data owners.
- **Контракт:** `.dmn` XML, XSD, метамодель и FEEL. Stable на дату проверки — DMN 1.6; 1.7 — beta. Нативный файл с указанием элемента предпочтительнее XML-строки в YAML. [OMG DMN](https://www.omg.org/spec/DMN/).
- **Проверки:** schema/model validation, компиляция, исполнение на заданных входах; Drools анализирует gaps/overlaps в поддерживаемых таблицах. Пересечение не всегда ошибка: важна hit policy. Анализ полного произвольного FEEL не гарантируется. L4 проверяет входные домены, смысл решения и исключений. [Drools validation](https://kie.apache.org/docs/10.2.x/drools/drools/DMN/index.html).
- **Практичность:** полезен сложной web/backend и legacy-логике, необязателен простому mobile/CRUD. Стоимость средняя/высокая: XML, JVM, совместимость профиля. Зрелость подтверждается несколькими реализациями и TCK; текущий TCK основан на DMN 1.4, поэтому не доказывает полное соответствие новому 1.6. [TCK](https://dmn-tck.github.io/tck/index.html).

### 4.4. FEEL

- **Назначение:** вычисления, интервалы, piecewise expressions, списки, lookup, scoring и aggregation. Это язык DMN, а не новый DSL Synapse. Формула бизнес-политики может принадлежать Scoped Specification; уже существующее определение derived attribute не дублировать.
- **Контракт:** выражение с типизированными входами, выходом и закреплённым профилем; в YAML либо native DMN literal expression. Parser/evaluator проверяет язык и конкретные вычисления, но не правильность формулы во всём предметном пространстве.
- **Числа:** Drools описывает Decimal128/34 значащие цифры; FEEL также использует null и трёхзначную логику. Профиль конкретного движка должен различать отсутствующий вход, null-результат и ошибку. Decimal-семантика не определяет валюту, место округления и бизнес-допуск. Camunda имеет расширения, включая случайность; нормативный профиль должен исключать неявное время, randomness и внешние вызовы. [Типы/числа Drools](https://kie.apache.org/docs/10.0.x/drools/drools/DMN/index.html), [FEEL numeric functions](https://docs.camunda.io/docs/components/modeler/feel/builtin-functions/feel-built-in-functions-numeric/).
- **Практичность:** средняя стоимость; сильный кандидат для legacy business calculations, не универсальная научная численная среда. FEEL-Scala используется в Camunda 7/8; библиотека работает локально. Полноценный готовый batch-validation CLI отдельно не подтверждён: library/REPL потребуют adapter. [FEEL-Scala](https://github.com/camunda/feel-scala).

### 4.5. CEL

- **Назначение:** чистые предикаты и ограничения в известном типизированном окружении. Для API/data validation сначала использовать владельца соответствующего контракта; для независимого бизнес-предиката допустима Scoped Specification.
- **Контракт:** открытая спецификация, grammar/AST/conformance tests; parser, optional static type checking, evaluator. Core имеет ограниченную вычислительную модель; host functions и стоимость обхода коллекций требуют ограничений. [CEL language](https://github.com/cel-expr/cel-spec/blob/master/doc/langdef.md).
- **Ограничения:** `int64`, `uint64`, double; core не даёт общего decimal money-типа с политикой округления. Missing, null и error различаются. Eval на примерах не доказывает правильность для всех входов. L4 нужен для выбора условия и источников.
- **Зрелость/применимость:** Kubernetes использует CEL в validation; пригоден offline как Go library и REPL. Средняя стоимость. Полезно сохранять существующий CEL в Brownfield; не вводить второй язык ради нескольких правил, если уже выбранный FEEL достаточен. [Kubernetes CEL](https://kubernetes.io/docs/reference/using-api/cel/), [cel-go](https://github.com/cel-expr/cel-go).

### 4.6. JSON Logic

- **Назначение:** JSON AST условий между frontend/backend. Может быть канонической политикой при утверждённом профиле, но сама реализация не делает policy одобренной.
- **Контракт/проверки:** JSON, известные операции, arity и evaluation; официального отраслевого стандарта и полноценной статической type system не подтверждено. Семантика truthiness/coercion требует внимания: например, пустой массив считается false. [JSON Logic](https://jsonlogic.com/), [операторы](https://jsonlogic.com/operations.html), [truthiness](https://jsonlogic.com/truthy.html).
- **Практичность:** разумный preserve/import option для существующих rules; для новых финансовых расчётов хуже мотивирован, чем FEEL. Вложенность снижает читаемость. JS library с тестами существует; собственного CLI не подтверждено. Последний подтверждённый релиз старый, что само по себе не доказывает заброшенность. [json-logic-js](https://github.com/jwadhams/json-logic-js).
- **L4/стоимость:** бизнес-смысл, coercion и fidelity; средняя стоимость адаптера. Широкое production-применение в этой проверке не удалось подтвердить. MIT кода не означает MIT всего текста сайта.

### 4.7. Content MathML

- **Назначение:** математическая структура выражения. Presentation MathML описывает отображение; Content MathML — содержание. Подходит научному/инженерному обмену и сохранению существующих источников, обычно избыточен для простого тарифа.
- **Контракт:** XML со схемами; W3C MathML 3 — Recommendation. MathML 4 на дату исследования — Working Draft, не готовая замена. [MathML 3](https://www.w3.org/TR/MathML3/), [MathML 4](https://www.w3.org/TR/mathml4/).
- **Проверки/owner:** XML/XSD/RelaxNG проверяют структуру, не математическую истинность, units или rounding. Canonical formula может принадлежать Scoped Specification; отображение генерируется. Универсальный зрелый evaluator с подтверждённым полным Content MathML coverage не найден.
- **Практичность:** высокая стоимость для обычного mobile/web; полезен научному Brownfield. `lxml` может валидировать XML-схему offline, но это не математический движок. L4 — смысл символов, область определения, точность. [lxml validation](https://lxml.de/validation.html).

### 4.8. OpenMath

- **Назначение:** обмен математическими объектами и символами Content Dictionaries. Лучше LaTeX для связи с определёнными математическими понятиями; не гарантирует алгоритм вычисления.
- **Контракт:** OpenMath Society 2.0r2, XML/binary и JSON representation; schemas и CDs. Owner формулы — специализированная область Scoped Specification. [OpenMath standard](https://openmath.org/standard/om20-2019-07-01/omstd20.html).
- **Проверки:** структура объектов, разрешение символов/CDs; numeric precision, интерпретация и соответствующий algebra runtime требуют отдельной реализации и L4.
- **Практичность:** preserve/import для научного Brownfield; высокая стоимость и мало оснований для Core. `py-openmath` существует, но последняя подтверждённая активность — 2020 год; production-зрелость текущего parser не подтверждена. RF policy для реализации не означает свободную переработку текста стандарта. [IPR](https://openmath.org/documents/openmath-ipr/), [py-openmath](https://github.com/OpenMath/py-openmath).

### 4.9. LaTeX

- **Назначение:** читаемое отображение формул; macro syntax не устанавливает типы, units, rounding или исполняемую семантику.
- **Owner/хранение:** `.tex` либо блок только как derived/ненормативное представление канонической формулы. Нельзя считать parse/render проверкой расчёта.
- **Реализация:** MathJax, Node/browser, offline assets. Это renderer, не evaluator. Стоимость низкая для отображения; высокая при попытке извлекать произвольную семантику.
- **Применимость/лицензия:** полезен людям во всех доменах, особенно scientific legacy. LPPL ядра LaTeX, лицензии отдельных packages/manuals и Apache-2.0 MathJax различаются. [LaTeX LPPL](https://www.latex-project.org/lppl/), [MathJax](https://github.com/mathjax/MathJax).

### 4.10. UCUM и QUDT

- **Назначение:** UCUM — коды единиц, grammar и conversion; QUDT — quantities, dimensions, units и quantity kinds в RDF/OWL. Это вспомогательные контракты, не языки всей спецификации.
- **Owner/проверки:** единицы метрики/величины задаются у её владельца; требования ссылаются на них. Проверяются синтаксис и совместимость единиц. Валюта и FX-rate не выводятся из физической размерности. [UCUM](https://ucum.org/ucum), [QUDT](https://qudt.org/pages/QUDToverviewPage.html).
- **Практичность:** UCUM полезен измеримым ограничениям и инженерному Brownfield; Java library работает локально. QUDT оправдан при существующем RDF/engineering graph; ради нескольких `ms` вводить онтологический стек избыточно. L4 проверяет, та ли величина измеряется.
- **Лицензии/ограничения:** UCUM имеет собственную лицензию, разрешающую использование в коммерческом ПО с условиями сохранения стандарта/notices; библиотека отдельно BSD-3-Clause. QUDT vocabulary — CC-BY-4.0, не лицензия всех возможных конвертеров. [UCUM license](https://ucum.org/license), [Ucum-java](https://github.com/FHIR/Ucum-java), [QUDT license](https://github.com/qudt/qudt-public-repo/blob/main/LICENSE).

### 4.11. JSON Schema

- **Назначение:** структура данных, диапазоны, обязательность, enums и условные ограничения экземпляров. Canonical owner — Data Schema/Interface Contract; в Scoped Specification — ссылка, если содержание уже определено там.
- **Контракт/проверки:** dialect 2020-12 уже принят локальными правилами. Валидатор проверяет известные keywords; custom business expressions и произвольная междокументная семантика не возникают автоматически. `format` требует выбранного режима assertion, defaults не являются автоматически присвоенными значениями. [JSON Schema validation](https://json-schema.org/draft/2020-12/json-schema-validation).
- **Практичность:** низкая стоимость и зрелая OSS-реализация Ajv; offline при локальных refs. Подходит всем рассматриваемым классам проектов и recovery data constraints. Не заменяет policy/state/NFR models. L4 — правильность данных и соответствие бизнес-смыслу.
- **Лицензии:** published draft имеет IETF Trust notice; repository specification содержит отдельные BSD/AFL условия. Ajv — MIT. Нельзя присваивать лицензии валидатора тексту стандарта. [Draft notice](https://json-schema.org/draft/2020-12/json-schema-core), [spec LICENSE](https://github.com/json-schema-org/json-schema-spec/blob/main/LICENSE), [Ajv](https://github.com/ajv-validator/ajv).

### 4.12. OCL

- **Назначение:** invariants, pre/postconditions и derived expressions над моделью UML/EMF. Лучше prose при уже формализованной объектной модели; без неё создаёт дополнительную инфраструктуру.
- **Контракт/owner:** OMG OCL 2.4, grammar/метамодель; `.ocl`/модельные ограничения. Структурные инварианты принадлежат Domain Model. Нельзя повторно размещать их в Scoped Specification только потому, что там есть блок constraint. [OMG OCL](https://www.omg.org/spec/OCL/2.4).
- **Проверки:** parse/type/evaluation относительно экземпляра и поддерживаемого OCL dialect; invalid/null и различия реализаций требуют профиля. Проверка всех возможных состояний не обеспечивается обычным evaluator.
- **Практичность:** высокая цена для простого mobile/web, полезен промышленному model-driven Brownfield. Eclipse OCL — Java/EMF, EPL-2.0, library/headless integration; самостоятельный универсальный CLI и последний packaged release в этой проверке не подтверждены. L4 — бизнес-инварианты и соответствие модели. [Eclipse OCL](https://github.com/eclipse-ocl/org.eclipse.ocl), [NOTICE](https://github.com/eclipse-ocl/org.eclipse.ocl/blob/master/NOTICE).

### 4.13. SHACL

- **Назначение:** ограничения RDF graph: формы узлов, cardinality, datatype, paths и связи. Подходит существующему RDF/knowledge graph, не является причиной создавать RDF в каждом проекте.
- **Контракт:** W3C SHACL 2017 Recommendation; shapes сами являются RDF, доступны Turtle/JSON-LD. SHACL 1.2 на дату проверки — draft, не baseline по умолчанию. [SHACL](https://www.w3.org/TR/2017/REC-shacl-20170720/), [1.2 status](https://www.w3.org/TR/shacl12-core/).
- **Owner/проверки:** Domain/Data owner определяет структурные shapes. `pySHACL` поддерживает CLI/library и validation reports. Вывод ограничен выбранным data graph, entailment/profile и поддерживаемыми extensions; не доказывает полноту реального мира.
- **Практичность:** средняя/высокая стоимость, оправдан для RDF Brownfield, избыточен обычному CRUD. L4 — корректность shape/domain и coverage. Apache-2.0 реализации отдельно от W3C document terms. [pySHACL](https://github.com/RDFLib/pySHACL).

### 4.14. OPA / Rego

- **Назначение:** общие декларативные политики над JSON. Native `.rego` + данные/входная схема могут быть утверждённым представлением бизнес-политики; runtime adapters остаются реализацией. Не использовать для всех сценариев, состояний и NFR.
- **Контракт/проверки:** grammar, compiler, `opa check/eval/test`, часть type checks и conflicts. Undefined и ошибки builtin не равны автоматически deny. Нужен контракт результата и обработки ошибок; внешние данные/время фиксируются как входы. [Policy language](https://www.openpolicyagent.org/docs/policy-language), [ошибки](https://www.openpolicyagent.org/docs/errors).
- **Практичность:** зрелый CNCF Graduated проект с опубликованными production adopters. Средняя стоимость, сильный Brownfield preserve и general-policy кандидат; L4 проверяет полноту прав и enforcement points. [CNCF evidence](https://www.cncf.io/announcements/2021/02/04/cloud-native-computing-foundation-announces-open-policy-agent-graduation/).
- **Offline:** CLI/library/Wasm; локальная проверка возможна. Для закрытого контура отключить version checks, remote bundles/log endpoints и неподходящие builtins. [CLI](https://www.openpolicyagent.org/docs/cli), [privacy](https://www.openpolicyagent.org/docs/privacy).

### 4.15. Cedar

- **Назначение:** application authorization principal–action–resource–context. `.cedar`, schema и entities JSON; не язык всех бизнес-расчётов. Approved policy может принадлежать Scoped Specification, исполняемая реализация без approval остаётся evidence.
- **Контракт:** grammar, schema/type validator, deterministic evaluation. Default-deny и forbid-overrides не означают fail-closed при любой ошибке: ошибочная policy пропускается, другая permit может разрешить запрос. [Grammar](https://docs.cedarpolicy.com/policies/syntax-grammar.html), [authorization semantics](https://docs.cedarpolicy.com/auth/authorization.html).
- **Проверки:** отдельный SymCC предоставляет symbolic queries, включая equivalence/disjointness и counterexamples, через SMT solver. Это дополнительный слой, не обычный schema validator; версия 0.x требует пилота. L4 проверяет выбранные права и полноту domain. [SymCC](https://github.com/cedar-policy/cedar/tree/main/cedar-policy-symcc).
- **Входы:** validation policy и validation requests/entities — разные проверки; схема не применяется автоматически во время authorization. Проверенная policy не оправдывает непроверенные runtime inputs. [Cedar validation](https://docs.cedarpolicy.com/policies/validation.html).
- **Практичность:** средняя цена; кандидат для новой сложной access policy web/mobile/backend. Rust/CLI/Wasm доступны offline без AWS. Реальное применение — Amazon Verified Permissions; hosted service не обязателен. [Cedar](https://github.com/cedar-policy/cedar), [AWS](https://docs.aws.amazon.com/verifiedpermissions/).

### 4.16. Casbin

- **Назначение:** ACL/RBAC/ABAC в приложениях; `.conf` model + `.csv` policy либо runtime adapter. Без model CSV не является полным контрактом.
- **Проверки:** parser, matcher/effect evaluation и tests на конкретных входах. Custom functions, priority и различия evaluators между языками требуют engine pin; глобальная полнота прав не доказана. [Model syntax](https://github.com/apache/casbin-website-v3/blob/master/content/docs/model/syntax-for-models.mdx).
- **Owner/применимость:** преимущественно implementation reference для Casbin Brownfield. Можно утвердить model+policy как нормативное определение вместе, но не автоматически. Полезен mobile/web/backend access, не formulas/NFR. L4 — grants/denies и область действия.
- **Зрелость/стоимость:** средняя; есть опубликованные integrations, library и отдельные CLI. Offline с локальным adapter. Не рекомендован универсальным новым языком всей библиотеки. [Adopters](https://casbin.apache.org/docs/adopters/), [CLI](https://casbin.apache.org/docs/command-line-tools/), [Apache Casbin](https://github.com/apache/casbin).

### 4.17. XACML

- **Назначение:** enterprise ABAC, combining algorithms, obligations/advice. OASIS XACML 3.0 XML/XSD; JSON request/response profile не означает, что весь policy-язык является JSON. [Стандарт](https://docs.oasis-open.org/xacml/3.0/xacml-3.0-core-spec-os-en.html).
- **Проверки:** XSD, поддерживаемые functions/types, evaluation Permit/Deny/NotApplicable/Indeterminate. Последние два нельзя молча превратить в boolean. Выполнение obligations и правильность PEP/PIP — отдельные обязанности реализации и review.
- **Owner:** approved policy может быть нормативной частью Scoped Specification по ссылке; конфигурация enforcement — implementation. L4 проверяет бизнес-права, источники attributes и completeness.
- **Практичность:** высокая сложность для обычного мобильного проекта; полезен enterprise Brownfield interoperability. AuthzForce — Java library/CLI, offline с локальными схемами и данными. Имеются project-reported adopters; это не benchmark преимуществ. [AuthzForce](https://github.com/authzforce/core), [adopters](https://github.com/authzforce/core/blob/develop/ADOPTERS.md).

### 4.18. SCXML и state transition tables

- **Назначение:** конечные, вложенные и параллельные состояния, события и переходы. W3C Recommendation, XML/XSD и нормативная execution semantics. Owner жизненного цикла — Domain Model; экранной навигации — Navigation. [SCXML](https://www.w3.org/TR/2015/REC-scxml-20150901/).
- **Проверки:** targets/IDs, профиль модели, simulation/traces. XSD не понимает произвольный guard. Графовая достижимость без guard semantics — приближение. Scripts, datamodel, invokes и event ordering нужно закрепить; незаданные события не превращать автоматически в согласованное игнорирование.
- **Практичность:** средняя/высокая; полезен stateful Brownfield, не обязателен каждому CRUD. Qt SCXML имеет runtime и `qscxmlc`, но свои пределы совместимости и лицензии. У Commons SCXML сайт показывает 0.9/2.0-SNAPSHOT: текущие commits не подтверждают современный стабильный релиз. [Qt compliance](https://doc.qt.io/qt-6/qtscxml-scxml-compliance.html), [qscxmlc](https://doc.qt.io/qt-6/qscxmlc.html), [Commons](https://commons.apache.org/proper/commons-scxml/).
- **Transition table:** допустимый вид той же модели. Отдельная произвольная YAML-таблица не наследует семантику SCXML; нужны правила guards, event consumption, priorities и entry/exit. L4 — fidelity состояний, ошибок, отмены и concurrency.

### 4.19. UML / XMI

- **Назначение:** model-based engineering, state/activity/sequence/structural models. UML — семантика/метамодель; XMI — обмен моделью. [OMG UML 2.5.1](https://www.omg.org/spec/UML/2.5.1).
- **Owner:** Domain, Architecture, Navigation или сценарный документ согласно смыслу. UML serialization не разрешает собирать всё в Scoped Specification.
- **Проверки:** XMI/metamodel/часть UML constraints. OpaqueExpression или свободная подпись guard не становится формальной от наличия XML. Для исполнения необходимы подмножество и семантика выражений.
- **Практичность:** высокая стоимость, большие diffs и tool-specific artifacts; сохранять существующий промышленный UML, не вводить default для mobile/web. Eclipse UML2/EMF — mature Java library, offline; универсальный CLI всех поведенческих проверок не подтверждён. L4 — смысл и корректность executable subset. [Eclipse UML2](https://projects.eclipse.org/projects/modeling.uml2).

### 4.20. XState

- **Назначение:** исполняемые statecharts/actors JS/TS. Открытая реализация, не эквивалент стандарта SCXML. Configuration со ссылками на JS guards/actions не является самодостаточной JSON-моделью.
- **Проверки:** types/runtime structure, переходы и тестовые traces; функции guards требуют отдельного анализа. Stable v5 и emerging v6 serialization нельзя смешивать в обещаниях совместимости. [v5 guards](https://dev.stately.ai/docs/xstate/v5/guards), [v6 serialization](https://dev.stately.ai/docs/xstate/v6/serialization).
- **Owner:** implementation/model reference у Domain/Navigation owner. Полезно сохранять в Brownfield, где XState уже выбран; не делать нейтральным обязательным форматом требований.
- **Практичность:** средняя цена в JS-проектах, library offline; отдельный универсальный requirements CLI не подтверждён. Активность есть; масштабная production-статистика не проверена. L4 — guards, side effects, actor/concurrency semantics. [XState](https://github.com/statelyai/xstate).

### 4.21. BPMN

- **Назначение:** процессы, events/gateways, orchestration, compensation; лучше свободной flowchart при реальном многошаговом бизнес-процессе.
- **Контракт:** OMG BPMN 2.0.2, XML/XSD/метамодель. `bpmn-moddle` читает/пишет модель и имеет schema tests; он не доказывает business correctness и не является полным process engine. [OMG BPMN](https://www.omg.org/spec/BPMN/2.0.2), [bpmn-moddle](https://github.com/bpmn-io/bpmn-moddle).
- **Owner:** согласованный процессный/сценарный owner; если такого контракта в библиотеке нет, Human Gate для обязанности документа. Не добавлять BPMN-копию Use Case в Scoped Specification. Decision logic может ссылаться на DMN.
- **Практичность:** высокая цена для простых приложений, полезен workflow Brownfield. Native file/reference, offline parser/library; execution semantics зависят также от engine profile/extensions. L4 — правильность процесса, compensation и exceptions. Стандарт и MIT parser имеют разные лицензии.

### 4.22. FRET / FRETish

- **Назначение:** temporal requirements с определённой семантикой времени, формализацией в логику и анализом realizability. Формальнее EARS именно в этом классе свойств.
- **Контракт:** FRETish grammar, project/export JSON, связанные variables/assumptions; generated formulas/diagrams — derived. CLI formalization/realizability доступен. [FRET](https://github.com/NASA-SW-VnV/fret), [CLI](https://github.com/NASA-SW-VnV/fret/blob/master/fret-electron/docs/_media/cli/cli.md).
- **Пределы:** фиксируются clocks/ticks, input/output variables и trace semantics; solver timeout/unknown не означает pass. Realizability требует solver stack и не поддерживается нативно в Windows; версии solver также ограничены. L4 — правильность перевода и assumptions. [Solver requirements](https://github.com/NASA-SW-VnV/fret/blob/master/fret-electron/docs/_media/exports/realizabilityManual.md).
- **Практичность:** высокая стоимость, NASA case studies — доказательство применимости, не массового mobile/web использования. Extended для нужных временных свойств; может быть native normative requirement у Scoped Specification. Текущий FRET 3.x Apache-2.0; старую NOSA нельзя автоматически приписывать новой версии. [Publications](https://github.com/NASA-SW-VnV/fret/blob/master/PUBLICATIONS.md).

### 4.23. TLA+

- **Назначение:** инварианты, liveness, concurrency и distributed protocols. `.tla`/`.cfg`, parser SANY и TLC model checker; обычно owner — Architecture/design model.
- **Проверки:** свойства конечной заданной модели, counterexamples. State explosion, fairness и abstraction ограничивают вывод; TLC pass не доказывает production implementation или все неограниченные executions.
- **Практичность:** высокая цена, оправдана критичной concurrency, не обычным CRUD. Java CLI offline; есть первичный AWS industrial case study. [Tools](https://github.com/tlaplus/tlaplus), [AWS case study](https://www.amazon.science/publications/how-amazon-web-services-uses-formal-methods).
- **L4/лицензия:** проверить модель и refinement к системе. MIT tooling отдельно от copyrighted language book. Хранить native model по ссылке, не дублировать все свойства в EARS. [Book terms](https://lamport.azurewebsites.net/tla/book.html), [tool license](https://lamport.azurewebsites.net/tla/license.html).

### 4.24. Измеримое ограничение и SEI quality scenario

- **Назначение:** качество через явно заданные условия, воздействие, реакцию и критерий проверки. SEI использует шесть составляющих сценария, включая источник и объект воздействия. Это практика elicitation, не готовый универсальный JSON DSL. [SEI QAW](https://www.sei.cmu.edu/library/quality-attribute-workshops-qaws-third-edition/), [состав сценария](https://www.sei.cmu.edu/documents/704/2003_005_001_14213.pdf).
- **Owner/хранение:** Scoped Specification владеет требуемой границей; Metric Catalog — определением измеряемой величины. Собственная минимальная YAML/JSON-оболочка неизбежна, если нужен общий проверяемый контракт: её следует явно назвать адаптацией, не стандартом SEI.
- **Проверки:** тип/диапазон порога, единицы, window/cohort/environment и references. Для performance требуются workload и measurement boundary; для качественного критерия — проверяемое inspection/analysis/demonstration условие. Наличие чисел не доказывает достижимость.
- **Практичность:** низкая/средняя стоимость, кандидат Core без привязки к домену; применимость конкретного NFR определяется проектом. L4 — достаточность измерения и value. Готовый универсальный engine всех NFR не найден. Материалы SEI copyrighted; не копировать методическое пособие как OSS-текст. [SEI permissions](https://www.sei.cmu.edu/legal/request-permission/).

### 4.25. OpenSLO

- **Назначение:** service objectives, indicators, budgeting/windows. Открытая спецификация YAML; применима к части reliability/latency/availability требований, не ко всем NFR. [OpenSLO specification](https://openslo.com/specification/).
- **Owner/проверки:** утверждённый SLO target может быть normative representation; SLI definition не дублирует Metric Catalog. SDK проверяет объекты, но есть различия с текстом spec: например, SDK требует одно time window при optional window в v1. Проверка не доказывает, что запрос метрики измеряет нужный пользовательский результат.
- **Практичность:** средняя стоимость; `oslo` CLI и Go SDK offline. SDK предупреждает о pre-v1 breaking changes. Поэтому OpenSLO — условное расширение, не зрелый неизменный контракт всего Core. [SDK](https://github.com/OpenSLO/go-sdk), [CLI](https://github.com/OpenSLO/oslo).
- **Integration:** Sloth генерирует Prometheus rules, но его опубликованный adapter `GenerateFromOpenSLOV1Alpha` нельзя объявить поддержкой всех OpenSLO v1/v2. Версию adapter проверять отдельно. L4 — SLI/window/error budget смысл. [Sloth release](https://github.com/slok/sloth/releases/tag/v0.15.0).

### 4.26. OpenMetrics / Prometheus

- **Назначение:** формат наблюдений и язык запросов метрик. OpenMetrics не описывает сам по себе допустимую задержку, SLO или критерий приёмки. [OpenMetrics](https://prometheus.io/docs/specs/om/open_metrics_spec/).
- **Owner:** definition/query у Metric/observability owner; Scoped Specification задаёт target и ссылается. Parser, `promtool` и query evaluation проверяют поддерживаемую структуру/запрос/данные, не бизнес-адекватность измерения.
- **Практичность:** зрелая observability ecosystem, offline на локальных данных. Полезен backend/services и измерению mobile/web journeys, не является language для authorization, accessibility или maintainability требований.
- **L4/ограничения:** cardinality, missing samples, aggregation, histogram resolution и границы измерения могут менять вывод. Цена средняя при существующем monitoring, высокая при внедрении только ради требований. OpenMetrics 2.0 находится в разработке; не считать draft стабильной заменой 1.0. [Repository/status](https://github.com/prometheus/OpenMetrics), [promtool](https://prometheus.io/docs/prometheus/latest/command-line/promtool/).

### 4.27. OSCAL

- **Назначение:** каталоги controls, profiles, system security plans и assessment evidence. JSON/XML/YAML со схемами; не executable access-policy engine и не автоматическое доказательство compliance. [NIST OSCAL validation](https://pages.nist.gov/OSCAL/concepts/layer/validation/).
- **Owner:** approved security/compliance definitions/assessment artifact; Scoped Specification ссылается на применимые controls и локальные обязательства. Сам нормативный источник не переписывается без оснований.
- **Проверки:** syntax/schema/model relations в поддерживаемых инструментах; schema-valid SSP не означает выполнение controls. Нужны assessment и L4 applicability/interpretation.
- **Практичность:** высокая цена, полезен regulated enterprise Brownfield/Greenfield; избыточен обычному приложению без такого процесса. NIST публикует schemas и инструменты; JSON можно проверять совместимым Ajv с нативным dialect, XML — соответствующим XSD validator. Repo имеет CC0/NIST notices. [Tools](https://pages.nist.gov/OSCAL/resources/tools/), [LICENSE](https://github.com/usnistgov/OSCAL/blob/main/LICENSE.md).

### 4.28. Mermaid

- **Назначение:** текстовое описание диаграммы для человека; parser и renderer существуют, но произвольные labels не задают исполнение бизнес-условий. [State diagrams](https://mermaid.js.org/syntax/stateDiagram).
- **Owner:** derived view из requirements/models; canonical owner для логики не рекомендуется. Parseable graph может быть корректным рисунком неверной модели.
- **Практичность:** низкая цена, MIT, JS/TS + `mmdc` CLI, offline с локальными assets. Подходит всем проектам как visualization; L4 проверяет соответствие отображения owner. GitHub adoption подтверждает распространённость визуализации, не нормативной семантики. [GitHub diagrams](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/creating-diagrams), [CLI](https://github.com/mermaid-js/mermaid-cli).

### 4.29. PlantUML

- **Назначение:** UML-подобная текстовая визуализация, sequence/activity/state views. Не равен полному machine-readable UML/XMI contract. [State syntax](https://plantuml.com/state-diagram).
- **Проверки/owner:** parse/render, references в пределах инструмента; не proof guards/полноты. Derived view, исходные требования принадлежат другим документам.
- **Практичность:** низкая/средняя стоимость, Java CLI offline; нужны локальные includes/fonts/Graphviz для соответствующих диаграмм. Выбор GPL/Apache/MIT и других сборок влияет на features; лицензия website documentation отличается от syntax и сгенерированных изображений. [Licenses](https://github.com/plantuml/plantuml/blob/master/LICENSES.md), [FAQ](https://plantuml.com/en/faq).

### 4.30. Graphviz DOT

- **Назначение:** графы nodes/edges с атрибутами. Есть формальная grammar, `dot` CLI и библиотеки, но произвольная подпись ребра не является формальным transition condition. [DOT language](https://graphviz.org/doc/info/lang).
- **Owner/проверки:** derived trace graph, dependencies и визуализация моделей. Проверяется графовый синтаксис; бизнес-семантика требует отдельного контракта и L4.
- **Практичность:** низкая цена, C/C++ ecosystem, offline; подходит всем проектам как view. Текущая лицензия Graphviz — EPL-2.0; нельзя выводить из неё свободное лицензирование всех текстов сайта. [License](https://graphviz.org/license/).

### 4.31. RFC 5545 / календарные правила

- **Назначение:** повторяющиеся события, исключения и calendar time zones. Лучше свободного prose для конкретного расписания; не язык retries, liveness или real-time deadline.
- **Контракт:** iCalendar `.ics`, ABNF, RRULE/RDATE/EXDATE/VTIMEZONE. Scope policy может владеть расписанием; runtime cron-конфигурация остаётся реализацией, если не утверждена как owner. [RFC 5545](https://www.rfc-editor.org/rfc/rfc5545.html).
- **Проверки:** syntax, комбинации полей и expansion в ограниченном горизонте. Нужны timezone/tzdb version, DST/исключения и бизнес-календарь; парсинг не доказывает выполнение задачи вовремя. L4 — нужное бизнес-расписание.
- **Практичность:** conditional Extended для scheduling, не обязательный Core. Проверенная реализация — [ical.js](https://github.com/kewisch/ical.js), JavaScript library с MPL-2.0, работающая offline. Полную совместимость со всем RFC и предпочтительность этого parser подтвердить не удалось; выбор engine остаётся открытым. Текст RFC регулируется IETF Trust, а не лицензией библиотеки.

## 5. Selection Rules

Предлагаемые правила применяются **после выделения и классификации требования**. Извлечение смысла из произвольного текста/кода остаётся анализом с L4; нельзя обещать детерминированность этого шага. При неизвестной категории или нескольких возможных owners агент фиксирует вопрос в существующем work item. Самостоятельно создавать новый block type нельзя.

Порядок выбора:

1. Найти существующее каноническое определение по ID, ссылкам и scope. Семантически похожие формулировки требуют ревью, а не только поиска строк.
2. Разделить смешанные обязанности; выбрать специализированного owner. Нельзя выбирать Scoped Specification только потому, что там удобнее схема.
3. Сохранить утверждённое нативное представление, если оно поддерживается и выражает требуемый смысл. Исходный код без утверждения не получает такой приоритет.
4. Для нового определения применить таблицу ниже и **один заранее утверждённый профиль проекта**. Агент не выбирает заново движок, диалект и способы округления для каждого требования.
5. Если профиль не подходит, зарегистрировать gap и предложение расширения. Сохранение исходного фрагмента — допустимое состояние draft, но не выполнение формальной проверки.

| Условие после классификации | Предпочтительное представление и owner | Fallback | Запрет / обязательный Human Gate |
| --- | --- | --- | --- |
| Последовательность actor–system interaction | Use Case, ссылки на правила в шагах | Draft UC с вопросами | Не превращать flow в набор Scoped Specification rules |
| Структура данных, типы, обязательность, wire-format | Data Schema / Interface Contract, нативная схема | Draft соответствующего owner | Не копировать OpenAPI/JSON Schema в новую бизнес-спецификацию |
| Состояния сущности и её допустимые переходы | Domain Model; поддерживаемый state profile | Draft Domain Model | Не создавать второй lifecycle в Scoped Specification |
| Экранные переходы и navigation guards | Navigation Specification, ссылки на доменные правила | Draft Navigation Specification | Не дублировать бизнес-состояния в UI lifecycle |
| Одиночное обязательство без другого специализированного owner | Структурированное требование; EARS допустим для формулировки | Тот же draft с незаполненным условием | Не принуждать к формуле или EARS, если смысл теряется; Gate при неизвестном условии |
| Предел/диапазон/качество с измеримым критерием | Измеримое ограничение, ссылка на метрику и метод | Draft с gap по измерению | Не подставлять придуманное число, среднее вместо percentile или неуказанную нагрузку |
| Нечисловое обязательство качества | Структурированное требование + проверяемый критерий inspection/analysis/demonstration | Draft с вопросом о критерии | «Безопасный», «удобный» без критерия не готовы к реализации |
| Функция входов в вычисляемый результат | Утверждённый expression profile; FEEL — кандидат для нового бизнес-расчёта | Сохранённый исходник + proposed formula, до Gate | Не LaTeX-only и не собственный DSL; Gate для смены числовой семантики |
| Решение зависит от набора комбинаций условий | DMN decision table в поддерживаемом профиле | Ограниченный lookup только после утверждения его контракта; иначе draft | Не выбирать hit policy/default по догадке; неоднозначность требует Gate |
| Утверждённым профилем требуется исполнение/композиция authorization policies либо policy engine уже выбран | Выбранный policy language; новый профиль Cedar/OPA согласуется отдельно | Полностью определённое простое access requirement допускается в Core; неизвестные права остаются draft | Не DMN и policy одновременно как owners одной авторизации; security Gate по риску |
| Существующий typed predicate CEL/Rego/etc. | Сохранить утверждённый язык и его owner | Source reference + gap неподдержанного validator | Не переводить в FEEL автоматически ради единого расширения |
| Отдельный deadline/latency с определённым способом измерения, без дополнительных зависимостей от истории | Измеримое ограничение; calendar recurrence — RFC 5545 при применимости | Draft с неизвестными часами/timezone | Не вводить temporal logic ради одного числа |
| Требование к истории/порядку событий, связанным временным обязательствам, safety/liveness | Domain/architecture model либо scoped temporal requirement; FRET по профилю | Формулировка + gap formalization | Gate для выбора модели времени, fairness, assumptions; TLA+ не автоматический fallback |
| SLI, objective, окно и error budget | OpenSLO при уже принятом SLO-процессе; иначе измеримое ограничение | Структурированная запись с тем же критерием | Не считать OpenSLO универсальным NFR-контейнером |
| Compliance control и assessment | Ссылка на нормативную версию; OSCAL при соответствующем процессе | Требование + проверяемая ссылка/доказательство | Агент не объявляет compliance по schema pass |
| Процесс/workflow пересекает несколько owners | Сохранить поддерживаемую модель, определить process owner | Source reference + ownership question | Не размещать BPMN в Scoped Specification без решения о responsibility |

Специализированные семантические строки имеют приоритет над общей строкой «одиночное обязательство». Если два профиля подходят одному неразделимому обязательству и проект не задаёт приоритет, нужен Human Gate. FEEL expression внутри утверждённого DMN-профиля — часть одного представления, а не второй owner.

Наличие таблицы само по себе не означает «DMN»: каталог значений, матрица трассировки и таблица решений имеют разные обязанности. Число строк также не является достаточным критерием; существенны комбинации входов, hit policy и требуемые операции.

Для нового проекта policy/decision/expression profiles утверждаются один раз при возникновении потребности, а затем проверяются автоматически. Это уменьшает число локальных решений агента, сохраняя возможность развития framework через контролируемые изменения.

## 6. Conflict and Precedence Rules

Универсальная иерархия `native > typed > EARS > prose` неверна: нативный файл может быть устаревшей реализацией, а текст — утверждённым требованием. Приоритет: **утверждённый owner и revision → допустимый контракт этого owner → поддерживаемая семантика → удобство представления**. При конфликте двух утверждённых источников агент не выбирает победителя по формату или дате.

| Пересечение | Правило |
| --- | --- |
| EARS / decision table | Комбинационная логика определяется таблицей; текст объясняет назначение или ссылается на decision ID. Нельзя вручную повторять все строки как требования |
| EARS / formula | Вычисление определяется выражением и числовым контрактом. EARS может определять момент вызова/обязанность использовать результат, не переписывая формулу |
| DMN / policy language | Business decision и authorization — разные результаты. Когда оба описывают один allow/deny, выбранный policy owner единственный; DMN может только ссылаться на него |
| State machine / Use Case | Domain Model определяет допустимость перехода; UC — взаимодействие, инициирующее его, и наблюдаемый ответ. Step ссылается на transition/rule ID |
| Quality requirement / metric catalog | Metric owner определяет, что и как считать; requirement — необходимый предел в заданных условиях. Формула метрики не копируется |
| Formula / derived domain attribute | Если формула составляет определение атрибута, владелец — Domain Model. Если это отдельная изменяемая политика расчёта, Domain Model ссылается на её owner. Пограничный случай требует согласования scope |
| API constraint / Scoped Specification | Тип, serialization и wire-validation принадлежат интерфейсу/схеме. Самостоятельный бизнес-лимит принадлежит политике; API ссылается на него. Дублированный numeric limit допустим лишь как явно генерируемое значение с проверкой синхронности |
| Navigation / business state | Экранный переход — Navigation; изменение состояния сущности — Domain Model. Связь между ними не превращает их в один lifecycle |
| Native file / YAML wrapper | Wrapper связывает ID, revision, owner и element locator. Семантика находится в одном месте: native file либо inline block; не в обоих |
| Requirement / test | Requirement задаёт обязательство; test проверяет его. Новый expected result из существующего теста — evidence до утверждения, не автоматический новый requirement |

Для одного требования допустимо несколько **производных views**, но одна normative representation. Генератор, входные версии и проверка актуальности views должны быть известны. Если разные представления описывают независимые обязательства, им нужны отдельные ID и связи, а не маскировка под «один requirement».

Связи записываются один раз; обратные направления и owner index выводятся инструментом. Совпадение ID проверяется детерминированно, смысловое дублирование разных ID — предмет L4.

## 7. Proposed Scoped Specification Block Model

Это концепция, не готовая схема и не новое правило репозитория.

### Разделить смысл, представление и хранение

| Ось | Что определяет | Примеры |
| --- | --- | --- |
| Семантическая категория | Какое обязательство выражено | observable obligation, calculation, business decision, quality target |
| Профиль представления | Какие структура и операции разрешены | structured statement, DMN subset, pinned FEEL profile |
| Хранение | Где находится единственное нормативное определение | inline value или reference на native element |

Не нужен enum `ears | quality_constraint | native_reference`: это разные оси. Также не следует разрешать произвольное произведение всех трёх списков. Пакет перечисляет **только поддерживаемые сочетания**; категория может выводиться из выбранного профиля, если отдельное поле не нужно для проверки.

Минимальные обязанности контракта:

- Сохранить существующий envelope: `artifact_id`, `revision`, `template_version`, `schema_ref`, provenance и traceability pins. Версия requirement внутри документа наследует его revision; ещё один независимый счётчик без необходимости не нужен.
- Каждый нормативный элемент имеет стабильный ID, одно представление и способ проверки. AC остаются в User Story; specification verification описывает пригодный метод, а не дублирует AC.
- Для inline expression нужны известные входы/результат, типы и выбранный профиль. Не включать одинаковые параметры движка в каждый элемент, если они уже закреплены пакетом/профилем.
- Для native reference нужны разрешимый artifact + pinned revision/digest, ID элемента и поддерживаемая версия формата. Один path без версии не отвечает действующим Template Rules.
- Источники и решения о преобразовании связываются через существующие provenance/Source Processing Map. Не заводить второй независимый register owners или evidence.

### Schema, checks и native adapters

**JSON Schema:** одна внешняя схема пакета с `oneOf` по непересекающимся discriminators; reusable definitions в `$defs`/`$ref`. Закрыть неизвестные поля в корректных местах ветвей. Нужно проверить композицию: наивный `additionalProperties: false` в общей `allOf`-части может запрещать законные поля расширения. Это техническая деталь проектирования будущей схемы, не причина создавать новую schema framework. [JSON Schema composition](https://json-schema.org/understanding-json-schema/reference/combining).

**Checks:** предопределённые операции shared validator. Пакет выбирает разрешённый adapter и его параметры; заполняющий документы агент не вставляет произвольные shell commands, Python/JS или новые операции. Schema ограничивает форму, checks выполняют известные локальные операции; L3 разрешает внешние ID/версии.

**Native:** `.dmn`, `.scxml`, policy files, `.tla`, OpenAPI/OSCAL и другие уже существующие многоэлементные модели лучше хранить нативно с wrapper/reference. Короткое FEEL/CEL выражение допустимо inline. XML внутри YAML-строки затрудняет diff и не отменяет XSD/model validation.

**Shared validator:** общий orchestrator не должен знать бизнес-типы отдельных шаблонов; специализированные adapters знают язык и возвращают нормализованные diagnostics с rule ID, location и причиной. «Template-agnostic» не означает «без специализированных движков». Произвольный общий parser для всех этих семантик не найден.

**Версии:** pin package/schema/checks; отдельно pin native dialect/engine/profile и внешние данные, когда от них зависит результат. Immutable package не требует проверять его конфигурацию заново на каждом документе; сами проверки исполняются для изменившегося документа и затронутых зависимостей.

До реализации нужно согласовать ровно два контрактных вопроса: как Template Rules разрешает native assets рядом с проекцией и где хранится утверждённое исходное определение, из которого она восстанавливается. Текущий Working File Layout считает projection восстанавливаемой; нельзя оставлять единственную утверждённую политику только в ней.

## 8. Validation Matrix

L0 — parse; L1 — structural/native contract; L2 — локальные детерминированные проверки; L3 — междокументные связи; L4 — смысловой review. Там, где parser объединяет L0/L1, уровни остаются логическими обязанностями, а не требованием запускать его дважды.

| Представление | L0 / L1 | L2 — что реально проверяется | L3 | L4 — что не доказывают предыдущие уровни |
| --- | --- | --- | --- | --- |
| Structured statement / EARS | YAML/JSON, обязательные части и выбранный pattern | ID, пустые/неизвестные части; не истинность текста | Actor/entity/rule/source/verification refs и pins | Однозначность, полнота, правильный subject/condition/response |
| Измеримое ограничение | Числа, операторы, единицы, context/method contract | Диапазоны, совместимость единиц, правильность формы target; примеры измерений | Metric, test method, workload и environment versions | Достаточность target, реалистичность нагрузки, критерий измеряет нужное свойство |
| Конечная lookup/truth table | Типы столбцов, допустимые values | Дубликаты/coverage по конечному domain, если задан и перебор доступен | Domain и output owners | Полнота самого domain и нужные результаты |
| DMN | XML/XSD + supported model validation | Type/errors, hit-policy consistency; gaps/overlaps в поддержанном анализатором подмножестве; sample execution | Inputs, decisions и native element pins | Правильная политика, пропущенные business cases |
| FEEL / CEL / JSON Logic | Grammar/AST, известные операции; typing где поддержан | Types, unit adapters, разрешённые функции, примеры/границы, error behavior | Input definitions, rates/lookups/derived values | Правильность формулы; equivalence legacy вне проверенных входов |
| MathML / OpenMath | XML/grammar/CD references | Только реализуемые символические/evaluation checks выбранного движка | Dictionary/version/input units | Смысл формулы и domain assumptions; общего evaluator не подтверждено |
| OPA / Cedar / Casbin / XACML | Grammar/model/schema по инструменту | Compilation/validation, decision tests, явное handling error/undefined; symbolic checks лишь где поддержаны | Principal/action/resource/entity schemas, attributes и revisions | Нужная access policy, completeness угроз и контекста |
| State model: SCXML / UML / XState / table | Native parser/model validation | Существование targets, допустимость конструкции; graph reachability без guards лишь структурная; guarded reachability зависит от модели/engine | Entity/state/event/guard owners | Правильный lifecycle, concurrency, внешние действия и пропущенные события |
| FRET / TLA+ | Grammar/parser и допустимая модель | Formalization/model checking/realizability в явно заданной модели и пределах solver | Variables, time model и abstraction correspondence | Верность модели системе, assumptions, достаточность доказанного свойства |
| RFC 5545 | ABNF и calendar constraints | Expansion в заданном горизонте, допустимые timezone/recurrence combinations | Calendar/tzdb/exception sources | Бизнес-календарь и нужный смысл DST; своевременное исполнение |
| OpenSLO | YAML + native versioned schema | Model consistency, units/windows в поддержанном SDK | SLI/metric/data source refs | Objective и window отражают SLA/потребность; telemetry корректна |
| JSON Schema / OCL / SHACL | Native dialect/grammar | Instance/model/graph conformance в профиле инструмента | Domain/Data/model refs | Модель данных соответствует предметной области |
| BPMN / UML activity | XML/XMI/native model | Supported structural/process checks; исполняемость — только в конкретном профиле | Process interfaces/events/rules | Правильный process, нет потери бизнес-действий |
| OSCAL | Native schema/model | Реализованные cross-field/model checks | Controls/profile/assessment evidence | Applicability и фактическое выполнение controls |
| Native reference | Wrapper contract | Допустимый locator/digest/profile | Artifact/element/revision разрешаются | Выбран правильный элемент и owner |
| Mermaid / PlantUML / DOT / LaTeX | Parse/render | Синтаксис и воспроизводимость генерации | Связь с исходной моделью, актуальность версии | Отображение не искажает модель; rendering не доказывает требование |

Следует различать:

- **Missing default:** ошибка только если профиль требует тотальности. «Нет совпадения» может быть допустимым результатом; агент не придумывает catch-all.
- **Unreachable/overlap:** обнаружение зависит от выразительности условий и возможностей анализатора. Loop сам по себе не ошибка, как и intentional overlap при соответствующей hit policy.
- **Unsupported/timeout/unknown:** не `pass`. Это незавершённая обязательная проверка с причиной; её нельзя заменить общей фразой L4 «выглядит корректно».
- **Полностью L0–L2:** можно полностью проверить соответствие ограниченному формальному контракту; нельзя полностью проверить корректность реальных требований. Даже конечная исчерпывающая таблица требует L4 для проверки выбранных входов и результатов.

### Контракт расчётов

Для финансовой/инженерной формулы по применимости нужны: типы и domain входов; единицы/валюта; промежуточная точность; output scale; rounding mode и момент округления; missing/null/error/division-by-zero/overflow policy; версия rates/lookup; допуск сравнения и граничные примеры. Не все поля нужны каждой формуле, но применимые нельзя молча наследовать из языка реализации.

Например, округление каждого слагаемого и округление итоговой суммы могут давать разные результаты. FEEL устраняет необходимость писать свой expression parser, но не выбирает правильную из этих политик. Legacy float, SQL decimal и spreadsheet semantics требуют явного сравнения; совпадение тестовых результатов подтверждает только проверенную область.

### NFR strategy

Базовая запись связывает **объект + требуемое свойство/предел + условия + проверку**. Определение метрики хранится у Metric owner. SEI quality scenario помогает выявить стимул, среду, артефакт, response и measure, но это не повод навязать шесть пустых полей всем требованиям. ISO/IEC 25010 — контроль покрытия категорий, а не DSL и не список автоматически обязательных требований.

| Категория | Что фиксировать/проверять | Специализированная граница |
| --- | --- | --- |
| Performance, latency, throughput | Metric, percentile/aggregation, load, window, environment, threshold | Metric definition и load-test method по ссылке |
| Availability, reliability | SLI definition, objective, window, exclusions; при необходимости OpenSLO | Incident/telemetry — evidence, не само требование |
| Scalability, capacity, resources | Границы нагрузки/объёма/CPU/memory, допустимая деградация и способ измерения | Deployment/architecture определяет способ достижения |
| Security, privacy | Проверяемые обязательства, threat/context, ссылки на policy/data rules | Access policy, data retention/classification не копируются |
| Accessibility | Версия критерия, UI scope, test/inspection evidence | UI owner и применимый внешний стандарт по ссылке |
| Maintainability, observability | Конкретная проверяемая способность: изменить/диагностировать/наблюдать в условиях | Логи/метрики/architecture contract определяются своими owners |
| Recoverability, resilience | Fault scenario, ожидаемая реакция, время/потеря данных, recovery evidence | State/process/architecture models по ссылке |
| Portability, compatibility | Поддерживаемые environments/interfaces/versions и conformance method | Матрица среды/Interface Contract — канонические зависимости |

OpenSLO и OpenMetrics не покрывают этот набор полностью. Нечисловая проверка допустима, если у неё есть предмет, процедура и критерий результата; слово «проверяемый» не равно «выраженный одним числом».

## 9. Minimal Core vs Extended Set

### Minimal Core — предлагаемая начальная поставка

1. **Структурированное отдельное требование:** обязанность, применимые условия, ссылки и verification. EARS — допустимый профиль формулировки; qualitative NFR допустим с проверяемым критерием.
2. **Измеримое ограничение:** ссылка на метрику/измеряемую величину, target/range, условия и метод проверки. Параметры, которые уже определены у Metric owner, повторять не нужно.
3. **Общая инфраструктура:** IDs/versions/refs, native binding, Source Processing Map и контролируемые findings. Это не третий семантический вид требования.

Для такой оболочки нет найденного универсального стандарта, полностью совпадающего с существующими правилами Synapse Forge. Небольшой собственный JSON Schema contract оправдан как adapter; это не основание изобретать новый язык выражений. Структурированные clauses также не обещают понимания произвольной фразы валидатором.

### Extended Set — подключать по содержанию

| Потребность | Кандидат | Почему не обязательный Core |
| --- | --- | --- |
| Бизнес-расчёт | FEEL; существующий язык сохранять при совместимости | Нужен arithmetic profile и engine; обычный проект может не иметь расчётов |
| Комбинационные решения | DMN subset | Нужно определить supported features/hit policies; не каждый condition требует таблицы |
| Typed predicate | CEL | Второй expression engine увеличивает сопровождение |
| Access policy | Cedar / OPA; Casbin/XACML для существующего окружения | Зависит от entity model, enforcement и действующего runtime |
| States / process | Ссылки на SCXML/UML/XState/BPMN у их owners | Это не дополнительные независимые owners в Scoped Specification |
| SLO | OpenSLO | Сужает задачу до objective/window/SLI; не универсален для NFR |
| Temporal / concurrency | FRET / TLA+ | Модель/solver и квалификация оправданы не всегда |
| Science / engineering | MathML/OpenMath, UCUM; QUDT при semantic graph | Нет универсального полного evaluator; может быть большой ontology overhead |
| RDF/model constraints | SHACL / OCL | Только когда соответствующая модель уже нужна |
| Compliance | OSCAL | Отдельный процесс controls/assessment, высокая цена внедрения |

Extended не означает «только high risk» или «только Brownfield»: обычному Greenfield pricing module может понадобиться DMN, а высокорисковое простое обязательство может оставаться текстовым с сильной проверкой. Выбор языка определяется семантикой; глубина evidence — риском.

**80–90%:** этот Minimal Core — стартовая гипотеза, не измеренное покрытие. Его нужно оценивать на корпусе mobile/web/backend/legacy проектов по доле требований, сохранённых без потери смысла и без новых блоков, а также по времени review. Процент файлов или заполненных полей для этого непригоден.

## 10. Brownfield Mapping

Восстановление требований не равно механической транскрипции реализации. Источник может содержать дефект, исторический workaround, наблюдение, намерение или утверждённое правило. Этот статус должен сохраняться до решения владельца требований.

| Legacy construct | Куда переносить смысл | Что особенно проверить |
| --- | --- | --- |
| Prose, tickets, random documents | Разделить по owners; statement / UC / context / gap | Модальность, scope, источник утверждения, пропущенные отрицания |
| `if/else` tree, switch, rule engine | DMN/table или сохранённый supported native rule | Порядок ветвей, short-circuit, side effects, null/coercion, отсутствие совпадения |
| Calculation code, spreadsheet, SQL expression | Formula profile либо существующий канонический calculation artifact | Decimal/float, intermediate rounding, locale, precision, lookup/rates; spreadsheet не автоматически математическая функция без side effects |
| Derived database field | Domain definition либо ссылка на отдельную calculation policy | Различить бизнес-определение и оптимизацию хранения |
| Enum + transition handlers | Domain Model / existing state model | Enum перечисляет states, но сам не определяет transitions/guards/concurrency |
| UI routing и guards | Navigation Specification, ссылки на access/domain rules | Не смешать состояние экрана и состояние бизнес-объекта |
| Validation code | Data Schema для структуры; predicate/policy для бизнес-правила | Default/coercion и дополнительные ограничения, отсутствующие в схеме |
| SQL constraints / migrations | Data Schema; migration/architecture evidence отдельно | FK/check/unique, null semantics, транзакционные условия |
| Authorization code/config | Существующая policy либо proposed policy + source evidence | Deny/permit precedence, error behavior, attribute sources, enforcement gaps |
| Retries, timeout, circuit breaker | Числовые constraints, policy/state/architecture owner по смыслу | Реальная необходимость vs implementation choice, backoff/jitter, clocks, отмена и повторные side effects |
| Cron/calendar config | Schedule requirement/RFC 5545 при применимости; runtime config по ссылке | Timezone/DST, исключения, пропуски запуска; не вся cron-семантика тождественна RFC |
| BPMN/workflow definitions | Native process owner, decision rules по ссылке | Engine extensions, compensation, messages, tasks и exceptions |
| OpenAPI/AsyncAPI/contracts | Interface Contract в native формате | Дрейф с реализацией и сохранение стабильных element IDs |
| Tests / snapshots | Verification evidence, ссылки на proposed requirements | Test oracle может быть ошибочным; покрытие примеров не доказывает completeness |
| Telemetry / logs / dashboards | Metric/evidence; proposed target отдельно | Наблюдавшийся p95 или uptime не становится обязательным SLO автоматически |
| Manual diagrams / images | Source evidence; proposed model после анализа | Неподписанные guards, скрытые состояния, невозможность доказать эквивалентность изображения парсером |

**Source Processing Map:** каждому существенному фрагменту сопоставить target definition/reference либо явный unresolved/deferred/excluded outcome с основанием. Учитывать fragments, а не только файлы: один источник может разбиваться между UC, Data Schema и specification. Exclusion не разрешает потерять исходник, а defer не означает completed conversion.

**Проверка fidelity:** закрепить source revision/digest; сравнить исходный и новый смысл в обе стороны; выполнить differential/boundary tests там, где есть executable legacy; проверить конфликтующие источники; записать просмотренную область и пробелы. Исчерпывающее сравнение возможно только для конечной доступной области либо в рамках доказанного формального результата. В остальных случаях честно ограничить вывод.

Ontology/index полезны для поиска связанных фрагментов; они не заменяют оригинал при подтверждении спорного правила. При изменении source/policy revision связанные review/evidence пересматриваются согласно действующим правилам, а не считаются вечными.

## 11. Greenfield Usage

Не заполнять каталог форматов целиком. Сначала scope и owners, затем только необходимые требования. Входное пожелание с неизвестным threshold остаётся draft; отсутствие сложной логики не требует создавать DMN, policy engine или state machine.

| Семейство механизма | Когда нужно / optional | Когда не применять | Риск и достаточный старт |
| --- | --- | --- | --- |
| Statement / measured constraint | Есть самостоятельное обязательство/quality target | Другой owner уже определяет тот же смысл | Во всех классах по содержанию; schema/refs обязательны для выбранного контракта |
| Decision / expression | Комбинации условий или вычисление, где prose теряет компактность/однозначность | Единственное простое обязательство без таких вычислений | Обычно не косметическая работа; R1+ с checks, R2/R3 с усиленными boundary/error evidence |
| Policy | Нужно формально задать доступ либо уже существует policy engine | Нет подобной семантики; не заменять им всю бизнес-логику | Auth/protected changes требуют соответствующей risk escalation, не R0-пути |
| State / process | Реальный lifecycle/workflow | Только линейный пользовательский сценарий или статичная CRUD-структура | Класс конкретного изменения; Domain/Navigation/process owner, checks применимого engine |
| SLO | Принят процесс SLI/objectives/windows | Нечисловые NFR или обычный лимит без SLO | По impact; начать с одного действительного objective, не полного SLO-каталога |
| FRET / TLA+ | Требуется проверять temporal/concurrency properties модели | Формализация дороже ценности и нет соответствующих свойств | Чаще R2/R3, но risk сам по себе не требует formal methods |
| Scientific/OCL/SHACL/OSCAL | Уже требуется соответствующая предметная модель | Нет её доменной потребности | Принадлежность домену/модели прежде уровня риска; libraries optional |
| Derived diagrams | Улучшают проверку/обсуждение | Дублируют вручную нормативную логику | Любой класс; генерировать по необходимости |

В репозитории глубина package описана как R0: template+schema; R1: +checks; R2/R3: +examples. Это **не основание игнорировать уже обязательные checks документа**. Иначе сложная формула, ошибочно помеченная R0, обходила бы собственный контракт. Risk class принадлежит work item; смена семантики, ownership или validator требует оценки риска, а не маскируется как formatting.

Есть дополнительная неоднозначность текущего DESCRIPTION: таблица относит auth к R2, а правило контакта с auth/protected data принудительно поднимает до R3. До реализации автоматического routing это нужно согласовать; исследование не исправляет правило самостоятельно. [DESCRIPTION](C:/Users/motio/Documents/ai_pdlc/DESCRIPTION.md:40).

Greenfield readiness определяется нужной задачей: достаточны согласованные применимые требования, проверяемые зависимости и отсутствие блокирующих gaps. Необязательные шаблоны остаются незаполненными. Human Gate не вызывается на каждый допустимый блок; он нужен на границах существующих approvals, изменении ownership/профиля и нерешённом смысле.

## 12. Open-source Implementations and Licenses

Лицензия реализации не лицензирует текст стандарта. Ниже — проверенные источники и ограничения; это не полный аудит всех transitive dependencies будущей поставки. «Коммерчески допустимо» означает разрешённость соответствующей лицензией при соблюдении её условий, а не отсутствие obligations. Бесплатный доступ к PDF сам по себе не разрешает его переработку и распространение.

### Стандарты, спецификации и текст

| Формат / источник | Читать | Использование / копирование текста | Lock-in и предел подтверждения |
| --- | --- | --- | --- |
| EARS, [авторское описание](https://alistairmavin.com/ears/) | Бесплатно | Публичного общего OSS grant на текст не подтверждено; не копировать публикацию в package | Формулировки не требуют сервиса; единого официального semantic engine нет |
| Собственный structured statement/lookup/quality wrapper | Контракт ещё не создан | Лицензия будет зависеть от принятой лицензии framework; это не внешний стандарт | Весь semantic maintenance такого adapter остаётся Synapse |
| DMN / FEEL | OMG spec доступна | В проверенном [DMN 1.5 PDF](https://www.omg.org/spec/DMN/1.5/PDF) разрешена реализация ПО, включая коммерческую; текст защищён, свободной адаптации стандарта нет. Terms нового 1.6 отдельно не подтверждены | Зафиксировать версию; не считать TCK 1.4 доказательством 1.6 |
| UML | [UML 2.5.1 PDF](https://www.omg.org/spec/UML/2.5.1/PDF) доступен | OMG implementation grant и ограничения copyright на документ; не OSS-текст | Tool-specific XMI/extensions создают lock-in |
| BPMN / OCL | [BPMN 2.0.2 PDF](https://www.omg.org/spec/BPMN/2.0.2/PDF) и [OCL 2.4 PDF](https://www.omg.org/spec/OCL/2.4/PDF) доступны | Разрешено создавать/распространять основанное на спецификации ПО; текст copyrighted, ограничены копирование/публикация, перепродажа и изменение. Отдельно оговорены patent risks | Лицензия parser не снимает ограничений документа; платный vendor service не обязателен |
| CEL | [cel-spec](https://github.com/cel-expr/cel-spec) доступен | Apache-2.0; коммерческое применение и адаптация по условиям лицензии | Закрепить extensions/engine profile |
| JSON Logic | Сайт доступен | MIT реализации подтверждён; лицензия всего текста сайта не подтверждена | Engine/port semantics, custom operations |
| MathML / SCXML / SHACL | W3C specs доступны | Соответствующая [W3C Document License](https://www.w3.org/copyright/document-license-2015/) разрешает использование/распространение с условиями, но ограничивает modified technical specifications; это не MIT. Для новых публикаций проверять [редакцию terms](https://www.w3.org/copyright/document-license-2023/) | Реализация не требует платного сервиса; supported subset может отличаться |
| OpenMath | Spec/CD доступны | [IPR](https://openmath.org/documents/openmath-ipr/) разрешает royalty-free реализации, включая коммерческие; текст/CD имеют отдельные copyright terms | Семантика зависит от словарей и evaluator; единого полного runtime нет |
| LaTeX | Документация доступна | Core LaTeX использует [LPPL 1.3c](https://www.latex-project.org/lppl/); это не blanket-license всех manuals/packages | Для требований остаётся presentation-only |
| UCUM | [Стандарт](https://ucum.org/ucum) доступен | [UCUM License 1.1](https://ucum.org/license): no-charge использование в ПО, в том числе коммерческом, с ограничениями на изменение стандарта/notices | Стандарт units имеет отдельную лицензию от Java parser |
| QUDT | RDF vocabulary доступен | [CC-BY-4.0](https://github.com/qudt/qudt-public-repo/blob/main/LICENSE); attribution | Ontology/profile overhead; не готовый calculation engine |
| OPA / Rego | Repo/docs доступны | Apache-2.0 кода и соответствующих project docs | Runtime extensions/data adapters требуют pin |
| Cedar | Code/spec/docs доступны | Apache-2.0, включая [cedar-docs](https://github.com/cedar-policy/cedar-docs/blob/main/LICENSE) | AWS service необязателен; extensions и schema совместимость существенны |
| Casbin | Model format/docs доступны | Apache-2.0 проекта; не отдельный отраслевой стандарт | Policy зависит от model и matcher implementation |
| XACML | [OASIS standard](https://docs.oasis-open.org/xacml/3.0/xacml-3.0-core-spec-os-en.html) доступен | Copyright OASIS: допускаются копии/переводы/комментарии с notices, но не свободное изменение стандарта. Коммерческие OSS реализации существуют | Не смешивать текстовые permissions с IPR выбранного profile |
| XState | Repo/API доступны | MIT реализации; blanket-license текстов сайта Stately отдельно не подтверждена | JS functions/actors могут сделать модель runtime-dependent |
| FRETish | Repo/docs доступны | FRET 3.x Apache-2.0; solver licenses отдельно | Зависимость от formalization/solver versions |
| TLA+ | Книга доступна для чтения/скачивания | [Книга](https://lamport.azurewebsites.net/tla/book.html) copyrighted; [MIT tools](https://lamport.azurewebsites.net/tla/license.html) не лицензируют её перепечатку | Язык не требует сервиса; ограничение — model/tool expertise |
| SEI quality scenarios | Report доступен | CMU copyright; permissions через [SEI](https://www.sei.cmu.edu/legal/request-permission/) | Практику можно исследовать; не выдавать копию пособия за OSS |
| ISO/IEC 25010:2023 | Публичное описание; полный стандарт платный | © ISO, не open-source; не включать текст в package без прав | Taxonomy не требует vendor runtime; приобретение текста отдельно |
| OpenSLO / OpenMetrics | Открытые repositories/specs | Apache-2.0 соответствующих проектов | Диалекты/SDK и telemetry backend могут различаться |
| JSON Schema | Published drafts доступны | Published IETF draft: [IETF Trust/BCP 78](https://json-schema.org/draft/2020-12/json-schema-core), code components BSD; [repo LICENSE](https://github.com/json-schema-org/json-schema-spec/blob/main/LICENSE) содержит BSD-3-Clause/AFL-3.0. Не смешивать редакции | Implementation license отдельно; dialect обязателен |
| OSCAL | Models/docs доступны | [NIST repo](https://github.com/usnistgov/OSCAL/blob/main/LICENSE.md): US public domain / CC0, с указанными notices и правилами обозначения изменений | Не даёт прав на любой включённый внешний control text |
| Mermaid / PlantUML / DOT | Syntax docs доступны | Mermaid MIT code; PlantUML syntax и output описаны в FAQ, software license зависит от сборки; Graphviz EPL-2.0 code. Это не единая лицензия всех текстов сайтов | Результат визуализации не требует hosted service |
| RFC 5545 | RFC доступен | IETF Trust: права на текст ограничены соответствующими notices, code components отдельно BSD; это не MIT всего RFC | ical.js MPL-2.0 отдельно; timezone data/profile и preferred engine ещё требуют выбора |

### Реализации: проверенный срез

Даты ниже — опубликованный release или последняя видимая активность на дату исследования, не обещание поддержки. `push` — сигнал активности репозитория, не объём разработки. Процент unit-test coverage большинства библиотек **не удалось подтвердить**; наличие тестов/TCK не заменяет этот показатель. Наличие CLI означает возможность локального вызова, не готовую интеграцию с Synapse.

| Реализация | Лицензия / язык | Последний подтверждённый release; активность | CLI / offline / embedding | Зрелость и тесты |
| --- | --- | --- | --- | --- |
| [Apache KIE / Drools](https://github.com/apache/incubator-kie) | Apache-2.0 / Java | 10.2.0, 2026-04-28 | Maven/API; local deps; library | DMN validator + engine; [TCK](https://dmn-tck.github.io/tck/index.html) submission: 3388/3437, 3 failed, 46 missing. Это DMN 1.4 suite, не coverage всего кода |
| [FEEL-Scala](https://github.com/camunda/feel-scala) | Apache-2.0 / Scala/JVM | 1.22.1, 2026-09-17 | Library + REPL script; offline; batch adapter нужен | Реальное использование Camunda 7/8; тесты есть, % не подтверждён |
| [cel-go](https://github.com/cel-expr/cel-go) | Apache-2.0 / Go | 0.33.4, 2026-11-17 | Library/REPL; offline | Kubernetes usage + conformance tests; commercial service не нужен |
| [json-logic-js](https://github.com/jwadhams/json-logic-js) | MIT / JS | 2.0.5, 2024-07-09; текущий maintenance cadence не подтверждён | Library, offline; готовый CLI не подтверждён | QUnit tests; broad production evidence не подтверждено |
| [lxml](https://github.com/lxml/lxml) | BSD-3-Clause / Python/Cython | 6.2.1, 2026-11-29 | Library; XML/XSD/RNG offline | Зрелый XML stack; не semantic evaluator MathML; libxml/libxslt имеют отдельные notices |
| [py-openmath](https://github.com/OpenMath/py-openmath) | MIT / Python | GitHub releases не найдены; push 2020-05-22 | Library; offline | Reference/import option; активная поддержка не подтверждена |
| [MathJax](https://github.com/mathjax/MathJax) | Apache-2.0 / JS/TS | 4.1.3, 2026-07-03 | Library/Node local rendering | Mature presentation engine, не расчётный validator |
| [FHIR UCUM Java](https://github.com/FHIR/Ucum-java) | BSD-3-Clause / Java | 1.0.12, 2026-12-03 | Library; offline с definitions | Parser/conversion; UCUM dataset terms отдельно; standalone CLI не подтверждён |
| [QUDT](https://github.com/qudt/qudt-public-repo) | CC-BY-4.0 / RDF/OWL | 3.5.4, 2026-11-23 | Data/model, не engine | Активная ontology; preferred calculation library не подтверждена |
| [OPA](https://github.com/open-policy-agent/opa) | Apache-2.0 / Go | 1.23.0, 2026-11-26; push 2026-12-05 | CLI/library/Wasm; offline при настройке | CNCF Graduated, опубликованные adopters, test tooling |
| [Cedar](https://github.com/cedar-policy/cedar) | Apache-2.0 / Rust | 4.15.0, 2026-11-16; push 2026-12-04 | CLI/library/Wasm; offline | Production AWS Verified Permissions; отдельные validator и evaluator |
| [Cedar SymCC](https://github.com/cedar-policy/cedar/tree/main/cedar-policy-symcc) | Apache-2.0 / Rust + solver | 0.9.1, 2026-11-25 | [Experimental Cedar CLI flavor](https://github.com/cedar-policy/cedar/tree/main/cedar-policy-cli), cvc5; offline dependencies | Symbolic analysis, 0.x — требуется pilot; не часть обычного CLI build |
| [Apache Casbin](https://github.com/apache/casbin) | Apache-2.0 / Go | 3.11.0, 2026-08-20; push 2026-11-25 | Library, отдельные CLI; offline adapters | Adopters/test suites; ports нельзя считать семантически идентичными без проверки |
| [AuthzForce Core](https://github.com/authzforce/core) | Apache-2.0 / Java | 21.2.0, 2026-08-25; push 2026-09-21 | CLI/library; offline | XACML conformance/features и published adopters; profile pin |
| [Qt SCXML](https://doc.qt.io/qt-6/qtscxml-index.html) | LGPL-3.0 / GPL-2.0 / commercial по поставке; C++ | Docs 6.12; точный latest module release не подтверждён; push 2026-12-04 | `qscxmlc` + runtime; offline | Documented conformance limits. Отдельные tools могут иметь GPL-3.0 с exception; выбирать конкретный artifact |
| [Commons SCXML](https://commons.apache.org/proper/commons-scxml/) | Apache-2.0 / Java | Сайт 0.9 / 2.0-SNAPSHOT; современный stable не подтверждён; push 2026-11-30 | Library; offline | Наличие commits не решает вопрос production release readiness |
| [Eclipse UML2](https://github.com/eclipse-uml2/uml2) | EPL-2.0 / Java | 5.6.1, 2026-06-10; push 2026-09-15 | EMF library; offline; universal CLI не подтверждён | Долгоживущий Eclipse model stack; не полный behavioral proof engine |
| [XState](https://github.com/statelyai/xstate) | MIT / JS/TS | 5.33.4, 2026-11-07; push 2026-12-05 | Library; offline | Активный runtime/tests; generic requirements CLI не подтверждён |
| [bpmn-moddle](https://github.com/bpmn-io/bpmn-moddle) | MIT / JS | Точный latest release/activity не подтверждены в срезе | Library; offline | Parser/writer + schema tests; не process execution engine |
| [NASA FRET](https://github.com/NASA-SW-VnV/fret) | Apache-2.0 / JS/Electron | 3.1.0, 2026-03-13; push 2026-04-14 | CLI/UI; offline + solver stack | NASA case studies; native Windows realizability unsupported |
| [TLA+ tools](https://github.com/tlaplus/tlaplus) | MIT / Java | 1.7.4, 2024-08-05; push 2026-12-03 | SANY/TLC CLI; offline | AWS case study; finite-state model checking, не proof arbitrary implementation |
| [OpenSLO Go SDK](https://github.com/OpenSLO/go-sdk) | Apache-2.0 / Go | 0.9.2, 2026-05-20; push 2026-11-17 | Library; offline | Pre-v1 breaking changes; schema/spec differences требуют fixtures |
| [oslo](https://github.com/OpenSLO/oslo) | Apache-2.0 / Go | 0.13.0, 2025-06-29; push 2026-04-07 | CLI validate/fmt; offline | Проверять совместимость с выбранным OpenSLO dialect |
| [Sloth](https://github.com/slok/sloth) | Apache-2.0 / Go | 0.16.0, 2026-04-04; push 2026-10-28 | CLI/library; offline generation | OpenSLO V1Alpha adapter не означает полную v1/v2 поддержку |
| [Prometheus / promtool](https://prometheus.io/docs/prometheus/latest/command-line/promtool/) | Apache-2.0 / Go | Точный latest Prometheus release не подтверждён; OpenMetrics repo push 2026-12-04 | CLI; offline rules/test input | Mature telemetry; не общий NFR engine |
| [Ajv](https://github.com/ajv-validator/ajv) | MIT / TS | 8.20.0, 2026-04-24; push 2026-09-06 | Library; `ajv-cli` — отдельный package; offline refs | Schema tests; нужен выбранный draft и format settings |
| [Eclipse OCL](https://github.com/eclipse-ocl/org.eclipse.ocl) | EPL-2.0 / Java | Точный latest packaged release не подтверждён; push 2026-11-29 | EMF library/tooling; offline | Model ecosystem; universal standalone CLI не подтверждён |
| [pySHACL](https://github.com/RDFLib/pySHACL) | Apache-2.0 / Python | 0.40.2, 2026-10-28; push той же даты | CLI/library; offline graphs | SHACL validation tests; RDF necessity отдельно обосновать |
| [OSCAL models](https://github.com/usnistgov/OSCAL) | Public domain / CC0 + notices; JSON/XML/YAML | 1.2.3, 2026-08-07 | Schemas + NIST-listed tools, offline | Published standard models; не compliance adjudicator |
| [Mermaid](https://github.com/mermaid-js/mermaid) / [CLI](https://github.com/mermaid-js/mermaid-cli) | MIT / TS | Mermaid 12.4.1, 2026-12-01; repo push 2026-12-05 | `mmdc`; offline assets | Mature rendering/GitHub integration; no business proof |
| [PlantUML](https://plantuml.com/en/download) | Default GPL-3.0-or-later; отдельные MIT/Apache/BSD/LGPL/EPL/GPL builds; Java | 1.2026.10; точная дата релиза не подтверждена | Java CLI; offline includes | Mature renderer; features/terms зависят от сборки |
| [Graphviz](https://graphviz.org/license/) | EPL-2.0 / C/C++ | Точный latest release/activity не подтверждены | `dot` CLI/library; offline | Mature graph layout; не state/policy engine |
| [ical.js](https://github.com/kewisch/ical.js) | [MPL-2.0](https://github.com/kewisch/ical.js/blob/main/LICENSE) / JS | [2.2.1, 2025-08-08](https://github.com/kewisch/ical.js/releases/tag/v2.2.1); актуальный maintenance cadence не подтверждён | Library; offline; готовый CLI не подтверждён | RFC 5545 parser/recurrence support; полный conformance не подтверждён |

OSS позволяет локальную работу, но закрытый контур требует **подготовленной поставки**, а не просто клонирования repo: версии и лицензии зависимостей, локальные schemas/CDs/tzdb/solvers, отключённые remote includes/telemetry/version checks, воспроизводимый запуск. Это инженерная обязанность будущей интеграции; здесь она не реализована.

Использовать libraries/CLI предпочтительнее копирования исходников без необходимости. Vendoring допустим только с license/notices выбранных версий и зависимостей; Apache/MIT/BSD не требуют облака, а LGPL/GPL/EPL имеют дополнительные условия распространения. Масштаб lock-in определяется не только лицензией, но и extensions, данными, engine behavior и форматом export.

## 13. Comparison with OpenSpec / Spec Kit / Kiro / HG-SDLC

Правильные названия: **Kiro**, **GitHub Spec Kit**, **OpenSpec**, **Sber HG-SDLC**. Сравнение ограничено requirements и проверками; не всей экосистемой продуктов.

Проверенный срез: OpenSpec 2.3.0 (2026-12-02), main `7413e4142d8e1639f03dd718f654b771cc2b874d`; Spec Kit 1.4.8 (2026-12-04), main `be0c8d65066b576ddf734ea7a58db0b45c0e0b0f`; HG-SDLC GitVerse 2.4.0 (2026-11-19), доступный GitHub mirror `83d7e73be2c6eef0f0e46641712c9356fbe57bc6`; Kiro — текущие docs, единой версии всей документации нет. Возможность в main не приписывается автоматически последнему release. [OpenSpec releases](https://github.com/Fission-AI/OpenSpec/releases), [Spec Kit releases](https://github.com/github/spec-kit/releases), [HG-SDLC releases](https://gitverse.ru/sber/hgsdlc/releases).

### Проверенные механизмы

**OpenSpec.** Master specs и change deltas используют requirements/scenarios в Markdown. Default schema задаёт observable behavior, ошибки и NFR; код валидирует структуру и правила deltas. Custom schema — прежде всего DAG артефактов и templates, не автоматически JSON Schema содержимого каждого requirement. Native validator можно интегрировать, но его ещё нужно написать/подключить. Lifecycle actions как инструкции агенту не равны гарантированному enforcement в CI. [Default schema](https://github.com/Fission-AI/OpenSpec/blob/7413e4142d8e1639f03dd718f654b771cc2b874d/schemas/spec-driven/schema.yaml), [content model](https://github.com/Fission-AI/OpenSpec/blob/7413e4142d8e1639f03dd718f654b771cc2b874d/src/core/schemas/base.schema.ts), [validator](https://github.com/Fission-AI/OpenSpec/blob/7413e4142d8e1639f03dd718f654b771cc2b874d/src/core/validation/validator.ts), [customization](https://github.com/Fission-AI/OpenSpec/blob/7413e4142d8e1639f03dd718f654b771cc2b874d/docs/customization.md).

**Spec Kit.** Feature spec включает functional IDs, prioritized user scenarios, acceptance scenarios, edge cases, entities и measurable success criteria. `analyze`/`converge` задают агентный анализ противоречий и расхождения кода с intent; это не formal proof. Но нельзя описывать современный Spec Kit как «только prompts»: есть YAML workflow runner, shell tasks, human-review gates, resume и runtime hooks. [Spec template](https://github.com/github/spec-kit/blob/be0c8d65066b576ddf734ea7a58db0b45c0e0b0f/templates/spec-template.md), [analyze](https://github.com/github/spec-kit/blob/be0c8d65066b576ddf734ea7a58db0b45c0e0b0f/templates/commands/analyze.md), [converge](https://github.com/github/spec-kit/blob/be0c8d65066b576ddf734ea7a58db0b45c0e0b0f/templates/commands/converge.md), [workflow runner](https://github.com/github/spec-kit/blob/be0c8d65066b576ddf734ea7a58db0b45c0e0b0f/docs/workflows/overview.md), [extension hooks](https://github.com/github/spec-kit/blob/be0c8d65066b576ddf734ea7a58db0b45c0e0b0f/docs/extensions/developing.md).

**Kiro.** Feature workflow связывает requirements, design и tasks; EARS используется для требований. Analyze Requirements ищет неоднозначности и gaps. Correctness properties и property-based testing связываются с acceptance criteria; это реальный verification механизм, но генерация property из текста остаётся анализом, а успешные tests не доказывают completeness. Возможности отличаются между IDE/CLI; описанный PBT workflow относится к IDE. [Feature specs](https://kiro.dev/docs/specs/feature-specs/), [Analyze Requirements](https://kiro.dev/docs/specs/analyze-requirements/), [correctness](https://kiro.dev/docs/specs/correctness/), [hooks](https://kiro.dev/docs/hooks/).

**HG-SDLC.** Проверенный OpenSpec flow включает explore/proposal/deltas/design/tasks/approvals/apply/verify/archive. Node validation проверяет выходные файлы и изменения; это не универсальный semantic validator требований. Command nodes и response schema позволяют интегрировать дополнительные проверки. В Sber `frontend_sdd` уже демонстрируются NFR, routes/guards, data models и OpenAPI/Zod; README отдельно предупреждает, что обычные OpenSpec validate/archive не обрабатывают non-Markdown artifacts. Это прямой пример того, что hybrid native contracts можно добавить и в существующий стек. [Full-cycle flow](https://github.com/npronnikov/hgsdlc/blob/83d7e73be2c6eef0f0e46641712c9356fbe57bc6/docs/aidlc/flows/openspec-full-cycle/1.1/FLOW.yaml), [node validation](https://github.com/npronnikov/hgsdlc/blob/83d7e73be2c6eef0f0e46641712c9356fbe57bc6/docs/spec/execution/node_validation/spec.md), [command contract](https://github.com/npronnikov/hgsdlc/blob/83d7e73be2c6eef0f0e46641712c9356fbe57bc6/backend/src/main/resources/schemas/node-command.schema.json), [Sber frontend_sdd](https://gitverse.ru/sber_id/frontend_sdd).

### Техническая матрица

«Не подтверждено» ниже относится к проверенному стандартному workflow, а не утверждает невозможность расширения продукта.

| Аспект | OpenSpec | Spec Kit | Kiro | HG-SDLC | Synapse Forge сейчас / предложение |
| --- | --- | --- | --- | --- | --- |
| Requirements / scenarios | Markdown requirements + scenarios | Feature spec, FR IDs, user scenarios/AC | EARS requirements, design/tasks | OpenSpec flow + собственные process artifacts | Use Case package существует; Scoped Specification только принцип |
| Decision logic / formulas | Можно записать текстом/таблицей; native engine не подтверждён | Template extension; native engine не подтверждён | Текст/design; универсальный typed engine не подтверждён | Custom artifacts/command integration | Предложены FEEL/DMN profiles; runtime пока нет |
| NFR | В требованиях/constraints | Measurable success criteria | EARS/requirements/design | Есть предметные customization примеры | Предлагается metric/context/method contract; package пока нет |
| State / policy | Custom content/native files через расширение | Custom templates/extension | Design и код; специализированная библиотека contracts не подтверждена | Проектные модели возможны | Сохранить Domain/Navigation/policy owners; adapters не реализованы |
| Master specification | `openspec/specs`, deltas, sync/archive; shared stores | Living Spec как выбираемая convention; единого обязательного system-wide master/delta-merge protocol нет | Persistent feature specs; universal master registry не подтверждён | OpenSpec master в соответствующем flow | Принцип канонических определений, revision pins и rebuildable projection |
| Brownfield | Delta changes относительно existing specs; existing-code workflow | Analyze/converge и обычная работа в existing repo | Импорт существующих материалов, Sync Files | Explore/delta/verify stages | Source Processing Map и L4 fidelity описаны; converter не реализован |
| Structural validation | Реальный parser/schema/imperative validator | Workflow/config/scripts; spec content преимущественно prose | Spec assistance + исполняемые tests/hooks | Workflow/node/file/schema checks | JSON Schema Use Case и checks declarations; общего executor нет |
| Semantic checks | Agent instructions + подключаемые tools | Agent analysis + выполняемые scripts | Analyze Requirements + PBT/test evidence | Agent verify + command nodes | L4 механизм описан; native L2 предлагается |
| Customization | Artifact schema/templates/DAG | Presets/templates/extensions/hooks/workflows | Steering/hooks/tools | Flows/skills/command nodes | Controlled packages и shared validator принцип |
| Лицензия реализации | MIT | MIT | Основной продукт проприетарный; Crew рассматривается отдельно | Apache-2.0 | Требуется проверять каждую будущую dependency; не выводить лицензию из методологии |

OpenSpec shared stores позволяют локальный checkout внешнего Git master repo; consumer copy read-only и не синхронизируется автоматически. Это уже реализованный способ разделения authority и потребления, с которым нужно сравнивать projection-модель Synapse. [Stores](https://openspec.dev/docs/stores).

Spec Kit документирует Living Spec, Flow-back, Flow-forward и Constitution-only как альтернативные стратегии сохранения спецификаций; ни одна не default. `converge` дописывает оставшиеся задачи, но не переписывает spec/plan и не выбирает стратегию baseline. Поэтому было бы неверно считать долговечный canonical spec уникальной возможностью Synapse. [Persisting specifications](https://github.com/github/spec-kit/blob/main/docs/how-to/persisting-specs.md), [Evolving specifications](https://github.com/github/spec-kit/blob/main/docs/how-to/evolving-specs.md).

### Закрытый контур: уточнение конкурентной гипотезы

Локальные Git/CLI, локальная модель и полностью автономная поставка — разные свойства.

- **OpenSpec:** локальные CLI/files; модель предоставляет coding agent. Telemetry и update checks отключаемы (`OPENSPEC_TELEMETRY=0`/`DO_NOT_TRACK`, `OPENSPEC_NO_UPDATE_CHECK`). Полный no-egress всей связки требует проверки агента и tools. [Opt-out](https://github.com/Fission-AI/OpenSpec/blob/main/src/telemetry/opt-out.ts), [update checks](https://github.com/Fission-AI/OpenSpec/blob/main/src/core/version-check.ts).
- **Spec Kit:** уже есть официальная air-gapped установка с переносимыми wheel/dependencies и bundled assets. Модель всё равно определяется выбранным агентом. Поэтому offline installation нельзя заявлять отсутствующей у конкурента. [Air-gapped guide](https://github.com/github/spec-kit/blob/main/docs/install/air-gapped.md), [OpenCode integration](https://github.com/github/spec-kit/blob/main/docs/integrations/opencode.md).
- **Kiro:** PrivateLink даёт приватный путь к AWS, а не on-prem inference. При этом **Kiro Crew уже описывает локальные Ollama/LM Studio через OpenCode/Pi/goose**. Утверждение «Kiro не поддерживает локальные модели» без уточнения продукта неверно. Полный air-gap, отсутствие fallback к KAS у workers и паритет всех Spec/PBT возможностей на локальном harness не подтверждены. [PrivateLink](https://kiro.dev/docs/privacy-and-security/vpc-endpoints/), [Crew local models](https://github.com/kirodotdev/KiroCrew/blob/main/docs/guides/local-and-hosted-models.md), [agent backends](https://kiro.dev/docs/crew/features/agent-backends/).
- **HG-SDLC:** self-hosted runtime запускает локальные ACP agents, включая настраиваемый OpenCode adapter. Это путь к локальному inference, но не доказательство end-to-end offline deployment. Документация ограничивает проверенность интеграций конкретными прогонами. [Coding agents](https://github.com/npronnikov/hgsdlc/blob/master/docs/user-guide/getting-started/coding-agents.md), [runtime settings](https://github.com/npronnikov/hgsdlc/blob/master/docs/user-guide/reference/runtime-settings.md).

Проверяемая конкурентная цель Synapse — работа **всей цепочки** в закрытом контуре с известными ограничениями и качеством локальных моделей. Уникальность самой возможности локального запуска не доказана.

## 14. Competitive Value

| Уровень утверждения | Что обосновано |
| --- | --- |
| **Existing difference** | В локальных принципах Synapse явно описаны ownership, revision-pinned references, Source Processing Map, schema/checks/L4 и typed mechanisms. Это описание подхода; исполнение многих частей ещё отсутствует |
| **Feature gap в проверенных default workflows** | Не подтверждена готовая единая библиотека валидируемых DMN/FEEL/policy/quality profiles с конвертацией Brownfield и общим ownership validation. Это не доказательство отсутствия таких расширений у всех пользователей конкурентов |
| **Potential advantage — гипотеза** | Один executable contract уменьшает повторную интерпретацию арифметики/решений; typed references выявляют сломанные зависимости; impact analysis помогает изменять связанные требования. Выигрыш зависит от правильности входной модели и качества UX |
| **Sustainable advantage — пока не доказано** | Проверенные converters/adapters, корпус legacy edge cases, локальные model evals, стабильная диагностика и меньше времени человека на проверку. Скопировать шаблон легче, чем накопить такую проверенную совместимость |

**Что легко повторяется:** YAML envelopes, разделы EARS/decision/formula, names/IDs, правила prompting, custom workflow и вызов существующего CLI. OpenSpec/Spec Kit уже имеют extension points; именно «ещё один шаблон» не даёт устойчивого преимущества.

**Что требует отдельного engineering layer:** semantic profiles чисел/ошибок/time, native adapters, stable element identities, cross-artifact ownership/version checks, controlled baseline updates, Source Processing Map fidelity и воспроизводимые offline tests. Этот слой может работать и как расширение конкурента; он не обязан требовать собственного orchestration framework.

**Почему это потенциально лучше общего `requirements.md`:** валидатор способен обнаружить конкретный неизвестный ID, несовместимую единицу или ошибку типа без понимания всей прозы. Такой выигрыш в классе детектируемых ошибок следует из контрактов. Утверждение «агенты в целом создают меньше дефектов/быстрее» требует сравнения: дополнительная формальность может увеличить время подготовки и число ошибок конвертации.

Предлагаемый эксперимент, без реализации сейчас:

1. Один корпус задач: mobile CRUD, web integration, pricing/rounding, access policy, stateful workflow, recovery/SLO. Отдельно Greenfield и Brownfield с конфликтующими источниками.
2. Три условия: default competitor workflow; тот же workflow с одинаковыми native validators; Synapse typed pipeline. Зафиксировать модель, compute/time budget и исходные данные.
3. Измерить потерянные/выдуманные требования, ошибочно пройденные проверки, пропущенные затронутые зависимости, дефекты реализации, минуты human review, полную длительность и стоимость. Эталон утверждает человек независимо от сгенерированных тестов.
4. Повторить задачи изменений: rounding policy, доступ, state transition, API version. Проверить не только initial generation, но и drift после нескольких итераций.
5. Решить, даёт ли отдельный framework выигрыш поверх тех же validators, подключённых к OpenSpec/Spec Kit. Если нет, рациональнее переиспользовать их execution layer.

Для закрытого контура преимущество нужно демонстрировать запуском без внешних запросов на выбранных локальных моделях. Open-source format, локальный Git и отсутствие GitHub-сервера сами по себе не подтверждают качество агентов или изоляцию всей цепочки.

## 15. Risks and Complexity Cost

| Риск | Что уменьшает его |
| --- | --- |
| Агент неверно классифицировал смысл до выбора блока | Evidence-linked classification, явный unknown, L4/Human Gate для неоднозначности |
| Много языков увеличивают когнитивную нагрузку и размер context | Маленький Core, один утверждённый профиль на потребность; загружать только применимые контракты |
| Формально валидное, но неверное бизнес-правило | Отдельный source fidelity review и независимый oracle; schema не заменяет approval |
| Дублирование inline/native/prose definitions | Один нормативный элемент; ссылки и генерируемые views; проверка актуальности |
| Переименование/экспорт native model ломает IDs | Stable native IDs, version pins, explicit migration mapping |
| Decimal/null/error semantics расходятся между движками | Pinned dialect + conformance fixtures + boundary/differential tests |
| «Совместимость со стандартом» преувеличена | Матрица supported subset; неизвестная операция не pass; DMN 1.4 TCK не сертифицирует 1.6 |
| Метрика формально корректна, но измеряет не то | Metric ownership, environment/workload/window, L4 validity of measurement |
| Solver/перебор зависает или исчерпывает память | Явные bounds/resource limits; unknown сохраняется как незавершённая проверка |
| Raw Brownfield code/scripts исполняются при импорте | Parsing как данные; only approved adapters, isolated evaluation и фиксированные capabilities |
| «Offline» незаметно использует downloads/includes/telemetry | Локальные dependencies, запрет внешнего разрешения refs, проверка запуска без сети |
| Policy error разрешает доступ | Явный error contract, negative/error cases, enforcement verification; default-deny отдельно недостаточен |
| XML/модели дают шумные diffs | Стабильная сериализация, element-level diff; нельзя менять порядок там, где он семантический |
| Проверки и implementation сгенерированы из одной ошибочной интерпретации | Независимые source/requirement review и эталонные примеры; PBT не исправляет неверный oracle |
| Rules/template становятся вторым framework в framework | Новый профиль только при доказанном отсутствии подходящего; переиспользовать engine, не писать свой |
| Governance задерживает простые изменения | Проверять affected scope; не требовать все шаблоны и все языки; risk gates по work item |

Самая дорогая часть — не YAML Schema, а поддержка семантики между версиями, recovery исходного смысла и проверка изменений. Поэтому разумный первый результат — небольшой работающий вертикальный срез, а не каталог десятков незапущенных adapters.

## 16. Recommendation

### Предлагаемый следующий шаг после обсуждения

| Действие | Содержание |
| --- | --- |
| **Использовать** | Существующие canonical ownership, pins, Source Processing Map, L0–L4; два простых content contracts и общий механизм native references |
| **Адаптировать** | EARS как необязательный стиль; SEI quality scenario как подсказку elicitation; JSON Schema как оболочку, native validators как adapters |
| **Не использовать** | Свой универсальный formula/rule DSL; diagram-as-code как доказательство поведения; незаметные defaults; одинаковое требование в нескольких owners |
| **Отложить** | Общий каталог всех engines, новые document types, formal methods по умолчанию, обязательную ontology на все блоки |
| **Проверить экспериментом** | FEEL vs сохранённая legacy arithmetic; ограниченный DMN vs typed lookup; качество source mapping; затраты локальной модели и человека; выигрыш относительно customized OpenSpec/Spec Kit |

Первый пилот целесообразно ограничить: одно обычное требование, один quality target, один расчёт с rounding/null и одна таблица с overlap/no-match. Проверить исходник → proposed definition → checks → review → связанная Story/AC → test evidence → изменение правила. Состояния, API и data shape должны при этом оставаться у своих owners. Это предложение состава эксперимента, не поручение на реализацию и не утверждённый package.

### Ответы на обязательные открытые вопросы

| Вопрос | Ответ / статус |
| --- | --- |
| EARS обязателен? | Нет. Полезен для отдельных обязанностей; не универсальная семантическая модель |
| Что не следует представлять только EARS? | Арифметику с точностью/округлением, комбинационные решения, полный lifecycle, formal temporal properties, data/API structure. Пояснение EARS допустимо по ссылке |
| DMN или lightweight table? | DMN обоснован для решений с нужной семантикой hit policies. Ограниченный lookup может быть легче. Выбор базового профиля **unresolved до пилота**, без собственного общего rule engine |
| Нужен отдельный formula DSL? | Собственный — нет. Существующий expression language — да, когда есть расчёты; FEEL первый кандидат, не утверждённый default |
| Где states и граница Domain/Specification? | Lifecycle/structural invariant/definition атрибута — Domain. Отдельная изменяемая политика — Scoped Specification. Ссылки между ними; спорный scope проходит Gate |
| Как temporal rules? | Простой предел — measured constraint; calendar recurrence — профиль RFC 5545; temporal logic — FRET/формальная модель по реальной потребности; concurrency design — Architecture/TLA+ |
| Как NFR? | Объект, критерий, условия и verification; metric owner по ссылке. OpenSLO только для соответствующих SLO. Qualitative проверка допустима |
| Какие policy languages? | Сохранить существующий совместимый. Cedar для application authorization; OPA для general policies; Casbin/XACML для соответствующего окружения. Ни один не обязателен всем проектам |
| Что полностью валидируется L0–L2? | Соответствие конкретному формальному контракту в поддержанном профиле; конечная таблица при полном переборе. Полнота бизнес-требований — нет |
| Что требует L4? | Всякая новая/существенно изменённая семантика и Brownfield mapping; глубина review по scope/риску. Даже model checking не выбирает правильные assumptions |
| Что reference, а не embed? | Многоэлементные DMN/SCXML/BPMN/UML/policy/TLA/OSCAL и уже существующие API/data models. Малое expression может быть inline |
| Диаграмма canonical? | Native semantic model может быть; Mermaid/PlantUML/DOT как единственная семантика — не рекомендуется. Rendered diagram — view |
| Несколько representations? | Да, при одном нормативном и остальных derived/reference. Независимые обязательства получают отдельные IDs |
| Как избежать нескольких истин? | Owner index из definitions, schema definition boundaries, pinned refs, deterministic links и semantic duplicate review |
| Core покрывает 80–90%? | **Не подтверждено.** Нужны corpus и критерий coverage без потери смысла |
| Какие блоки только Brownfield/high-risk? | Строго таких нет: смысл важнее origin/risk. Preservation особенно нужен Brownfield; formal methods чаще оправданы сложностью/ценой ошибки |
| Чем лучше `spec.md`? | Больше классов автоматически обнаруживаемых формальных ошибок и точных зависимостей; общий выигрыш качества/скорости пока гипотеза |
| Может OpenSpec повторить? | Формат/шаблоны — легко; общий проверенный semantic integration layer требует engineering, но тоже подключаем |
| Цена сложности? | Engines, profiles, native identities, cross-version tests, local distribution, onboarding. Измерять полной стоимостью подготовки/изменения/проверки |
| Что согласовать в Synapse до package? | Native binding и хранение authoritative source; scope одного owner; minimum readiness; AC/verification terminology; неоднозначность auth R2/R3; формат supported profiles |

**Итог исследования:** typed composition целесообразна как ограниченная библиотека проверяемых представлений с сохранением владельцев. Оснований заранее обещать превосходство над конкурентами, полную конвертацию любых источников или отсутствие hallucinations нет. Архитектурные решения, шаблоны, schemas и dependencies этим отчётом не утверждаются и не изменяются.

Проверка неизменности: состав и SHA-256 всех 60 файлов репозитория вне `.git` совпали до и после исследования; добавленных, удалённых и изменённых файлов нет. Создан только этот research output вне репозитория. Git-команды и установка зависимостей не выполнялись.



