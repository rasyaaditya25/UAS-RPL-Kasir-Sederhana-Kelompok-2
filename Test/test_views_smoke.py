"""Smoke test GUI asli. Dilewati otomatis bila tidak ada display / customtkinter.

Di CI dijalankan lewat ``xvfb-run`` agar ada layar virtual.
"""
import pytest

ctk = pytest.importorskip("customtkinter")
tk = pytest.importorskip("tkinter")

from Config.Database import Database  # noqa: E402


@pytest.fixture
def app():
    from Views.MainView import AplikasiKasir
    db = Database(":memory:")
    db.isi_data_contoh()
    try:
        ctk.set_appearance_mode("light")
        jendela = AplikasiKasir(db)
    except tk.TclError as exc:          # tidak ada display
        pytest.skip(f"Display tidak tersedia: {exc}")
    jendela.withdraw()
    yield jendela
    jendela._tutup()


def test_semua_halaman_dapat_dibuka(app):
    for kunci in ("dashboard", "kasir", "produk", "riwayat"):
        app.tampilkan(kunci)
        app.update_idletasks()
        assert app._aktif == kunci


def test_alur_kasir_dasar(app):
    app.tampilkan("kasir")
    kasir = app.halaman["kasir"]
    produk = app.kasir_ctl.produk.by_kode("MNM-001")
    kasir._tambah(produk.id)
    assert app.kasir_ctl.keranjang.jumlah_qty == 1
    assert kasir.total_lbl.cget("text") == "Rp 5.550"
    kasir._uang_cepat(None)
    tid = app.kasir_ctl.checkout("Tunai", 0, kasir.bayar_entry.get())
    assert tid == 1


def test_pindah_tab_tidak_membangun_ulang_katalog(app):
    """Regresi lag: kembali ke tab Kasir tanpa perubahan data tidak boleh
    menghancurkan lalu membuat ulang semua kartu produk."""
    kasir = app.halaman["kasir"]
    app.update()
    gen = kasir._gen
    app.tampilkan("dashboard")
    app.tampilkan("kasir")
    app.update()
    assert kasir._gen == gen


def test_katalog_diperbarui_bila_stok_berubah(app):
    kasir = app.halaman["kasir"]
    app.update()
    gen = kasir._gen
    app.tampilkan("dashboard")
    app.db.conn.execute("UPDATE produk SET stok = stok - 1 WHERE kode = 'MNM-001'")
    app.db.conn.commit()
    app.tampilkan("kasir")
    app.update()
    assert kasir._gen > gen


def test_status_stok_produk():
    from Views.ProdukView import status_stok
    assert status_stok(0)[1] == "habis"
    assert status_stok(3)[1] == "menipis"
    assert status_stok(50)[1] == ""


def test_format_waktu_riwayat():
    from Views.RiwayatView import format_waktu
    assert format_waktu("2026-12-02 13:35:00") == "02 Des 2026  \u2022  13:35"
    assert format_waktu("bukan tanggal") == "bukan tanggal"
