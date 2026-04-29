import json
import queue
import socket
import threading
import tkinter as tk


HOST = "127.0.0.1"
PORT = 5001
MAX_POINTS = 60


class DispatcherApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Пульт диспетчера: температура и давление")
        self.root.geometry("820x560")

        self.data_queue = queue.Queue()
        self.stop_event = threading.Event()
        self.server_socket = None

        self.times = []
        self.temperatures = []
        self.pressures = []

        self.status_label = tk.Label(root, text=f"Ожидание контроллера на {HOST}:{PORT}", anchor="w")
        self.status_label.pack(fill="x", padx=10, pady=8)

        self.temperature_canvas = tk.Canvas(root, height=220, bg="white", highlightthickness=1, highlightbackground="#999999")
        self.temperature_canvas.pack(fill="both", expand=True, padx=10, pady=5)

        self.pressure_canvas = tk.Canvas(root, height=220, bg="white", highlightthickness=1, highlightbackground="#999999")
        self.pressure_canvas.pack(fill="both", expand=True, padx=10, pady=5)

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.server_thread = threading.Thread(target=self.run_server, daemon=True)
        self.server_thread.start()

        self.update_from_queue()
        self.draw_graphs()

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
            file = client_socket.makefile("r", encoding="utf-8")
            while not self.stop_event.is_set():
                line = file.readline()
                if not line:
                    break

                try:
                    data = json.loads(line)
                    temperature = float(data["temperature"])
                    pressure = float(data["pressure"])
                    current_time = str(data.get("time", ""))
                except (json.JSONDecodeError, KeyError, TypeError, ValueError):
                    self.data_queue.put(("status", "Получены некорректные данные от контроллера"))
                    continue

                self.data_queue.put(("data", current_time, temperature, pressure))

    def update_from_queue(self):
        while True:
            try:
                message = self.data_queue.get_nowait()
            except queue.Empty:
                break

            if message[0] == "status":
                self.status_label.config(text=message[1])
            elif message[0] == "data":
                _, current_time, temperature, pressure = message
                self.times.append(current_time)
                self.temperatures.append(temperature)
                self.pressures.append(pressure)

                self.times = self.times[-MAX_POINTS:]
                self.temperatures = self.temperatures[-MAX_POINTS:]
                self.pressures = self.pressures[-MAX_POINTS:]

                self.status_label.config(
                    text=f"{current_time}: температура {temperature:.2f} °C, давление {pressure:.2f} атм"
                )
                self.draw_graphs()

        if not self.stop_event.is_set():
            self.root.after(200, self.update_from_queue)

    def draw_graphs(self):
        self.draw_single_graph(
            self.temperature_canvas,
            self.temperatures,
            0,
            100,
            "Температура, °C",
            "#cc2222",
        )
        self.draw_single_graph(
            self.pressure_canvas,
            self.pressures,
            0,
            6,
            "Давление, атм",
            "#2266cc",
        )

    def draw_single_graph(self, canvas, values, min_value, max_value, title, color):
        canvas.delete("all")
        width = max(canvas.winfo_width(), 300)
        height = max(canvas.winfo_height(), 180)
        left = 55
        right = 20
        top = 30
        bottom = 35

        canvas.create_text(width // 2, 15, text=title, font=("Arial", 12, "bold"))
        canvas.create_line(left, top, left, height - bottom, fill="#333333")
        canvas.create_line(left, height - bottom, width - right, height - bottom, fill="#333333")
        canvas.create_text(28, top, text=str(max_value), fill="#555555")
        canvas.create_text(28, height - bottom, text=str(min_value), fill="#555555")

        if not values:
            canvas.create_text(width // 2, height // 2, text="Данные еще не получены", fill="#777777")
            return

        graph_width = width - left - right
        graph_height = height - top - bottom

        points = []
        for index, value in enumerate(values):
            if len(values) == 1:
                x = left + graph_width
            else:
                x = left + index * graph_width / (len(values) - 1)
            y = height - bottom - (value - min_value) * graph_height / (max_value - min_value)
            points.extend([x, y])

        if len(points) >= 4:
            canvas.create_line(points, fill=color, width=2)

        x = points[-2]
        y = points[-1]
        canvas.create_oval(x - 4, y - 4, x + 4, y + 4, fill=color, outline=color)
        canvas.create_text(x, y - 12, text=f"{values[-1]:.2f}", fill=color)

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
