import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src" / "pythonpath"))
import oddcell_rules as rules


def look(rows, values=None, **more):
    """Cells as typed. The value of a formula is 1, unless said otherwise."""
    formulas = [[c if isinstance(c, str) else str(c) for c in row] for row in rows]
    values = values or [[1.0 if rules.is_formula(c) else float(c) if isinstance(c, (int, float)) else c for c in row] for row in rows]
    return [(rules.address(f.row, f.column), f.kind) for f in rules.check(formulas, values, **more)]


def column(*cells):
    return [[c] for c in cells]


def test_names():
    for n, name in ((0, "A"), (25, "Z"), (26, "AA"), (701, "ZZ"), (702, "AAA")):
        assert rules.column_name(n) == name and rules.column_number(name) == n


def test_relative():
    r = rules.relative
    assert r("=A1*2", 0, 1) == r("=A2*2", 1, 1) == "=R[0]C[-1]*2"
    assert r("=A$1*2", 0, 1) == r("=A$1*2", 5, 1)
    assert r("=$A1", 0, 1) == r("=$A1", 0, 7)
    assert r("=A1", 0, 1) != r("=A1", 1, 1)
    assert r('=IF(B1="A1";LOG10(B1);$Sheet2.C1)', 0, 0) == '=IF(R[0]C[1]="A1";LOG10(R[0]C[1]);$Sheet2.R[0]C[2])'
    assert r("='Year 2024'.A1+TAXES2024", 0, 0) == "='Year 2024'.R[0]C[0]+TAXES2024"


def test_sheet_that_is_called_like_a_cell():
    assert rules.relative("=$Q1.B2+Q1", 0, 0) == "=$Q1.R[1]C[1]+R[0]C[16]"


def products(n, **change):
    rows = [[i + 1, 2, "=A%d*B%d" % (i + 1, i + 1)] for i in range(n)]
    for name, cell in change.items():
        rows[int(name[1:]) - 1][2] = cell
    return rows


def test_all_the_same():
    assert look(products(20)) == []


def test_different_formula():
    assert look(products(10, C5="=A5+B5")) == [("C5", "different")]
    assert look(products(10, C5="=A4*B5")) == [("C5", "different")]


def test_typed_number():
    assert look(products(10, C5=17)) == [("C5", "typed")]


def test_ends_and_short_runs_are_left_alone():
    assert look(products(10, C1="=5", C10="=SUM(C1:C9)")) == []
    assert look(products(3, C2=17)) == []


def test_along_a_row():
    row = ["=%s1*2" % rules.column_name(i) for i in range(8)]
    top = [float(i) for i in range(8)]
    row = ["=%s1*2" % rules.column_name(i) for i in range(8)]
    row[4] = 9
    assert look([top, row]) == [("E2", "typed")]


def test_sum_that_stops_too_early():
    assert look(column(1, 2, 3, 4, "=SUM(A1:A3)")) == [("A5", "range")]
    assert look(column(1, 2, 3, 4, "=SUM(A1:A4)")) == []
    assert look(column(1, 2, 3, "", "=SUM(A1:A3)")) == []
    assert look(column(1, 2, 3, "Total", "=SUM(A1:A3)")) == []
    assert look([[1, 2, 3, 4, "=SUM(A1:C1)"]]) == [("E1", "range")]
    found = rules.check([["1"], ["2"], ["3"], ["4"], ["=SUM(A1:A2)"]], [[1.0], [2.0], [3.0], [4.0], [3.0]])
    assert found[0].title == "SUM leaves out A3 to A4"


def test_two_totals_below_each_other():
    # The second one is not wrong: it is the same range on purpose, after another total
    assert look(column(1, 2, 3, "=SUM(A1:A3)", "=AVERAGE(A1:A3)")) == []


def test_subtotals_are_fine():
    assert look(products(12, C6="=SUM(C1:C5)")) == []
    row = ["=%s1*2" % rules.column_name(i) for i in range(8)]
    row[4] = "=SUM(A2:D2)"
    assert look([[1.0] * 8, row]) == []


def test_a_column_of_its_own():
    # A quarter between months, written with plus
    rows = [["=%s%d*2" % (rules.column_name(c), r + 10) for c in range(7)] for r in range(5)]
    for r in range(5):
        rows[r][3] = "=A%d+B%d+C%d" % (r + 1, r + 1, r + 1)
    assert look(rows) == []
    rows[2][3] = 8
    assert look(rows) == [("D3", "typed")]


def test_total_of_totals():
    # The last column adds up rows. Its own total forgets the last one
    rows = [[1, 2, "=SUM(A%d:B%d)" % (r + 1, r + 1)] for r in range(4)] + [["", "", "=SUM(C1:C3)"]]
    assert look(rows) == [("C5", "range")]


def test_numbers_as_text():
    assert look(column(1, 2, "3", 4)) == [("A3", "text")]
    assert look(column(1, 2, "1.250,50 ", 4)) == [("A3", "text")]
    assert look(column("Year", 1, 2, 3)) == []
    assert look(column("a", "b", "3", "c")) == []
    assert look(column(1, 2, "10-12", 4)) == []


def test_only_the_first_error():
    rows = [["=1/0", "=A1+1", "=B1+1"]]
    assert look(rows, errors={(0, 0): "#DIV/0!", (0, 1): "#DIV/0!", (0, 2): "#DIV/0!"}) == [("A1", "error")]


def test_part_of_a_sheet():
    rows = [["=A%d*2" % (i + 5)] for i in range(9)]
    rows[4][0] = 3
    assert look(rows, first_row=4, first_column=1) == [("B9", "typed")]


def test_empty():
    assert look([]) == [] and look([[""]]) == []


def test_finds_every_planted_mistake():
    random.seed(1)
    for _ in range(200):
        n = random.randint(8, 60)
        bad = random.randint(3, n - 2)
        cell = random.choice([42, "=A%d*B%d+1" % (bad, bad), "=A%d*B%d" % (bad - 1, bad), "=5"])
        assert [a for a, _ in look(products(n, **{"C%d" % bad: cell}))] == ["C%d" % bad]
