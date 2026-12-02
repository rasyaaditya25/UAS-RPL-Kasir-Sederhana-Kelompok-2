"""Controller manajemen produk: validasi input sebelum menyentuh model."""
from __future__ import annotations

import re
from typing import Optional

from Config.Database import Database
from Config.Settings import parse_angka
from Model.Errors import ValidasiError
from Model.Produk import Produk, ProdukModel

POLA_KODE = re.compile(r"^[A-Z0-9][A-Z0-9_\-]{0,19}$")
HARGA_MAKS = 100_000_000
STOK_MAKS = 1_000_000


class ProdukController:
    def __init__(self, db: Database) -> None:
        self.model = ProdukModel(db)

    def daftar(self, keyword: str = "", kategori: str = "") -> list[Produk]:
        return self.model.semua(keyword, kategori)

    def kategori(self) -> list[str]:
        return self.model.daftar_kategori()

    def validasi(self, kode: str, nama: str, kategori: str, harga: str,
                 stok: str, produk_id: Optional[int] = None) -> tuple:
        """Kembalikan (kode, nama, kategori, harga, stok) yang sudah bersih.

        Melempar ``ValidasiError`` untuk data kosong, format salah, atau ganda.
        """
        kode = (kode or "").strip().upper()
        nama = re.sub(r"\s+", " ", (nama or "").strip())
        kategori = re.sub(r"\s+", " ", (kategori or "").strip()) or "Umum"

        if not kode:
            raise ValidasiError("Kode produk wajib diisi.")
        if not POLA_KODE.match(kode):
            raise ValidasiError(
                "Kode hanya boleh huruf, angka, '-' atau '_' (maks. 20 karakter).")
        if not nama:
            raise ValidasiError("Nama produk wajib diisi.")
        if len(nama) > 60:
            raise ValidasiError("Nama produk maksimal 60 karakter.")
        if len(kategori) > 30:
            raise ValidasiError("Kategori maksimal 30 karakter.")

        nilai_harga = parse_angka(harga, "Harga")
        if nilai_harga < 1:
            raise ValidasiError("Harga harus lebih dari 0.")
        if nilai_harga > HARGA_MAKS:
            raise ValidasiError("Harga terlalu besar.")
        nilai_stok = parse_angka(stok, "Stok")
        if nilai_stok > STOK_MAKS:
            raise ValidasiError("Stok terlalu besar.")

        if self.model.kode_ada(kode, produk_id):
            raise ValidasiError(f"Kode '{kode}' sudah dipakai produk lain.")
        if self.model.nama_ada(nama, produk_id):
            raise ValidasiError(f"Produk bernama '{nama}' sudah ada.")
        return kode, nama, kategori, nilai_harga, nilai_stok

    def simpan(self, kode: str, nama: str, kategori: str, harga: str,
               stok: str, produk_id: Optional[int] = None) -> int:
        data = self.validasi(kode, nama, kategori, harga, stok, produk_id)
        if produk_id is None:
            return self.model.tambah(*data)
        self.model.ubah(produk_id, *data)
        return produk_id

    def hapus(self, produk_id: Optional[int]) -> None:
        if produk_id is None:
            raise ValidasiError("Pilih produk yang akan dihapus terlebih dahulu.")
        self.model.hapus(produk_id)
