"""Synthetic fixtures test the verifier, not scanner behavior or actual image evidence."""
import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("report", Path(__file__).parents[1] / "scripts/report.py")
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.expected = {"org.opencontainers.image.source": "https://github.com/example/demo",
                         "org.opencontainers.image.revision": "a" * 40}
        for variant in ("without-labels", "with-labels"):
            path = self.root / variant
            path.mkdir()
            labels = self.expected if variant == "with-labels" else {}
            config_id = "sha256:" + ("b" if labels else "a") * 64
            native = {"source": {"metadata": {"labels": labels, "imageID": config_id}},
                      "artifacts": [{"type": "npm", "name": "express", "version": "4.21.2"}]}
            objects = {
                "expected-labels.json": self.expected,
                "inspect.json": [{"Id": config_id, "Config": {"Labels": labels, "Cmd": ["server.js"]},
                                  "RootFS": {"Type": "layers", "Layers": ["sha256:shared"]}}],
                "manifest.json": {"config": {"digest": config_id}, "layers": [{"digest": "sha256:shared"}]},
                "syft.json": native,
                "grype-image.json": {"source": {"target": native["source"]["metadata"]}},
                "grype-sbom.json": {"source": {"target": native["source"]["metadata"]}},
                "syft.cdx.json": {"metadata": {"properties": [{"name": f"syft:image:labels:{k}", "value": v} for k, v in labels.items()]}},
                "syft.spdx.json": {"packages": []},
                "trivy.json": {"Metadata": {"ImageID": config_id, "ImageConfig": {"config": {"Labels": labels}}}},
                "trivy.cdx.json": {"metadata": {"component": {"properties": [{"name": f"aquasecurity:trivy:Labels:{k}", "value": v} for k, v in labels.items()]}}},
                "trivy.spdx.json": {"packages": [{"annotations": [{"comment": f"Labels:{k}: {v}"} for k, v in labels.items()]}]},
                "smoke.json": {"status": "ok", "stack": "express"},
                "scanner-images.json": [{"Id": "sha256:scanner"}],
            }
            for name, value in objects.items():
                self.write(path / name, value)
            (path / "image-reference.txt").write_text(f"ghcr.io/example/{variant}@{config_id}\n")

    def write(self, path, value):
        path.write_text(json.dumps(value))

    def test_valid_pair_generates_report_without_changing_raw_files(self):
        raw = self.root / "with-labels/syft.json"
        before = raw.read_bytes()
        report.compare(self.root)
        self.assertEqual(raw.read_bytes(), before)
        self.assertTrue(all(report.read(self.root / "comparison.json").values()))

    def test_missing_label_in_sbom_is_rejected(self):
        path = self.root / "with-labels/syft.cdx.json"
        self.write(path, {"metadata": {}})
        with self.assertRaisesRegex(ValueError, "syft.cdx.json"):
            report.variant(path.parent)

    def test_wrong_value_is_rejected_even_when_key_exists(self):
        path = self.root / "with-labels/syft.json"
        data = report.read(path)
        data["source"]["metadata"]["labels"]["org.opencontainers.image.revision"] = "forged"
        self.write(path, data)
        with self.assertRaisesRegex(ValueError, "syft.json"):
            report.variant(path.parent)

    def test_control_contamination_is_rejected(self):
        path = self.root / "without-labels/grype-sbom.json"
        data = report.read(path)
        data["source"]["target"]["labels"] = copy.deepcopy(self.expected)
        self.write(path, data)
        with self.assertRaisesRegex(ValueError, "control image"):
            report.variant(path.parent)

    def test_different_layers_are_rejected(self):
        path = self.root / "with-labels/inspect.json"
        data = report.read(path)
        data[0]["RootFS"]["Layers"] = ["sha256:different"]
        self.write(path, data)
        with self.assertRaisesRegex(ValueError, "same_nonempty_rootfs_diff_ids"):
            report.compare(self.root)

    def test_report_for_another_image_is_rejected(self):
        path = self.root / "with-labels/trivy.json"
        data = report.read(path)
        data["Metadata"]["ImageID"] = "sha256:another-image"
        self.write(path, data)
        with self.assertRaisesRegex(ValueError, "ImageID"):
            report.variant(path.parent)

    def test_label_like_vulnerability_text_is_not_evidence(self):
        data = {"description": "org.opencontainers.image.source: https://example.com"}
        self.assertEqual(report.labels_in("trivy.cdx.json", data), {})


if __name__ == "__main__":
    unittest.main()
