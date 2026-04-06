"""Webhook Service - dispatches webhook events."""

import json
import threading
import requests
from datetime import datetime, timezone
from models.webhook import Webhook


class WebhookService:
    """Dispatches webhook events to registered endpoints."""

    @staticmethod
    def dispatch(event_name, payload):
        """Dispatch event to all matching webhooks."""
        all_hooks = Webhook.list_all(per_page=9999)
        for hook in all_hooks.get("items", []):
            if hook.get("is_active") != "true":
                continue
            events = hook.get("events", "").split(",")
            if event_name in events or "*" in events:
                thread = threading.Thread(
                    target=WebhookService._send,
                    args=(hook, event_name, payload),
                    daemon=True,
                )
                thread.start()

    @staticmethod
    def _send(hook, event_name, payload):
        """Send webhook request."""
        try:
            resp = requests.post(
                hook["url"],
                json={
                    "event": event_name,
                    "payload": payload,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                },
                headers={"Content-Type": "application/json"},
                timeout=10,
            )
            Webhook.update(hook["id"], {
                "last_triggered_at": datetime.now(timezone.utc).isoformat(),
                "last_status_code": str(resp.status_code),
            })
            if resp.status_code >= 400:
                count = int(hook.get("failure_count", 0)) + 1
                Webhook.update(hook["id"], {"failure_count": str(count)})
        except Exception:
            count = int(hook.get("failure_count", 0)) + 1
            Webhook.update(hook["id"], {
                "failure_count": str(count),
                "last_status_code": "0",
            })

