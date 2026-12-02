"""Remote startup gives the user one private way to connect."""
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import qrcode

from PQEnalyzer import _remote as remote


def test_private_route(monkeypatch):
    address = "example.ts.net:443"
    handler = {"/": {"Proxy": "http://localhost:9000"}}
    config = {"TCP": {"443": {"HTTPS": True}},
              "Web": {"example.org:443": {}, address: {"Handlers": handler}}}
    monkeypatch.setattr(remote.subprocess, "run",
                        lambda *a, **kw: SimpleNamespace(stdout=json.dumps(config)))
    assert remote.private_route(9000) == "https://example.ts.net"
    assert remote.private_route(9001) is None
    config["AllowFunnel"] = {address: True}
    with pytest.raises(ValueError, match="Funnel"):
        remote.private_route(9000)


def test_ssh_fallback(monkeypatch, capsys):
    monkeypatch.setattr(remote.subprocess, "run", Mock(side_effect=FileNotFoundError))
    monkeypatch.setattr(remote.getpass, "getuser", lambda: "reader")
    monkeypatch.setattr(remote.socket, "getfqdn", lambda: "example.org")
    remote.show_remote(9000, remote.private_route(9000))
    output = capsys.readouterr().out
    assert "-L 127.0.0.1:9000:127.0.0.1:9000 reader@example.org" in output
    assert "Then open http://127.0.0.1:9000" in output


@pytest.mark.parametrize("interactive", [True, False])
def test_link_and_qr(monkeypatch, capsys, interactive):
    link = "https://example.ts.net"
    qr = Mock()
    monkeypatch.setattr(qrcode, "QRCode", qr)
    monkeypatch.setattr(remote.sys.stdout, "isatty", lambda: interactive)
    remote.show_remote(9000, link)
    assert capsys.readouterr().out.strip() == f"Open on your tailnet: {link}"
    if interactive:
        qr.return_value.add_data.assert_called_once_with(link)
        qr.return_value.print_ascii.assert_called_once_with(tty=False)
    else:
        qr.assert_not_called()
