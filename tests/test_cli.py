from pathlib import Path

from quota_desk.cli import main


def test_cli_create_and_list(tmp_path: Path, capsys):
    store = tmp_path / "store.json"
    assert main(["--store", str(store), "create-user", "林晓", "--balance", "8"]) == 0
    assert main(["--store", str(store), "list-users"]) == 0
    out = capsys.readouterr().out
    assert "林晓" in out
    assert "U001" in out


def test_cli_submit_insufficient(tmp_path: Path, capsys):
    store = tmp_path / "store.json"
    main(["--store", str(store), "create-user", "林晓", "--balance", "2"])
    code = main(["--store", str(store), "submit", "U001", "5"])
    assert code == 1
    out = capsys.readouterr().out
    assert "insufficient_balance" in out
