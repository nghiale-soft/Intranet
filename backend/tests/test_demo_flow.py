import io
import unittest
from pathlib import Path

from intranet import create_app

MOCK = Path(__file__).resolve().parents[2] / "mock"


class DemoFlowTest(unittest.TestCase):
    def test_import_graph_and_alert(self):
        client = create_app().test_client()
        res = client.post("/api/v1/cases", json={"name": "Kiểm thử ca Đà Nẵng"})
        self.assertEqual(res.status_code, 201, res.get_data(as_text=True))
        base = f"/api/v1/cases/{res.json['id']}"

        def upload(name, content):
            return client.post(f"{base}/imports", data={"file": (io.BytesIO(content), name)})

        self.assertEqual(upload("invalid.xml", b"<statement>").status_code, 400)
        count = 0
        for path in sorted(MOCK.glob("case-dn-?.xml")):
            result = upload(path.name, path.read_bytes())
            self.assertEqual(result.status_code, 201, result.get_data(as_text=True))
            count += result.json["entryCount"]
        self.assertEqual(count, 176)
        graph = client.get(f"{base}/graph").json["elements"]
        known = [n["data"] for n in graph["nodes"] if n["data"].get("accountCode")]
        self.assertEqual(len(known), 20)
        self.assertEqual(sum(n["data"]["coverage"] == "unresolved" for n in graph["nodes"]), 12)
        self.assertEqual(sum(e["data"]["reconciliationStatus"] == "needs_review" for e in graph["edges"]), 2)
        primary = [e["data"] for e in graph["edges"]
                   if e["data"]["reference"] in {f"DN-{n}" for n in range(101, 117)}]
        self.assertEqual(len(primary), 16)
        self.assertEqual(sum(int(e["amountMinor"]) for e in primary), 699446250000)
        self.assertEqual(sum(e["sourceEntryCount"] == 2 for e in primary), 7)
        edge = next(e for e in primary if e["reference"] == "DN-105")
        detail = client.get(f"{base}/transfers/{edge['id']}").json
        self.assertEqual({s["direction"] for s in detail["sources"]}, {"IN", "OUT"})
        source = detail["sources"][0]
        download = client.get(f"{base}/imports/{source['importId']}/source")
        self.assertEqual(download.data, (MOCK / source["filename"]).read_bytes())
        self.assertIn("attachment", download.headers["Content-Disposition"])
        download.close()

        alerts = client.get(f"{base}/alerts").json
        alert = next(a for a in alerts if a["accountCode"] == "TEST-DN-001")
        self.assertEqual(alert["status"], "NEW")
        self.assertEqual(alert["incomingVnd"], "145853750000")
        self.assertEqual(alert["outgoingVnd"], "138842500000")
        expected = {"DN-101", "DN-102", "DN-103", "DN-105", "DN-106"}
        self.assertEqual({e["reference"] for e in alert["evidence"]}, expected)
        highlighted = client.get(f"{base}/graph", query_string={"alertId": alert["id"]}).json
        self.assertEqual({e["data"]["reference"] for e in highlighted["elements"]["edges"]}, expected)
        self.assertEqual(len(highlighted["elements"]["edges"]), 5)

        duplicate = MOCK / "case-dn-a.xml"
        repeat = upload(duplicate.name, duplicate.read_bytes())
        self.assertEqual(repeat.status_code, 200)
        self.assertTrue(repeat.json["duplicate"])
        self.assertEqual(client.get(f"{base}/alerts").json, alerts)
        self.assertEqual(client.get(f"{base}/graph").json["elements"], graph)
