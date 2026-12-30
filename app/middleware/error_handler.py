import logging

from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


async def error_inesperado(request, exc):
    logger.error(
        "Error interno en %s %s (%s)",
        request.method,
        getattr(request.scope.get("route"), "path", "?"),
        type(exc).__name__,
    )
    return JSONResponse(
        status_code=500, content={"detail": "Error interno del servidor"}
    )
