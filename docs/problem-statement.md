# Зачем добавлять лейблы происхождения в Docker-образы

При разборе CVE, инвентаризации и расследовании инцидентов нужно понимать, из какого репозитория и коммита получен образ и где находится его сборка. Digest идентифицирует содержимое, но сам по себе не сообщает эти ссылки. Без метаданных связь приходится восстанавливать через CI, registry, внешнюю базу соответствий или знания команды.

Image labels позволяют переносить сведения о source, revision и build URL вместе с образом. Если генератор сохраняет их в SBOM или отчёте сканирования, инженер получает контекст происхождения рядом со списком компонентов и уязвимостей.

## Основание рекомендации

Рекомендация опирается на OCI Image Specification, официальную документацию Docker и GitHub, реализацию используемых сканеров и практические материалы.

| Источник | Что подтверждает |
|---|---|
| [OCI Image Specification 1.1.1: Image Configuration](https://github.com/opencontainers/image-spec/blob/v1.1.1/config.md#example) | В конфигурации образа предусмотрен объект `Labels`. В примере самой спецификации в нём указаны URL Git-репозитория и commit SHA: `com.example.project.git.url` и `com.example.project.git.commit`. |
| [OCI Image Specification 1.1.1: Pre-Defined Annotation Keys](https://github.com/opencontainers/image-spec/blob/v1.1.1/annotations.md#pre-defined-annotation-keys) | Определены значения стандартных ключей: `org.opencontainers.image.source` — URL исходного кода, `revision` — ревизия исходников, `version` — версия ПО. |
| [Dockerfile reference: LABEL](https://docs.docker.com/reference/dockerfile/#label) и [Docker: Using Tags and Labels to Manage Docker Image Sprawl](https://www.docker.com/blog/docker-best-practices-using-tags-and-labels-to-manage-docker-image-sprawl/#using-labels) | `LABEL` добавляет метаданные в образ, которые читаются через `docker image inspect`. Docker рассматривает лейблы как способ идентификации образа и рекомендует ключи пространства `org.opencontainers.image`. |
| [Docker: Manage tags and labels with GitHub Actions](https://docs.docker.com/build/ci/github-actions/manage-tags-labels/) | Официальный пример Docker показывает автоматическое формирование и применение OCI labels из событий GitHub в процессе сборки и публикации. |
| [GitHub: Connecting a repository to a container image](https://docs.github.com/en/packages/learn-github-packages/connecting-a-repository-to-a-package#connecting-a-repository-to-a-container-image-using-the-command-line) | GitHub документирует использование `org.opencontainers.image.source` для связи контейнерного пакета с репозиторием. Это конкретное применение метаданных платформой registry. |
| [Syft 1.57.2: ImageMetadata](https://github.com/anchore/syft/blob/v1.57.2/syft/source/image_metadata.go#L19) и [Grype 0.122.1: source presenter](https://github.com/anchore/grype/blob/v0.122.1/grype/presenter/models/source.go#L38) | Модель Syft содержит поле `labels`; Grype помещает метаданные образа в `source.target`. Это подтверждает поддержку метаданных в нативных JSON этих версий. |
| [Trivy 0.77.0: SBOM encoder](https://github.com/aquasecurity/trivy/blob/v0.77.0/pkg/sbom/io/encode.go#L113) | Реализация явно переносит image labels в свойства SBOM с префиксом `Labels:`; в CycloneDX они выводятся с пространством имён `aquasecurity:trivy:`. |
| [Anchore: Output Formats](https://oss.anchore.com/docs/guides/sbom/formats/#faq) | Документация предупреждает, что разные форматы SBOM сохраняют разный объём метаданных. Поэтому сохранение лейблов нужно проверять для конкретного генератора и формата. |
| [Хабр: Best Practices по Dockerfile, раздел 9.1](https://habr.com/ru/articles/1041784/) | Практическая рекомендация добавлять metadata labels и пример Dockerfile с ключами source, version, vendor и licenses. |

Поле `Labels` в OCI опционально: спецификация не требует заполнять source и revision в каждом образе. Стандарт задаёт механизм метаданных и значения ключей; их использование в шаблонах сборки является инженерной рекомендацией.

В этом проекте используются image config labels, задаваемые через Dockerfile `LABEL`. OCI manifest/index annotations — отдельное место хранения метаданных; одинаковые имена ключей не делают эти представления взаимозаменяемыми. Ключ `io.github.docker-image-traceability.build.url` является расширением проекта; OCI не определяет его значение.

## Проверка на данном примере

В [docker-image-traceability](https://github.com/mfominov/docker-image-traceability) это показано на двух вариантах одного Node.js-приложения: с лейблами и без их добавления. Оба pipeline собирают образ на обычном Node.js Debian slim и публикуют его в GHCR в job **Build + Push**. Затем отдельные job **Syft**, **Grype** и **Trivy** параллельно скачивают опубликованный образ из registry по digest. Последние команды открывают полученные JSON через `cat | jq` и показывают только поля с лейблами.

Проверенные прогоны для реализации с четырьмя job:

- [С лейблами](https://github.com/mfominov/docker-image-traceability/actions/runs/47303002526): вывод содержит source, revision и build URL.
- [Без добавления лейблов](https://github.com/mfominov/docker-image-traceability/actions/runs/47303002662): соответствующие поля проекта отсутствуют; фильтры показывают `{}` или `[]`.

Проверенный commit — `81f3c726b5f93000ccc4a422b74ac92bdef368e0`; версии — Syft 1.57.2, Grype 0.122.1, Trivy 0.77.0. Сырые JSON и digest образа сохранены в artifacts каждого scanner job. Для проверки достаточно сопоставить вывод двух pipeline и открыть эти отчёты. Grype в этом примере создаёт vulnerability report, а Syft и Trivy — SBOM.

## Границы выводов и применение

Лейблы содержат утверждения сборщика: они помогают traceability, но не заменяют подпись или проверяемый provenance. Без лейблов traceability тоже возможна, если поддерживается внешняя связь digest → source/commit/build.

Предлагается автоматически добавлять source, revision и build URL в шаблоны сборки образов. Обоснование состоит из трёх частей: стандартные значения метаданных определены OCI, их применение поддерживают Docker и registry, а сохранение в выбранных отчётах подтверждается воспроизводимым примером.
