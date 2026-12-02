"""Halaman riwayat transaksi: filter tanggal, detail struk, ekspor CSV."""
from __future__ import annotations

from datetime import date, datetime
from tkinter import messagebox
from typing import Optional

import customtkinter as ctk

from Config.Settings import format_rupiah
from Controllers.LaporanController import LaporanController
from Model.Errors import ValidasiError
from Views import Theme as T

KOLOM = [("faktur", "No. Faktur", 170, "w"), ("waktu", "Waktu", 200, "w"),
         ("metode", "Metode", 110, "center"), ("total", "Total", 130, "e")]
BATAS_BARIS = 500
BULAN = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep",
         "Okt", "Nov", "Des")
IKON_METODE = {"Tunai": T.IK["uang"], "QRIS": T.IK["qris"],
               "Debit": T.IK["debit"]}


def format_waktu(teks: str) -> str:
    """'2026-12-02 13:35:00' -> '02 Des 2026  •  13:35' (gagal: apa adanya)."""
    try:
        d = datetime.strptime(str(teks)[:19], "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return str(teks)
    return f"{d.day:02d} {BULAN[d.month - 1]} {d.year}  \u2022  {d:%H:%M}"


def format_metode(metode: str) -> str:
    ikon = IKON_METODE.get(metode)
    return f"{ikon}  {metode}" if ikon else metode


class RiwayatView(T.Halaman):
    def __init__(self, master, laporan: LaporanController) -> None:
        super().__init__(master)
        self.laporan = laporan
        self._id_terpilih: Optional[int] = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)
        self.grid_rowconfigure(0, weight=1)
        self._bangun_kiri()
        self._bangun_detail()

    def _bangun_kiri(self) -> None:
        kiri = ctk.CTkFrame(self, fg_color="transparent")
        kiri.grid(row=0, column=0, sticky="nsew", padx=(28, 10), pady=24)
        kiri.grid_columnconfigure(0, weight=1)
        kiri.grid_rowconfigure(2, weight=1)

        T.judul_halaman(kiri, "Riwayat Transaksi",
                        "Telusuri penjualan dan cetak ulang struk",
                        glyph=T.IK["riwayat"]).grid(row=0, column=0, sticky="w", pady=(0, 12))

        bar = ctk.CTkFrame(kiri, fg_color="transparent")
        bar.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        ctk.CTkLabel(bar, text=f"{T.IK['jam']}  Dari", font=T.font(12, True),
                     text_color=T.MUTED).grid(row=0, column=0, padx=(0, 6))
        self.dari_entry = T.entri(bar, "TTTT-BB-HH", width=120, height=38)
        self.dari_entry.grid(row=0, column=1)
        ctk.CTkLabel(bar, text="Sampai", font=T.font(12, True),
                     text_color=T.MUTED).grid(row=0, column=2, padx=(12, 6))
        self.sampai_entry = T.entri(bar, "TTTT-BB-HH", width=120, height=38)
        self.sampai_entry.grid(row=0, column=3)
        T.tombol(bar, f"{T.IK['ok']}  Terapkan", self._terapkan, tinggi=38,
                 width=116).grid(
            row=0, column=4, padx=(12, 0))
        T.tombol_netral(bar, f"{T.IK['jam']}  Hari Ini", self._hari_ini,
                        tinggi=38, width=106).grid(row=0, column=5, padx=(6, 0))
        T.tombol_netral(bar, f"{T.IK['produk']}  Semua", self._semua,
                        tinggi=38, width=92).grid(row=0, column=6, padx=(6, 0))
        for e in (self.dari_entry, self.sampai_entry):
            e.bind("<Return>", lambda _e: self._terapkan())

        kotak = T.kartu(kiri)
        kotak.grid(row=2, column=0, sticky="nsew")
        kotak.grid_columnconfigure(0, weight=1)
        kotak.grid_rowconfigure(0, weight=1)
        bingkai, self.tree = T.buat_tabel(kotak, KOLOM)
        bingkai.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        self.tree.bind("<<TreeviewSelect>>", self._dipilih)

        self.ringkas_lbl = ctk.CTkLabel(kiri, text="", font=T.font(13, True),
                                        text_color=T.TEXT, anchor="w")
        self.ringkas_lbl.grid(row=3, column=0, sticky="w", pady=(8, 0))

    def _bangun_detail(self) -> None:
        panel = T.kartu(self, width=400)
        panel.grid(row=0, column=1, sticky="ns", padx=(10, 28), pady=24)
        panel.grid_propagate(False)
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(panel, text=f"{T.IK['struk']}  Detail Struk", font=T.font(18, True),
                     text_color=T.TEXT).grid(row=0, column=0, sticky="w",
                                             padx=22, pady=(20, 8))
        self.teks = ctk.CTkTextbox(
            panel, font=ctk.CTkFont(family=T.FONT_MONO, size=12),
            fg_color=T.SURFACE, text_color=T.TEXT, border_width=1,
            border_color=T.BORDER, corner_radius=10, wrap="none")
        self.teks.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 8))
        self._tulis_struk("Pilih transaksi pada tabel\nuntuk melihat detail struk.")

        self.status = T.LabelStatus(panel, wraplength=360)
        self.status.grid(row=2, column=0, sticky="ew", padx=20)
        T.tombol(panel, f"{T.IK['unduh']}  Simpan Struk (.txt)",
                 self._simpan_struk,
                 tinggi=42).grid(row=3, column=0, sticky="ew", padx=16,
                                 pady=(4, 6))
        T.tombol(panel, f"{T.IK['tabel']}  Ekspor ke Excel (.xlsx)",
                 lambda: self._ekspor("xlsx"), tinggi=42).grid(
            row=4, column=0, sticky="ew", padx=16, pady=(0, 6))
        T.tombol_netral(panel, f"{T.IK['unduh']}  Ekspor ke CSV",
                        lambda: self._ekspor("csv"),
                        tinggi=40).grid(row=5, column=0, sticky="ew",
                                        padx=16, pady=(0, 16))

    def _tulis_struk(self, teks: str) -> None:
        self.teks.configure(state="normal")
        self.teks.delete("1.0", "end")
        self.teks.insert("1.0", teks)
        self.teks.configure(state="disabled")

    # ------------------------------------------------------------------
    def _isi_filter(self, dari: str, sampai: str) -> None:
        for e, v in ((self.dari_entry, dari), (self.sampai_entry, sampai)):
            e.delete(0, "end")
            if v:
                e.insert(0, v)

    def _hari_ini(self) -> None:
        hari = date.today().isoformat()
        self._isi_filter(hari, hari)
        self._terapkan()

    def _semua(self) -> None:
        self._isi_filter("", "")
        self._terapkan()

    def _terapkan(self) -> None:
        try:
            data = self.laporan.riwayat(self.dari_entry.get(),
                                        self.sampai_entry.get())
        except ValidasiError as exc:
            self.status.tampil(str(exc), sukses=False, ms=6000)
            return
        self.tree.delete(*self.tree.get_children())
        for i, r in enumerate(data[:BATAS_BARIS]):
            self.tree.insert("", "end", iid=str(r["id"]),
                             tags=("ganjil",) if i % 2 else (),
                             values=(T.pad(r["no_faktur"]),
                                     format_waktu(r["waktu"]),
                                     format_metode(r["metode"]),
                                     format_rupiah(r["total"])))
        T.atur_kosong(self.tree, "" if data else
                      f"{T.IK['riwayat']}\nBelum ada transaksi pada rentang ini.")
        total = sum(r["total"] for r in data)
        catatan = (f"  (tabel menampilkan {BATAS_BARIS} terbaru)"
                   if len(data) > BATAS_BARIS else "")
        self.ringkas_lbl.configure(
            text=f"{T.IK['transaksi']}  {len(data)} transaksi  •  "
                 f"Total {format_rupiah(total)}"
                 f"{catatan}")
        self._id_terpilih = None
        self._tulis_struk("Pilih transaksi pada tabel\nuntuk melihat detail struk.")

    def _dipilih(self, _event=None) -> None:
        pilihan = self.tree.selection()
        if not pilihan:
            return
        self._id_terpilih = int(pilihan[0])
        try:
            self._tulis_struk(self.laporan.buat_struk(self._id_terpilih))
        except ValidasiError as exc:
            self._tulis_struk(str(exc))

    def _simpan_struk(self) -> None:
        if self._id_terpilih is None:
            self.status.tampil("Pilih transaksi terlebih dahulu.", sukses=False)
            return
        try:
            path = self.laporan.simpan_struk(self._id_terpilih)
        except (ValidasiError, OSError) as exc:
            self.status.tampil(f"Gagal menyimpan: {exc}", sukses=False)
            return
        self.status.tampil(f"Tersimpan: {path}")

    def _ekspor(self, jenis: str = "xlsx") -> None:
        fungsi = (self.laporan.ekspor_xlsx if jenis == "xlsx"
                  else self.laporan.ekspor_csv)
        try:
            path = fungsi(self.dari_entry.get(), self.sampai_entry.get())
        except ValidasiError as exc:
            messagebox.showinfo("Ekspor CSV", str(exc))
            return
        except OSError as exc:
            messagebox.showerror("Ekspor CSV", f"Gagal menulis berkas: {exc}")
            return
        self.status.tampil(f"Diekspor: {path}")

    def refresh(self) -> None:
        self._terapkan()
