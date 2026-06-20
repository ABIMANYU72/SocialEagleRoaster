import logging
import logging.handlers
from pathlib import Path

LOG_DIR = Path("logs")
LOG_DIRS = ["app", "api", "ai", "github", "email", "jobs"]


def setup_logging(log_level: str = "INFO") -> None:
    for log_dir in LOG_DIRS:
        (LOG_DIR / log_dir).mkdir(parents=True, exist_ok=True)

    log_format = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    # Console handler
    console = logging.StreamHandler()
    console.setFormatter(log_format)
    root_logger.addHandler(console)

    # Per-concern rotating file handlers
    loggers_map: dict[str, list[str]] = {
        "app": ["app.main", "app.core"],
        "api": ["app.api"],
        "ai": ["app.services.review_service", "app.services.roast_service", "app.agents"],
        "github": ["app.services.github_service"],
        "email": ["app.services.email_service"],
        "jobs": ["app.tasks"],
    }
    for concern, logger_names in loggers_map.items():
        handler = logging.handlers.RotatingFileHandler(
            LOG_DIR / concern / f"{concern}.log",
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5,
        )
        handler.setFormatter(log_format)
        for name in logger_names:
            logging.getLogger(name).addHandler(handler)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
