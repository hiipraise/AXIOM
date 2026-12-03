# app/utils/error_tracking.py
"""Optional Sentry error tracking.

Everything here is a no-op unless ``SENTRY_DSN`` is set, so development and
tests run without a Sentry account and without network access. When a DSN is
configured, unhandled backend exceptions are reported to Sentry with the request
path and method attached, which is what makes a production 500 visible instead
of sitting unread in a container log.
"""

import logging

logger = logging.getLogger(__name__)

_initialised = False


def init_error_tracking(
    dsn: str,
    environment: str,
    release: str = "",
    traces_sample_rate: float = 0.0,
) -> bool:
    """Initialise Sentry if a DSN is configured. Returns True when enabled."""
    global _initialised

    if not dsn:
        logger.info("error tracking disabled: SENTRY_DSN is not set")
        return False

    if _initialised:
        return True

    import sentry_sdk

    # No request bodies, cookies or headers are attached: Sentry SDK 3.x does
    # not collect PII by default, and we keep it that way — CV contents, emails
    # and tokens must never leave the deployment.
    sentry_sdk.init(
        dsn=dsn,
        environment=environment,
        release=release or None,
        traces_sample_rate=traces_sample_rate,
    )
    _initialised = True
    logger.info("error tracking enabled", extra={"environment": environment})
    return True


def capture_exception(exc: BaseException, **tags: object) -> None:
    """Report an exception to Sentry when tracking is enabled."""
    if not _initialised:
        return
    try:
        import sentry_sdk

        with sentry_sdk.new_scope() as scope:
            for key, value in tags.items():
                scope.set_tag(key, str(value))
            sentry_sdk.capture_exception(exc)
    except Exception:  # pragma: no cover - tracking must never break a request
        logger.debug("failed to report exception to Sentry", exc_info=True)
