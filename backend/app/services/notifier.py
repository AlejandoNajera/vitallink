from dataclasses import dataclass, field
from typing import Protocol
from uuid import uuid4

from app.core.config import Settings, get_settings


@dataclass(frozen=True)
class NotificationResult:
    channel: str
    status: str
    sid: str | None
    recipient: str
    body: str


class AlertNotifier(Protocol):
    def send_whatsapp_alert(self, body: str, recipient: str | None = None) -> NotificationResult: ...


@dataclass
class MockTwilioWhatsAppNotifier:
    """Notificador 100% mockeado en memoria; nunca ejecuta llamadas de red a Twilio."""

    default_recipient: str = "whatsapp:+51900000000"
    sent_messages: list[NotificationResult] = field(default_factory=list)

    def send_whatsapp_alert(self, body: str, recipient: str | None = None) -> NotificationResult:
        target = recipient or self.default_recipient
        result = NotificationResult(
            channel="twilio_whatsapp_mock",
            status="MOCKED",
            sid=f"MOCK_SM_{uuid4().hex[:16]}",
            recipient=target,
            body=body,
        )
        self.sent_messages.append(result)
        return result


class TwilioWhatsAppNotifier:
    """Cliente real de Twilio WhatsApp (solo activo cuando TWILIO_MOCK=false)."""

    def __init__(self, settings: Settings) -> None:
        self._account_sid = settings.twilio_account_sid
        self._auth_token = settings.twilio_auth_token
        self._from_number = settings.twilio_whatsapp_from
        self._default_to = settings.twilio_whatsapp_to

    def send_whatsapp_alert(self, body: str, recipient: str | None = None) -> NotificationResult:
        from twilio.rest import Client

        target = recipient or self._default_to
        client = Client(self._account_sid, self._auth_token)
        message = client.messages.create(
            from_=self._from_number,
            to=target,
            body=body,
        )
        return NotificationResult(
            channel="twilio_whatsapp",
            status="SENT",
            sid=getattr(message, "sid", None),
            recipient=target,
            body=body,
        )


_default_mock_notifier = MockTwilioWhatsAppNotifier()


def get_notifier() -> AlertNotifier:
    settings = get_settings()
    if settings.twilio_mock:
        _default_mock_notifier.default_recipient = settings.twilio_whatsapp_to
        return _default_mock_notifier
    return TwilioWhatsAppNotifier(settings)
