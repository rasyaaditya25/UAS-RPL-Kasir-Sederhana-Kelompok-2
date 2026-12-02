"""Pengujian skema dan data contoh."""
import sqlite3

import pytest

from Config.Database import Database


def test_tabel_terbentuk(db):
    nama = {r[0] for r in db.conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"produk", "transaksi", "detail_transaksi"} <= nama


def test_constraint_database_menolak_data_buruk(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.conn.execute("INSERT INTO produk (kode,nama,kategori,harga,stok) "
                        "VALUES ('X','x','u',-1,1)")
    with pytest.raises(sqlite3.IntegrityError):
        db.conn.execute("INSERT INTO produk (kode,nama,kategori,harga,stok) "
                        "VALUES ('X','x','u',10,-1)")


def test_seed_hanya_untuk_database_baru(tmp_path):
    path = str(tmp_path / "k.db")
    d1 = Database(path, seed=True)
    n = d1.conn.execute("SELECT COUNT(*) FROM produk").fetchone()[0]
    assert n >= 10
    d1.conn.execute("DELETE FROM produk")
    d1.conn.commit()
    d1.close()
    d2 = Database(path, seed=True)      # file sudah ada -> tidak di-seed ulang
    assert d2.conn.execute("SELECT COUNT(*) FROM produk").fetchone()[0] == 0
    d2.close()
