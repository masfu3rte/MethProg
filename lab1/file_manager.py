from __future__ import annotations
import os
from typing import List, Optional, Dict
from structures import (
    ProductFileHeader,
    ProductRecord,
    SpecFileHeader,
    SpecRecord,
    ProductInfo,
    SpecInfo,
    ComponentType,
)


class FileManager:
    def __init__(self) -> None:
        self._product_header: Optional[ProductFileHeader] = None
        self._spec_header: Optional[SpecFileHeader] = None
        self._product_path: str = ""
        self._spec_path: str = ""
        self._product_file: Optional[object] = None
        self._spec_file: Optional[object] = None
        self.products: List[ProductInfo] = []
        self.specs: List[SpecInfo] = []
        self.is_open: bool = False

    # Чтение/запись заголовков
    def _read_product_header(self) -> None:
        self._product_file.seek(0)
        data = self._product_file.read(ProductFileHeader.SIZE)
        self._product_header = ProductFileHeader.unpack(data)

    def _write_product_header(self) -> None:
        assert self._product_header is not None
        self._product_file.seek(0)
        self._product_file.write(self._product_header.pack())
        self._product_file.flush()

    def _read_spec_header(self) -> None:
        self._spec_file.seek(0)
        data = self._spec_file.read(SpecFileHeader.SIZE)
        self._spec_header = SpecFileHeader.unpack(data)

    def _write_spec_header(self) -> None:
        assert self._spec_header is not None
        self._spec_file.seek(0)
        self._spec_file.write(self._spec_header.pack())
        self._spec_file.flush()

    # Создание и открытие базы данных
    def create_database(self, base_name: str, data_length: int = 32) -> None:
        self.close()
        if data_length <= 0:
            raise ValueError("Длина имени должна быть положительной")
        self.products.clear()
        self.specs.clear()
        product_file = f"{base_name}.prd"
        spec_file = f"{base_name}.prs"
        self._product_path = product_file
        self._spec_path = spec_file
        # создаём файлы заново
        with open(product_file, "wb") as pf, open(spec_file, "wb") as sf:
            pass
        # заголовки
        self._product_header = ProductFileHeader.create(spec_file, data_length)
        self._spec_header = SpecFileHeader.create()
        # открываем для чтения/записи
        self._product_file = open(product_file, "r+b")
        self._spec_file = open(spec_file, "r+b")
        # записываем заголовки
        self._write_product_header()
        self._write_spec_header()
        self.is_open = True

    def open_database(self, base_name: str) -> None:
        self.close()
        product_file = f"{base_name}.prd"
        spec_file = f"{base_name}.prs"
        if not os.path.exists(product_file):
            raise FileNotFoundError(f"Файл {product_file} не найден")
        if not os.path.exists(spec_file):
            raise FileNotFoundError(f"Файл спецификаций {spec_file} не найден")
        self._product_path = product_file
        self._spec_path = spec_file
        self._product_file = open(product_file, "r+b")
        self._spec_file = open(spec_file, "r+b")
        self._read_product_header()
        self._read_spec_header()
        if self._product_header.signature != b"PS":
            raise ValueError("Неверная сигнатура файла")
        self._load_products()
        self._load_specs()
        self.is_open = True

    def close(self) -> None:
        if self.is_open:
            self.truncate()
            if self._product_file:
                self._product_file.flush()
                self._product_file.close()
            if self._spec_file:
                self._spec_file.flush()
                self._spec_file.close()
        self._product_file = None
        self._spec_file = None
        self._product_header = None
        self._spec_header = None
        self.is_open = False

    # Загрузка данных
    def _load_products(self) -> None:
        self.products.clear()
        if self._product_header is None or self._product_file is None:
            return
        ptr = self._product_header.first_record_ptr
        index = 0
        visited = set()
        while ptr != -1 and ptr not in visited:
            visited.add(ptr)
            self._product_file.seek(ptr)
            record_data = self._product_file.read(ProductRecord.SIZE)
            if len(record_data) < ProductRecord.SIZE:
                break
            record = ProductRecord.unpack(record_data)
            name_bytes = self._product_file.read(self._product_header.data_length)
            name = name_bytes.decode("ascii", errors="ignore").rstrip(" \0")
            if record.is_deleted == -1:
                ptr = record.next_record_ptr
                index += 1
                continue
            if index == 0:
                ctype = ComponentType.PRODUCT
            else:
                ctype = ComponentType.DETAIL if record.spec_file_ptr == -1 else ComponentType.NODE
            self.products.append(
                ProductInfo(
                    file_offset=ptr,
                    name=name,
                    type=ctype,
                    spec_file_ptr=record.spec_file_ptr,
                    is_deleted=False,
                )
            )
            ptr = record.next_record_ptr
            index += 1

    def _load_specs(self) -> None:
        self.specs.clear()
        if self._spec_header is None or self._spec_file is None:
            return
        offset = SpecFileHeader.SIZE
        file_size = os.path.getsize(self._spec_path)
        while offset + SpecRecord.SIZE <= file_size:
            self._spec_file.seek(offset)
            data = self._spec_file.read(SpecRecord.SIZE)
            if len(data) < SpecRecord.SIZE:
                break
            rec = SpecRecord.unpack(data)
            if rec.is_deleted != -1:
                self.specs.append(
                    SpecInfo(
                        file_offset=offset,
                        product_file_ptr=rec.product_file_ptr,
                        multiplicity=rec.multiplicity,
                        next_record_ptr=rec.next_record_ptr,
                        is_deleted=False,
                        owner_offset=-1,
                    )
                )
            offset += SpecRecord.SIZE
        for prod in self.products:
            if prod.spec_file_ptr <= 0:
                continue
            sptr = prod.spec_file_ptr
            visited = set()
            while sptr != -1 and sptr not in visited:
                visited.add(sptr)
                spec = next((s for s in self.specs if s.file_offset == sptr), None)
                if spec is None:
                    break
                spec.owner_offset = prod.file_offset
                sptr = spec.next_record_ptr

    # Поиск компонента
    def find_product_by_name(self, name: str) -> Optional[ProductInfo]:
        lname = name.lower()
        for p in self.products:
            if not p.is_deleted and p.name.lower() == lname:
                return p
        return None

    # Добавление компонента
    def add_product(self, name: str, ctype: ComponentType) -> None:
        if not self.is_open:
            raise RuntimeError("База данных не открыта")
        if any(p.name.lower() == name.lower() and not p.is_deleted for p in self.products):
            raise ValueError("Компонент с таким именем уже существует")
        if ctype == ComponentType.PRODUCT and any(
            p.type == ComponentType.PRODUCT and not p.is_deleted for p in self.products
        ):
            raise ValueError("Изделие может быть только одно")
        if ctype == ComponentType.DETAIL:
            spec_ptr = -1
        else:
            spec_ptr = 0
        record = ProductRecord(is_deleted=0, spec_file_ptr=spec_ptr, next_record_ptr=-1)
        assert self._product_header is not None
        assert self._product_file is not None
        new_offset = self._product_header.free_area_ptr
        if self._product_header.first_record_ptr == -1:
            self._product_header.first_record_ptr = new_offset
        else:
            last = None
            for prod in self.products:
                if not prod.is_deleted:
                    last = prod
            if last is not None:
                self._product_file.seek(last.file_offset)
                rec_data = self._product_file.read(ProductRecord.SIZE)
                rec = ProductRecord.unpack(rec_data)
                rec.next_record_ptr = new_offset
                self._product_file.seek(last.file_offset)
                self._product_file.write(rec.pack())
        self._product_file.seek(new_offset)
        self._product_file.write(record.pack())
        name_bytes = name.encode("ascii", errors="ignore")[: self._product_header.data_length]
        name_bytes = name_bytes.ljust(self._product_header.data_length, b" ")
        self._product_file.write(name_bytes)
        self._product_header.free_area_ptr = new_offset + ProductRecord.SIZE + self._product_header.data_length
        self._write_product_header()
        self.products.append(
            ProductInfo(
                file_offset=new_offset,
                name=name,
                type=ctype,
                spec_file_ptr=spec_ptr,
                is_deleted=False,
            )
        )

    # Добавление комплектующего
    def add_to_specification(self, component_name: str, part_name: str, multiplicity: int = 1) -> None:
        if not self.is_open:
            raise RuntimeError("База данных не открыта")
        component = self.find_product_by_name(component_name)
        if component is None:
            raise ValueError(f"Компонент '{component_name}' не найден")
        part = self.find_product_by_name(part_name)
        if part is None:
            raise ValueError(f"Комплектующее '{part_name}' не найдено")
        if component.type == ComponentType.DETAIL:
            raise ValueError("Нельзя добавить в спецификацию детали")
        for s in self.specs:
            if (
                not s.is_deleted
                and s.owner_offset == component.file_offset
                and s.product_file_ptr == part.file_offset
            ):
                raise ValueError("Компонент уже присутствует в спецификации")
        assert self._spec_header is not None
        assert self._spec_file is not None
        new_offset = self._spec_header.free_area_ptr
        spec_record = SpecRecord(
            is_deleted=0,
            product_file_ptr=part.file_offset,
            multiplicity=multiplicity,
            next_record_ptr=-1,
        )
        if component.spec_file_ptr <= 0:
            component.spec_file_ptr = new_offset
            self._update_product_spec_ptr(component.file_offset, new_offset)
        else:
            last_spec = None
            for s in self.specs:
                if s.owner_offset == component.file_offset and not s.is_deleted:
                    if last_spec is None or s.file_offset > last_spec.file_offset:
                        last_spec = s
            if last_spec is not None:
                self._update_spec_next_ptr(last_spec.file_offset, new_offset)
        self._spec_file.seek(new_offset)
        self._spec_file.write(spec_record.pack())
        if self._spec_header.first_record_ptr == -1:
            self._spec_header.first_record_ptr = new_offset
        self._spec_header.free_area_ptr = new_offset + SpecRecord.SIZE
        self._write_spec_header()
        self.specs.append(
            SpecInfo(
                file_offset=new_offset,
                product_file_ptr=part.file_offset,
                multiplicity=multiplicity,
                next_record_ptr=-1,
                is_deleted=False,
                owner_offset=component.file_offset,
            )
        )

    def _update_product_spec_ptr(self, prod_offset: int, new_ptr: int) -> None:
        if self._product_file is None:
            return
        self._product_file.seek(prod_offset)
        data = self._product_file.read(ProductRecord.SIZE)
        rec = ProductRecord.unpack(data)
        rec.spec_file_ptr = new_ptr
        self._product_file.seek(prod_offset)
        self._product_file.write(rec.pack())
        self._product_file.flush()
        for p in self.products:
            if p.file_offset == prod_offset:
                p.spec_file_ptr = new_ptr
                break

    def _update_spec_next_ptr(self, spec_offset: int, new_ptr: int) -> None:
        if self._spec_file is None:
            return
        self._spec_file.seek(spec_offset)
        data = self._spec_file.read(SpecRecord.SIZE)
        rec = SpecRecord.unpack(data)
        rec.next_record_ptr = new_ptr
        self._spec_file.seek(spec_offset)
        self._spec_file.write(rec.pack())
        self._spec_file.flush()
        for s in self.specs:
            if s.file_offset == spec_offset:
                s.next_record_ptr = new_ptr
                break

    # Логическое удаление
    def logical_delete_product(self, name: str) -> None:
        if not self.is_open:
            raise RuntimeError("База данных не открыта")
        prod = self.find_product_by_name(name)
        if prod is None:
            raise ValueError(f"Компонент '{name}' не найден")
        if self._has_references(prod.file_offset):
            raise ValueError(f"На компонент '{name}' существуют ссылки в спецификациях")
        prod.is_deleted = True
        self._product_file.seek(prod.file_offset)
        data = self._product_file.read(ProductRecord.SIZE)
        rec = ProductRecord.unpack(data)
        rec.is_deleted = -1
        self._product_file.seek(prod.file_offset)
        self._product_file.write(rec.pack())
        self._product_file.flush()

    def remove_from_specification(self, owner_name: str, part_name: str) -> None:
        if not self.is_open:
            raise RuntimeError("База данных не открыта")
        owner = self.find_product_by_name(owner_name)
        if owner is None:
            raise ValueError(f"Компонент '{owner_name}' не найден")
        part = self.find_product_by_name(part_name)
        if part is None:
            raise ValueError(f"Комплектующее '{part_name}' не найдено")
        spec = None
        for s in self.specs:
            if (
                not s.is_deleted
                and s.owner_offset == owner.file_offset
                and s.product_file_ptr == part.file_offset
            ):
                spec = s
                break
        if spec is None:
            raise ValueError("Связь не найдена в спецификации")
        spec.is_deleted = True
        self._spec_file.seek(spec.file_offset)
        data = self._spec_file.read(SpecRecord.SIZE)
        rec = SpecRecord.unpack(data)
        rec.is_deleted = -1
        self._spec_file.seek(spec.file_offset)
        self._spec_file.write(rec.pack())
        self._spec_file.flush()

    # Восстановление
    def restore_product(self, name: str) -> None:
        if not self.is_open:
            raise RuntimeError("База данных не открыта")
        if name == "*":
            for p in self.products:
                if p.is_deleted:
                    self._undelete_product(p)
            for s in self.specs:
                if s.is_deleted:
                    self._undelete_spec(s)
            return
        prod = self.find_product_by_name(name)
        if prod is None:
            raise ValueError(f"Компонент '{name}' не найден")
        if prod.is_deleted:
            self._undelete_product(prod)

    def _undelete_product(self, prod: ProductInfo) -> None:
        prod.is_deleted = False
        self._product_file.seek(prod.file_offset)
        data = self._product_file.read(ProductRecord.SIZE)
        rec = ProductRecord.unpack(data)
        rec.is_deleted = 0
        self._product_file.seek(prod.file_offset)
        self._product_file.write(rec.pack())
        self._product_file.flush()

    def _undelete_spec(self, spec: SpecInfo) -> None:
        spec.is_deleted = False
        self._spec_file.seek(spec.file_offset)
        data = self._spec_file.read(SpecRecord.SIZE)
        rec = SpecRecord.unpack(data)
        rec.is_deleted = 0
        self._spec_file.seek(spec.file_offset)
        self._spec_file.write(rec.pack())
        self._spec_file.flush()

    # Проверка наличия ссылок
    def _has_references(self, product_offset: int) -> bool:
        for s in self.specs:
            if not s.is_deleted and s.product_file_ptr == product_offset:
                return True
        return False

    # Физическое удаление
    def truncate(self) -> None:
        if not self.is_open:
            return
        active_products = [p for p in self.products if not p.is_deleted]
        active_specs = [s for s in self.specs if not s.is_deleted]
        if not active_products:
            self._product_file.seek(0)
            self._product_file.truncate()
            self._spec_file.seek(0)
            self._spec_file.truncate()
            data_len = self._product_header.data_length if self._product_header else 32
            self._product_header = ProductFileHeader.create(self._spec_path, data_len)
            self._spec_header = SpecFileHeader.create()
            self._product_file.write(self._product_header.pack())
            self._spec_file.write(self._spec_header.pack())
            self._product_file.flush()
            self._spec_file.flush()
            return
        product_first = None
        for p in active_products:
            if p.type == ComponentType.PRODUCT:
                product_first = p
                break
        others = [p for p in active_products if p.type != ComponentType.PRODUCT]
        others.sort(key=lambda x: x.name.lower())
        ordered_products = []
        if product_first:
            ordered_products.append(product_first)
        ordered_products.extend(others)
        self._product_file.seek(0)
        self._product_file.truncate()
        self._spec_file.seek(0)
        self._spec_file.truncate()
        data_len = self._product_header.data_length if self._product_header else 32
        self._product_header = ProductFileHeader.create(self._spec_path, data_len)
        self._spec_header = SpecFileHeader.create()
        self._product_file.write(self._product_header.pack())
        self._spec_file.write(self._spec_header.pack())
        self._product_file.flush()
        self._spec_file.flush()
        p_header_size = ProductFileHeader.SIZE
        p_record_size = ProductRecord.SIZE + data_len
        s_header_size = SpecFileHeader.SIZE
        s_record_size = SpecRecord.SIZE
        old_to_new_prod: Dict[int, int] = {}
        for i, prod in enumerate(ordered_products):
            old_to_new_prod[prod.file_offset] = p_header_size + i * p_record_size
        specs_by_owner: Dict[int, List[SpecInfo]] = {}
        for s in active_specs:
            specs_by_owner.setdefault(s.owner_offset, []).append(s)
        owner_to_first_spec: Dict[int, int] = {}
        current_spec_offset = s_header_size
        for prod in ordered_products:
            if prod.type == ComponentType.DETAIL:
                continue
            spec_list = specs_by_owner.get(prod.file_offset)
            if spec_list:
                owner_to_first_spec[prod.file_offset] = current_spec_offset
                current_spec_offset += len(spec_list) * s_record_size
        for i, prod in enumerate(ordered_products):
            new_off = old_to_new_prod[prod.file_offset]
            next_ptr = (
                new_off + p_record_size if i < len(ordered_products) - 1 else -1
            )
            if prod.type != ComponentType.DETAIL and prod.file_offset in owner_to_first_spec:
                spec_ptr = owner_to_first_spec[prod.file_offset]
            else:
                spec_ptr = -1 if prod.type == ComponentType.DETAIL else 0
            record = ProductRecord(is_deleted=0, spec_file_ptr=spec_ptr, next_record_ptr=next_ptr)
            self._product_file.seek(new_off)
            self._product_file.write(record.pack())
            name_bytes = prod.name.encode("ascii", errors="ignore")[:data_len]
            name_bytes = name_bytes.ljust(data_len, b" ")
            self._product_file.write(name_bytes)
        for prod in ordered_products:
            if prod.type == ComponentType.DETAIL:
                continue
            spec_list = specs_by_owner.get(prod.file_offset)
            if not spec_list:
                continue
            for idx, s in enumerate(spec_list):
                new_spec_off = owner_to_first_spec[prod.file_offset] + idx * s_record_size
                next_ptr = (
                    new_spec_off + s_record_size if idx < len(spec_list) - 1 else -1
                )
                new_comp_ptr = old_to_new_prod[s.product_file_ptr]
                spec_record = SpecRecord(
                    is_deleted=0,
                    product_file_ptr=new_comp_ptr,
                    multiplicity=s.multiplicity,
                    next_record_ptr=next_ptr,
                )
                self._spec_file.seek(new_spec_off)
                self._spec_file.write(spec_record.pack())
        self._product_header.first_record_ptr = (
            p_header_size if ordered_products else -1
        )
        self._product_header.free_area_ptr = p_header_size + len(ordered_products) * p_record_size
        self._spec_header.first_record_ptr = (
            s_header_size if active_specs else -1
        )
        self._spec_header.free_area_ptr = s_header_size + len(active_specs) * s_record_size
        self._product_file.seek(0)
        self._product_file.write(self._product_header.pack())
        self._spec_file.seek(0)
        self._spec_file.write(self._spec_header.pack())
        self._product_file.flush()
        self._spec_file.flush()
        self.products = []
        self.specs = []
        self._load_products()
        self._load_specs()

    # Вывод информации
    def print_all_products(self) -> str:
        lines = []
        for p in sorted((x for x in self.products if not x.is_deleted), key=lambda x: x.name.lower()):
            lines.append(f"{p.name} ({p.type.value})")
        return "\n".join(lines)

    def print_specification(self, name: str) -> str:
        prod = self.find_product_by_name(name)
        if prod is None:
            raise ValueError(f"Компонент '{name}' не найден")
        if prod.type == ComponentType.DETAIL:
            raise ValueError("Нельзя вывести спецификацию детали")
        lines = [f"{prod.name} ({prod.type.value})"]
        self._print_spec_recursive(prod, 0, lines)
        return "\n".join(lines)

    def _print_spec_recursive(self, prod: ProductInfo, indent: int, lines: List[str]) -> None:
        if indent > 100:
            lines.append("|" * indent + " ... (глубокая вложенность)")
            return
        specs_for_owner = [s for s in self.specs if not s.is_deleted and s.owner_offset == prod.file_offset]
        for spec in specs_for_owner:
            comp = next((p for p in self.products if p.file_offset == spec.product_file_ptr), None)
            if comp is None:
                continue
            prefix = "|" * indent + " " if indent > 0 else "|" * indent + " "
            mult_str = f" x{spec.multiplicity}" if spec.multiplicity > 1 else ""
            lines.append(f"{prefix}{comp.name} ({comp.type.value}){mult_str}")
            if comp.spec_file_ptr > 0:
                self._print_spec_recursive(comp, indent + 1, lines)