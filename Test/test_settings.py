"""Tes fungsi bantu dan konstanta di Config/Settings.py (tanpa GUI)."""
import pytest

from Config import Settings
from Config.Settings import format_rupiah, parse_angka
from Model.Errors import ValidasiError


@pytest.mark.parametrize("teks, hasil", [
    ("15000", 15000),
    ("15.000", 15000),
    ("Rp 15.000", 15000),
    ("Rp. 15.000", 15000),
    ("rp15000", 15000),
    ("  2500  ", 2500),
    ("0", 0),
])
def test_parse_angka_format_valid(teks, hasil):
    assert parse_angka(teks) == hasil


@pytest.mark.parametrize("teks", [
    "", "   ", None, "-5000", "12,5", "1e3", "abc", "Rp", "15 ribu",
])
def test_parse_angka_menolak_input_tidak_valid(teks):
    with pytest.raises(ValidasiError):
        parse_angka(teks)


def test_parse_angka_pesan_memuat_nama_field():
    with pytest.raises(ValidasiError) as err:
        parse_angka("", "Harga")
    assert "Harga" in str(err.value)


@pytest.mark.parametrize("nilai, hasil", [
    (0, "Rp 0"),
    (999, "Rp 999"),
    (1000, "Rp 1.000"),
    (1250000, "Rp 1.250.000"),
    (-5000, "-Rp 5.000"),
    ("15000", "Rp 15.000"),
])
def test_format_rupiah(nilai, hasil):
    assert format_rupiah(nilai) == hasil


@pytest.mark.parametrize("nilai", [0, 1, 999, 1000, 123456789])
def test_format_lalu_parse_mengembalikan_nilai_awal(nilai):
    assert parse_angka(format_rupiah(nilai)) == nilai


def test_konfigurasi_default_masuk_akal():
    assert 0 <= Settings.PPN_PERSEN <= 100
    assert Settings.BATAS_STOK_MENIPIS >= 0
    assert "Tunai" in Settings.METODE_BAYAR
    assert len(set(Settings.METODE_BAYAR)) == len(Settings.METODE_BAYAR)
    assert len(Settings.KATEGORI_DEFAULT) > 0
    assert Settings.VERSI.count(".") == 2
