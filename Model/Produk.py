"""Model data produk (akses database tabel ``produk``)."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Optional

from Config.Database import Database
from Model.Errors import ValidasiError


@dataclass(frozen=True)
class Produk:
    id: int
    kode: str
    nama: str
    kategori: str
    harga: int
    stok: int

    @classmethod
    def dari_row(cls, row: sqlite3.Row) -> "Produk":
        return cls(row["id"], row["kode"], row["nama"], row["kategori"],
                   row["harga"], row["stok"])


class ProdukModel:
    def __init__(self, db: Database) -> None:
        self.db = db

    # ---- baca ----------------------------------------------------------
    def semua(self, keyword: str = "", kategori: str = "") -> list[Produk]:
        sql = "SELECT * FROM produk WHERE 1=1"
        params: list = []
        keyword = (keyword or "").strip()
        if keyword:
            sql += " AND (kode LIKE ? ESCAPE '\\' OR nama LIKE ? ESCAPE '\\')"
            like = "%" + keyword.replace("\\", "\\\\").replace("%", "\\%") \
                .replace("_", "\\_") + "%"
            params += [like, like]
        if kategori and kategori != "Semua":
            sql += " AND kategori = ?"
            params.append(kategori)
        sql += " ORDER BY kategori, nama"
        rows = self.db.conn.execute(sql, params).fetchall()
        return [Produk.dari_row(r) for r in rows]

    def by_id(self, produk_id: int) -> Optional[Produk]:
        row = self.db.conn.execute(
            "SELECT * FROM produk WHERE id = ?", (produk_id,)).fetchone()
        return Produk.dari_row(row) if row else None

    def by_kode(self, kode: str) -> Optional[Produk]:
        row = self.db.conn.execute(
            "SELECT * FROM produk WHERE UPPER(kode) = UPPER(?)",
            (kode.strip(),)).fetchone()
        return Produk.dari_row(row) if row else None

    def kode_ada(self, kode: str, kecuali_id: Optional[int] = None) -> bool:
        row = self.db.conn.execute(
            "SELECT id FROM produk WHERE UPPER(kode) = UPPER(?) AND id IS NOT ?",
            (kode, kecuali_id)).fetchone()
        return row is not None

    def nama_ada(self, nama: str, kecuali_id: Optional[int] = None) -> bool:
        row = self.db.conn.execute(
            "SELECT id FROM produk WHERE LOWER(nama) = LOWER(?) AND id IS NOT ?",
            (nama, kecuali_id)).fetchone()
        return row is not None

    def daftar_kategori(self) -> list[str]:
        rows = self.db.conn.execute(
            "SELECT DISTINCT kategori FROM produk ORDER BY kategori").fetchall()
        return [r["kategori"] for r in rows]

    def stok_menipis(self, batas: int) -> list[Produk]:
        rows = self.db.conn.execute(
            "SELECT * FROM produk WHERE stok <= ? ORDER BY stok, nama",
            (batas,)).fetchall()
        return [Produk.dari_row(r) for r in rows]

    def jumlah(self) -> int:
        return self.db.conn.execute(
            "SELECT COUNT(*) FROM produk").fetchone()[0]

    # ---- tulis ---------------------------------------------------------
    def tambah(self, kode: str, nama: str, kategori: str,
               harga: int, stok: int) -> int:
        try:
            with self.db.conn:
                cur = self.db.conn.execute(
                    "INSERT INTO produk (kode, nama, kategori, harga, stok) "
                    "VALUES (?, ?, ?, ?, ?)", (kode, nama, kategori, harga, stok))
        except sqlite3.IntegrityError as exc:
            raise ValidasiError(f"Data tidak dapat disimpan: {exc}") from exc
        return int(cur.lastrowid)

    def ubah(self, produk_id: int, kode: str, nama: str, kategori: str,
             harga: int, stok: int) -> None:
        try:
            with self.db.conn:
                cur = self.db.conn.execute(
                    "UPDATE produk SET kode=?, nama=?, kategori=?, harga=?, "
                    "stok=? WHERE id=?",
                    (kode, nama, kategori, harga, stok, produk_id))
        except sqlite3.IntegrityError as exc:
            raise ValidasiError(f"Data tidak dapat disimpan: {exc}") from exc
        if cur.rowcount == 0:
            raise ValidasiError("Produk tidak ditemukan (mungkin sudah dihapus).")

    def hapus(self, produk_id: int) -> None:
        with self.db.conn:
            cur = self.db.conn.execute(
                "DELETE FROM produk WHERE id = ?", (produk_id,))
        if cur.rowcount == 0:
            raise ValidasiError("Produk tidak ditemukan (mungkin sudah dihapus).")
