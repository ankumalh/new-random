import importlib.util
import sys
import unittest
from pathlib import Path


AEM_SETUP_DIR = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "aem_admin_tools",
    AEM_SETUP_DIR / "aem_admin_tools.py",
)
assert SPEC is not None
assert SPEC.loader is not None
aem_admin_tools = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = aem_admin_tools
SPEC.loader.exec_module(aem_admin_tools)


class AemAdminToolsTests(unittest.TestCase):
    def test_validate_author_url_requires_https_public_host(self):
        self.assertEqual(
            aem_admin_tools.validate_author_url(
                "https://author-p102255-e344380-cmstg.adobeaemcloud.com/"
            ),
            "https://author-p102255-e344380-cmstg.adobeaemcloud.com",
        )

        for value in [
            "http://author-p102255-e344380-cmstg.adobeaemcloud.com",
            "https://127.0.0.1",
            "https://localhost",
            "https://author-p102255-e344380-cmstg.adobeaemcloud.com:8443",
            "https://user@example.com",
            "https://author-p102255-e344380-cmstg.adobeaemcloud.com/aem/start.html",
        ]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    aem_admin_tools.validate_author_url(value)

    def test_tag_plan_includes_namespace_and_leaf_title_payloads(self):
        plan = aem_admin_tools.build_tag_plan(
            namespace="frescopa",
            tag_path="campaigns/mybarista",
            tag_title="MyBarista",
            namespace_title="Frescopa",
        )

        self.assertEqual(
            [step.path for step in plan],
            [
                "/content/cq:tags/frescopa",
                "/content/cq:tags/frescopa/campaigns",
                "/content/cq:tags/frescopa/campaigns/mybarista",
            ],
        )
        self.assertEqual(plan[0].data["jcr:title"], "Frescopa")
        self.assertEqual(plan[1].data["jcr:title"], "Campaigns")
        self.assertEqual(plan[2].data["jcr:title"], "MyBarista")
        self.assertTrue(all(step.data["jcr:primaryType"] == "cq:Tag" for step in plan))

    def test_metadata_schema_text_field_payload_maps_custom_property(self):
        payload = aem_admin_tools.build_metadata_schema_field_payload(
            property_name="frescopa:campaignId",
            field_label="Campaign ID",
            field_type="text",
            description="Identifier used by campaign reporting",
        )

        self.assertEqual(payload["fieldLabel"], "Campaign ID")
        self.assertEqual(payload["name"], "./jcr:content/metadata/frescopa:campaignId")
        self.assertEqual(
            payload["sling:resourceType"],
            "dam/gui/components/admin/schemafield",
        )
        self.assertEqual(
            payload["resourceType"],
            "granite/ui/components/coral/foundation/form/textfield",
        )
        self.assertNotIn("metaType", payload)
        self.assertEqual(payload["fieldDescription"], "Identifier used by campaign reporting")

        granite_data = aem_admin_tools.build_metadata_schema_granite_data_payload(
            property_name="frescopa:campaignId",
            field_type="text",
        )
        self.assertEqual(granite_data["metaType"], "text")
        self.assertEqual(granite_data["cq-msm-lockable"], "./metadata/frescopa:campaignId")

    def test_dropdown_field_payload_and_options_match_aem_schema_shape(self):
        payload = aem_admin_tools.build_metadata_schema_field_payload(
            property_name="campaignStatus",
            field_label="Campaign Status",
            field_type="dropdown",
        )

        self.assertEqual(
            payload["resourceType"],
            "dam/gui/coral/components/admin/schemaforms/formbuilder/formfields/v2/metadataselect",
        )
        self.assertEqual(payload["emptyText"], "Select Option")
        self.assertEqual(payload["ordered"], "true")

        granite_data = aem_admin_tools.build_metadata_schema_granite_data_payload(
            property_name="campaignStatus",
            field_type="dropdown",
        )
        self.assertEqual(granite_data["metaType"], "dropdown")
        self.assertEqual(granite_data["choicesCascading"], "default")

        option = aem_admin_tools.parse_dropdown_option("needs-review=Needs Review")
        self.assertEqual(option.node_name, "needs-review")
        self.assertEqual(option.value, "needs-review")
        self.assertEqual(option.text, "Needs Review")

    def test_date_field_payload_matches_aem_schema_shape(self):
        payload = aem_admin_tools.build_metadata_schema_field_payload(
            property_name="releaseDate",
            field_label="Release Date",
            field_type="date",
        )

        self.assertEqual(
            payload["resourceType"],
            "granite/ui/components/coral/foundation/form/datepicker",
        )
        self.assertEqual(payload["type"], "datetime")
        self.assertEqual(payload["displayedFormat"], "YYYY-MM-DD HH:mm")

        granite_data = aem_admin_tools.build_metadata_schema_granite_data_payload(
            property_name="releaseDate",
            field_type="date",
        )
        self.assertEqual(granite_data["metaType"], "datepicker")
        self.assertEqual(granite_data["typeHint"], "Date")

    def test_tagfield_payload_matches_aem_tag_picker_shape(self):
        payload = aem_admin_tools.build_metadata_schema_field_payload(
            property_name="campaignTag",
            field_label="Campaign Tag",
            field_type="tagfield",
            description="Campaign tag selector.",
            tag_root_path="/content/cq:tags/frescopa/campaigns",
        )

        self.assertEqual(
            payload["resourceType"],
            "cq/gui/components/coral/common/form/tagfield",
        )
        self.assertEqual(payload["rootPath"], "/content/cq:tags/frescopa/campaigns")
        self.assertEqual(payload["multiple"], "true")
        self.assertIn("tag_picker", payload["fieldDescription"])

        granite_data = aem_admin_tools.build_metadata_schema_granite_data_payload(
            property_name="campaignTag",
            field_type="tagfield",
        )
        self.assertEqual(granite_data["metaType"], "tagfield")
        self.assertEqual(granite_data["cq-msm-lockable"], "./metadata/campaignTag")

    def test_tagfield_requires_tag_root_under_cq_tags(self):
        for value in ["", "/content/dam/frescopa", "content/cq:tags/frescopa"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    aem_admin_tools.build_metadata_schema_field_payload(
                        property_name="campaignTag",
                        field_label="Campaign Tag",
                        field_type="tagfield",
                        tag_root_path=value,
                    )

    def test_schema_field_node_name_is_stable_and_safe(self):
        self.assertEqual(
            aem_admin_tools.schema_field_node_name("Frescopa Campaign ID"),
            "frescopa-campaign-id",
        )
        with self.assertRaises(ValueError):
            aem_admin_tools.schema_field_node_name("../bad")

    def test_add_schema_field_requires_existing_container(self):
        class MissingContainerClient:
            def __init__(self):
                self.posts = []

            def get_json_or_none(self, path):
                return None

            def post_form(self, path, data):
                self.posts.append((path, data))

        client = MissingContainerClient()

        with self.assertRaisesRegex(ValueError, "does not exist"):
            aem_admin_tools.add_metadata_schema_field(
                client,
                property_name="frescopa:campaignId",
                field_label="Campaign ID",
                materialize_default=False,
            )

        self.assertEqual(client.posts, [])

    def test_add_schema_field_can_materialize_full_default_schema_first(self):
        class MaterializingClient:
            def __init__(self):
                self.copied = []
                self.posts = []
                self.container_exists = False

            def get_json_or_none(self, path):
                if path == aem_admin_tools.DEFAULT_SCHEMA_CONTAINER:
                    return {"jcr:primaryType": "nt:unstructured"} if self.container_exists else None
                if path == f"{aem_admin_tools.DEFAULT_SCHEMA_SOURCE}.infinity.json":
                    return {"items": {"tabs": {"items": {"basic": {}}}}}
                return None

            def copy_node(self, source_path, destination_path):
                self.copied.append((source_path, destination_path))
                self.container_exists = True

            def post_form(self, path, data):
                self.posts.append((path, data))

        client = MaterializingClient()

        result = aem_admin_tools.add_metadata_schema_field(
            client,
            property_name="frescopa:campaignId",
            field_label="Campaign ID",
        )

        self.assertEqual(
            client.copied,
            [(aem_admin_tools.DEFAULT_SCHEMA_SOURCE, aem_admin_tools.DEFAULT_SCHEMA_PATH)],
        )
        self.assertEqual(result["fieldLabel"], "Campaign ID")
        self.assertEqual(len(client.posts), 2)
        self.assertEqual(client.posts[1][0], f"{client.posts[0][0]}/granite:data")

    def test_add_schema_field_discovers_materialized_tab_container(self):
        class TabOneClient:
            def __init__(self):
                self.posts = []

            def get_json_or_none(self, path):
                if path == aem_admin_tools.DEFAULT_SCHEMA_CONTAINER:
                    return None
                if path == f"{aem_admin_tools.DEFAULT_SCHEMA_PATH}.infinity.json":
                    return {
                        "items": {
                            "tabs": {
                                "items": {
                                    "tab1": {
                                        "jcr:title": "Basic",
                                        "items": {
                                            "col1": {
                                                "items": {
                                                    "title": {"fieldLabel": "Title"}
                                                }
                                            }
                                        },
                                    }
                                }
                            }
                        }
                    }
                return None

            def post_form(self, path, data):
                self.posts.append((path, data))

        client = TabOneClient()

        result = aem_admin_tools.add_metadata_schema_field(
            client,
            property_name="frescopa:campaignId",
            field_label="Campaign ID",
            field_type="dropdown",
            dropdown_options=[
                aem_admin_tools.DropdownOption(
                    node_name="approved",
                    value="approved",
                    text="Approved",
                )
            ],
        )

        self.assertEqual(
            result["fieldPath"],
            f"{aem_admin_tools.DEFAULT_SCHEMA_PATH}/items/tabs/items/tab1/items/col1/items/campaign-id",
        )
        self.assertEqual(client.posts[0][0], result["fieldPath"])
        self.assertEqual(client.posts[1][0], f"{result['fieldPath']}/granite:data")
        self.assertEqual(client.posts[2][0], f"{result['fieldPath']}/cascadeitems")
        self.assertEqual(client.posts[3][0], f"{result['fieldPath']}/items")
        self.assertEqual(client.posts[4][0], f"{result['fieldPath']}/items/approved")

    def test_add_schema_field_passes_tag_root_path(self):
        class TabOneClient:
            def __init__(self):
                self.posts = []

            def get_json_or_none(self, path):
                if path == aem_admin_tools.DEFAULT_SCHEMA_CONTAINER:
                    return None
                if path == f"{aem_admin_tools.DEFAULT_SCHEMA_PATH}.infinity.json":
                    return {
                        "items": {
                            "tabs": {
                                "items": {
                                    "tab1": {
                                        "items": {
                                            "col1": {
                                                "items": {
                                                    "title": {"fieldLabel": "Title"}
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                return None

            def post_form(self, path, data):
                self.posts.append((path, data))

        client = TabOneClient()

        result = aem_admin_tools.add_metadata_schema_field(
            client,
            property_name="campaignTag",
            field_label="Campaign Tag",
            field_type="tagfield",
            tag_root_path="/content/cq:tags/frescopa/campaigns",
        )

        self.assertEqual(client.posts[0][0], result["fieldPath"])
        self.assertEqual(client.posts[0][1]["rootPath"], "/content/cq:tags/frescopa/campaigns")
        self.assertEqual(client.posts[0][1]["resourceType"], "cq/gui/components/coral/common/form/tagfield")
        self.assertEqual(client.posts[1][0], f"{result['fieldPath']}/granite:data")

    def test_existing_schema_is_used_before_copying(self):
        class ExistingSchemaClient:
            def __init__(self):
                self.copied = []
                self.posts = []

            def get_json_or_none(self, path):
                if path == aem_admin_tools.DEFAULT_SCHEMA_CONTAINER:
                    return None
                if path == f"{aem_admin_tools.DEFAULT_SCHEMA_PATH}.infinity.json":
                    return {
                        "items": {
                            "tabs": {
                                "items": {
                                    "tab1": {
                                        "items": {
                                            "col1": {
                                                "items": {
                                                    "title": {"fieldLabel": "Title"}
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                if path == aem_admin_tools.DEFAULT_SCHEMA_PATH:
                    return {"jcr:primaryType": "cq:Page"}
                return None

            def copy_node(self, source_path, destination_path):
                self.copied.append((source_path, destination_path))

            def post_form(self, path, data):
                self.posts.append((path, data))

        client = ExistingSchemaClient()

        result = aem_admin_tools.add_metadata_schema_field(
            client,
            property_name="frescopa:campaignId",
            field_label="Campaign ID",
        )

        self.assertEqual(client.copied, [])
        self.assertIn("/items/tabs/items/tab1/items/col1/items/", result["fieldPath"])

    def test_restore_default_schema_overlay_deletes_only_generated_overlay(self):
        class GeneratedOverlayClient:
            def __init__(self):
                self.deleted = []

            def get_json_or_none(self, path):
                return {
                    "items": {
                        "tabs": {
                            "items": {
                                "default": {
                                    "items": {
                                        "col1": {
                                            "items": {
                                                "frescopa-agent-test-40a32ed0": {
                                                    "fieldLabel": "Frescopa Agent Test 40a32ed0"
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }

            def delete_node(self, path):
                self.deleted.append(path)

        client = GeneratedOverlayClient()

        result = aem_admin_tools.restore_generated_default_schema_overlay(client)

        self.assertEqual(result["deletedPath"], aem_admin_tools.DEFAULT_SCHEMA_PATH)
        self.assertEqual(client.deleted, [aem_admin_tools.DEFAULT_SCHEMA_PATH])

    def test_restore_default_schema_overlay_refuses_mixed_content(self):
        class MixedOverlayClient:
            def get_json_or_none(self, path):
                return {
                    "items": {
                        "tabs": {
                            "items": {
                                "basic": {
                                    "items": {
                                        "col1": {
                                            "items": {
                                                "title": {"fieldLabel": "Title"},
                                                "generated": {
                                                    "fieldLabel": "Frescopa Agent Test 40a32ed0"
                                                },
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }

            def delete_node(self, path):
                raise AssertionError("must not delete mixed overlays")

        with self.assertRaisesRegex(ValueError, "Refusing to delete"):
            aem_admin_tools.restore_generated_default_schema_overlay(MixedOverlayClient())


if __name__ == "__main__":
    unittest.main()
