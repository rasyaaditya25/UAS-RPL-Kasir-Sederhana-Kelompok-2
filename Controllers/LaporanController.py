"""Controller dashboard, riwayat transaksi, struk, dan ekspor CSV."""
from __future__ import annotations

import csv
import textwrap
from datetime import datetime
from pathlib import Path
from typing import Optional

from Config.Database import ROOT_DIR, Database
from Config.Settings import (ALAMAT_TOKO, BATAS_STOK_MENIPIS, NAMA_TOKO,
                             format_rupiah)
from Model.Errors import ValidasiError
from Model.Produk import ProdukModel
from Model.Transaksi import TransaksiModel

LEBAR_STRUK = 40
FOLDER_STRUK = ROOT_DIR / "struk"
FOLDER_LAPORAN = ROOT_DIR / "laporan"


def validasi_tanggal(teks: str, nama: str = "Tanggal") -> Optional[str]:
    """Kembalikan 'YYYY-MM-DD' atau None bila kosong; error bila format salah."""
    teks = (teks or "").strip()
    if not teks:
        return None
    try:
        return datetime.strptime(teks, "%Y-%m-%d").date().isoformat()
    except ValueError:
        raise ValidasiError(
            f"{nama} tidak valid. Gunakan format TTTT-BB-HH, mis. 2026-12-02."
        ) from None


class LaporanController:
    def __init__(self, db: Database) -> None:
        self.produk = ProdukModel(db)
        self.transaksi = TransaksiModel(db)

    # ---- dashboard -----------------------------------------------------
    def data_dashboard(self) -> dict:
        hari = self.transaksi.ringkasan_hari()
        return {
            "pendapatan": hari["pendapatan"],
            "jumlah": hari["jumlah"],
            "item_terjual": hari["item_terjual"],
            "jumlah_produk": self.produk.jumlah(),
            "terlaris": self.transaksi.terlaris(5),
            "menipis": self.produk.stok_menipis(BATAS_STOK_MENIPIS),
            "tren": self.transaksi.pendapatan_harian(7),
        }

    # ---- riwayat -------------------------------------------------------
    def riwayat(self, dari: str = "", sampai: str = "") -> list:
        d = validasi_tanggal(dari, "Tanggal awal")
        s = validasi_tanggal(sampai, "Tanggal akhir")
        if d and s and d > s:
            raise ValidasiError("Tanggal awal tidak boleh setelah tanggal akhir.")
        return self.transaksi.daftar(d, s)

    def detail(self, transaksi_id: int):
        head = self.transaksi.ambil(transaksi_id)
        if head is None:
            raise ValidasiError("Transaksi tidak ditemukan.")
        return head, self.transaksi.detail_items(transaksi_id)

    # ---- struk ---------------------------------------------------------
    def buat_struk(self, transaksi_id: int) -> str:
        t, items = self.detail(transaksi_id)
        garis = "-" * LEBAR_STRUK
        out = [NAMA_TOKO.upper().center(LEBAR_STRUK),
               ALAMAT_TOKO.center(LEBAR_STRUK), garis,
               f"No    : {t['no_faktur']}",
               f"Waktu : {t['waktu']}",
               f"Kasir : {t['kasir']}",
               f"Bayar : {t['metode']}", garis]
        for it in items:
            for baris in textwrap.wrap(it["nama"], LEBAR_STRUK) or [""]:
                out.append(baris)
            kiri = f"  {it['qty']} x {it['harga']:,}".replace(",", ".")
            kanan = f"{it['subtotal']:,}".replace(",", ".")
            out.append(kiri + kanan.rjust(LEBAR_STRUK - len(kiri)))
        out.append(garis)

        def baris(label: str, nilai: int) -> str:
            teks = format_rupiah(nilai)
            return label + teks.rjust(LEBAR_STRUK - len(label))

        out.append(baris("Subtotal", t["subtotal"]))
        if t["diskon"]:
            out.append(baris("Diskon", -t["diskon"]))
        out.append(baris("PPN", t["pajak"]))
        out.append(garis)
        out.append(baris("TOTAL", t["total"]))
        out.append(baris("Bayar", t["bayar"]))
        out.append(baris("Kembali", t["kembali"]))
        out.append(garis)
        out.append("Terima kasih atas kunjungan Anda".center(LEBAR_STRUK))
        return "\n".join(out)

    def simpan_struk(self, transaksi_id: int,
                     folder: Optional[Path] = None) -> Path:
        t, _ = self.detail(transaksi_id)
        folder = Path(folder) if folder else FOLDER_STRUK
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{t['no_faktur']}.txt"
        path.write_text(self.buat_struk(transaksi_id), encoding="utf-8")
        return path

    # ---- ekspor --------------------------------------------------------
    JUDUL_EKSPOR = ["No Faktur", "Waktu", "Kasir", "Metode", "Subtotal",
                    "Diskon", "PPN", "Total", "Bayar", "Kembali"]

    @staticmethod
    def _baris_ekspor(r) -> list:
        return [r["no_faktur"], r["waktu"], r["kasir"], r["metode"],
                r["subtotal"], r["diskon"], r["pajak"], r["total"],
                r["bayar"], r["kembali"]]

    def _siapkan_ekspor(self, dari, sampai, folder, ekstensi):
        rows = self.riwayat(dari, sampai)
        if not rows:
            raise ValidasiError("Tidak ada transaksi untuk diekspor.")
        folder = Path(folder) if folder else FOLDER_LAPORAN
        folder.mkdir(parents=True, exist_ok=True)
        return rows, folder / f"riwayat_{datetime.now():%Y%m%d_%H%M%S}.{ekstensi}"

    def ekspor_csv(self, dari: str = "", sampai: str = "",
                   folder: Optional[Path] = None) -> Path:
        """Ekspor CSV. Waktu diawali tab agar Excel membacanya sebagai teks
        (bukan tanggal), sehingga kolom tidak tampil '########'."""
        rows, path = self._siapkan_ekspor(dari, sampai, folder, "csv")
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(self.JUDUL_EKSPOR)
            for r in rows:
                baris = self._baris_ekspor(r)
                baris[1] = "\t" + baris[1]
                w.writerow(baris)
        return path

    def ekspor_xlsx(self, dari: str = "", sampai: str = "",
                    folder: Optional[Path] = None) -> Path:
        """Ekspor Excel dengan lebar kolom, format rupiah, dan baris total."""
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Alignment, Font, PatternFill
        except ImportError:
            raise ValidasiError(
                "Pustaka openpyxl belum terpasang. Jalankan: pip install openpyxl"
            ) from None
        rows, path = self._siapkan_ekspor(dari, sampai, folder, "xlsx")
        wb = Workbook()
        ws = wb.active
        ws.title = "Riwayat"
        ws.append(self.JUDUL_EKSPOR)
        for sel in ws[1]:
            sel.font = Font(bold=True, color="1C1917")
            sel.fill = PatternFill("solid", fgColor="FBBF24")
            sel.alignment = Alignment(horizontal="center", vertical="center")
        for r in rows:
            ws.append(self._baris_ekspor(r))
        akhir = len(rows) + 1
        ws.append(["TOTAL", "", "", "", f"=SUM(E2:E{akhir})", f"=SUM(F2:F{akhir})",
                   f"=SUM(G2:G{akhir})", f"=SUM(H2:H{akhir})", "", ""])
        for sel in ws[akhir + 1]:
            sel.font = Font(bold=True)
        for kolom, lebar in zip("ABCDEFGHIJ", (22, 22, 14, 12, 16, 14, 14, 16, 16, 14)):
            ws.column_dimensions[kolom].width = lebar
        for baris in ws.iter_rows(min_row=2, min_col=5, max_col=10):
            for sel in baris:
                sel.number_format = '"Rp" #,##0'
        ws.freeze_panes = "A2"
        wb.save(path)
        return path
