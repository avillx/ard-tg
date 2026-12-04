import logging

_LOG_LEVEL_LABLES: dict[int, str] = {
    logging.CRITICAL: "CRT",
    logging.ERROR: "ERR",
    logging.WARNING: "WRN",
    logging.INFO: "INF",
    logging.DEBUG: "DBG",
}


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s %(asctime)s %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    for log_level, log_level_name in _LOG_LEVEL_LABLES.items():
        logging.addLevelName(log_level, log_level_name)
