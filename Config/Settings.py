"""Konfigurasi global dan fungsi bantu (tanpa ketergantungan GUI)."""
from __future__ import annotations

import re

NAMA_TOKO = "Toko Sederhana"
ALAMAT_TOKO = "Jl. Contoh No. 1, Palu"
NAMA_KASIR_DEFAULT = "Kasir 1"
VERSI = "1.0.0"

PPN_PERSEN = 11            # PPN 11 %
BATAS_STOK_MENIPIS = 5     # stok <= 5 dianggap menipis
METODE_BAYAR = ("Tunai", "QRIS", "Debit")
KATEGORI_DEFAULT = ("Makanan", "Minuman", "Snack", "Kebutuhan")


def format_rupiah(nilai: int) -> str:
    """15000 -> 'Rp 15.000'."""
    nilai = int(nilai)
    tanda = "-" if nilai < 0 else ""
    return f"{tanda}Rp {abs(nilai):,}".replace(",", ".")


def parse_angka(teks: str, nama_field: str = "Nilai") -> int:
    """Ubah teks seperti '15.000', 'Rp 15.000' atau '15000' menjadi int.

    Menolak teks kosong, negatif, desimal, dan huruf (bug 'data tidak valid
    dapat disimpan').
    """
    from Model.Errors import ValidasiError

    bersih = (teks or "").strip()
    if not bersih:
        raise ValidasiError(f"{nama_field} wajib diisi.")
    bersih = re.sub(r"^rp\.?\s*", "", bersih, flags=re.IGNORECASE)
    bersih = bersih.replace(".", "").replace(" ", "")
    if not bersih.isdigit():
        raise ValidasiError(f"{nama_field} harus berupa angka bulat positif.")
    return int(bersih)
