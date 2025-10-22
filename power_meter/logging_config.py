"""
Logging configuration for power_meter package.
"""

import logging
import sys


def setup_logging(verbose: bool = False) -> None:
    """
    Configure logging for the power_meter package.

    Args:
        verbose: If True, set log level to DEBUG; otherwise INFO
    """
    # Determine log level
    log_level = logging.DEBUG if verbose else logging.INFO

    # Configure root logger
    logging.basicConfig(
        level=log_level,
        format='%(levelname)s: %(message)s',
        stream=sys.stderr,
        force=True  # Override any existing configuration
    )

    # Set level for our package loggers
    package_logger = logging.getLogger('power_meter')
    package_logger.setLevel(log_level)


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger for the specified module.

    Args:
        name: Logger name (typically __name__)

    Returns:
        Configured logger instance
    """
    return logging.getLogger(name)
