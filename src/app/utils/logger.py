"""Application logger configuration"""

import logging

def get_logger():
    """Configure the application logger"""

    # Configure basic logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(message)s"
    )

    # Silence verbose logs from external libraries
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)

    return logging.getLogger(__name__)

