import unittest

from main import (
    ExpressionError,
    calculate_expression,
    evaluate_postfix,
    infix_to_postfix,
    tokenize,
)


class TestLab5(unittest.TestCase):
    def assert_expression(self, expression, expected_postfix, expected_result):
        postfix, result = calculate_expression(expression)
        self.assertEqual(postfix, expected_postfix)
        self.assertEqual(result, expected_result)

    def test_tokenize(self):
        self.assertEqual(
            tokenize("12 + 3 ** (4 - 2)"),
            ["12", "+", "3", "**", "(", "4", "-", "2", ")"],
        )

    def test_simple_addition(self):
        self.assert_expression("2 + 3", ["2", "3", "+"], 5)

    def test_priority_multiplication_before_addition(self):
        self.assert_expression("2 + 3 * 4", ["2", "3", "4", "*", "+"], 14)

    def test_parentheses(self):
        self.assert_expression("(2 + 3) * 4", ["2", "3", "+", "4", "*"], 20)

    def test_power(self):
        self.assert_expression("2 ** 3", ["2", "3", "**"], 8)

    def test_power_right_associativity(self):
        self.assert_expression("2 ** 3 ** 2", ["2", "3", "2", "**", "**"], 512)

    def test_unary_minus(self):
        self.assert_expression("-5 + 2", ["5", "u-", "2", "+"], -3)

    def test_unary_plus(self):
        self.assert_expression("+5", ["5", "u+"], 5)

    def test_multiple_unary_operators(self):
        self.assert_expression("--2", ["2", "u-", "u-"], 2)

    def test_binary_minus_and_unary_minus(self):
        self.assert_expression("2 - -3", ["2", "3", "u-", "-"], 5)

    def test_division_slash(self):
        self.assert_expression("7 / 2", ["7", "2", "/"], 3.5)

    def test_division_colon(self):
        self.assert_expression("8 : 2 + 1", ["8", "2", ":", "1", "+"], 5)

    def test_unary_minus_with_parentheses(self):
        self.assert_expression("-(2 + 3)", ["2", "3", "+", "u-"], -5)

    def test_empty_expression_error(self):
        with self.assertRaisesRegex(ExpressionError, "Пустое выражение"):
            calculate_expression("   ")

    def test_invalid_symbol_error(self):
        with self.assertRaisesRegex(ExpressionError, "Неверный символ"):
            calculate_expression("2 + a")

    def test_unmatched_open_parenthesis_error(self):
        with self.assertRaisesRegex(ExpressionError, "Несогласованные скобки"):
            calculate_expression("(2 + 3")

    def test_unmatched_close_parenthesis_error(self):
        with self.assertRaisesRegex(ExpressionError, "Несогласованные скобки"):
            calculate_expression("2 + 3)")

    def test_invalid_operator_sequence_error(self):
        with self.assertRaisesRegex(ExpressionError, "Некорректная последовательность операторов"):
            calculate_expression("2 + * 3")

    def test_expression_ends_with_operator_error(self):
        with self.assertRaisesRegex(ExpressionError, "Выражение не может заканчиваться оператором"):
            calculate_expression("2 +")

    def test_two_operands_in_a_row_error(self):
        with self.assertRaisesRegex(ExpressionError, "Два операнда подряд"):
            calculate_expression("2 3")

    def test_empty_parentheses_error(self):
        with self.assertRaisesRegex(ExpressionError, "Пустые скобки"):
            calculate_expression("()")

    def test_missing_operator_before_parenthesis_error(self):
        with self.assertRaisesRegex(ExpressionError, "Перед открывающей скобкой пропущен оператор"):
            calculate_expression("2(3 + 4)")

    def test_division_by_zero_error(self):
        with self.assertRaisesRegex(ExpressionError, "Деление на ноль"):
            calculate_expression("10 / (5 - 5)")

    def test_postfix_missing_operands_error(self):
        with self.assertRaisesRegex(ExpressionError, "Нехватка операндов"):
            evaluate_postfix(["2", "+"])

    def test_postfix_incorrect_record_error(self):
        with self.assertRaisesRegex(ExpressionError, "Некорректная ПОЛИЗ-запись"):
            evaluate_postfix(["2", "3"])

    def test_postfix_invalid_token_error(self):
        with self.assertRaisesRegex(ExpressionError, "Некорректный элемент ПОЛИЗ"):
            evaluate_postfix(["2", "x", "+"])

    def test_infix_to_postfix_result(self):
        self.assertEqual(infix_to_postfix("1 + 2 * 3 - 4"), ["1", "2", "3", "*", "+", "4", "-"])


if __name__ == "__main__":
    unittest.main()
