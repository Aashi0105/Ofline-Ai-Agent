import pytest
import agent


class TestAllowedArithmetic:
    @pytest.mark.parametrize(
        ("expr", "expected"),
        [
            ("2 + 3", "5"),
            ("10 - 4", "6"),
            ("6 * 7", "42"),
            ("15 / 4", "3.75"),
            ("2 ** 10", "1024"),
            ("-5 + 12", "7"),
            ("-(3 + 4) * 2", "-14"),
            ("(2 + 3) * (4 - 1) / 3", "5.0"),
            ("2.5 * 4 + 1.5", "11.5"),
            ("2 ** -2", "0.25"),
            ("0 ** 0", "1"),
        ],
    )
    def test_allowed_operators(self, expr: str, expected: str) -> None:
        assert agent.safe_calculator(expr) == expected

    def test_division_by_zero_returns_error(self) -> None:
        res = agent.safe_calculator("10 / 0")
        assert res.startswith("Error calculating:")


class TestInjectionAndDosRejected:
    @pytest.mark.parametrize(
        "payload",
        [
            "__import__('os').system('echo pwned')",
            "__import__('builtins').eval('1+1')",
            "(1).__class__.__bases__[0].__subclasses__()",
            "'abc'.upper()",
            "unknown_var + 1",
            "eval('2+2')",
            "open('/etc/passwd').read()",
            "abs(-5)",
            "print(1)",
            "2 ** 10000",
            "9 ** 9 ** 9",
            "10 ** 100000",
            "(10 ** 200) ** 200",
            "1e-100 ** -500",
            "'a' * 1000000000",
            "'hello' + 'world'",
            "True + True",
            "None",
            "x = 1",
            "(lambda: 42)()",
            "[x for x in range(5)]",
            "",
        ],
    )
    def test_unsafe_and_dos_expressions_rejected(self, payload: str) -> None:
        res = agent.safe_calculator(payload)
        assert res.startswith("Error calculating:"), f"Expected rejection for {payload!r}, got {res!r}"
