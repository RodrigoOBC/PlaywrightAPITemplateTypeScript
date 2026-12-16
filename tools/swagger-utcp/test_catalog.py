import json
import tempfile
import unittest
from pathlib import Path

from catalog import (
    Catalog,
    Problem,
    bundle,
    endpoint,
    modules,
    response,
    schema,
    search,
)

SPEC = """
swagger: '2.0'
paths:
  /task/:
    get:
      tags: [tasks]
      responses:
        200:
          description: OK
          schema:
            $ref: '#/definitions/Task'
    post:
      tags: [tasks]
      responses: {}
  /health:
    get:
      tags: [system]
      responses: {}
definitions:
  Task:
    type: object
    properties:
      created:
        type: string
        example: 2026-12-01
"""


class CatalogTest(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        root = Path(tmp)
        (root / "openapi.yaml").write_text(SPEC, encoding="utf-8")
        config = root / "sources.json"
        config.write_text(json.dumps({"sources": {"demo": {"file": "openapi.yaml"}}}))
        self.catalog = Catalog(config)
        self.doc = self.catalog.load("demo")

    def test_select_exact_module_and_paginate(self):
        self.assertEqual(
            modules(self.doc)["modules"],
            [{"tag": "system", "operations": 1}, {"tag": "tasks", "operations": 2}],
        )
        result = search(self.doc, limit=1, tag="tasks")
        self.assertEqual((result["total"], result["nextOffset"]), (2, 1))
        self.assertEqual(search(self.doc, tag="task")["items"], [])
        with self.assertRaises(Problem):
            search(self.doc, limit=0)

    def test_read_one_operation_and_its_response(self):
        self.assertEqual(
            endpoint(self.doc, "/task/", "GET")["data"]["statusCodes"], ["200"]
        )
        self.assertIn(
            "#/definitions/Task",
            response(self.doc, "/task/", "GET", "200")["references"],
        )
        self.assertEqual(
            schema(self.doc, "Task")["data"]["schema"]["properties"]["created"][
                "example"
            ],
            "2026-12-01",
        )
        with self.assertRaises(Problem):
            response(self.doc, "/task/", "GET", "404")

    def test_paths_extensions_are_not_operations(self):
        for version in ({"openapi": "3.0.3"}, {"swagger": "2.0"}):
            with self.subTest(version=version):
                doc = {
                    **version,
                    "paths": {**self.doc["paths"], "x-owner": "platform"},
                }
                self.assertEqual(modules(doc), modules(self.doc))
                self.assertEqual(search(doc), search(self.doc))
                self.assertEqual(search(doc, tag="tasks")["total"], 2)

    def test_swagger_operation_schemes_override_global_schemes(self):
        self.doc["schemes"] = ["https"]
        self.doc["paths"]["/task/"]["get"]["schemes"] = ["http"]

        self.assertEqual(endpoint(self.doc, "/task/", "GET")["data"]["schemes"], ["http"])
        self.assertEqual(
            endpoint(self.doc, "/task/", "POST")["data"]["schemes"], ["https"]
        )
        del self.doc["schemes"]
        self.assertEqual(endpoint(self.doc, "/task/", "GET")["data"]["schemes"], ["http"])
        self.assertNotIn("schemes", endpoint(self.doc, "/task/", "POST")["data"])

    def test_unknown_source_and_external_ref_are_not_fetched(self):
        with self.assertRaises(Problem):
            self.catalog.load("https://example.com/openapi.json")
        ref = "https://example.com/schema.json"
        self.assertEqual(bundle(self.doc, {"$ref": ref})["unresolvedReferences"], [ref])


if __name__ == "__main__":
    unittest.main()
