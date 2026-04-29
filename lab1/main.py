from __future__ import annotations

from file_manager import FileManager
from command_processor import CommandProcessor


def main() -> None:
    fm = FileManager()
    processor = CommandProcessor(fm)

    while True:
        try:
            cmd = input("PS> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break

        result = processor.execute(cmd)

        if result == "exit":
            break

        if result:
            print(result)

    fm.close()


if __name__ == "__main__":
    main()