"""Pengujian keranjang, perhitungan, dan penyimpanan transaksi."""
from datetime import datetime

import pytest

from Model.Errors import ValidasiError
from Model.Keranjang import hitung_ringkasan


def test_hitung_ringkasan_ppn_dan_diskon():
    r = hitung_ringkasan(100_000, 10)
    assert (r.diskon, r.pajak, r.total) == (10_000, 9_900, 99_900)
    r0 = hitung_ringkasan(0, 0)
    assert r0.total == 0


def test_pembulatan_pajak_ke_rupiah_terdekat():
    # 11 % dari 1.050 = 115,5 -> 116
    assert hitung_ringkasan(1050).pajak == 116


@pytest.mark.parametrize("persen", [-1, 101])
def test_diskon_di_luar_rentang_ditolak(persen):
    with pytest.raises(ValidasiError):
        hitung_ringkasan(1000, persen)


def test_tambah_item_sama_menambah_qty(kasir_ctl, contoh):
    kasir_ctl.tambah_produk(contoh["teh"])
    kasir_ctl.tambah_produk(contoh["teh"])
    assert kasir_ctl.keranjang.jumlah_qty == 2
    assert kasir_ctl.keranjang.subtotal == 10_000


def test_tidak_boleh_melebihi_stok(kasir_ctl, contoh):
    for _ in range(3):
        kasir_ctl.tambah_produk(contoh["roti"])
    with pytest.raises(ValidasiError, match="tidak cukup"):
        kasir_ctl.tambah_produk(contoh["roti"])
    assert kasir_ctl.keranjang.jumlah_qty == 3


def test_produk_stok_nol_ditolak(kasir_ctl, contoh):
    with pytest.raises(ValidasiError, match="habis"):
        kasir_ctl.tambah_produk(contoh["permen"])


def test_ubah_qty_dan_hapus_item(kasir_ctl, contoh):
    kasir_ctl.tambah_produk(contoh["teh"])
    kasir_ctl.ubah_qty(contoh["teh"], 4)
    assert kasir_ctl.keranjang.jumlah_qty == 4
    with pytest.raises(ValidasiError):
        kasir_ctl.ubah_qty(contoh["teh"], 11)
    assert kasir_ctl.keranjang.jumlah_qty == 4      # tidak berubah saat gagal
    kasir_ctl.ubah_qty(contoh["teh"], 0)            # qty 0 = hapus
    assert kasir_ctl.keranjang.kosong


def test_tambah_by_kode_tidak_peka_huruf_besar(kasir_ctl, contoh):
    kasir_ctl.tambah_by_kode(" a-1 ")
    assert kasir_ctl.keranjang.jumlah_qty == 1
    with pytest.raises(ValidasiError):
        kasir_ctl.tambah_by_kode("TIDAK-ADA")
    with pytest.raises(ValidasiError):
        kasir_ctl.tambah_by_kode("  ")


def test_checkout_tunai_mengurangi_stok_dan_menyimpan(
        kasir_ctl, produk_ctl, laporan_ctl, contoh):
    kasir_ctl.tambah_produk(contoh["teh"])
    kasir_ctl.ubah_qty(contoh["teh"], 2)
    kasir_ctl.tambah_produk(contoh["roti"])           # 2x5000 + 12500 = 22500
    tid = kasir_ctl.checkout("Tunai", 0, "Rp 30.000")
    head, items = laporan_ctl.detail(tid)
    assert head["subtotal"] == 22_500
    assert head["pajak"] == 2_475
    assert head["total"] == 24_975
    assert head["kembali"] == 5_025
    assert len(items) == 2
    assert produk_ctl.model.by_id(contoh["teh"]).stok == 8
    assert produk_ctl.model.by_id(contoh["roti"]).stok == 2
    assert kasir_ctl.keranjang.kosong


def test_uang_kurang_membatalkan_semuanya(kasir_ctl, produk_ctl, laporan_ctl, contoh):
    kasir_ctl.tambah_produk(contoh["teh"])
    with pytest.raises(ValidasiError, match="kurang"):
        kasir_ctl.checkout("Tunai", 0, "5000")
    assert produk_ctl.model.by_id(contoh["teh"]).stok == 10
    assert laporan_ctl.riwayat() == []
    assert not kasir_ctl.keranjang.kosong            # keranjang tetap utuh


def test_bayar_tunai_tidak_valid(kasir_ctl, contoh):
    kasir_ctl.tambah_produk(contoh["teh"])
    for teks in ("", "abc", "-100"):
        with pytest.raises(ValidasiError):
            kasir_ctl.checkout("Tunai", 0, teks)


def test_non_tunai_bayar_otomatis_pas(kasir_ctl, laporan_ctl, contoh):
    kasir_ctl.tambah_produk(contoh["teh"])
    tid = kasir_ctl.checkout("QRIS", 0, "")
    head, _ = laporan_ctl.detail(tid)
    assert head["bayar"] == head["total"] and head["kembali"] == 0


def test_checkout_keranjang_kosong_ditolak(kasir_ctl):
    with pytest.raises(ValidasiError, match="kosong"):
        kasir_ctl.checkout("Tunai", 0, "1000")


def test_metode_tidak_dikenal_ditolak(kasir_ctl, contoh):
    kasir_ctl.tambah_produk(contoh["teh"])
    with pytest.raises(ValidasiError):
        kasir_ctl.checkout("Kredit", 0, "99999")


def test_stok_berubah_setelah_masuk_keranjang_tidak_menyebabkan_stok_negatif(
        kasir_ctl, produk_ctl, contoh):
    kasir_ctl.tambah_produk(contoh["roti"])
    kasir_ctl.ubah_qty(contoh["roti"], 3)
    produk_ctl.simpan("B-1", "Roti Coklat", "Makanan", "12500", "1", contoh["roti"])
    with pytest.raises(ValidasiError, match="tidak cukup"):
        kasir_ctl.checkout("QRIS", 0, "")
    assert produk_ctl.model.by_id(contoh["roti"]).stok == 1


def test_sinkronkan_memperbarui_harga_dan_membuang_produk_terhapus(
        kasir_ctl, produk_ctl, contoh):
    kasir_ctl.tambah_produk(contoh["teh"])
    kasir_ctl.tambah_produk(contoh["roti"])
    produk_ctl.simpan("A-1", "Teh Botol", "Minuman", "7000", "10", contoh["teh"])
    produk_ctl.hapus(contoh["roti"])
    kasir_ctl.sinkronkan()
    daftar = kasir_ctl.keranjang.daftar()
    assert [i.harga for i in daftar] == [7000]


def test_nomor_faktur_berurutan_per_hari(kasir_ctl, laporan_ctl, contoh):
    t1 = kasir_ctl.transaksi.simpan([(contoh["teh"], 1)], "QRIS", 0, 0, "K",
                                    datetime(2026, 12, 2, 9, 0))
    t2 = kasir_ctl.transaksi.simpan([(contoh["teh"], 1)], "QRIS", 0, 0, "K",
                                    datetime(2026, 12, 2, 10, 0))
    t3 = kasir_ctl.transaksi.simpan([(contoh["teh"], 1)], "QRIS", 0, 0, "K",
                                    datetime(2026, 12, 3, 8, 0))
    fak = [laporan_ctl.detail(t)[0]["no_faktur"] for t in (t1, t2, t3)]
    assert fak == ["INV-20261202-0001", "INV-20261202-0002", "INV-20261203-0001"]


def test_parse_diskon(kasir_ctl):
    assert kasir_ctl.parse_diskon("") == 0
    assert kasir_ctl.parse_diskon("15") == 15
    for buruk in ("abc", "-5", "101", "5.5x"):
        with pytest.raises(ValidasiError):
            kasir_ctl.parse_diskon(buruk)


def test_tambah_produk_dengan_jumlah_dari_kartu(kasir_ctl, contoh):
    kasir_ctl.tambah_produk(contoh["teh"], 4)
    assert kasir_ctl.keranjang.jumlah_qty == 4
    with pytest.raises(ValidasiError, match="tidak cukup"):
        kasir_ctl.tambah_produk(contoh["teh"], 7)      # 4 + 7 > stok 10
    assert kasir_ctl.keranjang.jumlah_qty == 4
    with pytest.raises(ValidasiError):
        kasir_ctl.tambah_produk(contoh["teh"], 0)
