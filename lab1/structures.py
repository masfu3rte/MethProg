from __future__ import annotations
import enum
import struct
from dataclasses import dataclass, field


class ComponentType(enum.Enum):
    PRODUCT = "Product"
    NODE = "Node"
    DETAIL = "Detail"


@dataclass
class ProductFileHeader:
    signature: bytes = field(default=b"PS")
    data_length: int = 32
    first_record_ptr: int = -1
    free_area_ptr: int = 0
    spec_file_name: bytes = b""
    STRUCT_FORMAT = "<2s h i i 16s"
    SIZE = struct.calcsize(STRUCT_FORMAT)

    @classmethod
    def create(cls, spec_file_name: str, data_length: int) -> "ProductFileHeader":
        name_bytes = spec_file_name.encode("ascii", errors="ignore")
        name_bytes = name_bytes[:16].ljust(16, b" ")
        header = cls(
            signature=b"PS",
            data_length=data_length,
            first_record_ptr=-1,
            free_area_ptr=cls.SIZE,
            spec_file_name=name_bytes,
        )
        return header

    def pack(self) -> bytes:
        return struct.pack(
            self.STRUCT_FORMAT,
            self.signature,
            self.data_length,
            self.first_record_ptr,
            self.free_area_ptr,
            self.spec_file_name,
        )

    @classmethod
    def unpack(cls, data: bytes) -> "ProductFileHeader":
        sig, dlen, first_ptr, free_ptr, spec_name = struct.unpack(
            cls.STRUCT_FORMAT, data
        )
        return cls(
            signature=sig,
            data_length=dlen,
            first_record_ptr=first_ptr,
            free_area_ptr=free_ptr,
            spec_file_name=spec_name,
        )


@dataclass
class ProductRecord:
    is_deleted: int
    spec_file_ptr: int
    next_record_ptr: int
    STRUCT_FORMAT = "<b i i"
    SIZE = struct.calcsize(STRUCT_FORMAT)

    def pack(self) -> bytes:
        return struct.pack(
            self.STRUCT_FORMAT,
            self.is_deleted,
            self.spec_file_ptr,
            self.next_record_ptr,
        )

    @classmethod
    def unpack(cls, data: bytes) -> "ProductRecord":
        is_del, spec_ptr, next_ptr = struct.unpack(cls.STRUCT_FORMAT, data)
        return cls(is_deleted=is_del, spec_file_ptr=spec_ptr, next_record_ptr=next_ptr)


@dataclass
class SpecFileHeader:
    first_record_ptr: int = -1
    free_area_ptr: int = 0
    STRUCT_FORMAT = "<i i"
    SIZE = struct.calcsize(STRUCT_FORMAT)

    @classmethod
    def create(cls) -> "SpecFileHeader":
        return cls(first_record_ptr=-1, free_area_ptr=cls.SIZE)

    def pack(self) -> bytes:
        return struct.pack(self.STRUCT_FORMAT, self.first_record_ptr, self.free_area_ptr)

    @classmethod
    def unpack(cls, data: bytes) -> "SpecFileHeader":
        first_ptr, free_ptr = struct.unpack(cls.STRUCT_FORMAT, data)
        return cls(first_ptr, free_ptr)


@dataclass
class SpecRecord:
    is_deleted: int
    product_file_ptr: int
    multiplicity: int
    next_record_ptr: int
    STRUCT_FORMAT = "<b i h i"
    SIZE = struct.calcsize(STRUCT_FORMAT)

    def pack(self) -> bytes:
        return struct.pack(
            self.STRUCT_FORMAT,
            self.is_deleted,
            self.product_file_ptr,
            self.multiplicity,
            self.next_record_ptr,
        )

    @classmethod
    def unpack(cls, data: bytes) -> "SpecRecord":
        is_del, prod_ptr, mult, next_ptr = struct.unpack(cls.STRUCT_FORMAT, data)
        return cls(is_deleted=is_del, product_file_ptr=prod_ptr, multiplicity=mult, next_record_ptr=next_ptr)


@dataclass
class ProductInfo:
    file_offset: int
    name: str
    type: ComponentType
    spec_file_ptr: int
    is_deleted: bool


@dataclass
class SpecInfo:
    file_offset: int
    product_file_ptr: int
    multiplicity: int
    next_record_ptr: int
    is_deleted: bool
    owner_offset: int