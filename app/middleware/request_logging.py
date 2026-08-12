import logging
import time
import uuid

from fastapi import Request


logger = logging.getLogger("api")
logger.setLevel(logging.INFO)


async def request_logging_middleware(
    request: Request,
    call_next
):
    request_id = request.headers.get("X-Request-ID")

    if not request_id:
        request_id = str(uuid.uuid4())

    request.state.request_id = request_id

    start_time = time.time()

    print(
        f"REQUEST_STARTED | "
        f"request_id={request_id} | "
        f"method={request.method} | "
        f"path={request.url.path}"
    )

    logger.info(
        "REQUEST_STARTED | "
        "request_id=%s | "
        "method=%s | "
        "path=%s",
        request_id,
        request.method,
        request.url.path
    )

    try:
        response = await call_next(request)

        duration = time.time() - start_time

        response.headers["X-Request-ID"] = request_id

        print(
            f"REQUEST_COMPLETED | "
            f"request_id={request_id} | "
            f"status_code={response.status_code} | "
            f"duration={duration:.4f}s"
        )

        logger.info(
            "REQUEST_COMPLETED | "
            "request_id=%s | "
            "status_code=%s | "
            "duration=%.4fs",
            request_id,
            response.status_code,
            duration
        )

        return response

    except Exception as exc:
        duration = time.time() - start_time

        print(
            f"REQUEST_FAILED | "
            f"request_id={request_id} | "
            f"duration={duration:.4f}s | "
            f"error={exc}"
        )

        logger.exception(
            "REQUEST_FAILED | "
            "request_id=%s | "
            "duration=%.4fs | "
            "error=%s",
            request_id,
            duration,
            str(exc)
        )

        raise