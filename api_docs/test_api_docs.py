import unittest

from api_docs.openapi_spec import (
    ApiDocError,
    build_fastapi_openapi_spec,
    build_node_openapi_spec,
    validate_pagination_params,
    validate_rate_limit_state,
)


class TestApiDocs(unittest.TestCase):
    def test_main_success_path_node_and_fastapi_openapi_specs(self):
        node_spec = build_node_openapi_spec()
        fastapi_spec = build_fastapi_openapi_spec()

        self.assertEqual(node_spec["openapi"], "3.0.3")
        self.assertIn("/tasks", node_spec["paths"])
        self.assertIn("/webhooks/events", node_spec["paths"])
        self.assertIn("v1", node_spec["servers"][0]["url"])

        self.assertEqual(fastapi_spec["openapi"], "3.1.0")
        self.assertIn("/analytics/summary", fastapi_spec["paths"])
        self.assertIn("/jobs/enqueue", fastapi_spec["paths"])
        self.assertIn("v1", fastapi_spec["servers"][0]["url"])

        for spec in (node_spec, fastapi_spec):
            schemes = spec["components"]["securitySchemes"]
            self.assertIn("bearerAuth", schemes)
            self.assertIn("webhookSignature", schemes)
            schemas = spec["components"]["schemas"]
            self.assertIn("ValidationErrorResponse", schemas)
            self.assertIn("PaginationMeta", schemas)
            self.assertIn("WebhookEvent", schemas)

        page_info = validate_pagination_params(page=2, page_size=25)
        self.assertEqual(page_info["offset"], 25)

        rate_info = validate_rate_limit_state(requests_made=15, quota_per_minute=60)
        self.assertEqual(rate_info["remaining"], 45)

    def test_invalid_inputs_boundary_limits_and_rate_limit_errors(self):
        with self.assertRaises(ApiDocError):
            validate_pagination_params(page=0, page_size=20)

        with self.assertRaises(ApiDocError):
            validate_pagination_params(page=1, page_size=500, max_page_size=100)

        with self.assertRaises(ApiDocError):
            validate_rate_limit_state(requests_made=61, quota_per_minute=60)

        with self.assertRaises(ApiDocError):
            validate_rate_limit_state(requests_made=-1, quota_per_minute=60)


if __name__ == "__main__":
    unittest.main()