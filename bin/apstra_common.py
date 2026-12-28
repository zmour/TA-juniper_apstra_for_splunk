"""Juniper Apstra REST API: session token, blueprints, anomalies (raised / changed / cleared), systems."""
import hashlib
import json

import ta_common as tc

ADDON = "TA-juniper_apstra_for_splunk"


class Apstra(object):
    def __init__(self, client, account):
        self.client = client
        self.base = account["server_url"].rstrip("/")
        tok = client.json("POST", self.base + "/api/aaa/login",
                          data={"username": account["username"], "password": account["password"]})
        self.headers = {"AuthToken": tok["token"]}

    def get(self, path):
        return self.client.json("GET", self.base + path, headers=self.headers)

    def logout(self):
        try:
            self.client.request("POST", self.base + "/api/aaa/logout", headers=self.headers, data={})
        except Exception:  # best effort: the session expires anyway
            pass

    def blueprints(self, wanted=None):
        items = self.get("/api/blueprints").get("items") or []
        if wanted:
            items = [b for b in items if b.get("label") in wanted or b.get("id") in wanted]
        return items

    def anomalies(self, blueprint_id):
        return self.get("/api/blueprints/{}/anomalies".format(blueprint_id)).get("items") or []


def fingerprint(a):
    """What makes an anomaly 'change': severity, expected/actual values, role."""
    keep = {k: a.get(k) for k in ("severity", "expected", "actual", "role")}
    return hashlib.sha1(json.dumps(keep, sort_keys=True).encode()).hexdigest()[:16]


def diff(blueprint, current, previous, emit_active=False):
    """current: anomaly list; previous: {id: {"fp":..., "a": anomaly}}. Returns (events, new_previous)."""
    prev = previous or {}
    now_map = {a["id"]: a for a in current if a.get("id")}
    out = []
    for aid, a in now_map.items():
        p = prev.get(aid)
        if p is None:
            state = "raised"
        elif p["fp"] != fingerprint(a):
            state = "changed"
        else:
            state = "active" if emit_active else None
        if state:
            out.append(dict(a, state=state, blueprint_id=blueprint["id"], blueprint_label=blueprint.get("label")))
    for aid, p in prev.items():
        if aid not in now_map:
            out.append(dict(p["a"], state="cleared", blueprint_id=blueprint["id"], blueprint_label=blueprint.get("label")))
    new = {aid: {"fp": fingerprint(a), "a": {k: a.get(k) for k in ("id", "anomaly_type", "severity", "role", "identity", "expected", "actual")}}
           for aid, a in now_map.items()}
    return out, new


def summary(blueprint, current):
    by_type, by_sev = {}, {}
    for a in current:
        by_type[a.get("anomaly_type") or "unknown"] = by_type.get(a.get("anomaly_type") or "unknown", 0) + 1
        by_sev[a.get("severity") or "unknown"] = by_sev.get(a.get("severity") or "unknown", 0) + 1
    return {"record_type": "anomaly_summary", "blueprint_id": blueprint["id"], "blueprint_label": blueprint.get("label"),
            "design": blueprint.get("design"), "anomaly_count": len(current), "by_type": by_type, "by_severity": by_sev}


def systems(api):
    try:
        return api.get("/api/systems").get("items") or []
    except tc.HttpError as e:
        if e.status in (403, 404):
            return []
        raise
