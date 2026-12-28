Juniper Apstra Add-on for Splunk

**Download:** [TA-juniper_apstra_for_splunk-1.2.0.tgz](https://github.com/zmour/TA-juniper_apstra_for_splunk/releases/latest)
================================
Version 1.2.0 - Author: Ali Zemour (ali.zemour@gmail.com) - License: Apache 2.0

Collects Juniper Apstra (intent-based networking for data centers) anomalies and inventory through
the Apstra REST API.

Compatibility: Splunk Enterprise and Splunk Cloud 9.0+, Python 3.9 to 3.13. Apstra 4.x / 5.x / 6.x.

Where to install
  * Heavy forwarder / Inputs Data Manager / Splunk Cloud search head (Victoria): data collection
  * Search heads: props, eventtypes, tags

Setup
  1. Apstra: create a user with a read-only role (viewer).
  2. Configuration > Proxy (optional): http, socks4 or socks5, used for every call.
  3. Configuration > Apstra Server: https URL of the server, username, password (stored encrypted),
     TLS certificate verification.
  4. Inputs > Create New Input:
       Anomalies (all blueprints)          sourcetypes apstra:anomaly, apstra:anomaly:summary
       Blueprints and managed devices      sourcetypes apstra:blueprint, apstra:system

How the anomaly input works
  * POST /api/aaa/login (session token, header AuthToken), GET /api/blueprints, then
    GET /api/blueprints/<id>/anomalies for each blueprint, then POST /api/aaa/logout.
  * Apstra returns the current anomalies (a state, not a log). The add-on compares them with the
    previous run (KV Store collection ta_apstra_checkpoints) and writes:
       state=raised   new anomaly          state=changed  severity / expected / actual changed
       state=cleared  anomaly gone         state=active   every active anomaly (option)
  * One apstra:anomaly:summary event per blueprint and run: anomaly_count, by_type, by_severity.

CIM: eventtype apstra_anomaly_raised -> alert (signature, severity, dest, description, type=alarm).

Example searches
  eventtype=apstra_anomaly_raised | stats count by blueprint_label anomaly_type severity
  sourcetype=apstra:anomaly:summary | timechart latest(anomaly_count) by blueprint_label
  sourcetype=apstra:anomaly anomaly_type=bgp | table _time state dest identity.destination_ip expected.value actual.value

Troubleshooting
  index=_internal source=*ta_juniper_apstra_for_splunk_* (ERROR OR WARNING)
  401 on /api/aaa/login: wrong credentials; TLS error: install the CA or untick certificate verification.

Security: the password is stored encrypted and never logged. Read-only API calls only.

Release notes
-------------
1.2.0
- New icon and logo.
- Proxy: if the proxy settings cannot be read, the collection now stops and logs the error instead of silently going out without the proxy.

## License

Apache-2.0. Bundled libraries keep their own license.
