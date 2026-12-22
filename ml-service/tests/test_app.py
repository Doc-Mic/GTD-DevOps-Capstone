"""Exercise Flask routes with a four-record synthetic GTD extract."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from app import create_app


FIXTURE = Path(__file__).parent / "fixtures" / "synthetic.csv"


class DashboardApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(FIXTURE)

    def setUp(self):
        self.client = self.app.test_client()

    def test_health_and_connection_endpoints(self):
        self.assertEqual(self.client.get("/api/health").json, {"status": "ok"})

        response = self.client.get("/api/hello")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["status"], "success")
        self.assertTrue(response.json["message"])

    def test_metadata_describes_available_records(self):
        response = self.client.get("/api/metadata")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {
            "yearMin": 2000,
            "yearMax": 2002,
            "regions": ["Alpha Region", "Beta Region"],
            "missingYears": [2001],
            "records": 4,
        })

    def test_dashboard_preserves_fractions_zeroes_and_unknowns(self):
        response = self.client.get("/api/dashboard")
        self.assertEqual(response.status_code, 200)
        payload = response.json
        self.assertEqual(payload["filters"], {"startYear": 2000, "endYear": 2002, "region": None})
        self.assertEqual(payload["totals"], {
            "incidents": 4,
            "fatalities": 3,
            "injuries": 5.5,
            "unknownFatalities": 1,
            "unknownInjuries": 1,
        })
        self.assertEqual(payload["paired"]["incidents"], 2)
        self.assertEqual(payload["paired"]["fatalities"], 3)
        self.assertEqual(payload["byCountry"], [
            {"label": "Alpha Country", "count": 2},
            {"label": "Beta Country", "count": 2},
        ])

    def test_region_filter_distinguishes_gap_from_zero_count(self):
        response = self.client.get("/api/dashboard", query_string={"region": "Alpha Region"})
        self.assertEqual(response.status_code, 200)
        payload = response.json
        self.assertEqual(payload["totals"]["incidents"], 2)
        self.assertEqual(payload["trend"], [
            {"year": 2000, "incidents": 2},
            {"year": 2001, "incidents": None},
            {"year": 2002, "incidents": 0},
        ])
        self.assertEqual(payload["byRegion"], [{"label": "Alpha Region", "count": 2}])

        response = self.client.get("/api/dashboard?startYear=2002&endYear=2002")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["trend"], [{"year": 2002, "incidents": 1}])
        self.assertEqual(response.json["totals"]["unknownFatalities"], 1)

    def test_invalid_filters_return_json_bad_request(self):
        for query in (
            {"startYear": "bad"},
            {"endYear": 2003},
            {"startYear": 2002, "endYear": 2000},
            {"region": "Unknown Place"},
        ):
            with self.subTest(query=query):
                response = self.client.get("/api/dashboard", query_string=query)
                self.assertEqual(response.status_code, 400)
                self.assertTrue(response.json["error"])

    def test_missing_dataset_does_not_prevent_health_check(self):
        with TemporaryDirectory() as local:
            with self.assertLogs("app", level="WARNING"):
                client = create_app(Path(local) / "missing.csv").test_client()

            self.assertEqual(client.get("/api/health").status_code, 200)
            for endpoint in ("/api/metadata", "/api/dashboard"):
                with self.subTest(endpoint=endpoint):
                    response = client.get(endpoint)
                    self.assertEqual(response.status_code, 503)
                    self.assertTrue(response.json["error"])

    def test_cors_only_allows_the_local_dashboard_origins(self):
        for origin in ("http://localhost:4200", "http://127.0.0.1:4200", "https://example.com"):
            with self.subTest(origin=origin):
                response = self.client.get("/api/metadata", headers={"Origin": origin})
                self.assertEqual(response.status_code, 200)
                expected = origin if origin.startswith("http://") else None
                self.assertEqual(response.headers.get("Access-Control-Allow-Origin"), expected)
