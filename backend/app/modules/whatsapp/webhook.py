"""Secure inbound webhook endpoints for Meta WhatsApp Cloud API.

GET verifies the webhook subscription.
POST validates Meta's X-Hub-Signature-256 and acknowledges webhook events.

This initial integration intentionally does not persist messages or statuses.
Database-backed inbox/outbox processing will be added in a later step.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import PlainTextResponse

from app.core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/webhooks/whatsapp",
    tags=["WhatsApp Webhooks"],
)


@router.get("")
async def verify_webhook(request: Request) -> PlainTextResponse:
    """Handle Meta's webhook subscription verification challenge."""
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")

    configured_token = settings.WHATSAPP_VERIFY_TOKEN
    if not configured_token:
        logger.error("WhatsApp webhook verification token is not configured.")
        raise HTTPException(
            status_code=503,
            detail="WhatsApp webhook verification is not configured.",
        )

    if (
        mode == "subscribe"
        and token is not None
        and hmac.compare_digest(token, configured_token)
        and challenge is not None
    ):
        logger.info("Meta WhatsApp webhook subscription verified.")
        return PlainTextResponse(content=challenge, status_code=200)

    logger.warning("Meta WhatsApp webhook verification was rejected.")
    raise HTTPException(status_code=403, detail="Webhook verification failed.")


def _valid_meta_signature(body: bytes, signature: str | None) -> bool:
    """Validate the SHA-256 HMAC signature using the Meta App Secret."""
    app_secret = settings.WHATSAPP_APP_SECRET
    if not app_secret or not signature:
        return False

    expected = "sha256=" + hmac.new(
        app_secret.encode("utf-8"),
        body,
        hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(expected, signature)


def _process_change_value(value: dict[str, Any]) -> None:
    """Log safe event metadata; do not log message contents or phone numbers."""
    messages = value.get("messages", [])
    statuses = value.get("statuses", [])

    if isinstance(messages, list):
        for message in messages:
            if isinstance(message, dict):
                logger.info(
                    "WhatsApp inbound event received (type=%s, message_id_present=%s).",
                    message.get("type", "unknown"),
                    bool(message.get("id")),
                )

    if isinstance(statuses, list):
        for status in statuses:
            if isinstance(status, dict):
                logger.info(
                    "WhatsApp status event received (status=%s, message_id_present=%s).",
                    status.get("status", "unknown"),
                    bool(status.get("id")),
                )


@router.post("")
async def receive_webhook(request: Request) -> dict[str, bool | str]:
    """Receive and validate WhatsApp messages and delivery-status callbacks."""
    body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256")

    if not _valid_meta_signature(body, signature):
        logger.warning("Rejected WhatsApp webhook with invalid/missing signature.")
        raise HTTPException(status_code=403, detail="Invalid webhook signature.")

    try:
        payload = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(status_code=400, detail="Invalid JSON payload.") from None

    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Invalid webhook payload.")

    if payload.get("object") != "whatsapp_business_account":
        raise HTTPException(status_code=400, detail="Unsupported webhook object.")

    entries = payload.get("entry", [])
    if not isinstance(entries, list):
        raise HTTPException(status_code=400, detail="Invalid webhook entries.")

    for entry in entries:
        if not isinstance(entry, dict):
            continue

        changes = entry.get("changes", [])
        if not isinstance(changes, list):
            continue

        for change in changes:
            if not isinstance(change, dict):
                continue

            value = change.get("value", {})
            if isinstance(value, dict):
                _process_change_value(value)

    # Meta expects a fast 200 response. Persistent processing will be added
    # with the WhatsApp message tables and an idempotent event processor.
    return {"success": True, "message": "WhatsApp webhook received."}
