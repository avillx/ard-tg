import os

from ardtg.build.config import ConfigError, load_config
from ardtg.build.di import build_app_runtime
from ardtg.build.logging import configure_logging

if __name__ == "__main__":
    configure_logging()

    try:
        config = load_config(os.environ)
        app_rt = build_app_runtime(config)
        app_rt.run()
    except ConfigError as err:
        raise SystemExit(err) from err
