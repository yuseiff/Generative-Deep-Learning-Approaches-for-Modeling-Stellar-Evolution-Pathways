"""Minimal Gaia TAP client. Avoids astroquery's import-time status check
and fails loudly when a server returns a maintenance (HTML) page."""
import io
import time

import pandas as pd
import requests

SERVERS = {
    "esa": "https://gea.esac.esa.int/tap-server/tap",
    "ari": "https://gaia.ari.uni-heidelberg.de/tap",
}


class TapError(RuntimeError):
    pass


def _base(server):
    return SERVERS.get(server, server).rstrip("/")


def _check_not_html(text):
    head = text.lstrip()[:300].lower()
    if head.startswith("<!doctype") or head.startswith("<html") or "down for maintenance" in head:
        raise TapError("Server returned an HTML page (maintenance?): " + text.strip()[:120])


def _params(adql, maxrec=None):
    p = {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": adql}
    if maxrec is not None:
        p["MAXREC"] = str(maxrec)
    return p


def run_sync(adql, server="esa", timeout=120):
    r = requests.post(f"{_base(server)}/sync", data=_params(adql), timeout=timeout)
    _check_not_html(r.text)
    if r.status_code != 200:
        raise TapError(f"HTTP {r.status_code}: {r.text[:300]}")
    return pd.read_csv(io.StringIO(r.text))


def run_async(adql, server="esa", poll=5, max_wait=3600, timeout=60, maxrec=None):
    r = requests.post(f"{_base(server)}/async", data=_params(adql, maxrec), timeout=timeout)
    _check_not_html(r.text)
    job = r.url.rstrip("/")
    start = time.time()
    while True:
        phase = requests.get(f"{job}/phase", timeout=timeout).text.strip()
        if phase == "PENDING":
            requests.post(f"{job}/phase", data={"PHASE": "RUN"}, timeout=timeout)
        elif phase == "COMPLETED":
            break
        elif phase in ("ERROR", "ABORTED"):
            err = requests.get(f"{job}/error", timeout=timeout).text[:400]
            raise TapError(f"Job {phase}: {err}")
        if time.time() - start > max_wait:
            raise TapError("Timed out waiting for the job")
        time.sleep(poll)
    res = requests.get(f"{job}/results/result", timeout=600)
    _check_not_html(res.text)
    return pd.read_csv(io.StringIO(res.text))