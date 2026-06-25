import importlib.util
import unittest
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = PLUGIN_ROOT / "skills/discovery/scripts/discovery_script.py"


def load_module():
    spec = importlib.util.spec_from_file_location("discovery_script_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DiscoveryScriptTests(unittest.TestCase):
    def test_repo_info_includes_author_host_for_choice_description(self):
        module = load_module()

        repo = module._repo_info(
            {
                "repo:repositoryId": "https://author.example.com/",
                "dc:title": {"rdf:_1": {"@value": "Production Author"}},
            }
        )

        self.assertEqual(
            repo,
            {
                "id": "https://author.example.com",
                "title": "Production Author",
                "authorHost": "author.example.com",
            },
        )

    def test_repo_info_falls_back_to_author_host_as_title(self):
        module = load_module()

        repo = module._repo_info({"repo:repositoryId": "author.example.com"})

        self.assertEqual(repo["id"], "https://author.example.com")
        self.assertEqual(repo["title"], "author.example.com")
        self.assertEqual(repo["authorHost"], "author.example.com")


if __name__ == "__main__":
    unittest.main()
