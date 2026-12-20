from base64 import b64encode
from unittest import TestCase
from unittest.mock import patch
from fastapi.testclient import TestClient
import demo


class ReportTest(TestCase):
    def setUp(self):
        self.client = TestClient(demo.app)
        record = self.client.post("/api/texts", json={"text": "Sales grew."}).json()
        self.url = "/api/documents/" + record["id"]
        self.addCleanup(demo.jobs.pop, record["id"])

    @patch.dict("os.environ", GOOGLE_VISION_API_KEY="test")
    @patch("demo.httpx.post")
    def test_photo(self, post):
        post.return_value.json.return_value = {"responses": [{"fullTextAnnotation": {"text": "Q4"}}]}
        url = self.url + "/handwriting"
        self.assertEqual(self.client.post(url, json={"image":"bad"}).status_code, 400)
        post.assert_not_called()
        photo = b64encode(bytes.fromhex("ffd8ff")).decode()
        self.assertEqual(self.client.post(url, json={"image":photo}).json(), {"text":"Q4"})

    @patch("demo.get_deepseek_key", return_value="test")
    @patch("demo.DeepSeek.complete")
    def test_evidence(self, complete, key):
        item = {"title":"Sales", "body":"Sales grew.", "evidence_ids":["segment-0001"]}
        complete.return_value = {"sections":[item]}
        def submit():
            return self.client.post(self.url + "/report", json={"notes":"Sales"})
        self.assertEqual(submit().json(), complete.return_value)
        item["evidence_ids"] = []
        self.assertNotIn("Sales grew", submit().text)
        item["evidence_ids"] = ["unknown"]
        self.assertEqual(submit().status_code, 502)
