import re
import tkinter as tk
from pathlib import Path


class MenuItem:
    """One item of a hierarchical menu loaded from menu.txt."""

    def __init__(self, level, title, method=None):
        self.level = level
        self.title = title
        self.method = method
        self.children = []


class DataDrivenMenu:
    """Builds a tkinter menu from an external text file."""

    HIDDEN = 2
    DISABLED = 1
    ENABLED = 0

    def __init__(self, filename="menu.txt"):
        self.filename = Path(filename)
        self.items = self._load_menu()

    def _load_menu(self):
        roots = []
        stack = {}

        with self.filename.open("r", encoding="utf-8") as file:
            for line_number, line in enumerate(file, start=1):
                line = line.strip()

                if not line:
                    continue

                item = self._parse_menu_line(line, line_number)

                if item.level == 0:
                    roots.append(item)
                else:
                    parent = stack.get(item.level - 1)

                    if parent is None:
                        raise ValueError(
                            f"Строка {line_number}: не найден родительский пункт "
                            f"для уровня {item.level}"
                        )

                    parent.children.append(item)

                stack[item.level] = item
                self._remove_deeper_levels(stack, item.level)

        return roots

    def _parse_menu_line(self, line, line_number):
        parts = line.split()

        if len(parts) < 2:
            raise ValueError(
                f"Строка {line_number}: ожидался формат "
                "'Номер_уровня Название_пункта Имя_метода'"
            )

        try:
            level = int(parts[0])
        except ValueError as error:
            raise ValueError(f"Строка {line_number}: уровень должен быть числом") from error

        if level < 0:
            raise ValueError(f"Строка {line_number}: уровень не может быть отрицательным")

        title_parts = parts[1:]
        method = None

        if len(title_parts) > 1 and self._looks_like_method_name(title_parts[-1]):
            method = title_parts[-1]
            title_parts = title_parts[:-1]

        title = " ".join(title_parts)

        if not title:
            raise ValueError(f"Строка {line_number}: название пункта не задано")

        return MenuItem(level, title, method)

    def _looks_like_method_name(self, value):
        return re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value) is not None

    def _remove_deeper_levels(self, stack, current_level):
        for level in list(stack):
            if level > current_level:
                del stack[level]

    def build(self, window, permissions=None, command_handler=None):
        permissions = permissions or {}
        menu_bar = tk.Menu(window)

        for item in self.items:
            self._add_item(menu_bar, item, permissions, command_handler)

        return menu_bar

    def _add_item(self, parent_menu, item, permissions, command_handler):
        status = permissions.get(item.title, self.ENABLED)

        if status == self.HIDDEN:
            return

        state = tk.DISABLED if status == self.DISABLED else tk.NORMAL

        if item.children and item.method is None:
            submenu = tk.Menu(parent_menu, tearoff=0)

            for child in item.children:
                self._add_item(submenu, child, permissions, command_handler)

            parent_menu.add_cascade(label=item.title, menu=submenu, state=state)
        else:
            parent_menu.add_command(
                label=item.title,
                state=state,
                command=lambda menu_item=item: self._handle_command(
                    menu_item, command_handler
                ),
            )

    def _handle_command(self, item, command_handler):
        if command_handler is not None:
            command_handler(item.title, item.method)
            return

        print(f"Выбран пункт: {item.title}; метод: {item.method}")
