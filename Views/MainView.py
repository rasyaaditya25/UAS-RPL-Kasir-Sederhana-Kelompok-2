"""Jendela utama: sidebar navigasi + area halaman."""
from __future__ import annotations

import time
import tkinter as tk
from datetime import datetime

import customtkinter as ctk

from Config.Database import Database
from Config.Settings import NAMA_TOKO, VERSI
from Controllers.KasirController import KasirController
from Controllers.LaporanController import LaporanController
from Controllers.ProdukController import ProdukController
from Views import Theme as T
from Views.DashboardView import DashboardView, tanggal_indonesia
from Views.KasirView import KasirView
from Views.ProdukView import ProdukView
from Views.RiwayatView import RiwayatView

NAV_TEKS = "#6B6B6B"
IKON = {"dashboard": "\u2302", "kasir": "\u25A3", "produk": "\u2630",
        "riwayat": "\u21BA"}
MENU = (("dashboard", "Dashboard", "F1"), ("kasir", "Kasir", "F2"),
        ("produk", "Produk", "F3"), ("riwayat", "Riwayat", "F4"))


class AplikasiKasir(ctk.CTk):
    def __init__(self, db: Database) -> None:
        super().__init__()
        self.db = db
        self.title(f"{NAMA_TOKO} — Aplikasi Kasir")
        self.geometry("1366x800")
        self.minsize(1200, 720)
        self.configure(fg_color=T.BG)
        T.terapkan_gaya_tabel()

        self.produk_ctl = ProdukController(db)
        self.kasir_ctl = KasirController(db)
        self.laporan_ctl = LaporanController(db)
        self._job_jam = None
        self._aktif = ""
        self._tgl_teks = ""

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._bangun_sidebar()

        self.area = ctk.CTkFrame(self, fg_color=T.BG, corner_radius=0)
        self.area.grid(row=0, column=1, sticky="nsew")
        self.area.grid_columnconfigure(0, weight=1)
        self.area.grid_rowconfigure(0, weight=1)

        self.halaman = {
            "dashboard": DashboardView(
                self.area, self.laporan_ctl, self.kasir_ctl.kasir,
                lambda: self.tampilkan("kasir")),
            "kasir": KasirView(self.area, self.kasir_ctl, self.laporan_ctl),
            "produk": ProdukView(self.area, self.produk_ctl),
            "riwayat": RiwayatView(self.area, self.laporan_ctl),
        }
        for h in self.halaman.values():
            h.grid(row=0, column=0, sticky="nsew")

        for kunci, _teks, tombol in MENU:
            self.bind(f"<{tombol}>", lambda _e, k=kunci: self.tampilkan(k))

        self.protocol("WM_DELETE_WINDOW", self._tutup)
        self.tampilkan("kasir")
        self._tik()

    # ------------------------------------------------------------------
    def _bangun_sidebar(self) -> None:
        bar = ctk.CTkFrame(self, width=226, fg_color=T.CARD, corner_radius=0)
        bar.grid(row=0, column=0, sticky="nsew")
        bar.grid_propagate(False)
        bar.grid_columnconfigure(0, weight=1)
        bar.grid_rowconfigure(6, weight=1)
        ctk.CTkFrame(bar, width=1, fg_color=T.BORDER, corner_radius=0).place(
            relx=1.0, rely=0, relheight=1.0, anchor="ne")

        logo = ctk.CTkFrame(bar, fg_color="transparent")
        logo.grid(row=0, column=0, sticky="w", padx=26, pady=(30, 30))
        ctk.CTkLabel(logo, text="Kasir", font=T.font(26, True),
                     text_color=T.TEXT).pack(side="left")
        ctk.CTkLabel(logo, text="Pro", font=T.font(26, True),
                     text_color=T.PRIMARY).pack(side="left", padx=(4, 0))

        self.nav = {}
        for i, (kunci, teks, _tombol) in enumerate(MENU, start=1):
            self.nav[kunci] = self._item_menu(
                bar, i, f"{IKON[kunci]}   {teks}",
                lambda k=kunci: self.tampilkan(k))

        info = ctk.CTkFrame(bar, fg_color=T.SURFACE, corner_radius=14)
        info.grid(row=7, column=0, sticky="ew", padx=18, pady=(0, 10))
        self.jam_lbl = ctk.CTkLabel(info, text="", font=T.font(24, True),
                                    text_color=T.TEXT)
        self.jam_lbl.pack(pady=(14, 0))
        self.tgl_lbl = ctk.CTkLabel(info, text="", font=T.font(11),
                                    text_color=T.MUTED)
        self.tgl_lbl.pack()
        ctk.CTkLabel(info, text=f"{self.kasir_nama()}  \u2022  v{VERSI}",
                     font=T.font(11), text_color=T.MUTED).pack(pady=(6, 14))
        keluar = self._item_menu(bar, 8, "\u2190   Keluar", self._tutup)
        keluar[0].configure(text_color=T.MUTED)

    def _item_menu(self, bar, baris: int, teks: str, perintah):
        """Satu item menu: tombol + garis penanda oranye di tepi kanan."""
        wadah = ctk.CTkFrame(bar, fg_color="transparent", height=46)
        wadah.grid(row=baris, column=0, sticky="ew", pady=3)
        wadah.grid_columnconfigure(0, weight=1)
        b = ctk.CTkButton(wadah, text=teks, anchor="w", height=46,
                          corner_radius=12, font=T.font(14, True),
                          fg_color="transparent", hover_color=T.PRIMARY_LIGHT,
                          text_color=NAV_TEKS, command=perintah)
        b.grid(row=0, column=0, sticky="ew", padx=(16, 14))
        garis = ctk.CTkFrame(wadah, width=4, height=30, corner_radius=2,
                             fg_color="transparent")
        garis.place(relx=1.0, rely=0.5, anchor="e")
        return b, garis

    def kasir_nama(self) -> str:
        return self.kasir_ctl.kasir

    def tampilkan(self, kunci: str) -> None:
        if kunci not in self.halaman:
            return
        if kunci == self._aktif:            # klik menu yang sama: cukup segarkan
            self.halaman[kunci].refresh()
            return
        self._aktif = kunci
        for k, (b, garis) in self.nav.items():
            aktif = k == kunci
            b.configure(fg_color=T.PRIMARY_LIGHT if aktif else "transparent",
                        text_color=T.PRIMARY if aktif else NAV_TEKS)
            garis.configure(fg_color=T.PRIMARY if aktif else "transparent")
        # Halaman yang tidak aktif dilepas dari grid (bukan hanya ditumpuk),
        # sehingga tidak ikut dihitung ulang layout-nya. Isi halaman
        # disegarkan selagi masih tersembunyi, lalu ditampilkan sekaligus
        # agar tidak terlihat terisi sedikit demi sedikit.
        t = time.perf_counter()
        for k, h in self.halaman.items():
            if k != kunci:
                h.grid_remove()
        t = T.catat(f"[{kunci}] lepas halaman lain", t)
        self.halaman[kunci].refresh()
        t = T.catat(f"[{kunci}] refresh()", t)
        self.halaman[kunci].grid()
        if T.PROFIL:                        # paksa layout agar terukur
            self.update_idletasks()
            T.catat(f"[{kunci}] grid() + layout", t)

    def _tik(self) -> None:
        sekarang = datetime.now()
        self.jam_lbl.configure(text=sekarang.strftime("%H:%M:%S"))
        tgl = tanggal_indonesia(sekarang)
        if tgl != self._tgl_teks:           # tanggal jarang berubah
            self._tgl_teks = tgl
            self.tgl_lbl.configure(text=tgl)
        self._job_jam = self.after(1000, self._tik)

    def _tutup(self) -> None:
        if self._job_jam is not None:
            try:
                self.after_cancel(self._job_jam)
            except tk.TclError:
                pass
        try:
            self.db.close()
        finally:
            self.destroy()
