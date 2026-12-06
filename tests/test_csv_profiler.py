from pathlib import Path
import pytest

import agent
import tools


def test_inspect_dataset_valid_csv(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    uploads_dir = tmp_path / "uploads"
    uploads_dir.mkdir()
    monkeypatch.setattr(tools, "CSV_UPLOADS_DIR", uploads_dir)

    csv_file = uploads_dir / "sample.csv"
    csv_file.write_text(
        "Name,Age,Score\nAlice,30,95.5\nBob,25,88.0\nCharlie,35,91.2\n",
        encoding="utf-8",
    )

    result = agent.inspect_dataset("sample.csv")

    assert "Dataset Info:" in result
    assert "Name" in result
    assert "Score" in result
    assert "First 3 rows:" in result
    assert "Alice" in result
    assert "Statistics:" in result


def test_inspect_dataset_headers_only_csv(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    uploads_dir = tmp_path / "uploads"
    uploads_dir.mkdir()
    monkeypatch.setattr(tools, "CSV_UPLOADS_DIR", uploads_dir)

    csv_file = uploads_dir / "empty_rows.csv"
    csv_file.write_text("ColA,ColB\n", encoding="utf-8")

    result = agent.inspect_dataset("empty_rows.csv")

    assert "Dataset Info:" in result
    assert "ColA" in result
    assert "ColB" in result


def test_inspect_dataset_missing_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    uploads_dir = tmp_path / "uploads"
    uploads_dir.mkdir()
    monkeypatch.setattr(tools, "CSV_UPLOADS_DIR", uploads_dir)

    result = agent.inspect_dataset("does_not_exist.csv")
    assert result.startswith("Error reading CSV:")


def test_inspect_dataset_empty_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    uploads_dir = tmp_path / "uploads"
    uploads_dir.mkdir()
    monkeypatch.setattr(tools, "CSV_UPLOADS_DIR", uploads_dir)

    empty_file = uploads_dir / "blank.csv"
    empty_file.write_text("", encoding="utf-8")
    result = agent.inspect_dataset("blank.csv")
    assert result.startswith("Error reading CSV:")


@pytest.mark.parametrize(
    "bad_name",
    [
        "../secret.csv",
        "..\\secret.csv",
        "subdir/secret.csv",
        "subdir\\secret.csv",
        "C:\\temp\\secret.csv",
        "C:secret.csv",
        "/etc/passwd.csv",
        "secret..csv",
        "secret.txt",
        "",
        "   ",
    ],
)
def test_inspect_dataset_rejects_path_traversal_and_raw_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    bad_name: str,
) -> None:
    uploads_dir = tmp_path / "uploads"
    uploads_dir.mkdir()
    monkeypatch.setattr(tools, "CSV_UPLOADS_DIR", uploads_dir)

    outside_csv = tmp_path / "secret.csv"
    outside_csv.write_text("Secret,Token\nSECRET_VALUE,123\n", encoding="utf-8")

    for candidate in (bad_name, str(outside_csv)):
        result = agent.inspect_dataset(candidate)
        assert result.startswith("Error reading CSV:")
        assert "SECRET_VALUE" not in result


def test_save_uploaded_csv_rejects_traversal(tmp_path: Path) -> None:
    uploads_dir = tmp_path / "uploads"
    with pytest.raises(ValueError):
        tools.save_uploaded_csv("../evil.csv", b"a,b\n1,2\n", uploads_dir=uploads_dir)
    with pytest.raises(ValueError):
        tools.save_uploaded_csv("C:\\evil.csv", b"a,b\n1,2\n", uploads_dir=uploads_dir)

    saved = tools.save_uploaded_csv("clean.csv", b"a,b\n1,2\n", uploads_dir=uploads_dir)
    assert saved.parent == uploads_dir.resolve()
    assert saved.name == "clean.csv"
