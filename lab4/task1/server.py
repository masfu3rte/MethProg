import json
import os
import socket
import string
import threading
from pathlib import Path


HOST = "127.0.0.1"
PORT = 5000


def send_json(sock, data):
    message = json.dumps(data, ensure_ascii=False) + "\n"
    sock.sendall(message.encode("utf-8"))


def recv_json(sock):
    buffer = bytearray()
    while True:
        part = sock.recv(1)
        if not part:
            raise ConnectionError("Клиент разорвал соединение")
        if part == b"\n":
            break
        buffer.extend(part)

    try:
        return json.loads(buffer.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError("Получены некорректные данные") from exc


def get_logical_devices():
    if os.name == "nt":
        devices = []
        for letter in string.ascii_uppercase:
            drive = f"{letter}:\\"
            if Path(drive).exists():
                devices.append(drive)
        return devices

    return ["/", str(Path.home()), str(Path.cwd())]


def build_directory_tree(path):
    lines = [str(path)]

    def walk(current_path, prefix=""):
        try:
            items = sorted(current_path.iterdir(), key=lambda item: (not item.is_dir(), item.name.lower()))
        except PermissionError:
            lines.append(prefix + "[нет доступа]")
            return

        for index, item in enumerate(items):
            is_last = index == len(items) - 1
            marker = "└── " if is_last else "├── "
            lines.append(prefix + marker + item.name)

            if item.is_dir():
                next_prefix = prefix + ("    " if is_last else "│   ")
                walk(item, next_prefix)

    walk(path)
    return "\n".join(lines)


def read_text_file(path):
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="cp1251", errors="replace")


def process_path(path_text):
    path = Path(path_text).expanduser()

    if not path.exists():
        return {"ok": False, "error": "Путь не найден"}

    if path.is_dir():
        return {"ok": True, "kind": "directory", "data": build_directory_tree(path)}

    if path.is_file():
        try:
            return {"ok": True, "kind": "file", "data": read_text_file(path)}
        except OSError as exc:
            return {"ok": False, "error": f"Не удалось прочитать файл: {exc}"}

    return {"ok": False, "error": "Указанный путь не является каталогом или обычным файлом"}


def handle_client(client_socket, address):
    print(f"Клиент подключился: {address[0]}:{address[1]}")

    with client_socket:
        try:
            send_json(client_socket, {"type": "devices", "devices": get_logical_devices()})

            request = recv_json(client_socket)
            if request.get("command") == "close":
                return

            path_text = request.get("path")
            if not isinstance(path_text, str) or not path_text.strip():
                send_json(client_socket, {"ok": False, "error": "Не передан путь к файлу или каталогу"})
            else:
                send_json(client_socket, process_path(path_text.strip()))

            try:
                finish_message = recv_json(client_socket)
                if finish_message.get("command") == "close":
                    print(f"Клиент завершил работу: {address[0]}:{address[1]}")
            except (ConnectionError, ValueError):
                pass

        except (ConnectionError, ValueError, OSError) as exc:
            print(f"Ошибка при работе с клиентом {address}: {exc}")


def main():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_socket.bind((HOST, PORT))
        server_socket.listen()
        print(f"Сервер запущен на {HOST}:{PORT}")
        print("Ожидание подключений. Для остановки нажмите Ctrl+C.")

        try:
            while True:
                client_socket, address = server_socket.accept()
                thread = threading.Thread(target=handle_client, args=(client_socket, address), daemon=True)
                thread.start()
        except KeyboardInterrupt:
            print("\nСервер остановлен")


if __name__ == "__main__":
    main()
