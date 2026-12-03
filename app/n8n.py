import logging
import os

import requests


logger = logging.getLogger(__name__)


def send_webhook(payload: dict) -> bool:
    webhook_url = os.getenv("N8N_WEBHOOK_URL", "").strip()
    if not webhook_url:
        logger.warning("N8N_WEBHOOK_URL is not set; the purchase order was not sent to n8n.")
        return False

    try:
        response = requests.post(webhook_url, json=payload, timeout=10)
        response.raise_for_status()
    except requests.RequestException as error:
        logger.warning("Could not send purchase order to n8n: %s", error)
        return False
    return True
