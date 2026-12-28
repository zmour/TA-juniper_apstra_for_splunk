"""Apstra anomalies -> apstra:anomaly (raised / changed / cleared [/ active]) + apstra:anomaly:summary per blueprint."""
import json
import time

import import_declare_test  # noqa: F401
from splunklib import modularinput as smi

import apstra_common as ap
import ta_common as tc

ADDON = ap.ADDON


def validate_input(definition):
    pass


def stream_events(inputs, event_writer):
    for input_name, item in inputs.inputs.items():
        name = input_name.split("://")[-1]
        logger = tc.get_logger(ADDON, name)
        api = None
        try:
            session_key = inputs.metadata["session_key"]
            tc.apply_log_level(logger, session_key, ADDON)
            account = tc.get_account(session_key, ADDON, item["account"])
            client = tc.HttpClient(proxy=tc.get_proxy(session_key, ADDON), logger=logger,
                                   verify_ssl=tc.is_true(account.get("verify_ssl", "1")))
            api = ap.Apstra(client, account)
            ckpt = tc.Checkpoint(session_key, ADDON, "ta_apstra_checkpoints")
            wanted = {b.strip() for b in (item.get("blueprints") or "").split(",") if b.strip()}
            host = account["server_url"].split("//")[-1].split("/")[0]
            now = time.time()
            counts = {"raised": 0, "changed": 0, "cleared": 0, "active": 0}
            for bp in api.blueprints(wanted):
                current = api.anomalies(bp["id"])
                key = "anomalies_{}_{}".format(name, bp["id"])
                events, new = ap.diff(bp, current, (ckpt.get(key) or {}).get("anomalies"), tc.is_true(item.get("emit_active", "0")))
                for ev in events:
                    counts[ev["state"]] += 1
                    event_writer.write_event(smi.Event(data=json.dumps(ev, separators=(",", ":")), time="%.3f" % now,
                                                       index=item.get("index"), sourcetype="apstra:anomaly", host=host,
                                                       source="apstra:anomalies:" + (bp.get("label") or bp["id"])))
                event_writer.write_event(smi.Event(data=json.dumps(ap.summary(bp, current), separators=(",", ":")), time="%.3f" % now,
                                                   index=item.get("index"), sourcetype="apstra:anomaly:summary", host=host,
                                                   source="apstra:anomalies:" + (bp.get("label") or bp["id"])))
                ckpt.set(key, {"anomalies": new, "updated": now})
            logger.info("input=%s raised=%s changed=%s cleared=%s active=%s", name, counts["raised"], counts["changed"],
                        counts["cleared"], counts["active"])
        except Exception:
            logger.exception("input=%s collection failed", name)
        finally:
            if api:
                api.logout()
