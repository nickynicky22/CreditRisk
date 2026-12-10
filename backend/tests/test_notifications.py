"""Étape 3.3.8 — envoi des notifications client par email (SMTP), sans réseau."""

from types import SimpleNamespace

import pytest

from app.services import notifications


def _config(**overrides):
    values = {
        "notifications_enabled": True,
        "smtp_host": "smtp.test.local",
        "smtp_port": 587,
        "smtp_username": "",
        "smtp_password": "",
        "smtp_from": "no-reply@test.local",
        "smtp_starttls": True,
        "smtp_ssl": False,
        "notification_timeout_seconds": 5.0,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


class FakeSMTP:
    sent = []
    starttls_used = False

    def __init__(self, host, port, timeout=None, context=None):
        self.host = host
        self.port = port

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def ehlo(self):
        return None

    def starttls(self, context=None):
        FakeSMTP.starttls_used = True

    def login(self, username, password):
        return None

    def send_message(self, message):
        FakeSMTP.sent.append(message)


class FailingSMTP(FakeSMTP):
    def __init__(self, *args, **kwargs):
        raise OSError("réseau indisponible")


def _reset():
    FakeSMTP.sent = []
    FakeSMTP.starttls_used = False


def test_disabled_sends_nothing(monkeypatch):
    _reset()
    monkeypatch.setattr(notifications.smtplib, "SMTP", FakeSMTP)

    result = notifications.deliver_client_email(
        SimpleNamespace(email="client@test.local"), "Dossier X", _config(notifications_enabled=False)
    )

    assert result == notifications.DeliveryResult(False, False, "not_configured")
    assert FakeSMTP.sent == []


def test_email_is_sent_with_starttls(monkeypatch):
    _reset()
    monkeypatch.setattr(notifications.smtplib, "SMTP", FakeSMTP)
    customer = SimpleNamespace(email="client@test.local")

    result = notifications.deliver_client_email(customer, "Dossier X — statut approuve.", _config())

    assert result.sent is True
    assert result.status == "sent"
    assert FakeSMTP.starttls_used is True
    message = FakeSMTP.sent[0]
    assert message["To"] == "client@test.local"
    assert message["From"] == "no-reply@test.local"
    assert "Dossier X" in message.get_content()
    assert "envoyé automatiquement" in message.get_content()


def test_customer_without_address_is_skipped(monkeypatch):
    _reset()
    monkeypatch.setattr(notifications.smtplib, "SMTP", FakeSMTP)

    result = notifications.deliver_client_email(SimpleNamespace(email=None), "Dossier X", _config())

    assert result == notifications.DeliveryResult(False, False, "no_address")
    assert FakeSMTP.sent == []


def test_smtp_failure_is_reported_not_raised(monkeypatch):
    _reset()
    monkeypatch.setattr(notifications.smtplib, "SMTP", FailingSMTP)

    result = notifications.deliver_client_email(
        SimpleNamespace(email="client@test.local"), "Dossier X", _config()
    )

    assert result.attempted is True
    assert result.sent is False
    assert result.status == "failed:OSError"


def test_incomplete_configuration_is_refused():
    with pytest.raises(RuntimeError, match="SMTP_FROM"):
        notifications.validate_notification_configuration(_config(smtp_from=""))


def test_ssl_and_starttls_are_exclusive():
    with pytest.raises(RuntimeError, match="exclusifs"):
        notifications.validate_notification_configuration(_config(smtp_ssl=True))


def test_valid_configuration_passes():
    notifications.validate_notification_configuration(_config())
