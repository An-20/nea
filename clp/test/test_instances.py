from __future__ import annotations

from fractions import Fraction

from clp.cas import (
    ConstExpr,
    AddExpr,
    MulExpr,
    SymbolExpr,
    SymbolConstExpr,
    PowExpr,
    TrigExpr,
    LogExpr,
)
from clp.test.test_classes import (
    colourise,
    TestABC,
    ParserTest,
    AnswerCheckerTest,
    DiffTest,
    InteTest,
)


PARSER_TESTS = [
    ParserTest("P01", "3", ConstExpr(3)),
    ParserTest("P02", "17 pi", MulExpr(ConstExpr(17), SymbolConstExpr.pi())),
    ParserTest("P03", "x", SymbolExpr("x")),
    ParserTest("P04", "alpha", SymbolExpr("alpha")),
    ParserTest("P05", "12y", MulExpr(ConstExpr(12), SymbolExpr("y"))),
    ParserTest("P06", "pi^3", PowExpr(SymbolConstExpr.pi(), ConstExpr(3))),
    ParserTest("P07", "x^5", PowExpr(SymbolExpr("x"), ConstExpr(5))),
    ParserTest(
        "P08", "x^x^2", PowExpr(SymbolExpr("x"), PowExpr(SymbolExpr("x"), ConstExpr(2)))
    ),
    ParserTest(
        "P09",
        "5x^(1/2)",
        MulExpr(ConstExpr(5), PowExpr(SymbolExpr("x"), ConstExpr(Fraction(1, 2)))),
    ),
    ParserTest(
        "P10",
        "x^(-7/5)",
        PowExpr(SymbolExpr("x"), ConstExpr(Fraction(-7, 5))),
    ),
    ParserTest(
        "P11",
        "ln(x+2)",
        LogExpr(SymbolConstExpr.e(), AddExpr(SymbolExpr("x"), ConstExpr(2))),
    ),
    ParserTest(
        "P12",
        "ln|2/3 - x|",
        LogExpr(
            SymbolConstExpr.e(),
            AddExpr(MulExpr(SymbolExpr("x"), ConstExpr(-1)), ConstExpr(Fraction(2, 3))),
            mod_arg=True,
        ),
    ),
    ParserTest(
        "P13",
        "ln|x^2 - x - 6|",
        LogExpr(
            SymbolConstExpr.e(),
            AddExpr(
                PowExpr(SymbolExpr("x"), ConstExpr(2)),
                MulExpr(SymbolExpr("x"), ConstExpr(-1)),
                ConstExpr(-6),
            ),
            mod_arg=True,
        ),
    ),
    ParserTest(
        "P14", "log(sin(x))", LogExpr(ConstExpr(10), TrigExpr("sin", SymbolExpr("x")))
    ),
    ParserTest(
        "P15",
        "log(2, 1/2 * sin(x))",
        LogExpr(
            ConstExpr(2),
            MulExpr(TrigExpr("sin", SymbolExpr("x")), ConstExpr(Fraction(1, 2))),
        ),
    ),
    ParserTest(
        "P16",
        "sin(pi * x)",
        TrigExpr("sin", MulExpr(SymbolConstExpr.pi(), SymbolExpr("x"))),
    ),
    ParserTest(
        "P17",
        "3cos(2beta)",
        MulExpr(
            TrigExpr("cos", MulExpr(SymbolExpr("beta"), ConstExpr(2))),
            ConstExpr(3),
        ),
    ),
    ParserTest(
        "P18",
        "tan(cot(x))",
        TrigExpr("tan", TrigExpr("cot", SymbolExpr("x"))),
    ),
    ParserTest(
        "P19",
        "sec((csc(x))^2)",
        TrigExpr("sec", PowExpr(TrigExpr("csc", SymbolExpr("x")), ConstExpr(2))),
    ),
    ParserTest(
        "P20",
        "3x + 5",
        AddExpr(
            MulExpr(ConstExpr(3), SymbolExpr("x")),
            ConstExpr(5),
        ),
    ),
    ParserTest(
        "P21",
        "4/5x + sqrt(2)",
        AddExpr(
            MulExpr(ConstExpr(Fraction(4, 5)), SymbolExpr("x")),
            PowExpr(ConstExpr(2), ConstExpr(Fraction(1, 2))),
        ),
    ),
    ParserTest(
        "P22",
        "x + 5 pi + sec(x)",
        AddExpr(
            SymbolExpr("x"),
            MulExpr(ConstExpr(5), SymbolConstExpr.pi()),
            TrigExpr("sec", SymbolExpr("x")),
        ),
    ),
    ParserTest(
        "P23",
        "(sin(x))^2 + 3csc(x) - cot(x)",
        AddExpr(
            PowExpr(TrigExpr("sin", SymbolExpr("x")), ConstExpr(2)),
            MulExpr(ConstExpr(3), TrigExpr("csc", SymbolExpr("x"))),
            MulExpr(ConstExpr(-1), TrigExpr("cot", SymbolExpr("x"))),
        ),
    ),
    ParserTest(
        "P24",
        "x / cot(x)",
        MulExpr(
            SymbolExpr("x"),
            PowExpr(TrigExpr("cot", SymbolExpr("x")), ConstExpr(-1)),
        ),
    ),
    ParserTest(
        "P25",
        "-3/2 sin(x) / cos(x)",
        MulExpr(
            ConstExpr(Fraction(-3, 2)),
            TrigExpr("sin", SymbolExpr("x")),
            PowExpr(TrigExpr("cos", SymbolExpr("x")), ConstExpr(-1)),
        ),
    ),
    ParserTest(
        "P26",
        "-x / (pi cot(x))",
        MulExpr(
            ConstExpr(-1),
            SymbolExpr("x"),
            PowExpr(SymbolConstExpr.pi(), ConstExpr(-1)),
            PowExpr(TrigExpr("cot", SymbolExpr("x")), ConstExpr(-1)),
        ),
    ),
    ParserTest(
        "P27",
        "sqrt(x) * (ln|x| + x^2)",
        MulExpr(
            PowExpr(SymbolExpr("x"), ConstExpr(Fraction(1, 2))),
            AddExpr(
                LogExpr(SymbolConstExpr.e(), SymbolExpr("x"), mod_arg=True),
                PowExpr(SymbolExpr("x"), ConstExpr(2)),
            ),
        ),
    ),
    ParserTest(
        "P28",
        "(x^3 - x) / (sec(x) + csc(x))",
        MulExpr(
            AddExpr(
                PowExpr(SymbolExpr("x"), ConstExpr(3)),
                MulExpr(SymbolExpr("x"), ConstExpr(-1)),
            ),
            PowExpr(
                AddExpr(
                    TrigExpr("sec", SymbolExpr("x")),
                    TrigExpr("csc", SymbolExpr("x")),
                ),
                ConstExpr(-1),
            ),
        ),
    ),
    ParserTest(
        "P29",
        "e^(-x/3)(-3x^2 -18x -54)",
        MulExpr(
            PowExpr(
                SymbolConstExpr.e(),
                MulExpr(ConstExpr(Fraction(-1, 3)), SymbolExpr("x")),
            ),
            AddExpr(
                MulExpr(ConstExpr(-3), PowExpr(SymbolExpr("x"), ConstExpr(2))),
                MulExpr(ConstExpr(-18), SymbolExpr("x")),
                ConstExpr(-54),
            ),
        ),
    ),
    ParserTest(
        "P30",
        "8/147 (ln|x+4| - ln|5x-1|) - 3/(7x + 28)",
        AddExpr(
            MulExpr(
                ConstExpr(Fraction(8, 147)),
                AddExpr(
                    LogExpr(
                        SymbolConstExpr.e(),
                        AddExpr(SymbolExpr("x"), ConstExpr(4)),
                        mod_arg=True,
                    ),
                    MulExpr(
                        ConstExpr(-1),
                        LogExpr(
                            SymbolConstExpr.e(),
                            AddExpr(
                                MulExpr(ConstExpr(5), SymbolExpr("x")), ConstExpr(-1)
                            ),
                            mod_arg=True,
                        ),
                    ),
                ),
            ),
            MulExpr(
                ConstExpr(-3),
                PowExpr(
                    AddExpr(MulExpr(ConstExpr(7), SymbolExpr("x")), ConstExpr(28)),
                    ConstExpr(-1),
                ),
            ),
        ),
    ),
]


ANSWER_CHECKER_TESTS = [
    AnswerCheckerTest("A01", "0", "0", False, (True, "Symbolically equivalent")),
    AnswerCheckerTest("A02", "x", "x", False, (True, "Symbolically equivalent")),
    AnswerCheckerTest(
        "A03", "sin(x) + ln(x)", "cos(x) + ln(x)", False, (False, "Not equivalent")
    ),
    AnswerCheckerTest(
        "A04",
        "sin(x) + ln(x)",
        "sin(x) + ln(x)",
        False,
        (True, "Symbolically equivalent"),
    ),
    AnswerCheckerTest("A05", "x^2", "a", False, (False, "Undefined symbol 'a'")),
    AnswerCheckerTest("A06", "x^2", "x^1.5", False, (False, "Not equivalent")),
    AnswerCheckerTest("A07", "x^2", "x * x", False, (True, "Symbolically equivalent")),
    AnswerCheckerTest(
        "A08", "ln(x) + ln(x)", "2 * ln(x)", False, (True, "Symbolically equivalent")
    ),
    AnswerCheckerTest(
        "A09",
        "3(x + sqrt(x))",
        "3x + sqrt(9x)",
        False,
        (True, "Symbolically equivalent"),
    ),
    AnswerCheckerTest(
        "A10",
        "3(x + sqrt(x))",
        "3x + sqrt(9x) + C",
        False,
        (False, "Undefined symbol 'C'"),
    ),
    AnswerCheckerTest("A11", "1/x", "-1/x", False, (False, "Not equivalent")),
    AnswerCheckerTest(
        "A12", "3/(5x^2)", "3/x * 1/(5x)", False, (True, "Symbolically equivalent")
    ),
    AnswerCheckerTest("A13", "x^3", "x^3", True, (False, "No constant of integration")),
    AnswerCheckerTest("A14", "x^3", "x^3 + C", True, (True, "Symbolically equivalent")),
    AnswerCheckerTest(
        "A15",
        "2(e^x + cos(x))",
        "2e^x + 2cos(x)",
        True,
        (False, "No constant of integration"),
    ),
    AnswerCheckerTest(
        "A16",
        "2(e^x + cos(x))",
        "2e^x + 2cos(x) + C",
        True,
        (True, "Symbolically equivalent"),
    ),
    AnswerCheckerTest(
        "A17", "x^2", "x^2 + 2 + C", True, (True, "Symbolically equivalent")
    ),
    AnswerCheckerTest("A18", "x^2", "x^2.001 + 2 + C", True, (False, "Not equivalent")),
    AnswerCheckerTest(
        "A19",
        "ln(x)",
        "ln(2x) + C",
        True,
        (True, "Numerically equivalent (up to constant)"),
    ),
    AnswerCheckerTest(
        "A20", "ln(x)", "ln(2x + 3) + C", True, (False, "Not equivalent")
    ),
    AnswerCheckerTest(
        "A21", "ln(x)", "ln(2x + 0.001) + C", True, (False, "Not equivalent")
    ),
    AnswerCheckerTest(
        "A22",
        "sqrt(2) sin(x + pi/4)",
        "sin(x) + cos(x) + C",
        True,
        (True, "Numerically equivalent"),
    ),
    AnswerCheckerTest(
        "A23",
        "sqrt(2) sin(x + pi/4) + pi",
        "sin(x) + cos(x)",
        False,
        (False, "Not equivalent"),
    ),
    AnswerCheckerTest(
        "A24",
        "sqrt(2) sin(x + pi/4) + pi",
        "sin(x) + cos(x) + C",
        True,
        (True, "Numerically equivalent"),
    ),
    AnswerCheckerTest(
        "A25", "sin(2x)", "2sin(x)cos(x) + C", True, (True, "Numerically equivalent")
    ),
    AnswerCheckerTest(
        "A26",
        "e^(-x/3)(-3x^2 -18x -54)",
        "-3 e^(-x/3)(x^2+6x+18) + C",
        True,
        (True, "Numerically equivalent"),
    ),
    AnswerCheckerTest(
        "A27",
        "e^(-x/3)(-3x^2 -17.99x -54)",
        "-3 e^(-x/3)(x^2+6x+18) + C",
        True,
        (False, "Not equivalent"),
    ),
    AnswerCheckerTest(
        "A28",
        "27/841(ln|4x-7| - ln|3x+2|) + 13/(261x + 174)",
        "27/841 ln|4x-7| - 27/841 ln|3x+2| + 13/(261x + 174) + C",
        True,
        (True, "Symbolically equivalent"),
    ),
    AnswerCheckerTest(
        "A29",
        "27/841(ln|4x-7| - ln|3x+2|) + 13/(261x + 174)",
        "27/841(ln|(4x-7)/(3x+2)|) + 13/(261x + 174) + C",
        True,
        (True, "Numerically equivalent"),
    ),
    AnswerCheckerTest(
        "A30",
        "27/841(ln|4x-7| - ln|3x+2|) + 13/(261x + 174)",
        "27/841 ln|4x-7| - 27/841 ln|3x+2| + 13/(262x + 174) + C",
        True,
        (False, "Not equivalent"),
    ),
]


DIFF_TESTS = [
    DiffTest("D01", "5", "0"),
    DiffTest("D02", "7/2", "0"),
    DiffTest("D03", "pi", "0"),
    DiffTest("D04", "x", "1"),
    DiffTest("D05", "x^2", "2x"),
    DiffTest("D06", "x^3", "3x^2"),
    DiffTest("D07", "-x^3", "-3x^2"),
    DiffTest("D08", "x^(3/2)", "3/2 * x^(1/2)"),
    DiffTest("D09", "x^(-1)", "-1 * x^(-2)"),
    DiffTest("D10", "e^x", "e^x"),
    DiffTest("D11", "5^x", "5^x * ln(5)"),
    DiffTest("D12", "5^(x^2)", "5^(x^2) * ln(5) * 2x"),
    DiffTest("D13", "x^x", "x^x * (ln(x) + 1)"),
    DiffTest("D14", "ln(x)", "1/x"),
    DiffTest("D15", "-ln(2x)", "-1/x"),
    DiffTest("D16", "log(x)", "1/(ln(10) * x)"),
    DiffTest("D17", "sin(x)", "cos(x)"),
    DiffTest("D18", "sec(x)", "sec(x) * tan(x)"),
    DiffTest("D19", "tan(x)", "(sec(x))^2"),
    DiffTest("D20", "cos(x^2)", "-2x * sin(x^2)"),
    DiffTest("D21", "csc(ln(x))", "-1/x * csc(ln(x)) * cot(ln(x))"),
    DiffTest("D22", "cot(e^x)", "-(e^x) * (csc(e^x))^2"),
    DiffTest("D23", "5x^4 - 2/3 x^3 + 7", "20x^3 - 2x^2"),
    DiffTest("D24", "sin(2x) - e^(sin(x))", "2cos(2x) - cos(x)e^(sin(x))"),
    DiffTest(
        "D25", "e^(2x) * sin(x/2)", "e^(2x) * 1/2 * cos(x/2) + 2 * e^(2x) * sin(x/2)"
    ),
    DiffTest("D26", "-3x * ln(x)", "-3 - 3 ln(x)"),
    DiffTest("D27", "sqrt(x) * e^x", "e^x(sqrt(x) + 1/(2 * sqrt(x)))"),
    DiffTest("D28", "e^(x^2) * sec(x)", "e^(x^2) * sec(x) * (2x + tan(x))"),
    DiffTest("D29", "sin(x)/x", "(x * cos(x) - sin(x)) / x^2"),
    DiffTest("D30", "e^x/x^2", "e^x(x-2) / x^3"),
]


INTE_TESTS = [
    InteTest("I01", "0", "0"),
    InteTest("I02", "-1", "-x"),
    InteTest("I03", "x", "1/2 x^2"),
    InteTest("I04", "x^3", "x^4/4"),
    InteTest("I05", "3x^5 - x^(-2)", "1/2 x^6 + x^(-1)"),
    InteTest("I06", "4x^(3/5)", "5/2 x^(8/5)"),
    InteTest("I07", "-1/x", "-ln|x|"),
    InteTest("I08", "1/(4-2x)", "-1/2 * ln(4-2x)"),
    InteTest("I09", "e^x", "e^x"),
    InteTest("I10", "-1/2 e^(2x)", "-1/4 e^(2x)"),
    InteTest("I11", "x e^(x^2)", "1/2 e^(x^2)"),
    InteTest("I12", "-3/5 sin(x) e^(cos(x))", "3/5 e^(cos(x))"),
    InteTest("I13", "-5 cos(3x + 2)", "-5/3 sin(3x+ 2)"),
    InteTest("I14", "2x cos(x^2)", "sin(x^2)"),
    InteTest("I15", "5x sin(x^2)", "-5/2 cos(x^2)"),
    InteTest("I16", "-1/2 sec(x/2)tan(x/2)", "-sec(x/2)"),
    InteTest("I17", "sin(x) / cos(x)", "-ln|cos(x)|"),
    InteTest("I18", "(3x^2 - 2)/(x^3 - 2x)", "ln|x^3 - 2x|"),
    InteTest("I19", "-x csc(x^2)^2", "1/2 cot(x^2)"),
    InteTest("I20", "e^-x sec(e^-x)^2", "-tan(e^-x)"),
    InteTest("I21", "(3x^2 - 2)/(x^3 - 2x)", "ln|x^3 - 2x|"),
    InteTest("I22", "x e^x", "x e^x - e^x"),
    InteTest("I23", "-3/2 x e^x", "-3/2(x e^x - e^x)"),
    InteTest("I24", "x^2 sin(x)", "-(x^2) cos(x) + 2x sin(x) + 2 cos(x)"),
    InteTest("I25", "x^2 e^(-x/3)", "e^(-x/3)(-3x^2 - 18x - 54)"),
    InteTest("I26", "1/((x+2)(x-2))", "1/4 ln|x-2| - 1/4 ln|x+2|"),
    InteTest("I27", "(x+2)/((3x+2)(x-4))", "3/7 ln|x-4| - 2/21 ln|3x+2|"),
    InteTest(
        "I28",
        "(7x+2)/((3x+2)(x-4)(5x-2))",
        "5/42 ln|x-4| - 1/12 ln|5x-2| - 1/28 ln|3x+2|",
    ),
    InteTest(
        "I29",
        "(5x + 2/3)/((3x +4)(1-2x)(x+3))",
        "43/105 ln|x+3| - 19/231 ln|1-2x| - 18/55 ln|3x+4|",
    ),
    InteTest(
        "I30", "(x-5)/((x+4)^2 (5x-1))", "8/147 (ln|x+4| - ln|5x-1|) - 3/(7x + 28)"
    ),
]


TESTS: list[TestABC] = PARSER_TESTS + ANSWER_CHECKER_TESTS + DIFF_TESTS + INTE_TESTS


def main():
    outcomes = [test.run() for test in TESTS]
    num_passed = len([x for x in outcomes if x["is_pass"]])
    num_total = len(outcomes)
    print(f"{colourise('PASSED', 'GREEN')}: {num_passed} / {num_total}")
    print(f"{colourise('FAILED', 'RED')}: {num_total - num_passed} / {num_total}")


if __name__ == "__main__":
    main()
