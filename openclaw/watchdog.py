"""Watchdog monitoring for OpenClaw workflows."""

import asyncio
import os
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Callable, Optional

import aiohttp


class AlertLevel(Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class Alert:
    """An alert to be sent via configured channels."""

    level: AlertLevel
    title: str
    message: str
    source: str = "openclaw"
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class Watchdog:
    """Monitors workflow execution and sends alerts."""

    def __init__(self):
        self._checks: list[tuple[str, Callable[[], bool], AlertLevel]] = []
        self._alert_handlers: list[Callable[[Alert], None]] = []
        self._running = False

        # Auto-configure from environment
        if os.getenv("TELEGRAM_BOT_TOKEN"):
            self.add_telegram_handler()
        if os.getenv("SLACK_WEBHOOK_URL"):
            self.add_slack_handler()

    def add_check(
        self,
        name: str,
        check: Callable[[], bool],
        alert_level: AlertLevel = AlertLevel.ERROR,
    ):
        """Add a health check."""
        self._checks.append((name, check, alert_level))

    def add_alert_handler(self, handler: Callable[[Alert], None]):
        """Add a custom alert handler."""
        self._alert_handlers.append(handler)

    def add_telegram_handler(self):
        """Add Telegram alert handler."""
        token = os.getenv("TELEGRAM_BOT_TOKEN")
        chat_id = os.getenv("TELEGRAM_CHAT_ID")

        if not token or not chat_id:
            return

        async def send_telegram(alert: Alert):
            emoji = {
                AlertLevel.INFO: "ℹ️",
                AlertLevel.WARNING: "⚠️",
                AlertLevel.ERROR: "❌",
                AlertLevel.CRITICAL: "🚨",
            }
            text = f"{emoji[alert.level]} *{alert.title}*\n\n{alert.message}\n\n_{alert.source} | {alert.timestamp.strftime('%H:%M:%S')}_"

            url = f"https://api.telegram.org/bot{token}/sendMessage"
            async with aiohttp.ClientSession() as session:
                await session.post(
                    url,
                    json={
                        "chat_id": chat_id,
                        "text": text,
                        "parse_mode": "Markdown",
                    },
                )

        self._alert_handlers.append(lambda a: asyncio.create_task(send_telegram(a)))

    def add_slack_handler(self):
        """Add Slack webhook alert handler."""
        webhook_url = os.getenv("SLACK_WEBHOOK_URL")

        if not webhook_url:
            return

        async def send_slack(alert: Alert):
            color = {
                AlertLevel.INFO: "#36a64f",
                AlertLevel.WARNING: "#ffcc00",
                AlertLevel.ERROR: "#ff0000",
                AlertLevel.CRITICAL: "#8b0000",
            }

            payload = {
                "attachments": [
                    {
                        "color": color[alert.level],
                        "title": alert.title,
                        "text": alert.message,
                        "footer": alert.source,
                        "ts": int(alert.timestamp.timestamp()),
                    }
                ]
            }

            async with aiohttp.ClientSession() as session:
                await session.post(webhook_url, json=payload)

        self._alert_handlers.append(lambda a: asyncio.create_task(send_slack(a)))

    async def send_alert(self, alert: Alert):
        """Send alert through all configured handlers."""
        for handler in self._alert_handlers:
            try:
                result = handler(alert)
                if asyncio.iscoroutine(result):
                    await result
            except Exception as e:
                print(f"Alert handler error: {e}")

    async def run_checks(self) -> list[Alert]:
        """Run all health checks and return any alerts."""
        alerts = []
        for name, check, level in self._checks:
            try:
                if not check():
                    alert = Alert(
                        level=level,
                        title=f"Health Check Failed: {name}",
                        message=f"The health check '{name}' returned False",
                    )
                    alerts.append(alert)
                    await self.send_alert(alert)
            except Exception as e:
                alert = Alert(
                    level=AlertLevel.ERROR,
                    title=f"Health Check Error: {name}",
                    message=f"Exception during check: {e}",
                )
                alerts.append(alert)
                await self.send_alert(alert)

        return alerts

    async def start(self, interval_seconds: int = 60):
        """Start continuous monitoring."""
        self._running = True
        while self._running:
            await self.run_checks()
            await asyncio.sleep(interval_seconds)

    def stop(self):
        """Stop monitoring."""
        self._running = False
