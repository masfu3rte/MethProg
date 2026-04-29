from pathlib import Path


class AuthManager:
    """Authorization data loader for users.txt."""

    def __init__(self, filename="users.txt"):
        self.filename = Path(filename)
        self.users = {}
        self._load_users()

    def _load_users(self):
        current_user = None

        with self.filename.open("r", encoding="utf-8") as file:
            for line_number, line in enumerate(file, start=1):
                line = line.strip()

                if not line:
                    continue

                if line.startswith("#"):
                    current_user = self._parse_user_header(line, line_number)
                    self.users[current_user["name"]] = {
                        "password": current_user["password"],
                        "permissions": {},
                    }
                    continue

                if current_user is None:
                    raise ValueError(
                        f"Строка {line_number}: права указаны до описания пользователя"
                    )

                item_name, status = self._parse_permission(line, line_number)
                self.users[current_user["name"]]["permissions"][item_name] = status

    def _parse_user_header(self, line, line_number):
        header = line[1:].strip()
        parts = header.split(maxsplit=1)

        if len(parts) != 2:
            raise ValueError(
                f"Строка {line_number}: ожидался формат '#Имя_пользователя Пароль'"
            )

        return {"name": parts[0], "password": parts[1]}

    def _parse_permission(self, line, line_number):
        parts = line.rsplit(maxsplit=1)

        if len(parts) != 2:
            raise ValueError(
                f"Строка {line_number}: ожидался формат 'Название_пункта Статус'"
            )

        item_name, status_text = parts

        try:
            status = int(status_text)
        except ValueError as error:
            raise ValueError(
                f"Строка {line_number}: статус должен быть числом 0, 1 или 2"
            ) from error

        if status not in (0, 1, 2):
            raise ValueError(
                f"Строка {line_number}: статус должен быть числом 0, 1 или 2"
            )

        return item_name, status

    def authenticate(self, username, password):
        user = self.users.get(username)

        if user is None or user["password"] != password:
            return None

        return user["permissions"]

    def get_usernames(self):
        return list(self.users.keys())
