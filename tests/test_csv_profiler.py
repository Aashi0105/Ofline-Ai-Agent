from pathlib import Path
import agent


def test_inspect_dataset_valid_csv(tmp_path: Path) -> None:
    csv_file = tmp_path / "employees.csv"
    csv_file.write_text(
        "Name,Age,Salary\n"
        "Alice,30,85000\n"
        "Bob,25,70000\n"
        "Cara,35,95000\n"
        "Dan,40,110000\n",
        encoding="utf-8",
    )

    result = agent.inspect_dataset(str(csv_file))

    assert "Dataset Info:" in result
    assert "First 3 rows:" in result
    assert "Statistics:" in result
    assert "Name" in result
    assert "Age" in result
    assert "Salary" in result
    assert "Alice" in result
    assert "Dan" not in result  # head(3) only shows first 3 rows


def test_inspect_dataset_repo_sample_csv() -> None:
    sample_csv = Path(__file__).resolve().parent.parent / "data" / "data.csv"
    result = agent.inspect_dataset(str(sample_csv))

    assert "Dataset Info:" in result
    assert "Name" in result
    assert "Salary" in result
    assert "Alice" in result


def test_inspect_dataset_headers_only_csv(tmp_path: Path) -> None:
    csv_file = tmp_path / "empty_rows.csv"
    csv_file.write_text("ColA,ColB\n", encoding="utf-8")

    result = agent.inspect_dataset(str(csv_file))

    assert "Dataset Info:" in result
    assert "ColA" in result
    assert "ColB" in result


def test_inspect_dataset_missing_file(tmp_path: Path) -> None:
    missing = tmp_path / "does_not_exist.csv"
    result = agent.inspect_dataset(str(missing))
    assert result.startswith("Error reading CSV:")


def test_inspect_dataset_empty_file(tmp_path: Path) -> None:
    empty_file = tmp_path / "blank.csv"
    empty_file.write_text("", encoding="utf-8")
    result = agent.inspect_dataset(str(empty_file))
    assert result.startswith("Error reading CSV:")
