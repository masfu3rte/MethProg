import json
import queue
import socket
import threading
import tkinter as tk


HOST = "127.0.0.1"
PORT = 5002

WORKING = "работает"
ALARM = "авария"
REPAIR = "ремонт"

COLORS = {
    WORKING: "#37a34a",
    ALARM: "#d83a34",
    REPAIR: "#888888",
}


class DispatcherApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Пульт диспетчера: установки")
        self.root.geometry("720x480")

        self.data_queue = queue.Queue()
        self.stop_event = threading.Event()
        self.server_socket = None
        self.buttons = []

        self.status_label = tk.Label(root, text=f"Ожидание контроллера на {HOST}:{PORT}", anchor="w")
        self.status_label.pack(fill="x", padx=10, pady=8)

        self.buttons_frame = tk.Frame(root)
        self.buttons_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.server_thread = threading.Thread(target=self.run_server, daemon=True)
        self.server_thread.start()

        self.update_from_queue()

    def run_server(self):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
                self.server_socket = server_socket
                server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                server_socket.bind((HOST, PORT))
                server_socket.listen(1)
                server_socket.settimeout(1)

                while not self.stop_event.is_set():
                    try:
                        client_socket, address = server_socket.accept()
                    except socket.timeout:
                        continue

                    self.data_queue.put(("status", f"Контроллер подключен: {address[0]}:{address[1]}"))
                    self.handle_client(client_socket)
                    self.data_queue.put(("status", f"Соединение закрыто. Ожидание контроллера на {HOST}:{PORT}"))

        except OSError as exc:
            if not self.stop_event.is_set():
                self.data_queue.put(("status", f"Ошибка сервера: {exc}"))

    def handle_client(self, client_socket):
        with client_socket:
            file_in = client_socket.makefile("r", encoding="utf-8")
            file_out = client_socket.makefile("w", encoding="utf-8")

            first_line = file_in.readline()
            if not first_line:
                return

            try:
                first_message = json.loads(first_line)
                unit_count = int(first_message["unit_count"])
                if unit_count <= 0:
                    raise ValueError
            except (json.JSONDecodeError, KeyError, TypeError, ValueError):
                self.send_answer(file_out, {"ok": False, "error": "некорректное количество установок"})
                self.data_queue.put(("status", "Получено некорректное количество установок"))
                return

            self.send_answer(file_out, {"ok": True})
            self.data_queue.put(("unit_count", unit_count))

            for line in file_in:
                if self.stop_event.is_set():
                    break

                try:
                    message = json.loads(line)
                    states = message["states"]
                    if not isinstance(states, list) or len(states) != unit_count:
                        raise ValueError
                    if any(state not in COLORS for state in states):
                        raise ValueError
                except (json.JSONDecodeError, KeyError, TypeError, ValueError):
                    self.data_queue.put(("status", "Получены некорректные состояния установок"))
                    continue

                self.data_queue.put(("states", states))

    def send_answer(self, file_out, data):
        file_out.write(json.dumps(data, ensure_ascii=False) + "\n")
        file_out.flush()

    def update_from_queue(self):
        while True:
            try:
                message = self.data_queue.get_nowait()
            except queue.Empty:
                break

            if message[0] == "status":
                self.status_label.config(text=message[1])
            elif message[0] == "unit_count":
                self.create_buttons(message[1])
                self.status_label.config(text=f"Получено количество установок: {message[1]}")
            elif message[0] == "states":
                self.update_buttons(message[1])

        if not self.stop_event.is_set():
            self.root.after(200, self.update_from_queue)

    def create_buttons(self, unit_count):
        for widget in self.buttons_frame.winfo_children():
            widget.destroy()

        self.buttons = []
        columns = 4
        for index in range(unit_count):
            button = tk.Button(
                self.buttons_frame,
                text=f"Установка {index + 1}\n{WORKING}",
                width=18,
                height=4,
                bg=COLORS[WORKING],
                fg="white",
                activebackground=COLORS[WORKING],
                highlightbackground=COLORS[WORKING],
                font=("Arial", 12, "bold"),
            )
            row = index // columns
            column = index % columns
            button.grid(row=row, column=column, padx=8, pady=8, sticky="nsew")
            self.buttons.append(button)

        for column in range(columns):
            self.buttons_frame.columnconfigure(column, weight=1)

    def update_buttons(self, states):
        for index, state in enumerate(states):
            color = COLORS[state]
            button = self.buttons[index]
            button.config(
                text=f"Установка {index + 1}\n{state}",
                bg=color,
                activebackground=color,
                highlightbackground=color,
            )

        self.status_label.config(text="Состояния установок обновлены")

    def on_close(self):
        self.stop_event.set()
        if self.server_socket is not None:
            try:
                self.server_socket.close()
            except OSError:
                pass
        self.root.destroy()


def main():
    root = tk.Tk()
    app = DispatcherApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
