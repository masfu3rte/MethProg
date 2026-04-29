from __future__ import annotations

import re
from typing import Optional

from file_manager import FileManager
from structures import ComponentType


class CommandProcessor:
    def __init__(self, manager: FileManager) -> None:
        self.manager = manager

    def execute(self, input_str: str) -> Optional[str]:
        input_str = input_str.strip()

        if not input_str:
            return None

        parts = re.split(r"[\s]+", input_str, maxsplit=1)
        cmd = parts[0].lower()

        try:
            if cmd == "create":
                return self._handle_create(parts)
            elif cmd == "open":
                return self._handle_open(parts)
            elif cmd == "input":
                return self._handle_input(input_str)
            elif cmd == "delete":
                return self._handle_delete(input_str)
            elif cmd == "restore":
                return self._handle_restore(input_str)
            elif cmd == "truncate":
                return self._handle_truncate()
            elif cmd == "print":
                return self._handle_print(input_str)
            elif cmd == "help":
                return self._handle_help(parts)
            elif cmd == "exit":
                return "exit"
            else:
                return f"Неизвестная команда: {cmd}"
        except Exception as ex:
            return f"Ошибка: {ex}"

    def _handle_create(self, parts: list[str]) -> str:
        if len(parts) < 2:
            return "Использование: Create <имя> [длина]"

        args = parts[1].split()

        if len(args) < 1:
            return "Использование: Create <имя> [длина]"

        filename = args[0]

        if len(args) > 1:
            try:
                length = int(args[1])
            except ValueError:
                return "Длина должна быть числом"
        else:
            length = 32

        self.manager.create_database(filename, length)
        return f"Созданы файлы {filename}.prd и {filename}.prs"

    def _handle_open(self, parts: list[str]) -> str:
        if len(parts) < 2:
            return "Использование: Open <имя>"

        filename = parts[1].strip()
        self.manager.open_database(filename)

        return f"База данных '{filename}' открыта"

    def _handle_input(self, input_str: str) -> str:
        if not self.manager.is_open:
            return "Сначала нужно создать или открыть базу данных"

        match_pair = re.match(
            r"^input\s*\(\s*([^,/()]+)\s*,\s*([^()/]+)\s*\)$",
            input_str,
            re.IGNORECASE,
        )

        if match_pair:
            name = match_pair.group(1).strip()
            type_str = match_pair.group(2).strip()

            try:
                ctype = ComponentType(type_str.capitalize())
            except Exception:
                return f"Неверный тип. Доступны: {', '.join([t.value for t in ComponentType])}"

            self.manager.add_product(name, ctype)
            return f"Компонент '{name}' добавлен ({ctype.value})"

        match_spec = re.match(
            r"^input\s*\(\s*([^/()]+)\s*/\s*([^/,()]+)\s*(?:,\s*(\d+))?\s*\)$",
            input_str,
            re.IGNORECASE,
        )

        if match_spec:
            owner = match_spec.group(1).strip()
            part = match_spec.group(2).strip()
            mult_str = match_spec.group(3)

            mult = 1

            if mult_str:
                mult = int(mult_str)

                if mult <= 0:
                    return "Кратность должна быть положительной"

            self.manager.add_to_specification(owner, part, mult)
            return f"'{part}' добавлен в спецификацию '{owner}'"

        return "Неверный формат команды Input"

    def _handle_delete(self, input_str: str) -> str:
        if not self.manager.is_open:
            return "Сначала нужно создать или открыть базу данных"

        match_prod = re.match(
            r"^delete\s*\(\s*([^/()]+)\s*\)$",
            input_str,
            re.IGNORECASE,
        )

        if match_prod:
            name = match_prod.group(1).strip()
            self.manager.logical_delete_product(name)
            return f"Компонент '{name}' помечен на удаление"

        match_spec = re.match(
            r"^delete\s*\(\s*([^/()]+)\s*/\s*([^/()]+)\s*\)$",
            input_str,
            re.IGNORECASE,
        )

        if match_spec:
            owner = match_spec.group(1).strip()
            part = match_spec.group(2).strip()
            self.manager.remove_from_specification(owner, part)
            return f"Связь '{owner}/{part}' помечена на удаление"

        return "Неверный формат команды Delete"

    def _handle_restore(self, input_str: str) -> str:
        if not self.manager.is_open:
            return "Сначала нужно создать или открыть базу данных"

        match = re.match(
            r"^restore\s*\(\s*([^()]+)\s*\)$",
            input_str,
            re.IGNORECASE,
        )

        if not match:
            return "Использование: Restore (имя) или Restore (*)"

        name = match.group(1).strip()
        self.manager.restore_product(name)

        if name == "*":
            return "Все записи восстановлены"

        return f"Компонент '{name}' восстановлен"

    def _handle_truncate(self) -> str:
        if not self.manager.is_open:
            return "Сначала нужно создать или открыть базу данных"

        self.manager.truncate()
        return "Файлы очищены от удалённых записей"

    def _handle_print(self, input_str: str) -> str:
        if not self.manager.is_open:
            return "Сначала нужно создать или открыть базу данных"

        match = re.match(
            r"^print\s*\(\s*([^()]+)\s*\)$",
            input_str,
            re.IGNORECASE,
        )

        if not match:
            return "Использование: Print (имя) или Print (*)"

        name = match.group(1).strip()

        if name == "*":
            return self.manager.print_all_products() or ""

        return self.manager.print_specification(name)

    def _handle_help(self, parts: list[str]) -> str:
        help_text = (
            "Доступные команды:\n"
            "  Create <имя> [длина]            - создать новую базу данных\n"
            "  Open <имя>                      - открыть существующую базу\n"
            "  Input (имя, тип)               - добавить компонент Product/Node/Detail\n"
            "  Input (имя/компл[, кратность]) - добавить комплектующее в спецификацию\n"
            "  Delete (имя)                   - логически удалить компонент\n"
            "  Delete (имя/компл)             - логически удалить связь в спецификации\n"
            "  Restore (имя) или Restore (*)  - восстановить компонент или все записи\n"
            "  Truncate                       - физически удалить помеченные записи\n"
            "  Print (имя) или Print (*)      - вывести спецификацию или список компонентов\n"
            "  Help [файл]                    - вывести справку или сохранить её в файл\n"
            "  Exit                           - завершить работу\n"
        )

        if len(parts) > 1:
            fname = parts[1].strip()

            with open(fname, "w", encoding="utf-8") as file:
                file.write(help_text)

            return f"Справка сохранена в {fname}"

        return help_text