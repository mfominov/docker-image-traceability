# Docker image traceability

Воспроизводимый A/B-эксперимент: одинаковое Node.js/Express-приложение, одинаковые файловые слои, два образа — с метаданными происхождения и без добавления этих метаданных.

Цель — проверить, какие сведения о репозитории, коммите и запуске CI доступны непосредственно из образа и сохраняются в SBOM/отчётах Syft, Grype и Trivy после публикации в GHCR.

**Статус:** [реальный прогон 4 декабря 2026 успешно завершён](https://github.com/mfominov/docker-image-traceability/actions/runs/47294920191). Все 12 лейблов извлечены из Syft JSON/CycloneDX, Grype JSON и Trivy JSON/CycloneDX/SPDX. В Syft SPDX извлечено 0/12. Файловые слои, runtime config без Labels и состав пакетов совпали. [Результаты и digest образов](docs/experiment-result.md); [скачать сырые отчёты](https://github.com/mfominov/docker-image-traceability/actions/runs/47294920191/artifacts/15820474032).

## Почему это нужно

Обнаружить уязвимый пакет недостаточно: нужно понять, где исправлять исходники, какой процесс пересоберёт образ и какой коммит попал в конкретный артефакт. Digest однозначно идентифицирует содержимое, но сам по себе не содержит ссылку на Git-репозиторий или запуск CI. Лейблы позволяют переносить эти ссылки вместе с образом и извлекать их при инвентаризации и анализе SBOM.

Полный текст для обсуждения и внедрения: [проблематика и обоснование](docs/problem-statement.md).

Основа эксперимента — рекомендация [раздела 9.1 статьи о Dockerfile на Хабре](https://habr.com/ru/articles/1041784/). Исходный пример взят из [ex-devops-team/distroless/apps/nodejs](https://github.com/ex-devops-team/distroless/tree/e6545cc306f4dc3ed03c69ec366a91931c8737b2/apps/nodejs). Весь код скопирован в [`app/`](app/): `server.js`, `package.json`, `package-lock.json`, ESLint-конфигурация и unit tests. CI собирает приложение из этого репозитория и не скачивает соседний репозиторий. Это небольшой HTTP-сервис с `/health`, а не официальный Docker-образ `hello-world`.

## Как устроен эксперимент

1. `experiment.yml` использует локальный каталог `app/`, запускает ESLint и unit tests, один раз собирает distroless-приложение для `linux/amd64` и сохраняет Docker archive с контрольной суммой.
2. Два отдельных reusable pipeline — `without-labels.yml` и `with-labels.yml` — получают один и тот же архив и переупаковывают его через разные targets общего Dockerfile.
3. Каждый pipeline публикует свой образ в GHCR. Теги содержат `run_id` и `run_attempt`; последующие операции используют полученный registry digest.
4. Образ скачивается из GHCR по digest. Из него сохраняются конфигурация, manifest и архив; запускается smoke-проверка `/health`.
5. Syft генерирует native SBOM, CycloneDX и SPDX; Grype сканирует образ и отдельно Syft SBOM; Trivy создаёт vulnerability JSON, CycloneDX и SPDX.
6. Проверяющий скрипт открывает исходные JSON, извлекает лейблы и формирует сравнение. Сырые отчёты сканеров не обогащаются данными из CI.

Общая реализация `_variant.yml` гарантирует одинаковые команды и версии инструментов в обоих pipeline. Разница заключена в target `with-labels` и его build arguments.

Контрольный образ **не получает лейблы этого проекта**. Если у базового runtime есть собственные лейблы, они сохраняются в обеих ветках и видны в отчёте. Это не подменяется утверждением, что у контрольного образа всегда полностью пустой `Labels`.

BuildKit SBOM/provenance attestations отключены в обеих ветках для изоляции эксперимента. Названия image tags не содержат commit SHA; соответствие всё равно известно из внешнего контекста GitHub Actions. Эксперимент проверяет доступность сведений внутри артефакта при отсутствии этого контекста.

## Запуск в GitHub

После загрузки файлов в публичный репозиторий `mfominov/docker-image-traceability`:

1. Открыть **Actions → Image traceability experiment → Run workflow**. Push в `main` также запускает эксперимент.
2. Дождаться двух pipeline и job `comparison`.
3. Открыть **Summary**: таблицы с доступностью метаданных, идентичностью слоёв и значениями source/revision/build URL.
4. Скачать artifact `traceability-comparison`, открыть `comparison.md`, затем соответствующие сырые SBOM/JSON.

Используется стандартный `GITHUB_TOKEN` с `contents: read` и `packages: write`; отдельный PAT не нужен. Если namespace уже содержит одноимённые GHCR packages, у репозитория должен быть доступ на запись к ним.

Образы:

```text
ghcr.io/mfominov/docker-image-traceability/without-labels:run-<run_id>-<attempt>
ghcr.io/mfominov/docker-image-traceability/with-labels:run-<run_id>-<attempt>
```

Публичность GitHub-репозитория не гарантирует публичность новых GHCR packages. Для анонимного просмотра образов нужно отдельно сделать packages публичными. Выполнение самих pipeline использует аутентификацию.

## Где открывать лейблы

Пути подтверждены чтением исходников закреплённых версий; фактическое сохранение проверяется pipeline. Отсутствие ожидаемых метаданных в обязательных форматах завершает эксперимент ошибкой.

| Файл в каталоге варианта | Что это | Поле с лейблами |
|---|---|---|
| `inspect.json` | Конфигурация скачанного образа | `[0].Config.Labels` |
| `syft.json` | Нативный Syft SBOM | `source.metadata.labels` |
| `syft.cdx.json` | Syft CycloneDX | `metadata.properties[]`, префикс `syft:image:labels:` |
| `syft.spdx.json` | Syft SPDX | Сохранение произвольных лейблов не предполагается; результат фиксируется отдельно |
| `grype-image.json` | Grype vulnerability report по образу | `source.target.labels` |
| `grype-sbom.json` | Grype vulnerability report по Syft SBOM | `source.target.labels` |
| `trivy.json` | Trivy vulnerability report | `Metadata.ImageConfig.config.Labels` |
| `trivy.cdx.json` | Trivy CycloneDX | `metadata.component.properties[]`, префикс `aquasecurity:trivy:Labels:` |
| `trivy.spdx.json` | Trivy SPDX | `packages[].annotations[].comment`, префикс `Labels:` |

**Grype — сканер уязвимостей, его native JSON не является SBOM.** Наличие лейблов в нём показывает сохранение контекста образа в отчёте сканирования и при обработке Syft SBOM.

Примеры открытия скачанных артефактов:

```bash
jq '.source.metadata.labels' with-labels/syft.json
jq '.metadata.properties[]? | select(.name | startswith("syft:image:labels:"))' with-labels/syft.cdx.json
jq '.source.target.labels' with-labels/grype-sbom.json
jq '.Metadata.ImageConfig.config.Labels' with-labels/trivy.json
jq '.metadata.component.properties[]? | select(.name | startswith("aquasecurity:trivy:Labels:"))' with-labels/trivy.cdx.json
jq '.packages[].annotations[]? | select(.comment | startswith("Labels:"))' with-labels/trivy.spdx.json
python3 scripts/report.py compare .
sha256sum --check SHA256SUMS
```

Последние две команды выполняются из распакованного artifact; для Python-команды нужно указать путь к `report.py` из checkout. Проверку checksum лучше выполнить до повторной генерации отчёта.

## Набор лейблов

| Лейбл | Назначение |
|---|---|
| `org.opencontainers.image.source` | Репозиторий с рецептом упаковки и pipeline |
| `org.opencontainers.image.revision` | Полный commit SHA рецепта упаковки |
| `org.opencontainers.image.created` | Время общей сборки приложения, UTC |
| `org.opencontainers.image.version` | Версия экспериментального пакета `git-<packaging SHA>` |
| `org.opencontainers.image.title` / `description` | Идентификация назначения образа |
| `org.opencontainers.image.documentation` | Документация проекта |
| `org.opencontainers.image.vendor` | Распространитель образа |
| `org.opencontainers.image.licenses` | Лицензия проекта и upstream-приложения; лицензии зависимостей учитываются отдельно |
| `io.github.docker-image-traceability.build.url` | Запуск и попытка GitHub Actions |
| `io.github.docker-image-traceability.upstream.source` | Исходный репозиторий приложения |
| `io.github.docker-image-traceability.upstream.revision` | Зафиксированный upstream commit SHA |

OCI-ключи используются как image config labels (`Dockerfile LABEL`). Это не Kubernetes labels, не Docker container labels и не отдельные OCI manifest/index annotations. Поскольку репозиторий переупаковывает чужое приложение, packaging revision и upstream revision показаны раздельно.

## Критерии успешности

- У двух образов совпадают непустые RootFS diff IDs, registry layer descriptors и runtime config за исключением Labels.
- Config IDs различаются; manifest каждого образа ссылается на config ID скачанного образа.
- Нативные отчёты сканеров содержат тот же config ID.
- Syft показывает одинаковый набор `(type, name, version, purl)` компонентов.
- Контрольный образ не содержит лейблов эксперимента, treatment сохраняет все ожидаемые значения и исходные лейблы базы.
- Обязательные представления сохраняют точные значения; Syft SPDX исследуется отдельно, без требования искусственно добавить метаданные.
- Обе smoke-проверки проходят с одинаковым ответом; версии контейнеров сканеров совпадают.

Равенство числа CVE не используется как критерий: базы уязвимостей могут обновляться независимо. Версии инструментов, resolved image IDs/digests и сведения о базах сохраняются рядом с отчётами.

## Воспроизводимость и ограничения

Код в `app/` скопирован из upstream revision `e6545cc306f4dc3ed03c69ec366a91931c8737b2`; эта ссылка нужна для атрибуции, загрузки upstream во время CI нет. Текущая версия исходников приложения определяется commit SHA этого репозитория. Контрольные суммы локальных файлов сохраняются в `application-sources-sha256.txt`. Node builder и distroless runtime разрешаются в digest один раз для общего base; эти ссылки сохраняются в `build-inputs.json`. Внутри одного A/B-прогона база идентична. Повторный запуск в другую дату может получить обновлённый distroless runtime и базы CVE: побитовая воспроизводимость между датами не заявляется.

Syft `1.57.2`, Grype `0.122.1`, Trivy `0.77.0` закреплены по версиям; каждый job запускает сканеры по локальному image ID после pull и сохраняет digest контейнера инструмента. GitHub Actions закреплены на полных commit SHA.

Эксперимент показывает практическую пользу self-contained metadata. Лейблы — утверждения сборщика: их можно записать с ложными значениями. Они не являются криптографическим доказательством происхождения и не заменяют подпись, provenance или SLSA. Внешняя база соответствий digest → source/commit/build тоже может обеспечивать traceability без лейблов.

Приложение намеренно взято с историческими зависимостями upstream: отчёт может содержать CVE. Это демонстрационный стенд, автоматическое развёртывание в Kubernetes не выполняется.

## Локальная проверка кода

```bash
python3 -m unittest discover -s tests -v
bash -n scripts/prepare.sh scripts/variant.sh scripts/scan.sh
yamllint -d '{extends: relaxed, rules: {line-length: disable}}' .github/workflows
```

Тестовые fixtures синтетические и проверяют только логику анализатора. Они не заменяют реальный запуск Docker и сканеров. Скрипты запускаются через Bash 4+; CI использует Ubuntu 24.04. Нужны Docker с Buildx, Git, jq, Python 3 и доступ к GitHub, GHCR, Docker Hub, GCR и базам CVE. Локальный `variant.sh` также публикует образы; для проверки без публикации достаточно приведённых команд тестирования.

## Ссылки

- [Хабр: раздел 9.1, metadata labels](https://habr.com/ru/articles/1041784/).
- [Исходное Node.js-приложение](https://github.com/ex-devops-team/distroless/tree/e6545cc306f4dc3ed03c69ec366a91931c8737b2/apps/nodejs).
- [OCI: определённые ключи метаданных](https://github.com/opencontainers/image-spec/blob/main/annotations.md).
- [Syft 1.57.2: ImageMetadata](https://github.com/anchore/syft/blob/v1.57.2/syft/source/image_metadata.go).
- [Syft 1.57.2: перенос labels в CycloneDX](https://github.com/anchore/syft/blob/v1.57.2/syft/format/common/cyclonedxhelpers/to_format_model.go).
- [Trivy 0.77.0: labels как SBOM properties](https://github.com/aquasecurity/trivy/blob/v0.77.0/pkg/sbom/io/encode.go).
- [Trivy 0.77.0: properties в SPDX annotations](https://github.com/aquasecurity/trivy/blob/v0.77.0/pkg/sbom/spdx/marshal.go).

Код проекта распространяется по Apache-2.0. Приложение и проверки включены в `app/` из указанной upstream-ревизии; см. [NOTICE](NOTICE).
