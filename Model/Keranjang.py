"""Keranjang belanja dan perhitungan total (logika murni, tanpa GUI)."""
from __future__ import annotations

from dataclasses import dataclass, field

from Config.Settings import PPN_PERSEN
from Model.Errors import ValidasiError
from Model.Produk import Produk


@dataclass(frozen=True)
class Ringkasan:
    subtotal: int
    diskon: int
    pajak: int
    total: int


def hitung_ringkasan(subtotal: int, diskon_persen: int = 0,
                     ppn_persen: int = PPN_PERSEN) -> Ringkasan:
    """Hitung diskon, PPN, dan total dengan aritmetika bilangan bulat."""
    if not 0 <= diskon_persen <= 100:
        raise ValidasiError("Diskon harus antara 0 sampai 100 persen.")
    diskon = subtotal * diskon_persen // 100
    dpp = subtotal - diskon
    pajak = (dpp * ppn_persen + 50) // 100   # pembulatan ke rupiah terdekat
    return Ringkasan(subtotal, diskon, pajak, dpp + pajak)


@dataclass
class ItemKeranjang:
    produk_id: int
    kode: str
    nama: str
    harga: int
    stok: int
    qty: int = 1

    @property
    def subtotal(self) -> int:
        return self.harga * self.qty


@dataclass
class Keranjang:
    items: dict[int, ItemKeranjang] = field(default_factory=dict)

    def tambah(self, produk: Produk, qty: int = 1) -> None:
        if qty < 1:
            raise ValidasiError("Jumlah harus minimal 1.")
        ada = self.items.get(produk.id)
        baru = (ada.qty if ada else 0) + qty
        if produk.stok <= 0:
            raise ValidasiError(f"Stok {produk.nama} habis.")
        if baru > produk.stok:
            raise ValidasiError(
                f"Stok {produk.nama} tidak cukup (tersisa {produk.stok}).")
        if ada:
            ada.qty = baru
            ada.stok = produk.stok
            ada.harga = produk.harga
        else:
            self.items[produk.id] = ItemKeranjang(
                produk.id, produk.kode, produk.nama, produk.harga,
                produk.stok, qty)

    def ubah_qty(self, produk_id: int, qty: int) -> None:
        item = self.items.get(produk_id)
        if item is None:
            return
        if qty <= 0:
            self.hapus(produk_id)
            return
        if qty > item.stok:
            raise ValidasiError(
                f"Stok {item.nama} tidak cukup (tersisa {item.stok}).")
        item.qty = qty

    def hapus(self, produk_id: int) -> None:
        self.items.pop(produk_id, None)

    def kosongkan(self) -> None:
        self.items.clear()

    def daftar(self) -> list[ItemKeranjang]:
        return list(self.items.values())

    @property
    def kosong(self) -> bool:
        return not self.items

    @property
    def jumlah_qty(self) -> int:
        return sum(i.qty for i in self.items.values())

    @property
    def subtotal(self) -> int:
        return sum(i.subtotal for i in self.items.values())
