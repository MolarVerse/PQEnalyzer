"""
Local HTTP server for the PQEnalyzer web front end.

Run with ``pqenalyzer web FILE [FILE ...]``. Binds to loopback only, like
PQViewer: no authentication, do not expose to untrusted networks.
"""

from contextlib import asynccontextmanager
import json
from pathlib import Path
from socket import AF_INET, AF_INET6, create_server
from threading import Timer
import webbrowser

from .._terminal import event_logger, print_web_startup

STATIC_DIR = Path(__file__).resolve().parent / "static"
DEFAULT_HOST = "127.0.0.1"
LOOPBACK_HOSTS = ("127.0.0.1", "localhost", "::1")
DEFAULT_PORT = 8766
# Phones over a VPN pause often; reconnecting costs a full round trip.
KEEP_ALIVE_SECONDS = 75


def _write_startup_banner(url, state):
    """Present the server URL and dataset after successful startup."""
    files = state.status()["files"]
    print_web_startup(url, sum(item["rows"] for item in files), len(files))


def _excluded(text):
    """Parse the hidden file indices of a request, e.g. ``"0,5,7"``."""
    return frozenset(int(part) for part in text.split(",") if part.strip().isdigit())


def create_app(filenames, input_format="auto", reader=None, run_progress=None):
    """
    Build the FastAPI application for already-validated input files.
    """
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import StreamingResponse
    from fastapi.staticfiles import StaticFiles

    from ..readers import create_reader
    from .api import WebState
    from .delivery import FastDelivery

    state = WebState(
        reader if reader is not None
        else create_reader(filenames, input_format))

    @asynccontextmanager
    async def lifespan(_application):
        try:
            yield
        finally:
            state.close()

    application = FastAPI(title="PQEnalyzer Web", lifespan=lifespan)
    application.add_middleware(FastDelivery)
    application.state.web_state = state

    @application.middleware("http")
    async def no_store_api_responses(request, call_next):
        """
        Live-monitoring data must never be served from an HTTP cache.
        """
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    progress_path = Path(run_progress).resolve() if run_progress is not None else None

    @application.get("/api/run-progress")
    def get_run_progress():
        if progress_path is None:
            return None
        try:
            with progress_path.open(encoding="utf-8") as snapshot:
                progress = json.load(snapshot)
            keys = ("state", "stage", "total", "steps", "target")
            if progress["state"] not in {"running", "completed", "failed"}:
                raise ValueError("Invalid run state")
            if not (0 <= progress["steps"] <= progress["target"]
                    and 0 <= progress["stage"] <= progress["total"]):
                raise ValueError("Invalid run counts")
            return {key: progress[key] for key in keys} | {
                key: progress[key] for key in ("elapsed_seconds", "eta_seconds", "steps_per_second")
                if key in progress
            }
        except (OSError, ValueError, TypeError, KeyError) as error:
            raise HTTPException(503, "Run progress is unavailable.") from error

    @application.get("/api/meta")
    def get_meta():
        return state.meta()

    @application.get("/api/status")
    def get_status():
        return state.status()

    @application.post("/api/refresh")
    def post_refresh(session: bool = False, exclude: str = ""):
        try:
            status = state.refresh()
            if session:
                # One round trip for a live update instead of four in a row.
                status["session"] = {
                    "meta": state.meta(),
                    "parameters": state.parameters()["parameters"],
                    "summaries": state.summaries(
                        exclude=_excluded(exclude))["summaries"],
                }
            return status
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error))
        except Exception as error:  # pylint: disable=broad-exception-caught
            event_logger.error("Refresh failed: %s", error)
            raise HTTPException(status_code=500, detail=str(error))

    @application.get("/api/events")
    def get_events():
        """
        Live staleness pushes (text/event-stream). The manual path stays
        POST /api/refresh; GET /api/status stays the poll fallback.
        """
        return StreamingResponse(
            state.events(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-store",
                "X-Accel-Buffering": "no",
            },
        )

    @application.get("/api/parameters")
    def get_parameters():
        return state.parameters()

    @application.get("/api/series")
    def get_series(parameter: str, max_points: int = 4000, exclude: str = "",
                   split: bool = False):
        try:
            return state.series(parameter, max_points=max_points,
                                exclude=_excluded(exclude), split=split)
        except ValueError as error:
            raise HTTPException(status_code=404, detail=str(error))

    @application.get("/api/overlays")
    def get_overlays(
        parameter: str,
        mean: bool = False,
        median: bool = False,
        cumulative_average: bool = False,
        # Compatibility for clients released before the spelling was fixed.
        cummulative_average: bool = False,
        autocorrelation: bool = False,
        running_average: bool = False,
        window_size: str = "",
        exclude: str = "",
    ):
        try:
            return state.overlays(parameter, {
                "mean": mean,
                "median": median,
                "cumulative_average": (
                    cumulative_average or cummulative_average
                ),
                "autocorrelation": autocorrelation,
                "running_average": running_average,
            }, window_size=window_size, exclude=_excluded(exclude))
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error))

    @application.get("/api/histogram")
    def get_histogram(parameter: str, bins: str = "auto", exclude: str = ""):
        try:
            return state.histogram(parameter, bins=bins,
                                   exclude=_excluded(exclude))
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error))

    @application.get("/api/summary")
    def get_summary(parameter: str, exclude: str = ""):
        try:
            return state.summary(parameter, exclude=_excluded(exclude))
        except ValueError as error:
            raise HTTPException(status_code=404, detail=str(error))

    @application.get("/api/summaries")
    def get_summaries(exclude: str = ""):
        try:
            return state.summaries(exclude=_excluded(exclude))
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error))

    if STATIC_DIR.is_dir():
        application.mount(
            "/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
    else:
        @application.get("/")
        def missing_frontend():
            raise HTTPException(
                status_code=404,
                detail="Web frontend not built yet: run "
                "`npm --prefix PQEnalyzer/PQEnalyzer/web/frontend run build`.",
            )

    return application


def serve(filenames, input_format="auto", host=DEFAULT_HOST, port=DEFAULT_PORT,
          open_browser=True, reader=None, log_level="info", run_progress=None):
    """
    Validate inputs, then serve the web front end on loopback.
    """
    if host not in LOOPBACK_HOSTS:
        raise ValueError(
            "--host must be a loopback address (127.0.0.1, localhost or ::1).")

    import uvicorn

    from ..readers import create_reader

    if reader is None:
        try:
            reader = create_reader(filenames, input_format)
        except Exception as error:  # pylint: disable=broad-exception-caught
            raise ValueError(f"Could not open source: {error}")

    url_host = f"[{host}]" if ":" in host else host
    url = f"http://{url_host}:{port}"
    try:
        listener = create_server(
            (host, port), family=AF_INET6 if ":" in host else AF_INET)
    except OSError as error:
        raise ValueError(
            f"Could not start Web server at {url}: {error}. "
            "Choose another --port.") from error
    with listener:
        application = create_app(filenames, input_format, reader=reader, run_progress=run_progress)

        class StreamingServer(uvicorn.Server):
            """Close live streams before Uvicorn waits for connections."""

            async def startup(self, sockets=None):
                await super().startup(sockets=sockets)
                if not self.started:
                    return

                _write_startup_banner(
                    url,
                    application.state.web_state,
                )
                event_logger.info("Server ready.")
                if open_browser:
                    _open_browser_later(url)

            async def shutdown(self, sockets=None):
                was_started = self.started
                application.state.web_state.close()
                await super().shutdown(sockets=sockets)
                if was_started:
                    event_logger.info("Server stopped.")

        uvicorn_log_level = {
            "debug": "debug",
            "warning": "warning",
            "error": "error",
        }.get(str(log_level).lower(), "warning")

        config = uvicorn.Config(
            application,
            host=host,
            port=port,
            reload=False,
            log_level=uvicorn_log_level,
            access_log=uvicorn_log_level == "debug",
            timeout_keep_alive=KEEP_ALIVE_SECONDS,
        )
        StreamingServer(config).run(sockets=[listener])


def _open_browser_later(url):
    """
    Open the browser shortly after startup without blocking the server.
    """
    timer = Timer(0.75, webbrowser.open, args=(url,))
    timer.daemon = True
    timer.start()
