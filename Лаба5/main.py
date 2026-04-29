from typing import List, Union


Number = Union[int, float]


class ExpressionError(Exception):
    """Ошибка разбора или вычисления арифметического выражения."""


OPERATORS = {"+", "-", "*", "/", ":", "**", "u+", "u-"}

PRECEDENCE = {
    "+": 1,
    "-": 1,
    "*": 2,
    "/": 2,
    ":": 2,
    "**": 3,
    "u+": 4,
    "u-": 4,
}

ASSOCIATIVITY = {
    "+": "left",
    "-": "left",
    "*": "left",
    "/": "left",
    ":": "left",
    "**": "right",
    "u+": "right",
    "u-": "right",
}


def tokenize(expression: str) -> List[str]:
    """Разбивает исходную строку на числа, операции и скобки."""
    if not expression.strip():
        raise ExpressionError("Пустое выражение")

    tokens = []
    i = 0

    while i < len(expression):
        char = expression[i]

        if char.isspace():
            i += 1
            continue

        if char.isdigit():
            start = i
            while i < len(expression) and expression[i].isdigit():
                i += 1
            tokens.append(expression[start:i])
            continue

        if char == "*" and i + 1 < len(expression) and expression[i + 1] == "*":
            tokens.append("**")
            i += 2
            continue

        if char in "+-*/:()":
            tokens.append(char)
            i += 1
            continue

        raise ExpressionError(f"Неверный символ: {char}")

    return tokens


def should_pop_operator(stack_operator: str, current_operator: str) -> bool:
    """Определяет, нужно ли перенести оператор со стека в ПОЛИЗ."""
    if stack_operator == "(":
        return False

    stack_priority = PRECEDENCE[stack_operator]
    current_priority = PRECEDENCE[current_operator]

    if stack_priority > current_priority:
        return True

    return stack_priority == current_priority and ASSOCIATIVITY[current_operator] == "left"


def infix_to_postfix(expression: str) -> List[str]:
    """Переводит инфиксную запись выражения в ПОЛИЗ."""
    tokens = tokenize(expression)
    output = []
    operators_stack = []
    expecting_operand = True

    for token in tokens:
        if token.isdigit():
            if not expecting_operand:
                raise ExpressionError("Два операнда подряд")
            output.append(token)
            expecting_operand = False
            continue

        if token == "(":
            if not expecting_operand:
                raise ExpressionError("Перед открывающей скобкой пропущен оператор")
            operators_stack.append(token)
            expecting_operand = True
            continue

        if token == ")":
            if expecting_operand:
                raise ExpressionError("Пустые скобки или оператор перед закрывающей скобкой")

            while operators_stack and operators_stack[-1] != "(":
                output.append(operators_stack.pop())

            if not operators_stack:
                raise ExpressionError("Несогласованные скобки")

            operators_stack.pop()
            expecting_operand = False
            continue

        if token in OPERATORS:
            if expecting_operand:
                if token == "+":
                    token = "u+"
                elif token == "-":
                    token = "u-"
                else:
                    raise ExpressionError("Некорректная последовательность операторов")
            else:
                expecting_operand = True

            while operators_stack and should_pop_operator(operators_stack[-1], token):
                output.append(operators_stack.pop())

            operators_stack.append(token)
            continue

        raise ExpressionError(f"Некорректный элемент выражения: {token}")

    if expecting_operand:
        raise ExpressionError("Выражение не может заканчиваться оператором")

    while operators_stack:
        operator = operators_stack.pop()
        if operator == "(":
            raise ExpressionError("Несогласованные скобки")
        output.append(operator)

    return output


def apply_operator(operator: str, operands_stack: List[Number]) -> None:
    """Применяет оператор к значениям на стеке операндов."""
    if operator in {"u+", "u-"}:
        if len(operands_stack) < 1:
            raise ExpressionError("Нехватка операндов")

        value = operands_stack.pop()
        operands_stack.append(value if operator == "u+" else -value)
        return

    if len(operands_stack) < 2:
        raise ExpressionError("Нехватка операндов")

    right = operands_stack.pop()
    left = operands_stack.pop()

    if operator == "+":
        operands_stack.append(left + right)
    elif operator == "-":
        operands_stack.append(left - right)
    elif operator == "*":
        operands_stack.append(left * right)
    elif operator in {"/", ":"}:
        if right == 0:
            raise ExpressionError("Деление на ноль")
        operands_stack.append(left / right)
    elif operator == "**":
        operands_stack.append(left ** right)
    else:
        raise ExpressionError(f"Неизвестный оператор: {operator}")


def evaluate_postfix(postfix_tokens: List[str]) -> Number:
    """Вычисляет выражение, записанное в ПОЛИЗ."""
    operands_stack: List[Number] = []

    for token in postfix_tokens:
        if token.isdigit():
            operands_stack.append(int(token))
        elif token in OPERATORS:
            apply_operator(token, operands_stack)
        else:
            raise ExpressionError(f"Некорректный элемент ПОЛИЗ: {token}")

    if len(operands_stack) != 1:
        raise ExpressionError("Некорректная ПОЛИЗ-запись")

    return operands_stack[0]


def calculate_expression(expression: str) -> tuple[List[str], Number]:
    postfix_tokens = infix_to_postfix(expression)
    result = evaluate_postfix(postfix_tokens)
    return postfix_tokens, result


def format_number(value: Number) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def main() -> None:
    print("Лабораторная работа №5. Перевод выражения в ПОЛИЗ")
    print("Введите арифметическое выражение:")
    expression = input("> ")

    try:
        postfix_tokens, result = calculate_expression(expression)
        print("ПОЛИЗ:", " ".join(postfix_tokens))
        print("Результат:", format_number(result))
    except ExpressionError as error:
        print("Ошибка:", error)


if __name__ == "__main__":
    main()
