"""Koneksi SQLite, pembuatan skema, dan data contoh."""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = str(ROOT_DIR / "kasir.db")

SKEMA = """
CREATE TABLE IF NOT EXISTS produk (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    kode      TEXT    NOT NULL UNIQUE,
    nama      TEXT    NOT NULL,
    kategori  TEXT    NOT NULL DEFAULT 'Umum',
    harga     INTEGER NOT NULL CHECK (harga > 0),
    stok      INTEGER NOT NULL CHECK (stok >= 0)
);

CREATE TABLE IF NOT EXISTS transaksi (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    no_faktur  TEXT    NOT NULL UNIQUE,
    waktu      TEXT    NOT NULL,
    kasir      TEXT    NOT NULL,
    metode     TEXT    NOT NULL,
    subtotal   INTEGER NOT NULL,
    diskon     INTEGER NOT NULL DEFAULT 0,
    pajak      INTEGER NOT NULL DEFAULT 0,
    total      INTEGER NOT NULL,
    bayar      INTEGER NOT NULL,
    kembali    INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS detail_transaksi (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    transaksi_id INTEGER NOT NULL REFERENCES transaksi(id) ON DELETE CASCADE,
    produk_id    INTEGER REFERENCES produk(id) ON DELETE SET NULL,
    kode         TEXT    NOT NULL,
    nama         TEXT    NOT NULL,
    harga        INTEGER NOT NULL,
    qty          INTEGER NOT NULL CHECK (qty > 0),
    subtotal     INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_transaksi_waktu ON transaksi(waktu);
CREATE INDEX IF NOT EXISTS idx_detail_transaksi ON detail_transaksi(transaksi_id);
"""

PRODUK_CONTOH = [
    ("MKN-001", "Nasi Goreng Spesial", "Makanan", 25000, 40),
    ("MKN-002", "Mie Goreng", "Makanan", 18000, 35),
    ("MKN-003", "Ayam Geprek", "Makanan", 22000, 30),
    ("MKN-004", "Roti Bakar Coklat", "Makanan", 15000, 25),
    ("MNM-001", "Es Teh Manis", "Minuman", 5000, 80),
    ("MNM-002", "Kopi Susu", "Minuman", 15000, 60),
    ("MNM-003", "Jus Jeruk", "Minuman", 12000, 45),
    ("MNM-004", "Air Mineral 600ml", "Minuman", 4000, 120),
    ("SNK-001", "Keripik Singkong", "Snack", 10000, 50),
    ("SNK-002", "Biskuit Coklat", "Snack", 8000, 4),
    ("SNK-003", "Permen Mint", "Snack", 2000, 200),
    ("KBT-001", "Tissue Saku", "Kebutuhan", 6000, 70),
    ("KBT-002", "Sabun Cuci Tangan", "Kebutuhan", 14000, 3),
    ("KBT-003", "Baterai AA", "Kebutuhan", 12000, 28),
]


class Database:
    """Pembungkus koneksi SQLite.

    Gunakan ``Database(":memory:")`` untuk pengujian otomatis.
    """

    def __init__(self, path: str = DB_PATH, seed: bool = False) -> None:
        baru = path != ":memory:" and not os.path.exists(path)
        self.path = path
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.buat_tabel()
        if seed and baru:
            self.isi_data_contoh()

    def buat_tabel(self) -> None:
        self.conn.executescript(SKEMA)
        self.conn.commit()

    def isi_data_contoh(self) -> None:
        with self.conn:
            self.conn.executemany(
                "INSERT INTO produk (kode, nama, kategori, harga, stok) "
                "VALUES (?, ?, ?, ?, ?)",
                PRODUK_CONTOH,
            )

    def close(self) -> None:
        self.conn.close()
