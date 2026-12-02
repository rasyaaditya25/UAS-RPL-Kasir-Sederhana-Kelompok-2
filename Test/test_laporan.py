"""Pengujian dashboard, riwayat, struk, dan ekspor."""
from datetime import date, datetime, timedelta

import pytest

from Model.Errors import ValidasiError


def _jual(kasir_ctl, pid, qty, waktu, metode="QRIS", diskon=0):
    return kasir_ctl.transaksi.simpan([(pid, qty)], metode, diskon, 0, "K", waktu)


def test_dashboard_hari_ini(kasir_ctl, laporan_ctl, contoh):
    sekarang = datetime.now()
    _jual(kasir_ctl, contoh["teh"], 2, sekarang)              # 10.000 + PPN = 11.100
    _jual(kasir_ctl, contoh["roti"], 1, sekarang)             # 12.500 + PPN = 13.875
    _jual(kasir_ctl, contoh["teh"], 1, sekarang - timedelta(days=2))
    d = laporan_ctl.data_dashboard()
    assert d["jumlah"] == 2
    assert d["pendapatan"] == 11_100 + 13_875
    assert d["item_terjual"] == 3
    assert d["jumlah_produk"] == 3
    assert d["terlaris"][0]["nama"] == "Teh Botol"
    assert d["terlaris"][0]["qty"] == 3
    assert len(d["tren"]) == 7
    assert d["tren"][-1] == (date.today().isoformat(), 11_100 + 13_875)
    assert d["tren"][-3][1] == 5_550               # transaksi 2 hari lalu


def test_tren_tujuh_hari_mengisi_hari_kosong(kasir_ctl, laporan_ctl, contoh):
    _jual(kasir_ctl, contoh["teh"], 1, datetime.now())
    tren = laporan_ctl.transaksi.pendapatan_harian(7)
    assert len(tren) == 7
    assert tren[-1][0] == date.today().isoformat()
    assert tren[-1][1] == 5_550
    assert all(t == 0 for _, t in tren[:-1])


def test_stok_menipis_di_dashboard(laporan_ctl, contoh):
    nama = [p.nama for p in laporan_ctl.data_dashboard()["menipis"]]
    assert nama == ["Permen", "Roti Coklat"]       # stok 0 dan 3


def test_filter_riwayat_dengan_tanggal(kasir_ctl, laporan_ctl, contoh):
    _jual(kasir_ctl, contoh["teh"], 1, datetime(2026, 11, 30, 10, 0))
    _jual(kasir_ctl, contoh["teh"], 1, datetime(2026, 12, 1, 23, 59))
    _jual(kasir_ctl, contoh["teh"], 1, datetime(2026, 12, 2, 0, 0))
    assert len(laporan_ctl.riwayat()) == 3
    assert len(laporan_ctl.riwayat("2026-12-01", "2026-12-01")) == 1
    assert len(laporan_ctl.riwayat("2026-12-01", "")) == 2
    assert len(laporan_ctl.riwayat("", "2026-11-30")) == 1


@pytest.mark.parametrize("dari,sampai", [("2026-13-01", ""), ("kemarin", ""),
                                         ("2026-12-05", "2026-12-01")])
def test_filter_tanggal_tidak_valid(laporan_ctl, dari, sampai):
    with pytest.raises(ValidasiError):
        laporan_ctl.riwayat(dari, sampai)


def test_struk_berisi_data_penting(kasir_ctl, laporan_ctl, contoh):
    kasir_ctl.tambah_produk(contoh["roti"])
    tid = kasir_ctl.checkout("Tunai", 0, "20000")
    struk = laporan_ctl.buat_struk(tid)
    for teks in ("Roti Coklat", "12.500", "Rp 13.875", "Rp 20.000",
                 "Rp 6.125", "INV-", "Tunai"):
        assert teks in struk
    assert all(len(b) <= 40 for b in struk.splitlines())


def test_simpan_struk_dan_ekspor_csv(kasir_ctl, laporan_ctl, contoh, tmp_path):
    kasir_ctl.tambah_produk(contoh["teh"])
    tid = kasir_ctl.checkout("QRIS", 0, "")
    p = laporan_ctl.simpan_struk(tid, tmp_path)
    assert p.exists() and "Teh Botol" in p.read_text(encoding="utf-8")
    csv_path = laporan_ctl.ekspor_csv(folder=tmp_path)
    isi = csv_path.read_text(encoding="utf-8-sig").splitlines()
    assert len(isi) == 2 and isi[0].startswith("No Faktur")


def test_ekspor_tanpa_data_ditolak(laporan_ctl, tmp_path):
    with pytest.raises(ValidasiError):
        laporan_ctl.ekspor_csv(folder=tmp_path)


def test_detail_transaksi_tidak_ada(laporan_ctl):
    with pytest.raises(ValidasiError):
        laporan_ctl.detail(12345)


def test_csv_waktu_diawali_tab_agar_dibaca_sebagai_teks(kasir_ctl, laporan_ctl,
                                                        contoh, tmp_path):
    kasir_ctl.tambah_produk(contoh["teh"])
    kasir_ctl.checkout("QRIS", 0, "")
    path = laporan_ctl.ekspor_csv(folder=tmp_path)
    import csv
    with open(path, encoding="utf-8-sig", newline="") as f:
        baris = list(csv.reader(f))
    assert baris[1][1].startswith("\t20")


def test_ekspor_xlsx_lebar_kolom_dan_isi(kasir_ctl, laporan_ctl, contoh, tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    kasir_ctl.tambah_produk(contoh["teh"])
    kasir_ctl.checkout("QRIS", 0, "")
    path = laporan_ctl.ekspor_xlsx(folder=tmp_path)
    ws = openpyxl.load_workbook(path).active
    assert ws["B1"].value == "Waktu"
    assert isinstance(ws["B2"].value, str) and len(ws["B2"].value) == 19
    assert ws.column_dimensions["B"].width >= 20      # cukup lebar -> tidak '####'
    assert ws["H2"].value == 5_550
    assert ws["H3"].value == "=SUM(H2:H2)"


def test_ekspor_xlsx_tanpa_data_ditolak(laporan_ctl, tmp_path):
    pytest.importorskip("openpyxl")
    with pytest.raises(ValidasiError):
        laporan_ctl.ekspor_xlsx(folder=tmp_path)
