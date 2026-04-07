"""Structured logging configuration using loguru."""

from __future__ import annotations

import sys

from loguru import logger

from app.config.settings import settings


def setup_logging() -> None:
    """Configure loguru with structured JSON output for production, pretty for dev."""
    logger.remove()

    if settings.DEBUG:
        logger.add(
            sys.stderr,
            level="DEBUG",
            format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
            colorize=True,
        )
    else:
        logger.add(
            sys.stderr,
            level="INFO",
            format="{message}",
            serialize=True,  # JSON output for log aggregation
        )

    logger.add(
        "logs/vela.log",
        rotation="100 MB",
        retention="30 days",
        compression="gz",
        level="INFO",
        serialize=not settings.DEBUG,
    )
