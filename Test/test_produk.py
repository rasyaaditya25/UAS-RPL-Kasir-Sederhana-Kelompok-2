"""Pengujian manajemen produk, termasuk regresi bug pada analisis bug."""
import pytest

from Config.Settings import format_rupiah, parse_angka
from Model.Errors import ValidasiError


# ---- BUG-01: data kosong dapat disimpan -------------------------------------
@pytest.mark.parametrize("kode,nama,harga,stok", [
    ("", "Teh", "5000", "1"),
    ("   ", "Teh", "5000", "1"),
    ("A1", "", "5000", "1"),
    ("A1", "   ", "5000", "1"),
    ("A1", "Teh", "", "1"),
    ("A1", "Teh", "5000", ""),
])
def test_data_kosong_ditolak(produk_ctl, kode, nama, harga, stok):
    with pytest.raises(ValidasiError):
        produk_ctl.simpan(kode, nama, "Minuman", harga, stok)
    assert produk_ctl.daftar() == []


@pytest.mark.parametrize("harga", ["abc", "-5000", "0", "12,5", "1e3", "5000.5x"])
def test_harga_tidak_valid_ditolak(produk_ctl, harga):
    with pytest.raises(ValidasiError):
        produk_ctl.simpan("A1", "Teh", "Minuman", harga, "1")


def test_stok_negatif_atau_huruf_ditolak(produk_ctl):
    for stok in ("-1", "banyak"):
        with pytest.raises(ValidasiError):
            produk_ctl.simpan("A1", "Teh", "Minuman", "5000", stok)


def test_kode_format_salah_ditolak(produk_ctl):
    with pytest.raises(ValidasiError):
        produk_ctl.simpan("A 1;--", "Teh", "Minuman", "5000", "1")


# ---- BUG-03: data ganda ---------------------------------------------------
def test_kode_ganda_ditolak_tanpa_peduli_huruf_besar(produk_ctl):
    produk_ctl.simpan("a-1", "Teh", "Minuman", "5000", "1")
    with pytest.raises(ValidasiError, match="sudah dipakai"):
        produk_ctl.simpan("A-1", "Kopi", "Minuman", "6000", "1")
    assert len(produk_ctl.daftar()) == 1


def test_nama_ganda_ditolak(produk_ctl):
    produk_ctl.simpan("A-1", "Teh Botol", "Minuman", "5000", "1")
    with pytest.raises(ValidasiError, match="sudah ada"):
        produk_ctl.simpan("A-2", "  teh   botol ", "Minuman", "5000", "1")


def test_ubah_produk_sendiri_tidak_dianggap_ganda(produk_ctl, contoh):
    produk_ctl.simpan("A-1", "Teh Botol", "Minuman", "6000", "9", contoh["teh"])
    p = produk_ctl.model.by_id(contoh["teh"])
    assert (p.harga, p.stok) == (6000, 9)


def test_ubah_menjadi_kode_milik_produk_lain_ditolak(produk_ctl, contoh):
    with pytest.raises(ValidasiError):
        produk_ctl.simpan("B-1", "Teh Botol", "Minuman", "6000", "9", contoh["teh"])


# ---- BUG-02: tombol hapus tidak berfungsi ----------------------------------
def test_hapus_produk_berfungsi(produk_ctl, contoh):
    produk_ctl.hapus(contoh["teh"])
    assert produk_ctl.model.by_id(contoh["teh"]) is None
    assert len(produk_ctl.daftar()) == 2


def test_hapus_tanpa_pilihan_atau_id_tidak_ada(produk_ctl):
    with pytest.raises(ValidasiError):
        produk_ctl.hapus(None)
    with pytest.raises(ValidasiError):
        produk_ctl.hapus(999)


def test_hapus_produk_yang_pernah_terjual_tidak_merusak_riwayat(
        produk_ctl, kasir_ctl, laporan_ctl, contoh):
    kasir_ctl.tambah_produk(contoh["teh"])
    tid = kasir_ctl.checkout("QRIS", 0, "")
    produk_ctl.hapus(contoh["teh"])
    _, items = laporan_ctl.detail(tid)
    assert items[0]["nama"] == "Teh Botol"
    assert items[0]["produk_id"] is None


# ---- pencarian & utilitas -------------------------------------------------
def test_pencarian_dan_filter_kategori(produk_ctl, contoh):
    assert [p.nama for p in produk_ctl.daftar("teh")] == ["Teh Botol"]
    assert [p.nama for p in produk_ctl.daftar("", "Makanan")] == ["Roti Coklat"]
    assert produk_ctl.daftar("zzz") == []


def test_pencarian_karakter_wildcard_diperlakukan_literal(produk_ctl, contoh):
    assert produk_ctl.daftar("%") == []
    assert produk_ctl.daftar("_") == []


def test_normalisasi_input(produk_ctl):
    pid = produk_ctl.simpan(" x-9 ", "  Kopi   Hitam ", "", "Rp 7.500", "4")
    p = produk_ctl.model.by_id(pid)
    assert (p.kode, p.nama, p.kategori, p.harga) == ("X-9", "Kopi Hitam", "Umum", 7500)


def test_parse_dan_format_rupiah():
    assert parse_angka("Rp 15.000") == 15000
    assert parse_angka("15000") == 15000
    assert format_rupiah(1250000) == "Rp 1.250.000"
    assert format_rupiah(0) == "Rp 0"
    assert format_rupiah(-5000) == "-Rp 5.000"
