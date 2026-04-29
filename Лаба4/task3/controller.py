import json
import random
import socket
import time
from pathlib import Path


DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5002
CONFIG_FILE = Path(__file__).with_name("config.json")

WORKING = "работает"
ALARM = "авария"
REPAIR = "ремонт"


def send_json(sock, data):
    message = json.dumps(data, ensure_ascii=False) + "\n"
    sock.sendall(message.encode("utf-8"))


def recv_json(sock):
    buffer = bytearray()
    while True:
        part = sock.recv(1)
        if not part:
            raise ConnectionError("Пульт разорвал соединение")
        if part == b"\n":
            break
        buffer.extend(part)

    try:
        return json.loads(buffer.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError("Получены некорректные данные от пульта") from exc


def load_unit_count():
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        unit_count = int(data["unit_count"])
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"Не удалось прочитать количество установок из {CONFIG_FILE}: {exc}") from exc

    if unit_count <= 0:
        raise ValueError("Количество установок должно быть положительным числом")

    return unit_count


def ask_port():
    port_text = input(f"Введите порт пульта [{DEFAULT_PORT}]: ").strip()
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


def next_state(current_state):
    if current_state == WORKING:
        return WORKING if random.random() < 0.8 else ALARM

    if current_state == ALARM:
        return REPAIR

    if current_state == REPAIR:
        return WORKING if random.random() < 0.5 else REPAIR

    return WORKING


def main():
    try:
        unit_count = load_unit_count()
    except ValueError as exc:
        print(f"Ошибка конфигурации: {exc}")
        return

    host = input(f"Введите адрес пульта [{DEFAULT_HOST}]: ").strip() or DEFAULT_HOST
    port = ask_port()

    states = [WORKING for _ in range(unit_count)]

    try:
        with socket.create_connection((host, port), timeout=5) as sock:
            print(f"Контроллер подключен к пульту {host}:{port}")
            send_json(sock, {"unit_count": unit_count})

            answer = recv_json(sock)
            if not answer.get("ok"):
                print("Пульт отказал в запуске:", answer.get("error", "неизвестная ошибка"))
                return

            print(f"Передано количество установок: {unit_count}")
            print("Передача состояний каждые 2 секунды. Для остановки нажмите Ctrl+C.")

            while True:
                states = [next_state(state) for state in states]
                send_json(sock, {"states": states})
                print(time.strftime("%H:%M:%S"), " | ".join(f"{index + 1}: {state}" for index, state in enumerate(states)))
                time.sleep(2)

    except KeyboardInterrupt:
        print("\nКонтроллер остановлен")
    except ConnectionRefusedError:
        print("Ошибка: пульт недоступен. Сначала запустите dispatcher.py.")
    except socket.timeout:
        print("Ошибка: время ожидания подключения истекло.")
    except (ConnectionError, ValueError) as exc:
        print(f"Ошибка обмена данными: {exc}")
    except OSError as exc:
        print(f"Сетевая ошибка: {exc}")


if __name__ == "__main__":
    main()
