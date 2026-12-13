"""Generic PE helpers: sections, address translation, .pdata function bounds.

No game-specific knowledge here. Works for any PE/PE+ image (e.g. a Unity IL2CPP
target.dll) by path only.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass


@dataclass(frozen=True)
class Section:
    name: str
    va: int          # RVA of section start
    raw_size: int
    raw_ptr: int
    virtual_size: int


class PEImage:
    def __init__(self, path: str):
        with open(path, "rb") as f:
            self.data = f.read()
        self.path = path
        self.image_base = self._read_image_base()
        self.sections = self._read_sections()

    # --- headers -----------------------------------------------------------
    def _pe_offset(self) -> int:
        return struct.unpack_from("<I", self.data, 0x3C)[0]

    def _read_image_base(self) -> int:
        pe = self._pe_offset()
        magic = struct.unpack_from("<H", self.data, pe + 24)[0]
        if magic == 0x20B:      # PE32+
            return struct.unpack_from("<Q", self.data, pe + 24 + 24)[0]
        return struct.unpack_from("<I", self.data, pe + 24 + 28)[0]

    def _read_sections(self) -> list[Section]:
        pe = self._pe_offset()
        nsec = struct.unpack_from("<H", self.data, pe + 6)[0]
        opt_size = struct.unpack_from("<H", self.data, pe + 20)[0]
        table = pe + 24 + opt_size
        out = []
        for i in range(nsec):
            o = table + 40 * i
            name = self.data[o:o + 8].rstrip(b"\x00").decode("latin1")
            vsize, va, raw_size, raw_ptr = struct.unpack_from("<IIII", self.data, o + 8)
            out.append(Section(name, va, raw_size, raw_ptr, vsize))
        return out

    # --- address translation ----------------------------------------------
    def va_to_offset(self, va: int) -> int | None:
        rva = va - self.image_base
        for s in self.sections:
            span = max(s.raw_size, s.virtual_size)
            if s.va <= rva < s.va + span:
                return s.raw_ptr + (rva - s.va)
        return None

    def offset_to_va(self, off: int) -> int | None:
        for s in self.sections:
            if s.raw_ptr <= off < s.raw_ptr + s.raw_size:
                return self.image_base + s.va + (off - s.raw_ptr)
        return None

    def section_bytes(self, name: str) -> bytes:
        for s in self.sections:
            if s.name == name:
                return self.data[s.raw_ptr:s.raw_ptr + s.raw_size]
        raise KeyError(name)

    def section_va(self, name: str) -> int:
        for s in self.sections:
            if s.name == name:
                return s.va
        raise KeyError(name)

    # --- .pdata -----------------------------------------------------------
    def pdata_functions(self) -> list[tuple[int, int]]:
        """Return (begin_va, end_va) pairs from the exception directory."""
        for s in self.sections:
            if s.name == ".pdata":
                out = []
                count = s.raw_size // 12
                for i in range(count):
                    o = s.raw_ptr + i * 12
                    begin, end, _unwind = struct.unpack_from("<III", self.data, o)
                    if begin == 0 or end <= begin:
                        continue
                    out.append((self.image_base + begin, self.image_base + end))
                return out
        return []

    def function_at(self, va: int) -> tuple[int, int] | None:
        for begin, end in self.pdata_functions():
            if begin <= va < end:
                return begin, end
        return None

