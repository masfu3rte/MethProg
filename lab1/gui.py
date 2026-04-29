from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from file_manager import FileManager
from command_processor import CommandProcessor
from structures import ComponentType


class ProductSpecGUI(tk.Tk):

    def __init__(self) -> None:
        super().__init__()

        self.title("ЛР1 — Многосвязная структура данных (.prd/.prs)")
        self.geometry("980x680")
        self.minsize(880, 600)

        self.manager = FileManager()
        self.processor = CommandProcessor(self.manager)

        self._build_ui()
        self._write_output(
            "Графический интерфейс запущен.\n"
            "Создайте новую базу или откройте существующую.\n"
        )

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        title = ttk.Label(
            self,
            text="Многосвязная организация данных: изделия, узлы, детали",
            font=("Arial", 16, "bold"),
        )
        title.grid(row=0, column=0, sticky="w", padx=12, pady=(10, 4))

        main = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        main.grid(row=1, column=0, sticky="nsew", padx=12, pady=8)

        left = ttk.Frame(main, padding=8)
        right = ttk.Frame(main, padding=8)
        main.add(left, weight=1)
        main.add(right, weight=2)

        self._build_left_panel(left)
        self._build_right_panel(right)

        bottom = ttk.Frame(self, padding=(12, 4, 12, 10))
        bottom.grid(row=2, column=0, sticky="ew")
        bottom.columnconfigure(0, weight=1)

        self.command_entry = ttk.Entry(bottom)
        self.command_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.command_entry.bind("<Return>", lambda _event: self.execute_manual_command())

        ttk.Button(
            bottom,
            text="Выполнить команду",
            command=self.execute_manual_command,
        ).grid(row=0, column=1)

    def _build_left_panel(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)

        db_frame = ttk.LabelFrame(parent, text="База данных", padding=8)
        db_frame.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        db_frame.columnconfigure(1, weight=1)

        ttk.Label(db_frame, text="Имя базы:").grid(row=0, column=0, sticky="w", padx=(0, 6), pady=3)
        self.db_name_var = tk.StringVar(value="test")
        ttk.Entry(db_frame, textvariable=self.db_name_var).grid(row=0, column=1, sticky="ew", pady=3)

        ttk.Label(db_frame, text="Длина имени:").grid(row=1, column=0, sticky="w", padx=(0, 6), pady=3)
        self.name_len_var = tk.StringVar(value="32")
        ttk.Entry(db_frame, textvariable=self.name_len_var).grid(row=1, column=1, sticky="ew", pady=3)

        ttk.Button(db_frame, text="Create", command=self.create_database).grid(
            row=2, column=0, sticky="ew", padx=(0, 4), pady=(6, 0)
        )
        ttk.Button(db_frame, text="Open", command=self.open_database).grid(
            row=2, column=1, sticky="ew", pady=(6, 0)
        )

        comp_frame = ttk.LabelFrame(parent, text="Добавить компонент", padding=8)
        comp_frame.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        comp_frame.columnconfigure(1, weight=1)

        ttk.Label(comp_frame, text="Имя:").grid(row=0, column=0, sticky="w", padx=(0, 6), pady=3)
        self.component_name_var = tk.StringVar()
        ttk.Entry(comp_frame, textvariable=self.component_name_var).grid(row=0, column=1, sticky="ew", pady=3)

        ttk.Label(comp_frame, text="Тип:").grid(row=1, column=0, sticky="w", padx=(0, 6), pady=3)
        self.component_type_var = tk.StringVar(value=ComponentType.DETAIL.value)
        ttk.Combobox(
            comp_frame,
            textvariable=self.component_type_var,
            values=[t.value for t in ComponentType],
            state="readonly",
        ).grid(row=1, column=1, sticky="ew", pady=3)

        ttk.Button(comp_frame, text="Добавить", command=self.add_component).grid(
            row=2, column=0, columnspan=2, sticky="ew", pady=(6, 0)
        )

        spec_frame = ttk.LabelFrame(parent, text="Добавить комплектующее", padding=8)
        spec_frame.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        spec_frame.columnconfigure(1, weight=1)

        ttk.Label(spec_frame, text="Владелец:").grid(row=0, column=0, sticky="w", padx=(0, 6), pady=3)
        self.owner_var = tk.StringVar()
        ttk.Entry(spec_frame, textvariable=self.owner_var).grid(row=0, column=1, sticky="ew", pady=3)

        ttk.Label(spec_frame, text="Комплектующее:").grid(row=1, column=0, sticky="w", padx=(0, 6), pady=3)
        self.part_var = tk.StringVar()
        ttk.Entry(spec_frame, textvariable=self.part_var).grid(row=1, column=1, sticky="ew", pady=3)

        ttk.Label(spec_frame, text="Кратность:").grid(row=2, column=0, sticky="w", padx=(0, 6), pady=3)
        self.multiplicity_var = tk.StringVar(value="1")
        ttk.Entry(spec_frame, textvariable=self.multiplicity_var).grid(row=2, column=1, sticky="ew", pady=3)

        ttk.Button(
            spec_frame,
            text="Включить в спецификацию",
            command=self.add_to_spec,
        ).grid(row=3, column=0, columnspan=2, sticky="ew", pady=(6, 0))

        actions_frame = ttk.LabelFrame(parent, text="Операции", padding=8)
        actions_frame.grid(row=3, column=0, sticky="ew", pady=(0, 8))
        actions_frame.columnconfigure(1, weight=1)

        ttk.Label(actions_frame, text="Имя:").grid(row=0, column=0, sticky="w", padx=(0, 6), pady=3)
        self.action_name_var = tk.StringVar()
        ttk.Entry(actions_frame, textvariable=self.action_name_var).grid(row=0, column=1, sticky="ew", pady=3)

        ttk.Button(actions_frame, text="Delete (имя)", command=self.delete_component).grid(
            row=1, column=0, sticky="ew", padx=(0, 4), pady=3
        )
        ttk.Button(actions_frame, text="Restore (имя)", command=self.restore_component).grid(
            row=1, column=1, sticky="ew", pady=3
        )
        ttk.Button(actions_frame, text="Restore (*)", command=lambda: self._run_command("Restore (*)")).grid(
            row=2, column=0, sticky="ew", padx=(0, 4), pady=3
        )
        ttk.Button(actions_frame, text="Truncate", command=lambda: self._run_command("Truncate")).grid(
            row=2, column=1, sticky="ew", pady=3
        )

        print_frame = ttk.LabelFrame(parent, text="Печать", padding=8)
        print_frame.grid(row=4, column=0, sticky="ew")
        print_frame.columnconfigure(1, weight=1)

        ttk.Label(print_frame, text="Имя:").grid(row=0, column=0, sticky="w", padx=(0, 6), pady=3)
        self.print_name_var = tk.StringVar()
        ttk.Entry(print_frame, textvariable=self.print_name_var).grid(row=0, column=1, sticky="ew", pady=3)

        ttk.Button(print_frame, text="Print (имя)", command=self.print_spec).grid(
            row=1, column=0, sticky="ew", padx=(0, 4), pady=3
        )
        ttk.Button(print_frame, text="Print (*)", command=lambda: self._run_command("Print (*)")).grid(
            row=1, column=1, sticky="ew", pady=3
        )

    def _build_right_panel(self, parent: ttk.Frame) -> None:
        parent.rowconfigure(1, weight=1)
        parent.columnconfigure(0, weight=1)

        toolbar = ttk.Frame(parent)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        toolbar.columnconfigure(3, weight=1)

        ttk.Button(toolbar, text="Help", command=lambda: self._run_command("Help")).grid(row=0, column=0, padx=(0, 6))
        ttk.Button(toolbar, text="Очистить вывод", command=self.clear_output).grid(row=0, column=1, padx=(0, 6))
        ttk.Button(toolbar, text="Сохранить вывод", command=self.save_output).grid(row=0, column=2, padx=(0, 6))

        self.status_var = tk.StringVar(value="База данных не открыта")
        ttk.Label(toolbar, textvariable=self.status_var).grid(row=0, column=3, sticky="e")

        output_frame = ttk.LabelFrame(parent, text="Вывод программы", padding=6)
        output_frame.grid(row=1, column=0, sticky="nsew")
        output_frame.rowconfigure(0, weight=1)
        output_frame.columnconfigure(0, weight=1)

        self.output = tk.Text(output_frame, wrap="word", font=("Menlo", 12))
        self.output.grid(row=0, column=0, sticky="nsew")

        scroll = ttk.Scrollbar(output_frame, orient="vertical", command=self.output.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.output.configure(yscrollcommand=scroll.set)

    def create_database(self) -> None:
        name = self.db_name_var.get().strip()
        length = self.name_len_var.get().strip()

        if not name:
            messagebox.showwarning("Ошибка", "Введите имя базы данных")
            return

        command = f"Create {name} {length}" if length else f"Create {name}"
        self._run_command(command)

    def open_database(self) -> None:
        name = self.db_name_var.get().strip()

        if not name:
            messagebox.showwarning("Ошибка", "Введите имя базы данных")
            return

        self._run_command(f"Open {name}")

    def add_component(self) -> None:
        name = self.component_name_var.get().strip()
        comp_type = self.component_type_var.get().strip()

        if not name:
            messagebox.showwarning("Ошибка", "Введите имя компонента")
            return

        self._run_command(f"Input ({name}, {comp_type})")

    def add_to_spec(self) -> None:
        owner = self.owner_var.get().strip()
        part = self.part_var.get().strip()
        multiplicity = self.multiplicity_var.get().strip()

        if not owner or not part:
            messagebox.showwarning("Ошибка", "Введите владельца и комплектующее")
            return

        if multiplicity:
            self._run_command(f"Input ({owner}/{part}, {multiplicity})")
        else:
            self._run_command(f"Input ({owner}/{part})")

    def delete_component(self) -> None:
        name = self.action_name_var.get().strip()

        if not name:
            messagebox.showwarning("Ошибка", "Введите имя компонента")
            return

        self._run_command(f"Delete ({name})")

    def restore_component(self) -> None:
        name = self.action_name_var.get().strip()

        if not name:
            messagebox.showwarning("Ошибка", "Введите имя компонента")
            return

        self._run_command(f"Restore ({name})")

    def print_spec(self) -> None:
        name = self.print_name_var.get().strip()

        if not name:
            messagebox.showwarning("Ошибка", "Введите имя компонента")
            return

        self._run_command(f"Print ({name})")

    def execute_manual_command(self) -> None:
        command = self.command_entry.get().strip()

        if not command:
            return

        self.command_entry.delete(0, tk.END)
        self._run_command(command)

    def clear_output(self) -> None:
        self.output.delete("1.0", tk.END)

    def save_output(self) -> None:
        path = filedialog.asksaveasfilename(
            title="Сохранить вывод",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )

        if not path:
            return

        with open(path, "w", encoding="utf-8") as file:
            file.write(self.output.get("1.0", tk.END))

        messagebox.showinfo("Готово", f"Вывод сохранён в файл:\n{path}")

    def _run_command(self, command: str) -> None:
        self._write_output(f"PS> {command}\n")
        result = self.processor.execute(command)

        if result == "exit":
            self.destroy()
            return

        if result:
            self._write_output(f"{result}\n")

        if self.manager.is_open:
            self.status_var.set("База данных открыта")
        else:
            self.status_var.set("База данных не открыта")

    def _write_output(self, text: str) -> None:
        self.output.insert(tk.END, text)
        self.output.see(tk.END)

    def on_close(self) -> None:
        try:
            self.manager.close()
        finally:
            self.destroy()


if __name__ == "__main__":
    app = ProductSpecGUI()
    app.protocol("WM_DELETE_WINDOW", app.on_close)
    app.mainloop()
