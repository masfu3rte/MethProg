import json
import socket


DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5000


def send_json(sock, data):
    message = json.dumps(data, ensure_ascii=False) + "\n"
    sock.sendall(message.encode("utf-8"))


def recv_json(sock):
    buffer = bytearray()
    while True:
        part = sock.recv(1)
        if not part:
            raise ConnectionError("Сервер разорвал соединение")
        if part == b"\n":
            break
        buffer.extend(part)

    try:
        return json.loads(buffer.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError("Получены некорректные данные от сервера") from exc


def ask_port():
    port_text = input(f"Введите порт сервера [{DEFAULT_PORT}]: ").strip()
    if not port_text:
        return DEFAULT_PORT

    try:
        port = int(port_text)
    except ValueError:
        print("Порт должен быть числом. Используется порт по умолчанию.")
        return DEFAULT_PORT

    if not 1 <= port <= 65535:
        print("Порт должен быть в диапазоне от 1 до 65535. Используется порт по умолчанию.")
        return DEFAULT_PORT

    return port


def main():
    host = input(f"Введите адрес сервера [{DEFAULT_HOST}]: ").strip() or DEFAULT_HOST
    port = ask_port()

    try:
        with socket.create_connection((host, port), timeout=5) as sock:
            print(f"Соединение установлено с {host}:{port}")

            greeting = recv_json(sock)
            devices = greeting.get("devices", [])
            print("\nЛогические устройства, полученные от сервера:")
            for device in devices:
                print(f"  {device}")

            path = input("\nВведите путь к каталогу или текстовому файлу: ").strip()
            send_json(sock, {"path": path})

            response = recv_json(sock)
            print("\nОтвет сервера:")
            if response.get("ok"):
                if response.get("kind") == "directory":
                    print("Структура каталога:")
                elif response.get("kind") == "file":
                    print("Содержимое файла:")
                print(response.get("data", ""))
            else:
                print("Ошибка:", response.get("error", "неизвестная ошибка"))

            send_json(sock, {"command": "close"})

    except ConnectionRefusedError:
        print("Ошибка: сервер недоступен. Сначала запустите server.py.")
    except socket.timeout:
        print("Ошибка: время ожидания подключения истекло.")
    except OSError as exc:
        print(f"Сетевая ошибка: {exc}")
    except (ConnectionError, ValueError) as exc:
        print(f"Ошибка обмена данными: {exc}")


if __name__ == "__main__":
    main()
