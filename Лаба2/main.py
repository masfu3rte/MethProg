import ast
import math
import os
import re
import struct
from dataclasses import dataclass
from typing import BinaryIO, List, Optional


SIGNATURE = b"VM"
PAGE_SIZE = 512
HEADER_SIZE = 64
DEFAULT_ARRAY_LENGTH = 12000
MIN_BUFFER_PAGES = 3

TYPE_INT = "I"
TYPE_CHAR = "C"
TYPE_VARCHAR = "V"

HEADER_STRUCT = struct.Struct("<2s Q c I I I Q 33x")


class VMError(Exception):
    """Ошибка виртуальной памяти, которую можно показать пользователю."""


@dataclass
class Page:
    number: int
    modified: int
    access_time: int
    bitmap: List[int]
    values: List[object]


class VirtualMemoryManager:
    def __init__(self, buffer_pages: int = MIN_BUFFER_PAGES):
        if buffer_pages < MIN_BUFFER_PAGES:
            raise VMError("Размер буфера должен быть не меньше 3 страниц.")

        self.buffer_limit = buffer_pages
        self.file: Optional[BinaryIO] = None
        self.str_file: Optional[BinaryIO] = None
        self.filename: Optional[str] = None
        self.array_length = 0
        self.array_type = ""
        self.string_limit = 0
        self.item_size = 0
        self.page_capacity = 0
        self.page_count = 0
        self.bitmap_size = 0
        self.time_counter = 0
        self.buffer: dict[int, Page] = {}

    def create(self, filename: str, array_type: str, string_limit: int = 0) -> None:
        self.close()

        if not filename:
            raise VMError("Не указано имя файла.")

        array_type = array_type.upper()
        if array_type not in (TYPE_INT, TYPE_CHAR, TYPE_VARCHAR):
            raise VMError("Неизвестный тип массива.")

        if array_type in (TYPE_CHAR, TYPE_VARCHAR) and string_limit <= 0:
            raise VMError("Длина строки должна быть положительным числом.")

        self.array_length = DEFAULT_ARRAY_LENGTH
        self.array_type = array_type
        self.string_limit = string_limit
        self.item_size = self._item_size(array_type, string_limit)
        self.page_capacity = self._calculate_page_capacity(self.item_size)
        self.bitmap_size = self._bitmap_byte_count(self.page_capacity)
        self.page_count = math.ceil(self.array_length / self.page_capacity)
        self.filename = filename

        try:
            with open(filename, "wb") as f:
                f.write(self._pack_header())
                empty_page = bytes(PAGE_SIZE)
                for _ in range(self.page_count):
                    f.write(empty_page)

            if self.array_type == TYPE_VARCHAR:
                with open(self._strings_filename(), "wb"):
                    pass

            self.file = open(filename, "r+b")
            if self.array_type == TYPE_VARCHAR:
                self.str_file = open(self._strings_filename(), "r+b")

            self.buffer.clear()
            self._load_initial_pages()
        except OSError as exc:
            self.close()
            raise VMError(f"Ошибка файловой операции: {exc}") from exc

    def open(self, filename: str) -> None:
        self.close()

        if not filename:
            raise VMError("Не указано имя файла.")

        try:
            f = open(filename, "r+b")
            header = f.read(HEADER_SIZE)
            if len(header) != HEADER_SIZE:
                f.close()
                raise VMError("Файл слишком мал и не является файлом VM.")

            signature, length, type_byte, string_limit, page_size, capacity, pages = (
                HEADER_STRUCT.unpack(header)
            )

            if signature != SIGNATURE:
                f.close()
                raise VMError("Неправильная сигнатура файла. Ожидалась сигнатура VM.")

            if page_size != PAGE_SIZE:
                f.close()
                raise VMError("Неподдерживаемый размер страницы в файле.")

            try:
                array_type = type_byte.decode("ascii")
            except UnicodeDecodeError as exc:
                f.close()
                raise VMError("Файл содержит некорректный код типа массива.") from exc
            if array_type not in (TYPE_INT, TYPE_CHAR, TYPE_VARCHAR):
                f.close()
                raise VMError("Файл содержит неизвестный тип массива.")

            self.file = f
            self.filename = filename
            self.array_length = int(length)
            self.array_type = array_type
            self.string_limit = int(string_limit)
            self.item_size = self._item_size(array_type, self.string_limit)
            self.page_capacity = int(capacity)
            self.page_count = int(pages)
            self.bitmap_size = self._bitmap_byte_count(self.page_capacity)
            self.buffer.clear()

            expected_size = HEADER_SIZE + self.page_count * PAGE_SIZE
            actual_size = os.path.getsize(filename)
            if actual_size < expected_size:
                raise VMError("Файл VM поврежден: не хватает страниц данных.")

            if self.array_type == TYPE_VARCHAR:
                strings_name = self._strings_filename()
                if not os.path.exists(strings_name):
                    raise VMError(
                        f"Для varchar не найден файл строк: {strings_name}"
                    )
                self.str_file = open(strings_name, "r+b")

            self._load_initial_pages()
        except VMError:
            self.close()
            raise
        except OSError as exc:
            self.close()
            raise VMError(f"Ошибка файловой операции: {exc}") from exc

    def close(self) -> None:
        try:
            self.flush()
        finally:
            if self.file is not None:
                self.file.close()
            if self.str_file is not None:
                self.str_file.close()
            self.file = None
            self.str_file = None
            self.buffer.clear()

    def flush(self) -> None:
        if self.file is None:
            return

        for page in list(self.buffer.values()):
            if page.modified:
                self._write_page(page)
                page.modified = 0

        self.file.flush()
        if self.str_file is not None:
            self.str_file.flush()

    def read(self, index: int):
        self._require_opened()
        self._validate_index(index)

        page, offset = self._get_page_by_index(index)
        if page.bitmap[offset] == 0:
            return None
        return page.values[offset]

    def write(self, index: int, value: str) -> None:
        self._require_opened()
        self._validate_index(index)

        prepared_value = self._prepare_value(value)
        page, offset = self._get_page_by_index(index)
        page.values[offset] = prepared_value
        page.bitmap[offset] = 1
        page.modified = 1
        page.access_time = self._next_time()

    def info(self) -> str:
        self._require_opened()
        type_name = {
            TYPE_INT: "int",
            TYPE_CHAR: f"char({self.string_limit})",
            TYPE_VARCHAR: f"varchar({self.string_limit})",
        }[self.array_type]
        pages = ", ".join(str(page_no) for page_no in sorted(self.buffer))
        return (
            f"Файл: {self.filename}\n"
            f"Тип массива: {type_name}\n"
            f"Размерность массива: {self.array_length}\n"
            f"Размер страницы: {PAGE_SIZE} байт\n"
            f"Элементов на странице: {self.page_capacity}\n"
            f"Всего страниц: {self.page_count}\n"
            f"Страницы в буфере: {pages if pages else 'нет'}"
        )

    def _require_opened(self) -> None:
        if self.file is None:
            raise VMError("Сначала выполните команду Create или Open.")

    def _validate_index(self, index: int) -> None:
        if index < 0 or index >= self.array_length:
            raise VMError(
                f"Индекс {index} выходит за границы массива 0..{self.array_length - 1}."
            )

    def _prepare_value(self, value: str):
        if self.array_type == TYPE_INT:
            try:
                return int(value)
            except ValueError as exc:
                raise VMError("Для массива int значение должно быть целым числом.") from exc

        text = self._strip_quotes(value)
        encoded = text.encode("utf-8")
        if len(encoded) > self.string_limit:
            raise VMError(
                f"Строка занимает {len(encoded)} байт, максимум {self.string_limit}."
            )
        return text

    def _strip_quotes(self, value: str) -> str:
        value = value.strip()
        if len(value) >= 2 and value[0] in ("'", '"') and value[-1] == value[0]:
            try:
                parsed = ast.literal_eval(value)
            except (ValueError, SyntaxError) as exc:
                raise VMError("Неправильный формат строкового значения.") from exc
            if not isinstance(parsed, str):
                raise VMError("Строковое значение должно быть строкой.")
            return parsed
        return value

    def _get_page_by_index(self, index: int) -> tuple[Page, int]:
        page_number = index // self.page_capacity
        offset = index % self.page_capacity
        page = self._get_page(page_number)
        return page, offset

    def _get_page(self, page_number: int) -> Page:
        if page_number in self.buffer:
            page = self.buffer[page_number]
            page.access_time = self._next_time()
            return page

        if len(self.buffer) >= self.buffer_limit:
            self._evict_oldest_page()

        page = self._read_page(page_number)
        page.access_time = self._next_time()
        self.buffer[page_number] = page
        return page

    def _evict_oldest_page(self) -> None:
        oldest_number = min(
            self.buffer,
            key=lambda page_number: self.buffer[page_number].access_time,
        )
        oldest_page = self.buffer.pop(oldest_number)
        if oldest_page.modified:
            self._write_page(oldest_page)

    def _load_initial_pages(self) -> None:
        for page_number in range(min(MIN_BUFFER_PAGES, self.page_count)):
            self._get_page(page_number)

    def _read_page(self, page_number: int) -> Page:
        if self.file is None:
            raise VMError("Файл не открыт.")

        self.file.seek(self._page_position(page_number))
        raw_page = self.file.read(PAGE_SIZE)
        if len(raw_page) != PAGE_SIZE:
            raise VMError(f"Не удалось прочитать страницу {page_number}.")

        bitmap = self._unpack_bitmap(raw_page[: self.bitmap_size])
        data = raw_page[self.bitmap_size :]
        values: List[object] = []

        for slot in range(self.page_capacity):
            start = slot * self.item_size
            end = start + self.item_size
            chunk = data[start:end]

            if self.array_type == TYPE_INT:
                values.append(struct.unpack("<i", chunk)[0])
            elif self.array_type == TYPE_CHAR:
                values.append(chunk.rstrip(b"\x00").decode("utf-8", errors="replace"))
            else:
                address = struct.unpack("<q", chunk)[0]
                if bitmap[slot] == 1:
                    values.append(self._read_varchar_record(address))
                else:
                    values.append("")

        return Page(
            number=page_number,
            modified=0,
            access_time=0,
            bitmap=bitmap,
            values=values,
        )

    def _write_page(self, page: Page) -> None:
        if self.file is None:
            raise VMError("Файл не открыт.")

        raw_page = bytearray(PAGE_SIZE)
        raw_page[: self.bitmap_size] = self._pack_bitmap(page.bitmap)

        data_position = self.bitmap_size
        for slot in range(self.page_capacity):
            value = page.values[slot]
            start = data_position + slot * self.item_size

            if self.array_type == TYPE_INT:
                raw_page[start : start + self.item_size] = struct.pack(
                    "<i", int(value)
                )
            elif self.array_type == TYPE_CHAR:
                encoded = str(value).encode("utf-8")
                raw_page[start : start + self.item_size] = encoded.ljust(
                    self.item_size, b"\x00"
                )
            else:
                if page.bitmap[slot] == 1:
                    address = self._append_varchar_record(str(value))
                else:
                    address = -1
                raw_page[start : start + self.item_size] = struct.pack("<q", address)

        self.file.seek(self._page_position(page.number))
        self.file.write(raw_page)

    def _read_varchar_record(self, address: int) -> str:
        if self.str_file is None or address < 0:
            return ""

        self.str_file.seek(address)
        length_raw = self.str_file.read(4)
        if len(length_raw) != 4:
            raise VMError("Файл строк varchar поврежден.")

        length = struct.unpack("<I", length_raw)[0]
        text_raw = self.str_file.read(length)
        if len(text_raw) != length:
            raise VMError("Файл строк varchar поврежден.")
        return text_raw.decode("utf-8", errors="replace")

    def _append_varchar_record(self, value: str) -> int:
        if self.str_file is None:
            raise VMError("Файл строк varchar не открыт.")

        encoded = value.encode("utf-8")
        self.str_file.seek(0, os.SEEK_END)
        address = self.str_file.tell()
        self.str_file.write(struct.pack("<I", len(encoded)))
        self.str_file.write(encoded)
        return address

    def _page_position(self, page_number: int) -> int:
        return HEADER_SIZE + page_number * PAGE_SIZE

    def _pack_header(self) -> bytes:
        return HEADER_STRUCT.pack(
            SIGNATURE,
            self.array_length,
            self.array_type.encode("ascii"),
            self.string_limit,
            PAGE_SIZE,
            self.page_capacity,
            self.page_count,
        )

    def _strings_filename(self) -> str:
        if self.filename is None:
            raise VMError("Не задано имя основного файла.")
        return self.filename + ".strings"

    def _item_size(self, array_type: str, string_limit: int) -> int:
        if array_type == TYPE_INT:
            return 4
        if array_type == TYPE_CHAR:
            return string_limit
        if array_type == TYPE_VARCHAR:
            return 8
        raise VMError("Неизвестный тип массива.")

    def _calculate_page_capacity(self, item_size: int) -> int:
        capacity = 0
        for candidate in range(1, PAGE_SIZE + 1):
            bitmap_size = self._bitmap_byte_count(candidate)
            if bitmap_size + candidate * item_size <= PAGE_SIZE:
                capacity = candidate
            else:
                break

        if capacity == 0:
            raise VMError(
                "Элемент не помещается на страницу 512 байт. "
                "Уменьшите длину строки."
            )
        return capacity

    def _bitmap_byte_count(self, bit_count: int) -> int:
        return (bit_count + 7) // 8

    def _pack_bitmap(self, bitmap: List[int]) -> bytes:
        result = bytearray(self.bitmap_size)
        for i, bit in enumerate(bitmap[: self.page_capacity]):
            if bit:
                byte_index = i // 8
                bit_index = i % 8
                result[byte_index] |= 1 << bit_index
        return bytes(result)

    def _unpack_bitmap(self, raw_bitmap: bytes) -> List[int]:
        bitmap = []
        for i in range(self.page_capacity):
            byte_index = i // 8
            bit_index = i % 8
            bitmap.append((raw_bitmap[byte_index] >> bit_index) & 1)
        return bitmap

    def _next_time(self) -> int:
        self.time_counter += 1
        return self.time_counter


HELP_TEXT = """Команды:
  Create имя_файла(int)
  Create имя_файла(char(длина_строки))
  Create имя_файла(varchar(максимальная_длина_строки))
  Open имя_файла
  Input (индекс, значение)
  Print (индекс)
  Help
  Help имя_файла
  Info
  Exit

Примеры:
  Create data.vm(int)
  Input (10, 123)
  Print (10)
  Create names.vm(char(20))
  Input (2, "Ivan")
  Create text.vm(varchar(100))
  Input (5, "строка переменной длины")

Примечания:
  Индексы начинаются с 0.
  Размерность массива в этой учебной версии фиксирована: 12000 элементов.
  Для строк длина char(n) и varchar(n) задается в байтах UTF-8.
  Help имя_файла записывает эту справку в указанный файл.
"""


def parse_create(command: str) -> Optional[tuple[str, str, int]]:
    rest = command[len("Create") :].strip()
    if rest.lower().endswith("(int)"):
        filename = rest[: -len("(int)")].strip()
        return filename, TYPE_INT, 0

    match = re.fullmatch(r"(.+)\(char\((\d+)\)\)", rest, flags=re.IGNORECASE)
    if match:
        return match.group(1).strip(), TYPE_CHAR, int(match.group(2))

    match = re.fullmatch(r"(.+)\(varchar\((\d+)\)\)", rest, flags=re.IGNORECASE)
    if match:
        return match.group(1).strip(), TYPE_VARCHAR, int(match.group(2))

    return None


def parse_input(command: str) -> Optional[tuple[int, str]]:
    match = re.fullmatch(
        r"Input\s*\(\s*(-?\d+)\s*,\s*(.*?)\s*\)", command, flags=re.IGNORECASE
    )
    if not match:
        return None
    return int(match.group(1)), match.group(2)


def parse_print(command: str) -> Optional[int]:
    match = re.fullmatch(r"Print\s*\(\s*(-?\d+)\s*\)", command, flags=re.IGNORECASE)
    if not match:
        return None
    return int(match.group(1))


def command_loop() -> None:
    vm = VirtualMemoryManager()
    print("Модель виртуальной памяти. Введите Help для списка команд.")

    while True:
        try:
            command = input("VM> ").strip()
        except EOFError:
            print()
            vm.close()
            break

        if not command:
            continue

        try:
            lower = command.lower()

            if lower == "exit":
                vm.close()
                print("Работа завершена.")
                break

            if lower == "help":
                print(HELP_TEXT)
                continue

            if lower.startswith("help "):
                help_filename = command[5:].strip()
                if not help_filename:
                    raise VMError("Укажите имя файла для записи справки.")
                with open(help_filename, "w", encoding="utf-8") as f:
                    f.write(HELP_TEXT)
                print(f"Справка записана в файл {help_filename}.")
                continue

            if lower == "info":
                print(vm.info())
                continue

            if lower.startswith("create "):
                parsed = parse_create(command)
                if parsed is None:
                    raise VMError("Неправильный формат команды Create.")
                filename, array_type, string_limit = parsed
                vm.create(filename, array_type, string_limit)
                print(f"Массив создан: {filename}")
                print(vm.info())
                continue

            if lower.startswith("open "):
                filename = command[5:].strip()
                if not filename:
                    raise VMError("Неправильный формат команды Open.")
                vm.open(filename)
                print(f"Файл открыт: {filename}")
                print(vm.info())
                continue

            if lower.startswith("input"):
                parsed = parse_input(command)
                if parsed is None:
                    raise VMError("Неправильный формат команды Input.")
                index, value = parsed
                vm.write(index, value)
                print(f"Записано: индекс {index}")
                continue

            if lower.startswith("print"):
                index = parse_print(command)
                if index is None:
                    raise VMError("Неправильный формат команды Print.")
                value = vm.read(index)
                if value is None:
                    print("Элемент еще не был записан.")
                else:
                    print(value)
                continue

            raise VMError("Неизвестная команда. Введите Help для списка команд.")
        except VMError as exc:
            print(f"Ошибка: {exc}")
        except OSError as exc:
            print(f"Ошибка файловой операции: {exc}")


if __name__ == "__main__":
    command_loop()
