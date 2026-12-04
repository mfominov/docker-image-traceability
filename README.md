# Docker image traceability

Один Node.js/Express-сервис, два Docker-образа: с image labels и без добавления labels.
Runtime — обычный `node:22.22.0-bookworm-slim`. Код приложения лежит в [app/](app/).

## Как работает

1. Два pipeline — [with-labels.yml](.github/workflows/with-labels.yml) и [without-labels.yml](.github/workflows/without-labels.yml) — собирают разные targets одного [Dockerfile](docker/Dockerfile).
2. Job **Build + Push** собирает образ, публикует его в GHCR и передаёт registry digest через job output.
3. После него параллельно запускаются три независимых job: **Syft**, **Grype**, **Trivy**. У каждого собственный раннер; инструмент скачивает образ из GHCR по полученному digest и выводит лейблы из своего JSON через `cat | jq`.

В общем workflow [_image.yml](.github/workflows/_image.yml) Syft и Grype используют источник `registry:`, Trivy — `--image-src remote`. Общего Docker archive и `docker save` нет. Сканерам передаётся Docker config после login в GHCR; локальный Docker socket им не подключается.

Образы публикуются в `ghcr.io/mfominov/docker-image-traceability/{with-labels,without-labels}`.
Тег — `run-<run_id>-<attempt>`; digest сохраняется в `reports/image.txt`.
Обе сборки используют один исходный код и lock-файл; побитовое равенство независимо собранных слоёв не проверяется.

## Где смотреть

В GitHub Actions открыть нужный pipeline. На графе будут четыре job:

- **Build + Push** — сборка и публикация;
- **Syft** — SBOM и вывод лейблов;
- **Grype** — vulnerability report и вывод лейблов;
- **Trivy** — SBOM и вывод лейблов.

Каждый сканер зависит только от **Build + Push**. Его ошибка не блокирует остальные сканеры.
Внутри scanner job открыть шаг **pull from GHCR and show labels** с названием инструмента.
Сырые файлы сохраняются отдельно: `reports-<variant>-syft`, `reports-<variant>-grype`, `reports-<variant>-trivy`, где variant — `with-labels` или `without-labels`.

Те же команды после скачивания artifact:

```bash
cat reports/syft.sbom.json | jq '.source.metadata.labels // {}'

cat reports/grype.json | jq '.source.target.labels // {}'

cat reports/trivy.sbom.json | jq '[.metadata.component.properties[]? |
  select(.name | startswith("aquasecurity:trivy:Labels:"))]'
```

Команды запускаются из каталога, содержащего `reports/`. Если artifact распакован непосредственно в текущий каталог, убрать префикс `reports/`.

В варианте с лейблами вывод содержит ссылки на репозиторий и сборку, commit SHA, версию, распространителя и лицензию.
В контрольном варианте этих лейблов проекта нет; собственные лейблы базового образа, если они есть, могут остаться.
Grype генерирует vulnerability report, а Syft и Trivy в этом примере — SBOM.

## Лейблы

| Лейбл | Значение |
|---|---|
| `org.opencontainers.image.title` | Название проекта |
| `org.opencontainers.image.source` | URL этого репозитория |
| `org.opencontainers.image.revision` | Commit SHA |
| `org.opencontainers.image.version` | `git-<SHA>` |
| `org.opencontainers.image.vendor` | `mfominov` |
| `org.opencontainers.image.licenses` | `Apache-2.0` для проекта |
| `io.github.docker-image-traceability.build.url` | URL запуска GitHub Actions |

## Запуск

Push в `main` запускает оба pipeline. Их также можно запускать отдельно через **Actions → Run workflow**.

## Инструменты

| Инструмент | Версия |
|---|---|
| Syft | 1.57.2 |
| Grype | 0.122.1 |
| Trivy | 0.77.0 |

BuildKit SBOM/provenance attestations отключены, чтобы показать именно image config labels.
Лейблы помогают связать образ с исходниками и CI, но содержат утверждения сборщика и сами по себе не доказывают подлинность происхождения.

[Текст обоснования](docs/problem-statement.md).

## Источники

- [OCI Image Specification 1.1.1: конфигурация образа](https://github.com/opencontainers/image-spec/blob/v1.1.1/config.md#example) и [стандартные ключи метаданных](https://github.com/opencontainers/image-spec/blob/v1.1.1/annotations.md#pre-defined-annotation-keys).
- [Dockerfile reference: LABEL](https://docs.docker.com/reference/dockerfile/#label).
- [Docker: автоматическое формирование tags и labels в GitHub Actions](https://docs.docker.com/build/ci/github-actions/manage-tags-labels/).
- [GitHub: связь контейнерного образа с репозиторием через source label](https://docs.github.com/en/packages/learn-github-packages/connecting-a-repository-to-a-package#connecting-a-repository-to-a-container-image-using-the-command-line).
- [Поддержка метаданных в Syft, Grype и Trivy и проверенные прогоны](docs/problem-statement.md#основание-рекомендации).
- [Хабр, раздел 9.1: metadata labels](https://habr.com/ru/articles/1041784/) — дополнительный практический материал.

Лицензия — Apache-2.0. Атрибуция исходного примера — в [NOTICE](NOTICE).
