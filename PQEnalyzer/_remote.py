"""Remote startup instructions for loopback web apps."""

import getpass
import json
import re
import socket
import subprocess
import sys


def private_route(port):
    """Read an existing root HTTPS route; never configure Serve or Funnel."""
    try:
        result = subprocess.run(
            ["tailscale", "serve", "status", "--json"], capture_output=True,
            text=True, timeout=2, check=True,
        )
        config = json.loads(result.stdout)
        if config.get("AllowFunnel") and any(config["AllowFunnel"].values()):
            raise ValueError("Public Funnel is enabled. Choose a server without Funnel.")
        for address, web in config.get("Web", {}).items():
            if not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)*\.ts\.net:[0-9]{1,5}", address):
                continue
            host, external = address.rsplit(":", 1)
            target = web.get("Handlers", {}).get("/", {}).get("Proxy")
            if (config.get("TCP", {}).get(external, {}).get("HTTPS") is True
                    and target in (f"http://127.0.0.1:{port}", f"http://localhost:{port}")):
                return "https://" + (host if external == "443" else address)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError, AttributeError, TypeError):
        pass
    return None


def show_remote(port, link):
    """Print one next step without passing user or host text to a shell."""
    if link:
        print(f"Open on your tailnet: {link}", flush=True)
        if sys.stdout.isatty():
            import qrcode
            qr = qrcode.QRCode()
            qr.add_data(link)
            qr.print_ascii(tty=False)
        return
    user, host = getpass.getuser(), socket.getfqdn()
    target = (f"{user}@{host}" if re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9._-]*", user)
              and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.-]*", host) else "user@server")
    print("Run on your laptop (use your usual SSH login or alias):\n"
          f"  ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:{port}:127.0.0.1:{port} {target}\n"
          f"Then open http://127.0.0.1:{port}", flush=True)
