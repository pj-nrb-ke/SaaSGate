import unittest

from app.saassgate.manifest import load_manifest_file, normalize_manifest


class SaasGateManifestTests(unittest.TestCase):
    def test_load_wizinvest_builtin(self) -> None:
        m = load_manifest_file("wizinvest")
        self.assertEqual(m["app_id"], "wizinvest")
        self.assertGreaterEqual(len(m["modules"]), 4)

    def test_load_wizvault_builtin(self) -> None:
        m = load_manifest_file("wizvault")
        self.assertEqual(m["app_id"], "wizvault")
        self.assertIn("learning_vault", {x["id"] for x in m["modules"]})

    def test_normalize_rejects_duplicate_module(self) -> None:
        raw = {
            "app_id": "demo",
            "app_name": "Demo",
            "modules": [
                {"id": "a", "label": "A"},
                {"id": "a", "label": "A2"},
            ],
        }
        with self.assertRaises(ValueError):
            normalize_manifest(raw)


if __name__ == "__main__":
    unittest.main()
