"""Étape 3.3.8 — envoi des notifications client par email (SMTP).

Sans configuration SMTP, aucun réseau n'est appelé : la notification reste
tracée dans le journal d'audit par ``client_notifications.record_client_notification``.
L'envoi est un canal d'exploitation : son échec ne doit jamais faire échouer une
décision métier déjà enregistrée.

Aucune donnée d'identité n'est écrite dans les journaux applicatifs : seul le
type d'erreur est conservé.
"""

from __future__ import annotations

import logging
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage

from app.config import settings

logger = logging.getLogger("creditrisk.notifications")

SUBJECT = "CreditRisk AI — suivi de votre demande de crédit"
SIGNATURE = (
    "\n\nCe message est envoyé automatiquement, merci de ne pas y répondre.\n"
    "Pour toute question, contactez votre chargé de clientèle."
)


@dataclass(frozen=True)
class DeliveryResult:
    """Résultat d'une tentative d'envoi, destiné à la piste d'audit."""

    attempted: bool
    sent: bool
    status: str  # sent | not_configured | no_address | failed:...


def notifications_configured(config=settings) -> bool:
    """Vrai seulement si l'envoi est activé et qu'un expéditeur est défini."""
    # Mode démonstration : jamais de véritable email, même si SMTP est configuré.
    from app.demo.context import is_demo_request

    if is_demo_request():
        return False
    sender = (config.smtp_from or config.smtp_username or "").strip()
    return bool(config.notifications_enabled and config.smtp_host.strip() and sender)


def validate_notification_configuration(config=settings) -> None:
    """Refuse au démarrage une activation d'envoi incomplète."""
    if not config.notifications_enabled:
        return
    missing = [
        name
        for name, value in (
            ("SMTP_HOST", config.smtp_host),
            ("SMTP_FROM", config.smtp_from),
        )
        if not str(value or "").strip()
    ]
    if missing:
        raise RuntimeError(
            "Démarrage refusé : NOTIFICATIONS_ENABLED=true sans "
            + " ni ".join(missing)
            + ". Renseignez l'hôte SMTP et l'adresse d'expédition, ou laissez "
            "l'envoi désactivé : seule la trace d'audit sera écrite."
        )
    if not 1 <= int(config.smtp_port) <= 65535:
        raise RuntimeError(
            f"Démarrage refusé : SMTP_PORT={config.smtp_port} hors bornes (1 à 65535)."
        )
    if bool(config.smtp_ssl) and bool(config.smtp_starttls):
        raise RuntimeError(
            "Démarrage refusé : SMTP_SSL et SMTP_STARTTLS sont exclusifs. "
            "Choisir l'un des deux selon le fournisseur."
        )


def build_message(to: str, body: str, config=settings) -> EmailMessage:
    """Message texte simple, sans HTML ni pièce jointe."""
    sender = (config.smtp_from or config.smtp_username).strip()
    message = EmailMessage()
    message["From"] = sender
    message["To"] = to
    message["Subject"] = SUBJECT
    message.set_content(body + SIGNATURE)
    return message


def send_email(to: str, body: str, config=settings) -> tuple[bool, str | None]:
    """Envoie un message. Retourne ``(envoyé, type d'erreur)``, sans lever."""
    if not notifications_configured(config):
        return False, "not_configured"
    message = build_message(to, body, config)
    timeout = float(config.notification_timeout_seconds)
    try:
        if config.smtp_ssl:
            with smtplib.SMTP_SSL(
                config.smtp_host, int(config.smtp_port), timeout=timeout,
                context=ssl.create_default_context(),
            ) as smtp:
                if config.smtp_username:
                    smtp.login(config.smtp_username, config.smtp_password)
                smtp.send_message(message)
        else:
            with smtplib.SMTP(
                config.smtp_host, int(config.smtp_port), timeout=timeout
            ) as smtp:
                smtp.ehlo()
                if config.smtp_starttls:
                    smtp.starttls(context=ssl.create_default_context())
                    smtp.ehlo()
                if config.smtp_username:
                    smtp.login(config.smtp_username, config.smtp_password)
                smtp.send_message(message)
        return True, None
    except Exception as exc:  # réseau, TLS, authentification, adresse refusée
        logger.warning(
            "notification_email_failed",
            extra={
                "event": "notification_email_failed",
                "error_type": type(exc).__name__,
            },
        )
        return False, type(exc).__name__


def deliver_client_email(customer, content: str, config=settings) -> DeliveryResult:
    """Tente l'envoi au client ; ne lève jamais."""
    if not notifications_configured(config):
        return DeliveryResult(attempted=False, sent=False, status="not_configured")
    address = (getattr(customer, "email", None) or "").strip()
    if not address:
        return DeliveryResult(attempted=False, sent=False, status="no_address")
    sent, error = send_email(address, content, config)
    if sent:
        return DeliveryResult(attempted=True, sent=True, status="sent")
    return DeliveryResult(attempted=True, sent=False, status=f"failed:{error}")
