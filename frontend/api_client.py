import os

import requests
import streamlit as st


def _base_url() -> str:
    try:
        return st.secrets["BACKEND_URL"].rstrip("/")
    except Exception:
        return os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")


def _raise(resp: requests.Response):
    if not resp.ok:
        try:
            detail = resp.json().get("detail", resp.text)
        except Exception:
            detail = resp.text
        raise RuntimeError(f"{resp.status_code}: {detail}")
    return resp.json()


def chat(messages: list[dict]) -> dict:
    payload = {"messages": [{"role": m["role"], "content": m["content"]} for m in messages]}
    # long timeout: free hosting can take ~1 min to wake up
    return _raise(requests.post(f"{_base_url()}/chat", json=payload, timeout=120))


def list_incidents(**filters) -> list[dict]:
    params = {k: v for k, v in filters.items() if v}
    return _raise(requests.get(f"{_base_url()}/incidents", params=params, timeout=60))


def update_incident(incident_id: int, **fields) -> dict:
    return _raise(requests.patch(f"{_base_url()}/incidents/{incident_id}", json=fields, timeout=60))


def stats() -> dict:
    return _raise(requests.get(f"{_base_url()}/incidents/stats/summary", timeout=60))
