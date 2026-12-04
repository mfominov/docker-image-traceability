# Результат реального прогона — 4 декабря 2026

Эксперимент [успешно выполнен в GitHub Actions](https://github.com/mfominov/docker-image-traceability/actions/runs/47293849235), attempt 1. Проверенный commit: `6dd2f6e91a9bdfb48d06ddc472cd252b8ceba32d`.

Инструменты: Syft 1.57.2, Grype 0.122.1, Trivy 0.77.0. Обе ветки сборки и итоговая проверка завершились успешно.

[Сырые SBOM, vulnerability reports, конфигурации образов и comparison.md — artifact traceability-comparison](https://github.com/mfominov/docker-image-traceability/actions/runs/47293849235/artifacts/15820757500). Размер ZIP: 1 578 993 байт; SHA-256 ZIP из журнала загрузки: `45f78f370b6498d4e7c0336e8d328b462b0299a75f7f96629c6c3de12509cd65`. Срок хранения artifact — 90 дней; эта сводка сохранена в Git.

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
| Какой коммит рецепта? | отсутствует | 6dd2f6e91a9bdfb48d06ddc472cd252b8ceba32d |
| Где запуск CI? | отсутствует | https://github.com/mfominov/docker-image-traceability/actions/runs/47293849235/attempts/1 |
| Откуда приложение? | отсутствует | https://github.com/ex-devops-team/distroless |
| Какой коммит приложения? | отсутствует | e6545cc306f4dc3ed03c69ec366a91931c8737b2 |
| Кто распространяет образ? | отсутствует | mfominov |

## Идентичность образов

- without-labels: `ghcr.io/mfominov/docker-image-traceability/without-labels@sha256:dd69410fb93bfd8656859d1c0c6b6329707baa209353a891a3bda0ed4cd95a4e`; config `sha256:eb749530902e006ec8c0486a19082c73dde6a7f5a0bfe92e46492406666c6c4f`
- with-labels: `ghcr.io/mfominov/docker-image-traceability/with-labels@sha256:3db5364aa27344a2bc1c0f1e4079c8542c772d7bdc7dd6e3c637f453d7392649`; config `sha256:51644a8ad2164e3509749345d17d831ddf1d77042b44b29ed88b34061aeaf272`

## Вывод и границы

Одинаковые слои и состав пакетов позволяют сравнить доступность сведений о происхождении. Лейблы связывают конкретный образ с исходниками, коммитом и запуском CI; сканеры могут перенести эту связь в SBOM и отчёты.

Лейблы содержат утверждения сборщика. Их наличие не доказывает честность сборки, не заменяет подпись или проверяемый provenance. Отсутствие лейблов не исключает traceability через внешнюю базу digest → commit/CI. Этот эксперимент проверяет самодостаточность метаданных образа и их сохранение инструментами, а не отсутствие любых альтернатив.

SPDX и CycloneDX — разные представления: потеря лейблов при экспорте фиксируется в таблице, а не маскируется ручным обогащением SBOM.
