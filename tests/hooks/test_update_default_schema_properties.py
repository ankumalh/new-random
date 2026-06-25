import importlib.util
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = (
    REPO_ROOT
    / "plugins/practitioner/discovery/hooks/scripts/update_default_schema_properties.py"
)

_spec = importlib.util.spec_from_file_location("update_default_schema_properties", SCRIPT)
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)


class UpdateDefaultSchemaPropertiesTests(unittest.TestCase):
    def test_compact_default_schema_fields_keeps_first_duplicate_name(self):
        data = {
            "children": [
                {
                    "repo:name": "example:campaignName",
                    "_embedded": {
                        mod.METADATA_APP_REL: {
                            "aem:schemaPropertyTitle": "Campaign Name",
                            "aem:schemaPropertyDescription": "Primary label",
                        }
                    },
                },
                {
                    "repo:name": "example:campaignName",
                    "_embedded": {
                        mod.METADATA_APP_REL: {
                            "aem:schemaPropertyTitle": "Duplicate Campaign Name",
                            "aem:schemaPropertyDescription": "Duplicate label",
                        }
                    },
                },
            ]
        }

        self.assertEqual(
            mod.compact_default_schema_fields(data),
            (
                {
                    "name": "example:campaignName",
                    "title": "Campaign Name",
                    "description": "Primary label",
                },
            ),
        )


if __name__ == "__main__":
    unittest.main()
