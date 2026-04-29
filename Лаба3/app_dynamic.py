import importlib
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox


APP_NAME = "Data Driven Menu"
APP_VERSION = "1.0"
BASE_DIR = Path(__file__).resolve().parent


def load_libraries():
    if str(BASE_DIR) not in sys.path:
        sys.path.insert(0, str(BASE_DIR))

    auth_module = importlib.import_module("auth_lib")
    menu_module = importlib.import_module("menu_lib")

    return auth_module.AuthManager, menu_module.DataDrivenMenu


def main():
    auth_manager_class, menu_class = load_libraries()
    auth_manager = auth_manager_class(BASE_DIR / "users.txt")
    show_login_window(auth_manager, menu_class)


def show_login_window(auth_manager, menu_class):
    login_window = tk.Tk()
    login_window.title(f"{APP_NAME} {APP_VERSION}: авторизация")
    login_window.resizable(False, False)

    username_var = tk.StringVar()
    password_var = tk.StringVar()

    tk.Label(login_window, text="Имя пользователя").grid(
        row=0, column=0, padx=10, pady=(10, 5), sticky="w"
    )
    tk.Entry(login_window, textvariable=username_var, width=25).grid(
        row=0, column=1, padx=10, pady=(10, 5)
    )

    tk.Label(login_window, text="Пароль").grid(
        row=1, column=0, padx=10, pady=5, sticky="w"
    )
    password_entry = tk.Entry(
        login_window, textvariable=password_var, show="*", width=25
    )
    password_entry.grid(row=1, column=1, padx=10, pady=5)

    tk.Label(
        login_window,
        text="Тестовые пользователи: Boss/boss, HR/hr, OO/oo",
        fg="gray",
    ).grid(row=2, column=0, columnspan=2, padx=10, pady=5)

    def login():
        username = username_var.get().strip()
        password = password_var.get()
        permissions = auth_manager.authenticate(username, password)

        if permissions is None:
            messagebox.showerror("Ошибка входа", "Неверное имя пользователя или пароль")
            return

        login_window.destroy()
        show_main_window(username, permissions, menu_class)

    tk.Button(login_window, text="Войти", width=12, command=login).grid(
        row=3, column=0, columnspan=2, pady=(5, 10)
    )

    password_entry.bind("<Return>", lambda event: login())
    login_window.mainloop()


def show_main_window(username, permissions, menu_class):
    window = tk.Tk()
    window.title(f"{APP_NAME} {APP_VERSION}: пользователь {username}")
    window.geometry("520x280")

    selected_var = tk.StringVar(value="Выберите пункт меню")

    def on_menu_selected(title, method):
        text = f"Выбран пункт: {title}; вызван метод: {method}"
        selected_var.set(text)
        messagebox.showinfo("Пункт меню", text)

    menu = menu_class(BASE_DIR / "menu.txt")
    window.config(menu=menu.build(window, permissions, on_menu_selected))

    tk.Label(
        window,
        text=f"{APP_NAME}\nВерсия {APP_VERSION}",
        font=("Arial", 16, "bold"),
        justify="center",
    ).pack(pady=(35, 10))

    tk.Label(
        window,
        textvariable=selected_var,
        font=("Arial", 12),
        wraplength=460,
        justify="center",
    ).pack(pady=20)

    window.mainloop()


if __name__ == "__main__":
    main()
