import importlib.util
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = PLUGIN_ROOT / "skills/discovery/scripts/discovery_script.py"


def load_module():
    spec = importlib.util.spec_from_file_location("discovery_script_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DiscoveryScriptTests(unittest.TestCase):
    def test_main_requires_non_empty_ims_org_id(self):
        module = load_module()
        calls = []

        def fake_api_request(service, path, method):
            calls.append((service, path, method))
            return {"executed": True, "status_code": 200, "body": {"children": []}}

        module.api_request = fake_api_request

        output = io.StringIO()
        with redirect_stdout(output):
            exit_code = module.main([])

        self.assertEqual(exit_code, 1)
        self.assertEqual(calls, [])
        self.assertEqual(
            json.loads(output.getvalue()),
            {"error": "ims_org_id argument is required", "status": None},
        )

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

    def test_discover_repositories_filters_org_tier_and_prefers_primary_matches(self):
        module = load_module()

        def primary(repo_id, owner, tier="author", service_code="dma_aem_cloud", solutions=None):
            return {
                "_embedded": {
                    "http://ns.adobe.com/adobecloud/rel/primary": {
                        "repo:repositoryId": repo_id,
                        "repo:owner": {"id": owner},
                        "aem:tier": tier,
                        "aem:serviceCode": service_code,
                        "aem:solutions": solutions or ["aemassets"],
                    }
                }
            }

        def fake_api_request(service, path, method):
            self.assertEqual(service, "aem_discovery")
            self.assertEqual(path, "/repositories")
            self.assertEqual(method, "GET")
            return {
                "executed": True,
                "status_code": 200,
                "body": {
                    "children": [
                        primary("author-other.example.com", "other-org"),
                        primary("publish.example.com", "org-1", tier="publish"),
                        primary("author-secondary.example.com", "org-1", service_code="other"),
                        primary("author-primary.example.com", "org-1"),
                    ]
                },
            }

        module.api_request = fake_api_request

        self.assertEqual(
            module._discover_repositories("org-1"),
            [
                {
                    "id": "https://author-primary.example.com",
                    "title": "author-primary.example.com",
                    "authorHost": "author-primary.example.com",
                }
            ],
        )


if __name__ == "__main__":
    unittest.main()
