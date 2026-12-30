
"""Rotating file and console logging configuration."""



from __future__ import annotations



import logging

from logging.handlers import RotatingFileHandler

from pathlib import Path





def setup_logging(

    log_dir: Path = Path("logs"),

    log_file: str = "aura.log",

    level: int = logging.INFO,

) -> logging.Logger:

    """Configure and return the root `aura` logger."""

    logger = logging.getLogger("aura")

    logger.setLevel(level)

    logger.propagate = False



    if logger.handlers:

        return logger



    formatter = logging.Formatter(

        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",

        datefmt="%Y-%m-%d %H:%M:%S",

    )



    console_handler = logging.StreamHandler()

    console_handler.setLevel(level)

    console_handler.setFormatter(formatter)

    logger.addHandler(console_handler)



    try:

        log_dir.mkdir(parents=True, exist_ok=True)

        file_handler = RotatingFileHandler(

            filename=log_dir / log_file,

            maxBytes=1_048_576,  # 1 MB

            backupCount=3,

            encoding="utf-8",

        )

        file_handler.setLevel(level)

        file_handler.setFormatter(formatter)

        logger.addHandler(file_handler)

    except OSError as exc:

        logger.warning("File logging disabled; continuing with console only: %s", exc)



    return logger

