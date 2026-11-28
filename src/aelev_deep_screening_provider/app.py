"""Mutually authenticated owner-facing HTTP application."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Annotated, Protocol

from fastapi import Body, FastAPI, HTTPException
from fastapi.responses import JSONResponse

from .contract import OWNER, TASK, RequestInvalid, parse_request, response
from .engine import ProviderUnavailable


class InferenceEngine(Protocol):
    def infer(self, model_input: dict[str, object]) -> dict[str, object]: ...


def create_app(
    engine: InferenceEngine | None, release_digest: str, blocker: str | None = None
) -> FastAPI:
    app = FastAPI(
        title="AELEV opaque Deep Screening provider",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz")
    def readyz() -> JSONResponse:
        ready = engine is not None
        reason = None if ready else blocker or "PROVIDER_NOT_READY"
        readiness = {
            "schema_version": 1,
            "owner": OWNER,
            "task": TASK,
            "release_digest": release_digest,
            "state": "READY" if ready else "BLOCKED",
            "blocker": reason,
            "capabilities": ["INFERENCE"],
            "observed_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        }
        return JSONResponse(
            {"status": "ready"} if ready else {"detail": reason},
            status_code=200 if ready else 503,
            headers={
                "Cache-Control": "no-store",
                "X-AELEV-Compute-Readiness": json.dumps(
                    readiness, separators=(",", ":")
                ),
            },
        )

    @app.post("/v1/analyze")
    def analyze(payload: Annotated[object, Body()]) -> dict[str, object]:
        if engine is None:
            raise HTTPException(status_code=503, detail=blocker or "PROVIDER_NOT_READY")
        try:
            request = parse_request(payload, release_digest)
            return response(request, release_digest, engine.infer(request.input))
        except RequestInvalid as error:
            raise HTTPException(
                status_code=422, detail="DSS_PROVIDER_REQUEST_INVALID"
            ) from error
        except (ProviderUnavailable, RuntimeError) as error:
            code = (
                str(error)
                if str(error).startswith("PROVIDER_")
                else "PROVIDER_RUNTIME_UNAVAILABLE"
            )
            raise HTTPException(status_code=503, detail=code) from error

    return app
