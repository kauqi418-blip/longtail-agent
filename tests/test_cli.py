import json

from longtail_agent.cli import main

TSLAX = "XsDoVfqeBukxuZHWhdvWHBhgEHjGNst4MLodqsJHzoB"


def test_scan_json_output(capsys):
    rc = main(["--mock", "scan", TSLAX, "--json"])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["symbol"] == "TSLAx"
    assert "risk_score" in out


def test_scan_human_output(capsys):
    rc = main(["--mock", "scan", TSLAX])
    assert rc == 0
    out = capsys.readouterr().out
    assert "TSLAx" in out and "/100" in out


def test_memo_output(capsys):
    assert main(["--mock", "memo", TSLAX]) == 0
    assert "Risk score" in capsys.readouterr().out


def test_compare_output(capsys):
    assert main(["--mock", "compare", TSLAX, "DEMOmeme111111111111111111111111111111111111"]) == 0
    assert "RUGME" in capsys.readouterr().out


def test_price_output(capsys):
    assert main(["--mock", "price", TSLAX]) == 0
    assert "usd" in capsys.readouterr().out


def test_catalog_output(capsys):
    assert main(["--mock", "catalog"]) == 0
    assert "TSLAx" in capsys.readouterr().out


def test_watch_add_and_list(capsys, tmp_path, monkeypatch):
    monkeypatch.setenv("LONGTAIL_STATE_DIR", str(tmp_path))
    assert main(["--mock", "watch", "add", TSLAX, "--label", "TSLAx"]) == 0
    capsys.readouterr()
    assert main(["--mock", "watch", "list"]) == 0
    listed = json.loads(capsys.readouterr().out)
    assert listed[0]["label"] == "TSLAx"
