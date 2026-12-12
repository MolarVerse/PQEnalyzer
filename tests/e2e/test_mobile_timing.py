"""Measure page load over a simulated slow mobile Tailscale link (not a gate)."""

import shutil
import socket
import threading
import time
import warnings
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
LINKS = {
    "4G via relay (5 Mbit/s, 150 ms)": (5_000_000, 150),
    "weak mobile (1 Mbit/s, 300 ms)": (1_000_000, 300),
}


def _files(tmp_path, count=60):
    rows = (ROOT / "examples" / "md-01.en").read_text().splitlines()
    files = []
    for index in range(count):
        path = tmp_path / f"run-{index + 1}.en"
        path.write_text("".join(
            " ".join([str(int(float(row.split()[0])) + index * len(rows)),
                      *row.split()[1:]]) + "\n" for row in rows))
        shutil.copy(ROOT / "examples" / "md-01.info", path.with_suffix(".info"))
        files.append(str(path))
    return files


def _serve(files, compressed):
    import uvicorn

    from PQEnalyzer.web.app import create_app

    application = create_app(files, "auto")
    if not compressed:
        application.user_middleware = [
            item for item in application.user_middleware
            if item.cls.__name__ != "FastDelivery"]
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(application, port=port, log_level="error"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)
    return server, port


def _visit(page, url):
    start = time.perf_counter()
    page.goto(url)
    page.get_by_role("button", name="TEMPERATURE K", exact=False).wait_for(timeout=120_000)
    dashboard = time.perf_counter() - start
    start = time.perf_counter()
    page.get_by_role("button", name="TEMPERATURE K", exact=False).click()
    page.get_by_text("samples ·", exact=False).wait_for(timeout=120_000)
    return dashboard, time.perf_counter() - start


@pytest.mark.e2e
def test_report_mobile_load_times(tmp_path):
    files = _files(tmp_path)
    lines = []
    for compressed in (False, True):
        server, port = _serve(files, compressed)
        try:
            for link, (bits, latency) in LINKS.items():
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch()
                    context = browser.new_context(viewport={"width": 390, "height": 844})
                    page = context.new_page()
                    cdp = context.new_cdp_session(page)
                    cdp.send("Network.enable")
                    cdp.send("Network.emulateNetworkConditions", {
                        "offline": False, "latency": latency,
                        "downloadThroughput": bits / 8, "uploadThroughput": bits / 16})
                    sizes = []
                    log = []
                    origin = [time.perf_counter()]
                    cdp.on("Network.loadingFinished",
                           lambda event: sizes.append(event["encodedDataLength"]))
                    page.on("request", lambda request: log.append(
                        f"{time.perf_counter() - origin[0]:6.2f} start {request.url.split('/', 3)[-1][:60]}"))
                    page.on("requestfinished", lambda request: log.append(
                        f"{time.perf_counter() - origin[0]:6.2f} done  {request.url.split('/', 3)[-1][:60]}"))
                    first = _visit(page, f"http://127.0.0.1:{port}/")
                    first_bytes, first_count = sum(sizes), len(sizes)
                    sizes.clear()
                    if compressed and latency == 300:
                        lines.extend(["-- first visit waterfall --", *log])
                    log.clear()
                    origin[0] = time.perf_counter()
                    repeat = _visit(page, f"http://127.0.0.1:{port}/")
                    if compressed and latency == 300:
                        lines.extend(["-- repeat visit waterfall --", *log])
                    browser.close()
                label = "after " if compressed else "before"
                lines.append(
                    f"{label} | {link} | first: dashboard {first[0]:.2f} s, chart {first[1]:.2f} s, "
                    f"{first_count} req, {first_bytes / 1024:.0f} KB | repeat: dashboard "
                    f"{repeat[0]:.2f} s, chart {repeat[1]:.2f} s, {len(sizes)} req, "
                    f"{sum(sizes) / 1024:.0f} KB")
        finally:
            server.should_exit = True
    warnings.warn("MOBILE TIMING\n" + "\n".join(lines))
