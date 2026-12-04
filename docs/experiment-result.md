# Предыдущий результат — runtime distroless

Текущая сборка переведена на `node:22.22.0-bookworm-slim`. Результат ниже относится к предыдущей версии; после повторного прогона сводка будет обновлена.

Эксперимент [успешно выполнен в GitHub Actions](https://github.com/mfominov/docker-image-traceability/actions/runs/47294920191), attempt 1. Проверенный commit: `a6ca231effecc952fbece1e5c7040ad484bb3335`.

Проверена версия, в которой весь исходный код Node.js-приложения, package-lock.json, ESLint и unit tests включены в `app/`. CI собирает приложение из этого репозитория и не скачивает соседний репозиторий. Поля `upstream.*` обозначают только историческое происхождение скопированного примера; текущий код определяется source/revision этого репозитория.

Инструменты: Syft 1.57.2, Grype 0.122.1, Trivy 0.77.0. Обе ветки сборки и итоговая проверка завершились успешно.

[Сырые SBOM, vulnerability reports, конфигурации образов, контрольные суммы файлов app/ и comparison.md — artifact traceability-comparison](https://github.com/mfominov/docker-image-traceability/actions/runs/47294920191/artifacts/15820474032). Размер ZIP: 1 580 211 байт; SHA-256 ZIP из журнала загрузки: `d79a01b544c7f1301782c9ed2ca92b44afb7318e9b02741df5116cca5ec6b1a3`. Срок хранения artifact — 90 дней; эта сводка сохранена в Git.

Ниже — содержимое автоматически сформированного comparison.md из журнала job comparison, без временных префиксов GitHub. Таблица отражает извлечённые значения, а не только наличие ключей. Все 12 проверок A/B прошли. Syft SPDX показал 0 из 12 лейблов, поэтому нельзя переносить вывод о сохранении метаданных на любой формат SBOM.

## Доказательство traceability через image labels

Отчёт получен из опубликованных образов, скачанных из GHCR по digest.

| Проверка | Результат |
|---|---|
| `same_nonempty_rootfs_diff_ids` | PASS |
| `same_registry_layer_descriptors` | PASS |
| `same_runtime_config_except_labels` | PASS |
| `different_config_ids` | PASS |
| `different_registry_references` | PASS |
| `same_syft_package_inventory` | PASS |
| `same_expected_metadata` | PASS |
| `control_has_no_project_labels` | PASS |
| `treatment_retains_inherited_labels` | PASS |
| `exact_label_delta` | PASS |
| `same_smoke_response` | PASS |
| `same_scanner_images` | PASS |

| Отчёт | Без лейблов | С лейблами |
|---|---|---|
| inspect.json | 0/12 | 12/12 |
| syft.json | 0/12 | 12/12 |
| syft.cdx.json | 0/12 | 12/12 |
| syft.spdx.json | 0/12 | 0/12 |
| grype-image.json | 0/12 | 12/12 |
| grype-sbom.json | 0/12 | 12/12 |
| trivy.json | 0/12 | 12/12 |
| trivy.cdx.json | 0/12 | 12/12 |
| trivy.spdx.json | 0/12 | 12/12 |

| Вопрос | Без лейблов: поле в конфигурации | С лейблами: извлечённое значение |
|---|---|---|
| Где рецепт сборки? | отсутствует | https://github.com/mfominov/docker-image-traceability |
| Какой коммит рецепта? | отсутствует | a6ca231effecc952fbece1e5c7040ad484bb3335 |
| Где запуск CI? | отсутствует | https://github.com/mfominov/docker-image-traceability/actions/runs/47294920191/attempts/1 |
| Откуда приложение? | отсутствует | https://github.com/ex-devops-team/distroless |
| Какой коммит приложения? | отсутствует | e6545cc306f4dc3ed03c69ec366a91931c8737b2 |
| Кто распространяет образ? | отсутствует | mfominov |

## Идентичность образов

- without-labels: `ghcr.io/mfominov/docker-image-traceability/without-labels@sha256:2f8ec383fef86e0f2f76a04664e2a436a00d9d7fb681b8a1b78e0b9a3533dd19`; config `sha256:8be92d281366323f45a22de237132b1c0a14f9ef11b184b977ec38af62aca9c7`
- with-labels: `ghcr.io/mfominov/docker-image-traceability/with-labels@sha256:e27424bbd1255954dd2ae92d3139c7aadf50429c5d74467e7082e2be9903c905`; config `sha256:430db34b3498784e8094ce503f67904134a1d87d6636cb4bd37ba0a5f32edce2`

## Вывод и границы

Одинаковые слои и состав пакетов позволяют сравнить доступность сведений о происхождении. Лейблы связывают конкретный образ с исходниками, коммитом и запуском CI; сканеры могут перенести эту связь в SBOM и отчёты.

Лейблы содержат утверждения сборщика. Их наличие не доказывает честность сборки, не заменяет подпись или проверяемый provenance. Отсутствие лейблов не исключает traceability через внешнюю базу digest → commit/CI. Этот эксперимент проверяет самодостаточность метаданных образа и их сохранение инструментами, а не отсутствие любых альтернатив.

SPDX и CycloneDX — разные представления: потеря лейблов при экспорте фиксируется в таблице, а не маскируется ручным обогащением SBOM.
