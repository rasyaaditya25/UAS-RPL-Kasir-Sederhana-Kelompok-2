"""Model transaksi penjualan dan query laporan."""
from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta
from typing import Iterable, Optional

from Config.Database import Database
from Config.Settings import METODE_BAYAR
from Model.Errors import ValidasiError
from Model.Keranjang import hitung_ringkasan

FORMAT_WAKTU = "%Y-%m-%d %H:%M:%S"


def hari_ini() -> str:
    return date.today().isoformat()


class TransaksiModel:
    def __init__(self, db: Database) -> None:
        self.db = db

    # ---- tulis ---------------------------------------------------------
    def simpan(self, items: Iterable[tuple[int, int]], metode: str,
               diskon_persen: int, bayar: int, kasir: str,
               waktu: Optional[datetime] = None) -> int:
        """Simpan transaksi secara atomik.

        ``items`` berisi pasangan (produk_id, qty). Harga dan stok dibaca ulang
        dari database; bila gagal di tengah jalan seluruh perubahan dibatalkan.
        """
        items = list(items)
        if not items:
            raise ValidasiError("Keranjang masih kosong.")
        if metode not in METODE_BAYAR:
            raise ValidasiError("Metode pembayaran tidak valid.")
        waktu = waktu or datetime.now()
        conn = self.db.conn

        with conn:   # commit bila sukses, rollback bila ada exception
            baris = []
            for produk_id, qty in items:
                if qty < 1:
                    raise ValidasiError("Jumlah barang harus minimal 1.")
                p = conn.execute("SELECT * FROM produk WHERE id = ?",
                                 (produk_id,)).fetchone()
                if p is None:
                    raise ValidasiError(
                        "Ada produk di keranjang yang sudah dihapus.")
                if p["stok"] < qty:
                    raise ValidasiError(
                        f"Stok {p['nama']} tidak cukup (tersisa {p['stok']}).")
                baris.append((p, qty))

            subtotal = sum(p["harga"] * qty for p, qty in baris)
            ringkas = hitung_ringkasan(subtotal, diskon_persen)
            if metode != "Tunai":
                bayar = ringkas.total
            if bayar < ringkas.total:
                kurang = ringkas.total - bayar
                raise ValidasiError(
                    f"Uang bayar kurang Rp {kurang:,}.".replace(",", "."))

            no_faktur = self._nomor_faktur(waktu)
            cur = conn.execute(
                "INSERT INTO transaksi (no_faktur, waktu, kasir, metode, "
                "subtotal, diskon, pajak, total, bayar, kembali) "
                "VALUES (?,?,?,?,?,?,?,?,?,?)",
                (no_faktur, waktu.strftime(FORMAT_WAKTU), kasir, metode,
                 ringkas.subtotal, ringkas.diskon, ringkas.pajak,
                 ringkas.total, bayar, bayar - ringkas.total))
            transaksi_id = int(cur.lastrowid)

            for p, qty in baris:
                conn.execute(
                    "INSERT INTO detail_transaksi (transaksi_id, produk_id, "
                    "kode, nama, harga, qty, subtotal) VALUES (?,?,?,?,?,?,?)",
                    (transaksi_id, p["id"], p["kode"], p["nama"], p["harga"],
                     qty, p["harga"] * qty))
                upd = conn.execute(
                    "UPDATE produk SET stok = stok - ? "
                    "WHERE id = ? AND stok >= ?", (qty, p["id"], qty))
                if upd.rowcount != 1:
                    raise ValidasiError(f"Stok {p['nama']} tidak cukup.")
        return transaksi_id

    def _nomor_faktur(self, waktu: datetime) -> str:
        awalan = f"INV-{waktu.strftime('%Y%m%d')}-"
        row = self.db.conn.execute(
            "SELECT MAX(CAST(SUBSTR(no_faktur, ?) AS INTEGER)) "
            "FROM transaksi WHERE no_faktur LIKE ?",
            (len(awalan) + 1, awalan + "%")).fetchone()
        urut = (row[0] or 0) + 1
        return f"{awalan}{urut:04d}"

    # ---- baca ----------------------------------------------------------
    def ambil(self, transaksi_id: int) -> Optional[sqlite3.Row]:
        return self.db.conn.execute(
            "SELECT * FROM transaksi WHERE id = ?", (transaksi_id,)).fetchone()

    def detail_items(self, transaksi_id: int) -> list[sqlite3.Row]:
        return self.db.conn.execute(
            "SELECT * FROM detail_transaksi WHERE transaksi_id = ? ORDER BY id",
            (transaksi_id,)).fetchall()

    def daftar(self, dari: Optional[str] = None,
               sampai: Optional[str] = None) -> list[sqlite3.Row]:
        sql = "SELECT * FROM transaksi WHERE 1=1"
        params: list = []
        if dari:
            sql += " AND date(waktu) >= date(?)"
            params.append(dari)
        if sampai:
            sql += " AND date(waktu) <= date(?)"
            params.append(sampai)
        sql += " ORDER BY waktu DESC, id DESC"
        return self.db.conn.execute(sql, params).fetchall()

    def ringkasan_hari(self, tanggal: Optional[str] = None) -> dict:
        tanggal = tanggal or hari_ini()
        row = self.db.conn.execute(
            "SELECT COUNT(*) AS jumlah, COALESCE(SUM(total), 0) AS pendapatan "
            "FROM transaksi WHERE date(waktu) = date(?)", (tanggal,)).fetchone()
        item = self.db.conn.execute(
            "SELECT COALESCE(SUM(d.qty), 0) FROM detail_transaksi d "
            "JOIN transaksi t ON t.id = d.transaksi_id "
            "WHERE date(t.waktu) = date(?)", (tanggal,)).fetchone()[0]
        return {"jumlah": row["jumlah"], "pendapatan": row["pendapatan"],
                "item_terjual": item}

    def terlaris(self, limit: int = 5) -> list[sqlite3.Row]:
        return self.db.conn.execute(
            "SELECT kode, nama, SUM(qty) AS qty, SUM(subtotal) AS omzet "
            "FROM detail_transaksi GROUP BY kode, nama "
            "ORDER BY qty DESC, omzet DESC LIMIT ?", (limit,)).fetchall()

    def pendapatan_harian(self, hari: int = 7,
                          sampai: Optional[date] = None) -> list[tuple[str, int]]:
        sampai = sampai or date.today()
        awal = sampai - timedelta(days=hari - 1)
        rows = self.db.conn.execute(
            "SELECT date(waktu) AS tgl, SUM(total) AS total FROM transaksi "
            "WHERE date(waktu) BETWEEN ? AND ? GROUP BY date(waktu)",
            (awal.isoformat(), sampai.isoformat())).fetchall()
        peta = {r["tgl"]: r["total"] for r in rows}
        hasil = []
        for i in range(hari):
            d = (awal + timedelta(days=i)).isoformat()
            hasil.append((d, peta.get(d, 0)))
        return hasil
