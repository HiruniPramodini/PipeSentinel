"""Native local runner using the validated host/port settings."""

import uvicorn

from pipesentinel.platform.config import get_settings


def main() -> None:
    settings = get_settings()
    uvicorn.run(
        "pipesentinel.api.main:app",
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
