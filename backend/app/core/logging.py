import sys
from loguru import logger

def setup_logging():
    logger.remove()
    logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level="INFO",
        backtrace=True,
        diagnose=True,
    )
    logger.add(
        "logs/nlp2sql_platform.json",
        rotation="10 MB",
        retention="30 days",
        format="{time} | {level} | {name}:{function}:{line} | {message}",
        level="DEBUG",
        serialize=True
    )
    logger.info("Structured logging system initialized.")

setup_logging()
