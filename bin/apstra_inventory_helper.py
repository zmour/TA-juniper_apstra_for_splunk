"""Apstra blueprints and managed devices -> apstra:blueprint, apstra:system (snapshot)."""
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
            host = account["server_url"].split("//")[-1].split("/")[0]
            now = time.time()
            bps = api.blueprints()
            for bp in bps:
                event_writer.write_event(smi.Event(data=json.dumps(dict(bp, record_type="blueprint"), separators=(",", ":")),
                                                   time="%.3f" % now, index=item.get("index"), sourcetype="apstra:blueprint",
                                                   host=host, source="apstra:blueprints"))
            systems = ap.systems(api)
            for s in systems:
                event_writer.write_event(smi.Event(data=json.dumps(dict(s, record_type="system"), separators=(",", ":")),
                                                   time="%.3f" % now, index=item.get("index"), sourcetype="apstra:system",
                                                   host=host, source="apstra:systems"))
            logger.info("input=%s blueprints=%s systems=%s", name, len(bps), len(systems))
        except Exception:
            logger.exception("input=%s collection failed", name)
        finally:
            if api:
                api.logout()
