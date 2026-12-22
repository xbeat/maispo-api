"""python3 -m unittest: the bridge against a small fake MAISPO, no network and no token."""
import json
import os
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

T = lambda n, d, r, p=False: {"name": n, "description": d, "annotations": {"readOnlyHint": r, "requiresPerson": p}, "inputSchema": {"type": "object", "properties": {}}}  # noqa: E731
TOOLS = [T("fatture_da_incassare", "Le fatture emesse non incassate", True), T("crea_fattura_bozza", "Prepara una bozza", False),
         T("emetti_fattura", "Emette la fattura", False, True)]
SEEN = []


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _go(self, body=None):
        SEEN.append((self.command, self.path, self.headers["Authorization"], self.headers["X-Azienda"], body))
        d = {"ok": True, "strumenti": TOOLS} if self.path.endswith("/strumenti") else {"ok": True, "path": self.path, "body": body}
        code = 200
        if self.path.endswith("/emetti_fattura"):
            code, d = 403, {"ok": False, "error": "no"}
        self.send_response(code)
        self.end_headers()
        self.wfile.write(json.dumps(d).encode())

    def do_GET(self):
        self._go()

    def do_POST(self):
        self._go(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))


class Bridge(unittest.TestCase):
    def setUp(self):
        SEEN.clear()
        self.srv = HTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def talk(self, *calls, **env):
        lines = [{"jsonrpc": "2.0", "id": i, "method": m, "params": p} for i, (m, p) in enumerate(calls)]
        r = subprocess.run([sys.executable, "bridge/maispo_mcp.py"], input="".join(json.dumps(x) + "\n" for x in lines), text=True, capture_output=True,
                           timeout=30, env={**os.environ, "NO_PROXY": "*", "MAISPO_URL": f"http://127.0.0.1:{self.srv.server_port}", "MAISPO_TOKEN": "t0k",
                                            "MAISPO_AZIENDA": "az_9", **env})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("t0k", r.stdout)
        return [json.loads(x) for x in r.stdout.splitlines()]

    @staticmethod
    def use(name, **a):
        return "tools/call", {"name": name, "arguments": a}

    def test_list_search_read_write(self):
        a = self.talk(("initialize", {"protocolVersion": "2025-06-18"}), ("tools/list", {}), self.use("cerca_strumenti", parole="fatture da incassare"),
                      self.use("leggi", strumento="fatture_da_incassare"), self.use("scrivi", strumento="crea_fattura_bozza", argomenti={"x": 1}))
        self.assertEqual([t["name"] for t in a[1]["result"]["tools"]], ["cerca_strumenti", "leggi", "stato_richiesta", "scrivi"])
        self.assertEqual(json.loads(a[2]["result"]["content"][0]["text"])["strumenti"][0]["name"], "fatture_da_incassare")
        self.assertFalse(a[3]["result"]["isError"])
        self.assertEqual(SEEN[-1], ("POST", "/api/agenti/v1/strumenti/crea_fattura_bozza", "Bearer t0k", "az_9", {"arguments": {"x": 1}}))

    def test_read_never_writes(self):
        a = self.talk(self.use("leggi", strumento="crea_fattura_bozza"), self.use("scrivi", strumento="crea_fattura_bozza"), MAISPO_SOLA_LETTURA="1")
        self.assertTrue(all(x["result"]["isError"] for x in a))
        self.assertFalse([s for s in SEEN if s[0] == "POST"])

    def test_direct_tools_refusal_and_unknown_method(self):
        a = self.talk(("tools/list", {}), self.use("emetti_fattura"), ("nope", {}), MAISPO_STRUMENTI="emetti_fattura")
        self.assertIn("emetti_fattura", [t["name"] for t in a[0]["result"]["tools"]])
        self.assertTrue(a[1]["result"]["isError"])
        self.assertEqual(a[2]["error"]["code"], -32601)

    def test_token_never_over_http(self):
        r = subprocess.run([sys.executable, "bridge/maispo_mcp.py"], input="", text=True, capture_output=True,
                           env={**os.environ, "MAISPO_URL": "http://example.com", "MAISPO_TOKEN": "t", "MAISPO_AZIENDA": "az_9"})
        self.assertNotEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
