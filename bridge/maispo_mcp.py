#!/usr/bin/env python3
"""MCP server (stdio) for the MAISPO agents API. Python 3.10 or later, standard library only.

It runs on your computer and holds the token in an environment variable: the model never sees it. MAISPO has hundreds of
tools, too many for a client's list, so by default the bridge shows four: search the tools, read, write, state of a request.

  MAISPO_URL            https://gestionale.maspo.it, or the address of your own installation
  MAISPO_TOKEN          the token of this agent
  MAISPO_AZIENDA        the code of the company, for example az_12
  MAISPO_SOLA_LETTURA   1: the writing tool is not offered and every write is refused here
  MAISPO_STRUMENTI      optional, names separated by commas: these tools are shown directly, with their own fields
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

VERSION = "0.1.0"
PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")


class Maispo:
    def __init__(self, url, token, azienda):
        u = urllib.parse.urlsplit(url)
        if u.scheme != "https" and u.hostname not in ("127.0.0.1", "localhost"):
            raise SystemExit("MAISPO_URL must be https: the token travels in the request")
        self.url, self.token, self.azienda, self._tools = url.rstrip("/"), token, azienda, None

    def call(self, method, path, body=None):
        r = urllib.request.Request(self.url + "/api/agenti/v1/" + path, method=method,
                                   data=None if body is None else json.dumps(body).encode(),
                                   headers={"Authorization": "Bearer " + self.token, "X-Azienda": self.azienda,
                                            "Content-Type": "application/json", "User-Agent": "maispo-mcp/" + VERSION})
        try:
            with urllib.request.urlopen(r, timeout=120) as f:
                return json.load(f)
        except urllib.error.HTTPError as e:
            t = e.read().decode("utf-8", "replace")
            try:
                d = json.loads(t)
            except ValueError:
                d = {"error": t[:500]}
            return {"ok": False, "status": e.code, **(d if isinstance(d, dict) else {"error": d})}
        except (urllib.error.URLError, TimeoutError, ValueError) as e:
            # a write whose answer was lost may have been done: say so, never retry by itself
            return {"ok": False, "error": f"no answer from MAISPO ({e}). If this was a write, check whether it was done before repeating it."}

    def tools(self):
        if self._tools is None:
            d = self.call("GET", "strumenti")
            if not d.get("ok"):
                raise RuntimeError(d.get("error") or d.get("detail") or "MAISPO refused the list of the tools")
            self._tools = {t["name"]: t for t in d["strumenti"]}
        return self._tools

    def use(self, name, args):
        return self.call("POST", "strumenti/" + urllib.parse.quote(name, safe=""), {"arguments": args})


def reads(t):
    return bool((t.get("annotations") or {}).get("readOnlyHint"))


def search(tools, words, limit=15):
    ws = [w for w in words.lower().replace("_", " ").split() if len(w) > 2]
    scored = []
    for t in tools.values():
        name, text = t["name"].lower().replace("_", " "), t["description"].lower()
        s = sum(3 * (w in name) + (w in text) for w in ws)
        if s:
            scored.append((-s, t["name"], t))
    return [{"name": n, "description": t["description"], "reads_only": reads(t),
             "waits_for_a_person": bool((t.get("annotations") or {}).get("requiresPerson")), "inputSchema": t["inputSchema"]}
            for _, n, t in sorted(scored, key=lambda x: x[:2])[:limit]]


def own_tools(read_only):
    call = {"type": "object", "additionalProperties": False, "required": ["strumento"],
            "properties": {"strumento": {"type": "string", "description": "name found with cerca_strumenti"},
                           "argomenti": {"type": "object", "description": "the fields of that tool's inputSchema"}}}
    out = [
        {"name": "cerca_strumenti", "description": "Search the tools of MAISPO by words, in Italian (for example: fatture da incassare). "
         "Gives name, description and fields. Start here.", "annotations": {"readOnlyHint": True},
         "inputSchema": {"type": "object", "additionalProperties": False, "required": ["parole"], "properties": {"parole": {"type": "string"}}}},
        {"name": "leggi", "description": "Use a MAISPO tool that only reads.", "annotations": {"readOnlyHint": True}, "inputSchema": call},
        {"name": "stato_richiesta", "description": "What a person decided on a request that was waiting.", "annotations": {"readOnlyHint": True},
         "inputSchema": {"type": "object", "additionalProperties": False, "required": ["id"], "properties": {"id": {"type": "integer"}}}}]
    if not read_only:
        out.append({"name": "scrivi", "description": "Use a MAISPO tool that writes. Some answers say that the request waits for a person: do not "
                    "repeat it, check it with stato_richiesta.", "annotations": {"readOnlyHint": False, "destructiveHint": True}, "inputSchema": call})
    return out


def run_tool(m, name, args, direct, read_only):
    tools = m.tools()
    if name == "cerca_strumenti":
        return {"ok": True, "strumenti": search(tools, str(args.get("parole", "")))}
    if name == "stato_richiesta":
        return m.call("GET", f"richieste/{int(args['id'])}")
    if name in ("leggi", "scrivi"):
        target, a, only = args.get("strumento"), args.get("argomenti") or {}, name == "leggi"
    elif name in direct:
        target, a, only = name, args, False
    else:
        return {"ok": False, "error": f"unknown tool: {name}"}
    if target not in tools:
        return {"ok": False, "error": f"{target} is not a tool of this token: search it with cerca_strumenti"}
    if (only or read_only) and not reads(tools[target]):
        return {"ok": False, "error": f"{target} writes: " + ("this bridge only reads" if read_only else "use scrivi")}
    return m.use(target, a)


def answer(m, msg, direct, read_only):
    method, p = msg.get("method"), msg.get("params") or {}
    if method == "initialize":
        v = p.get("protocolVersion")
        return {"protocolVersion": v if v in PROTOCOLS else PROTOCOLS[0], "capabilities": {"tools": {}},
                "serverInfo": {"name": "maispo", "version": VERSION}}
    if method == "ping":
        return {}
    if method == "tools/list":
        shown = [{k: t[k] for k in ("name", "description", "inputSchema")} | {"annotations": {"readOnlyHint": reads(t)}}
                 for n, t in (m.tools().items() if direct else ()) if n in direct and (reads(t) or not read_only)]
        return {"tools": own_tools(read_only) + shown}
    if method == "tools/call":
        try:
            r = run_tool(m, p.get("name"), p.get("arguments") or {}, direct, read_only)
        except (RuntimeError, KeyError, TypeError, ValueError) as e:
            r = {"ok": False, "error": str(e)}
        return {"content": [{"type": "text", "text": json.dumps(r, ensure_ascii=False)}], "isError": r.get("ok") is False}
    raise LookupError(method)


def main():
    missing = [k for k in ("MAISPO_URL", "MAISPO_TOKEN", "MAISPO_AZIENDA") if not os.environ.get(k)]
    if missing:
        raise SystemExit("missing: " + ", ".join(missing))
    m = Maispo(os.environ["MAISPO_URL"], os.environ["MAISPO_TOKEN"], os.environ["MAISPO_AZIENDA"])
    direct = {x.strip() for x in os.environ.get("MAISPO_STRUMENTI", "").split(",") if x.strip()}
    read_only = os.environ.get("MAISPO_SOLA_LETTURA") == "1"
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            out = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "not JSON"}}
        else:
            if not isinstance(msg, dict) or "id" not in msg:
                continue                                        # a notification has no answer
            out = {"jsonrpc": "2.0", "id": msg["id"]}
            try:
                out["result"] = answer(m, msg, direct, read_only)
            except LookupError as e:
                out["error"] = {"code": -32601, "message": f"method not found: {e}"}
            except RuntimeError as e:
                out["error"] = {"code": -32000, "message": str(e)}
        sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
