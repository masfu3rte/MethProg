import json
import random
import socket
import time


DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5001


def send_json(sock, data):
    message = json.dumps(data, ensure_ascii=False) + "\n"
    sock.sendall(message.encode("utf-8"))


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


def main():
    host = input(f"Введите адрес пульта [{DEFAULT_HOST}]: ").strip() or DEFAULT_HOST
    port = ask_port()

    try:
        with socket.create_connection((host, port), timeout=5) as sock:
            print(f"Контроллер подключен к пульту {host}:{port}")
            print("Передача данных каждую секунду. Для остановки нажмите Ctrl+C.")

            while True:
                data = {
                    "temperature": round(random.uniform(0, 100), 2),
                    "pressure": round(random.uniform(0, 6), 2),
                    "time": time.strftime("%H:%M:%S"),
                }
                send_json(sock, data)
                print(f"{data['time']}  температура={data['temperature']} °C  давление={data['pressure']} атм")
                time.sleep(1)

    except KeyboardInterrupt:
        print("\nКонтроллер остановлен")
    except ConnectionRefusedError:
        print("Ошибка: пульт недоступен. Сначала запустите dispatcher.py.")
    except socket.timeout:
        print("Ошибка: время ожидания подключения истекло.")
    except OSError as exc:
        print(f"Сетевая ошибка: {exc}")


if __name__ == "__main__":
    main()
