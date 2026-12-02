"""Controller transaksi kasir (keranjang, pembayaran)."""
from __future__ import annotations

from Config.Database import Database
from Config.Settings import NAMA_KASIR_DEFAULT, parse_angka
from Model.Errors import ValidasiError
from Model.Keranjang import Keranjang, Ringkasan, hitung_ringkasan
from Model.Produk import Produk, ProdukModel
from Model.Transaksi import TransaksiModel


class KasirController:
    def __init__(self, db: Database, kasir: str = NAMA_KASIR_DEFAULT) -> None:
        self.produk = ProdukModel(db)
        self.transaksi = TransaksiModel(db)
        self.keranjang = Keranjang()
        self.kasir = kasir

    # ---- produk --------------------------------------------------------
    def cari_produk(self, keyword: str = "", kategori: str = "") -> list[Produk]:
        return self.produk.semua(keyword, kategori)

    def kategori(self) -> list[str]:
        return self.produk.daftar_kategori()

    # ---- keranjang -----------------------------------------------------
    def tambah_produk(self, produk_id: int, qty: int = 1) -> None:
        produk = self.produk.by_id(produk_id)
        if produk is None:
            raise ValidasiError("Produk tidak ditemukan.")
        self.keranjang.tambah(produk, qty)

    def tambah_by_kode(self, kode: str) -> Produk:
        kode = (kode or "").strip()
        if not kode:
            raise ValidasiError("Masukkan kode produk.")
        produk = self.produk.by_kode(kode)
        if produk is None:
            raise ValidasiError(f"Kode '{kode.upper()}' tidak ditemukan.")
        self.keranjang.tambah(produk)
        return produk

    def ubah_qty(self, produk_id: int, qty: int) -> None:
        self.keranjang.ubah_qty(produk_id, qty)

    def hapus_item(self, produk_id: int) -> None:
        self.keranjang.hapus(produk_id)

    def kosongkan(self) -> None:
        self.keranjang.kosongkan()

    def sinkronkan(self) -> None:
        """Selaraskan keranjang dengan data produk terbaru (harga/stok/hapus)."""
        for item in self.keranjang.daftar():
            produk = self.produk.by_id(item.produk_id)
            if produk is None or produk.stok <= 0:
                self.keranjang.hapus(item.produk_id)
                continue
            item.harga = produk.harga
            item.nama = produk.nama
            item.stok = produk.stok
            item.qty = min(item.qty, produk.stok)

    # ---- hitung & bayar ------------------------------------------------
    @staticmethod
    def parse_diskon(teks: str) -> int:
        teks = (teks or "").strip()
        if not teks:
            return 0
        try:
            nilai = parse_angka(teks, "Diskon")
        except ValidasiError:
            raise ValidasiError("Diskon harus berupa angka 0-100.") from None
        if nilai > 100:
            raise ValidasiError("Diskon harus antara 0 sampai 100 persen.")
        return nilai

    def ringkasan(self, diskon_persen: int = 0) -> Ringkasan:
        return hitung_ringkasan(self.keranjang.subtotal, diskon_persen)

    def checkout(self, metode: str, diskon_persen: int,
                 bayar_teks: str) -> int:
        """Proses pembayaran; kembalikan id transaksi dan kosongkan keranjang."""
        if self.keranjang.kosong:
            raise ValidasiError("Keranjang masih kosong.")
        total = self.ringkasan(diskon_persen).total
        if metode == "Tunai":
            bayar = parse_angka(bayar_teks, "Uang bayar")
        else:
            bayar = total
        items = [(i.produk_id, i.qty) for i in self.keranjang.daftar()]
        transaksi_id = self.transaksi.simpan(
            items, metode, diskon_persen, bayar, self.kasir)
        self.keranjang.kosongkan()
        return transaksi_id
