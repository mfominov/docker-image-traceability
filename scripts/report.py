#!/usr/bin/env python3
"""Read raw evidence, verify the A/B experiment, produce a reviewable report."""
import copy
import hashlib
import json
import sys
from pathlib import Path

FILES = {
    "inspect.json": "[0].Config.Labels",
    "syft.json": "source.metadata.labels",
    "syft.cdx.json": "metadata.properties (syft:image:labels:*)",
    "syft.spdx.json": "SPDX fields (discovery; preservation is not assumed)",
    "grype-image.json": "source.target.labels",
    "grype-sbom.json": "source.target.labels (input: Syft SBOM)",
    "trivy.json": "Metadata.ImageConfig.config.Labels",
    "trivy.cdx.json": "metadata.component.properties (aquasecurity:trivy:Labels:*)",
    "trivy.spdx.json": "packages[].annotations[].comment (Labels:*)",
}
REQUIRED = set(FILES) - {"syft.spdx.json"}


def read(path):
    return json.loads(Path(path).read_text())


def walk(value, path="$", depth=0):
    """Walk only actual JSON. Report exact locations, without searching expected data."""
    yield path, value
    if isinstance(value, dict):
        for key, child in value.items():
            yield from walk(child, f"{path}[{json.dumps(key)}]", depth + 1)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from walk(child, f"{path}[{index}]", depth + 1)


def labels_in(name, data):
    if name == "inspect.json":
        return data[0].get("Config", {}).get("Labels") or {}
    if name == "syft.json":
        return data.get("source", {}).get("metadata", {}).get("labels") or {}
    if name in {"grype-image.json", "grype-sbom.json"}:
        return data.get("source", {}).get("target", {}).get("labels") or {}
    if name == "trivy.json":
        return (data.get("Metadata", {}).get("ImageConfig", {})
                .get("config", {}).get("Labels") or {})
    result = {}
    for _, node in walk(data):
        if not isinstance(node, dict):
            continue
        key = node.get("name", "")
        for prefix in ("syft:image:labels:", "aquasecurity:trivy:Labels:"):
            if key.startswith(prefix) and isinstance(node.get("value"), str):
                result[key[len(prefix):]] = node["value"]
        # Trivy SPDX encodes an image label as an annotation comment.
        comment = node.get("comment", "")
        if isinstance(comment, str) and comment.startswith("Labels:"):
            key, separator, value = comment[len("Labels:"):].partition(": ")
            if separator:
                result[key] = value
    return result


def inventory(data):
    return sorted((p.get("type", ""), p["name"], p["version"], p.get("purl", ""))
                  for p in data["artifacts"])


def cell(value):
    return str(value).replace("|", "\\|").replace("\n", " ")


def variant(directory):
    directory = Path(directory)
    expected = read(directory / "expected-labels.json")
    is_labeled = directory.name == "with-labels"
    inspection = read(directory / "inspect.json")[0]
    manifest = read(directory / "manifest.json")
    if manifest["config"]["digest"] != inspection["Id"]:
        raise ValueError("Registry manifest and downloaded image config ID disagree")
    checks = {}
    errors = []
    for name in FILES:
        data = read(directory / name)
        labels = labels_in(name, data)
        recovered = {k: v for k, v in labels.items() if k in expected}
        checks[name] = {"location": FILES[name], "labels": recovered,
                        "count": len(recovered), "expectedCount": len(expected)}
        if is_labeled and name in REQUIRED and recovered != expected:
            errors.append(f"{name}: expected exact traceability labels, got {len(recovered)}/{len(expected)}")
        if not is_labeled and recovered:
            errors.append(f"{name}: control image unexpectedly contains experiment labels")
        # Cross-bind native scanner output to the config retrieved from GHCR.
        if name in {"syft.json", "grype-image.json", "grype-sbom.json"}:
            key = "metadata" if name == "syft.json" else "target"
            actual_id = data.get("source", {}).get(key, {}).get("imageID")
            if actual_id != inspection["Id"]:
                errors.append(f"{name}: imageID does not match downloaded config")
        if name == "trivy.json" and data.get("Metadata", {}).get("ImageID") != inspection["Id"]:
            errors.append("trivy.json: ImageID does not match downloaded config")
    result = {"variant": directory.name, "image": (directory / "image-reference.txt").read_text().strip(),
              "configId": inspection["Id"], "observations": checks, "errors": errors}
    (directory / "observations.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    lines = [f"# {directory.name}", "", f"Image: `{result['image']}`", "",
             "Сырые отчёты не дополняются метаданными скриптом эксперимента.", "",
             "| Файл | Поле | Лейблы эксперимента |", "|---|---|---|"]
    for name, check in checks.items():
        lines.append(f"| {name} | `{check['location']}` | {check['count']}/{len(expected)} |")
    lines += ["", "## Значения из образа", "", "```json",
              json.dumps(labels_in("inspect.json", read(directory / "inspect.json")), indent=2), "```"]
    if errors:
        lines += ["", "## Ошибки проверки", ""] + [f"- {e}" for e in errors]
    (directory / "summary.md").write_text("\n".join(lines) + "\n")
    if errors:
        raise ValueError("; ".join(errors))
    return result


def compare(directory):
    root = Path(directory)
    without = root / "without-labels"
    with_ = root / "with-labels"
    a = read(without / "inspect.json")[0]
    b = read(with_ / "inspect.json")[0]
    ma, mb = (read(p / "manifest.json") for p in (without, with_))
    ca, cb = copy.deepcopy(a["Config"]), copy.deepcopy(b["Config"])
    la, lb = ca.pop("Labels", {}) or {}, cb.pop("Labels", {}) or {}
    expected = read(with_ / "expected-labels.json")
    checks = {
        "same_nonempty_rootfs_diff_ids": bool(a["RootFS"]["Layers"]) and a["RootFS"] == b["RootFS"],
        "same_registry_layer_descriptors": ma["layers"] == mb["layers"],
        "same_runtime_config_except_labels": ca == cb,
        "different_config_ids": a["Id"] != b["Id"],
        "different_registry_references": (without / "image-reference.txt").read_text() != (with_ / "image-reference.txt").read_text(),
        "same_syft_package_inventory": inventory(read(without / "syft.json")) == inventory(read(with_ / "syft.json")),
        "same_expected_metadata": expected == read(without / "expected-labels.json"),
        "control_has_no_project_labels": not (set(la) & set(expected)),
        "treatment_retains_inherited_labels": all(lb.get(k) == v for k, v in la.items()),
        "exact_label_delta": {k: v for k, v in lb.items() if la.get(k) != v} == expected,
        "same_smoke_response": read(without / "smoke.json") == read(with_ / "smoke.json"),
        "same_scanner_images": [i["Id"] for i in read(without / "scanner-images.json")] == [i["Id"] for i in read(with_ / "scanner-images.json")],
    }
    observations = [variant(without), variant(with_)]
    lines = ["# Доказательство traceability через image labels", "",
             "Отчёт получен из опубликованных образов, скачанных из GHCR по digest.", "",
             "| Проверка | Результат |", "|---|---|"]
    lines += [f"| `{name}` | {'PASS' if ok else 'FAIL'} |" for name, ok in checks.items()]
    lines += ["", "| Отчёт | Без лейблов | С лейблами |", "|---|---|---|"]
    for name in FILES:
        counts = [o["observations"][name]["count"] for o in observations]
        lines.append(f"| {name} | {counts[0]}/{len(expected)} | {counts[1]}/{len(expected)} |")
    lines += ["", "| Вопрос | Без лейблов: поле в конфигурации | С лейблами: извлечённое значение |",
              "|---|---|---|"]
    for question, key in [("Где рецепт сборки?", "org.opencontainers.image.source"),
                          ("Какой коммит рецепта?", "org.opencontainers.image.revision"),
                          ("Где запуск CI?", "io.github.docker-image-traceability.build.url"),
                          ("Откуда приложение?", "io.github.docker-image-traceability.upstream.source"),
                          ("Какой коммит приложения?", "io.github.docker-image-traceability.upstream.revision"),
                          ("Кто распространяет образ?", "org.opencontainers.image.vendor")]:
        lines.append(f"| {question} | {cell(la.get(key, 'отсутствует'))} | {cell(lb.get(key, 'отсутствует'))} |")
    lines += ["", "## Идентичность образов", ""]
    lines += [f"- {o['variant']}: `{o['image']}`; config `{o['configId']}`" for o in observations]
    lines += ["", "## Вывод и границы", "",
              "Одинаковые слои и состав пакетов позволяют сравнить доступность сведений о происхождении. "
              "Лейблы связывают конкретный образ с исходниками, коммитом и запуском CI; сканеры могут перенести эту связь в SBOM и отчёты.", "",
              "Лейблы содержат утверждения сборщика. Их наличие не доказывает честность сборки, не заменяет подпись или проверяемый provenance. "
              "Отсутствие лейблов не исключает traceability через внешнюю базу digest → commit/CI. "
              "Этот эксперимент проверяет самодостаточность метаданных образа и их сохранение инструментами, а не отсутствие любых альтернатив.", "",
              "SPDX и CycloneDX — разные представления: потеря лейблов при экспорте "
              "фиксируется в таблице, а не маскируется ручным обогащением SBOM."]
    (root / "comparison.md").write_text("\n".join(lines) + "\n")
    (root / "comparison.json").write_text(json.dumps(checks, indent=2) + "\n")
    # Checksums make accidental changes to the evidence bundle visible.
    paths = sorted(p for p in root.rglob("*") if p.is_file() and p.suffix in {".json", ".md", ".txt"})
    (root / "SHA256SUMS").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root)}\n" for p in paths))
    failed = [name for name, ok in checks.items() if not ok]
    if failed:
        raise ValueError("A/B checks failed: " + ", ".join(failed))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in {"variant", "compare"}:
        sys.exit("usage: report.py {variant|compare} REPORT_DIRECTORY")
    {"variant": variant, "compare": compare}[sys.argv[1]](sys.argv[2])
