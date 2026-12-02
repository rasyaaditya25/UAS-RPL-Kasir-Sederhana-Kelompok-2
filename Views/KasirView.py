"""Halaman kasir (point of sale): katalog produk, keranjang, pembayaran."""
from __future__ import annotations

import time
import tkinter as tk
from tkinter import messagebox
from typing import Optional

import customtkinter as ctk

from Config.Settings import (BATAS_STOK_MENIPIS, METODE_BAYAR, NAMA_TOKO,
                             PPN_PERSEN, format_rupiah, parse_angka)
from Controllers.KasirController import KasirController
from Controllers.LaporanController import LaporanController
from Model.Errors import ValidasiError
from Model.Produk import Produk
from Views import Theme as T
from Views.StrukDialog import StrukDialog

KOLOM_PRODUK = 2
PER_HALAMAN = 24      # kartu yang dimuat sekali tampil
URUTAN = {
    "Nama A-Z": lambda p: p.nama.lower(),
    "Harga Terendah": lambda p: p.harga,
    "Harga Tertinggi": lambda p: -p.harga,
    "Stok Terbanyak": lambda p: -p.stok,
}


potong = T.potong


class KasirView(T.Halaman):
    def __init__(self, master, kasir: KasirController,
                 laporan: LaporanController) -> None:
        super().__init__(master)
        self.kasir = kasir
        self.laporan = laporan
        self._debounce = None
        self._gen = 0                         # bertambah tiap katalog dibangun ulang
        self._sedang_bayar = False
        self._qty: dict[int, int] = {}        # jumlah yang dipilih pada kartu
        self._ref: dict[int, tuple] = {}      # produk_id -> (tombol, label qty)
        # cache: katalog tidak diambil/dibangun ulang bila datanya sama
        self._semua: list[Produk] = []
        self._sig_produk: Optional[tuple] = None
        self._kat: dict[int, str] = {}        # produk_id -> kategori
        self._daftar_kategori: list[str] = []
        self._tampil: Optional[list[Produk]] = None
        self._dirender = 0
        self._batas = PER_HALAMAN
        self._lagi = None                     # tombol "tampilkan lebih banyak"
        self._kata = ""                       # isi kolom cari terakhir
        self._sig_keranjang: Optional[tuple] = None
        self._chip_kategori: dict[str, ctk.CTkButton] = {}
        self._chip_metode: dict[str, ctk.CTkButton] = {}

        self.diskon_var = tk.StringVar(value="0")
        self.kategori_var = tk.StringVar(value="Semua")
        self.metode_var = tk.StringVar(value=METODE_BAYAR[0])
        self.urut_var = tk.StringVar(value=next(iter(URUTAN)))

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)
        self.grid_rowconfigure(0, weight=1)
        self._bangun_katalog()
        self._bangun_pesanan()
        self.diskon_var.trace_add("write", lambda *_: self._hitung())

    # ================== panel kiri: katalog =============================
    def _bangun_katalog(self) -> None:
        kiri = ctk.CTkFrame(self, fg_color="transparent")
        kiri.grid(row=0, column=0, sticky="nsew", padx=(28, 14), pady=(24, 20))
        kiri.grid_columnconfigure(0, weight=1)
        kiri.grid_rowconfigure(3, weight=1)

        bar = ctk.CTkFrame(kiri, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        bar.grid_columnconfigure(0, weight=1)
        self.cari_entry = T.entri(
            bar, f"{T.IK['cari']}  Cari nama / kode produk, atau scan barcode…",
            height=48, corner_radius=24, fg_color=T.CARD, border_width=1,
            border_color=T.BORDER)
        self.cari_entry.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        self.cari_entry.bind("<Return>", self._enter_cari)
        self.cari_entry.bind("<KeyRelease>", self._cari_berubah)
        self.urut_menu = ctk.CTkOptionMenu(
            bar, values=list(URUTAN), variable=self.urut_var,
            command=lambda _v: self._render_produk(), width=180, height=48,
            corner_radius=24, fg_color=T.PRIMARY, button_color=T.PRIMARY_HOVER,
            button_hover_color=T.PRIMARY_HOVER, text_color="white",
            dropdown_fg_color="white", dropdown_text_color=T.TEXT,
            dropdown_hover_color=T.PRIMARY_LIGHT, font=T.font(13, True))
        self.urut_menu.grid(row=0, column=1)

        self.chip_bar = ctk.CTkFrame(kiri, fg_color="transparent")
        self.chip_bar.grid(row=1, column=0, sticky="w", pady=(0, 14))

        judul = ctk.CTkFrame(kiri, fg_color="transparent")
        judul.grid(row=2, column=0, sticky="ew", pady=(0, 6))
        judul.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(judul, text=f"{T.IK['produk']}  Menu Produk",
                     font=T.font(20, True),
                     text_color=T.TEXT).grid(row=0, column=0, sticky="w")
        self.status = T.LabelStatus(judul, anchor="e")
        self.status.grid(row=0, column=1, sticky="e")

        self.scroll_produk = T.ScrollFrame(kiri, bg=T.BG)
        self.scroll_produk.grid(row=3, column=0, sticky="nsew")
        self.grid_produk = self.scroll_produk.isi
        for c in range(KOLOM_PRODUK):
            self.grid_produk.grid_columnconfigure(c, weight=1, uniform="kartu")

    def _bangun_chip(self, daftar: list[str]) -> None:
        if daftar == self._daftar_kategori and self._chip_kategori:
            return                            # kategori tidak berubah
        self._daftar_kategori = list(daftar)
        for w in self.chip_bar.winfo_children():
            w.destroy()
        self._chip_kategori = {}
        for nama in ["Semua"] + daftar:
            b = T.chip(self.chip_bar, nama, nama == self.kategori_var.get(),
                       lambda n=nama: self._pilih_kategori(n), tinggi=38,
                       width=96)
            b.pack(side="left", padx=(0, 10))
            self._chip_kategori[nama] = b

    def _pilih_kategori(self, nama: str) -> None:
        self.kategori_var.set(nama)
        for k, b in self._chip_kategori.items():
            T.gaya_chip(b, k == nama)
        self._render_produk()

    def _cari_berubah(self, *_args) -> None:
        teks = self.cari_entry.get()
        if teks == self._kata:                # mis. tombol panah / Shift
            return
        self._kata = teks
        if self._debounce is not None:
            self.after_cancel(self._debounce)
        self._debounce = self.after(180, self._render_produk)

    def _enter_cari(self, _event=None) -> None:
        teks = self.cari_entry.get().strip()
        if not teks:
            return
        try:
            produk = self.kasir.produk.by_kode(teks)
            if produk is None:
                hasil = self.kasir.cari_produk(teks, self.kategori_var.get())
                if len(hasil) != 1:
                    raise ValidasiError(
                        f"'{teks}' tidak cocok dengan satu produk. "
                        "Klik produk pada daftar.")
                produk = hasil[0]
            self.kasir.tambah_produk(produk.id)
        except ValidasiError as exc:
            self.status.tampil(str(exc), sukses=False)
            return
        if self._debounce is not None:
            self.after_cancel(self._debounce)
            self._debounce = None
        self.cari_entry.delete(0, "end")
        self.status.tampil(f"{produk.nama} ditambahkan.")
        self._render_keranjang()
        if self._kata:                        # katalog kembali menampilkan semua
            self._render_produk()

    def _muat_produk(self) -> bool:
        """Ambil produk dari database sekali; True bila ada yang berubah."""
        semua = self.kasir.cari_produk("", "")
        sig = tuple(semua)                    # Produk = dataclass beku
        if sig == self._sig_produk:
            return False
        self._sig_produk = sig
        self._semua = semua
        self._kat = {p.id: p.kategori for p in semua}
        return True

    def _filter(self) -> list[Produk]:
        """Saring + urutkan di memori (tanpa query database tiap ketikan)."""
        kata = self.cari_entry.get().strip().lower()
        kat = self.kategori_var.get()
        hasil = [p for p in self._semua
                 if (kat == "Semua" or p.kategori == kat)
                 and (not kata or kata in p.kode.lower()
                      or kata in p.nama.lower())]
        hasil.sort(key=URUTAN[self.urut_var.get()])
        return hasil

    def _render_produk(self) -> None:
        """Bangun ulang katalog sesuai filter. Semua kartu dibuat sekaligus
        (tanpa efek muncul satu per satu), sehingga tampil statis."""
        self._debounce = None
        self._gen += 1
        for w in self.grid_produk.winfo_children():
            w.destroy()
        self._ref = {}
        self._lagi = None
        self.scroll_produk.ke_atas()
        self._kata = self.cari_entry.get()
        self._tampil = self._filter()
        self._dirender = 0
        self._batas = PER_HALAMAN
        if not self._tampil:
            T.lbl(self.grid_produk, "Produk tidak ditemukan.", 13, False,
                  T.MUTED, T.BG, anchor="center").grid(
                row=0, column=0, columnspan=KOLOM_PRODUK, pady=40)
            return
        self._render_lanjut()

    def _render_lanjut(self) -> None:
        """Buat kartu sampai batas halaman (tombol 'tampilkan lebih banyak'
        menaikkan batas)."""
        target = min(len(self._tampil), self._batas)
        for i in range(self._dirender, target):
            self._kartu(i, self._tampil[i])
        self._dirender = target
        if target < len(self._tampil):
            self._tombol_lagi(len(self._tampil) - target)

    def _tombol_lagi(self, sisa: int) -> None:
        self._lagi = T.tombol_teks(
            self.grid_produk, f"Tampilkan lebih banyak ({sisa} lagi)",
            self._muat_lagi)
        self._lagi.grid(row=(self._dirender + KOLOM_PRODUK - 1) // KOLOM_PRODUK,
                        column=0, columnspan=KOLOM_PRODUK, sticky="ew",
                        padx=7, pady=10)

    def _muat_lagi(self) -> None:
        if self._lagi is not None:
            self._lagi.destroy()
            self._lagi = None
        self._batas += PER_HALAMAN
        self._render_lanjut()

    @staticmethod
    def _tombol_kecil(master, teks: str, perintah, ukuran: int = 14) -> tk.Label:
        """Tombol +/− ringan berupa label yang bisa diklik."""
        b = T.lbl(master, teks, ukuran, True, T.TEXT, T.SURFACE, width=2,
                  anchor="center", cursor="hand2", pady=5)
        b.bind("<Button-1>", lambda _e: perintah())
        b.bind("<Enter>", lambda _e: b.configure(bg=T.BORDER))
        b.bind("<Leave>", lambda _e: b.configure(bg=T.SURFACE))
        return b

    def _atur_tombol(self, b: tk.Label, produk_id: int) -> None:
        """Tampilan tombol kartu: 'Tambah' atau 'Ditambahkan (n)'."""
        item = self.kasir.keranjang.items.get(produk_id)
        if item:
            b.normal, b.hover = T.PRIMARY, T.PRIMARY_HOVER
            b.configure(text=f"{T.IK['ok']}  Ditambahkan ({item.qty})",
                        bg=b.normal,
                        fg="white", highlightbackground=T.PRIMARY,
                        highlightcolor=T.PRIMARY)
        else:
            b.normal, b.hover = T.CARD, T.PRIMARY_LIGHT
            b.configure(text=f"{T.IK['tambah']}  Tambah ke Keranjang",
                        bg=b.normal, fg=T.PRIMARY,
                        highlightbackground=T.PRIMARY_SOFT,
                        highlightcolor=T.PRIMARY_SOFT)

    def _kartu(self, i: int, p: Produk) -> None:
        """Kartu produk berisi teks saja (tanpa gambar/thumbnail)."""
        kartu = T.kotak(self.grid_produk)
        kartu.grid(row=i // KOLOM_PRODUK, column=i % KOLOM_PRODUK,
                   sticky="nsew", padx=7, pady=7)
        kartu.grid_columnconfigure(0, weight=1)

        bg, fg = T.warna_kategori(p.kategori)
        info = tk.Frame(kartu, bg=T.CARD)
        info.grid(row=0, column=0, sticky="ew", padx=18, pady=(16, 12))
        info.grid_columnconfigure(0, weight=1)
        T.lbl(info, potong(p.nama, 26), 14, True).grid(
            row=0, column=0, sticky="w")
        T.lbl(info, p.kategori, 9, True, fg, bg, padx=9, pady=2,
              anchor="center").grid(row=0, column=1, sticky="e", padx=(8, 0))
        T.lbl(info, format_rupiah(p.harga), 15, True, T.PRIMARY).grid(
            row=1, column=0, sticky="w", pady=(4, 0))
        if p.stok <= 0:
            teks_stok, warna_stok = f"{T.IK['hapus']} Stok habis", T.DANGER
        elif p.stok <= BATAS_STOK_MENIPIS:
            teks_stok, warna_stok = (f"{T.IK['awas']} Stok menipis: {p.stok}",
                                     T.WARNING)
        else:
            teks_stok, warna_stok = f"Stok {p.stok}", T.MUTED
        T.lbl(info, teks_stok, 10, True, warna_stok).grid(
            row=1, column=1, sticky="e", padx=(8, 0), pady=(4, 0))
        T.lbl(info, p.kode, 10, False, T.MUTED).grid(
            row=2, column=0, sticky="w", pady=(3, 0))

        bawah = tk.Frame(kartu, bg=T.CARD)
        bawah.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 16))
        bawah.grid_columnconfigure(1, weight=1)
        if p.stok <= 0:
            T.lbl(bawah, "Stok Habis", 11, True, T.MUTED, T.SURFACE,
                  anchor="center", pady=10).grid(row=0, column=0,
                                                 columnspan=2, sticky="ew")
            return
        step = tk.Frame(bawah, bg=T.SURFACE)
        step.grid(row=0, column=0, padx=(0, 10))
        lbl = T.lbl(step, str(self._qty.get(p.id, 1)), 12, True, T.TEXT,
                    T.SURFACE, width=3, anchor="center")
        self._tombol_kecil(step, "−", lambda: self._qty_kartu(p, -1, lbl)
                           ).pack(side="left", padx=(4, 0))
        lbl.pack(side="left")
        self._tombol_kecil(step, "+", lambda: self._qty_kartu(p, 1, lbl)
                           ).pack(side="left", padx=(0, 4))
        tombol = T.tombol_teks(bawah, "", lambda: self._tambah(p.id))
        self._atur_tombol(tombol, p.id)
        tombol.grid(row=0, column=1, sticky="ew")
        self._ref[p.id] = (tombol, lbl)

    def _qty_kartu(self, p: Produk, delta: int, lbl) -> None:
        baru = min(max(self._qty.get(p.id, 1) + delta, 1), max(p.stok, 1))
        self._qty[p.id] = baru
        lbl.configure(text=str(baru))

    def _segarkan_kartu(self) -> None:
        """Ubah tombol kartu menjadi 'Ditambahkan (n)' bila sudah di keranjang."""
        for pid, (tombol, _lbl) in self._ref.items():
            self._atur_tombol(tombol, pid)

    def _tambah(self, produk_id: int) -> None:
        try:
            self.kasir.tambah_produk(produk_id, self._qty.get(produk_id, 1))
        except ValidasiError as exc:
            self.status.tampil(str(exc), sukses=False)
            return
        self._qty[produk_id] = 1
        if produk_id in self._ref:
            self._ref[produk_id][1].configure(text="1")
        self._render_keranjang()

    # ================== panel kanan: pesanan ============================
    def _bangun_pesanan(self) -> None:
        panel = ctk.CTkFrame(self, width=392, fg_color=T.CARD, corner_radius=0)
        panel.grid(row=0, column=1, sticky="ns")
        panel.grid_propagate(False)
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(3, weight=1)
        ctk.CTkFrame(panel, width=1, fg_color=T.BORDER, corner_radius=0).place(
            relx=0, rely=0, relheight=1.0, anchor="nw")

        profil = ctk.CTkFrame(panel, fg_color="transparent")
        profil.grid(row=0, column=0, sticky="ew", padx=22, pady=(20, 10))
        avatar = ctk.CTkFrame(profil, width=46, height=46, corner_radius=23,
                              fg_color=T.PRIMARY_SOFT)
        avatar.grid(row=0, column=0, rowspan=2, padx=(0, 12))
        avatar.grid_propagate(False)
        ctk.CTkLabel(avatar, text=T.inisial(self.kasir.kasir),
                     font=T.font(15, True), text_color=T.PRIMARY_HOVER
                     ).place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(profil, text=self.kasir.kasir, font=T.font(14, True),
                     text_color=T.TEXT, anchor="w").grid(row=0, column=1,
                                                         sticky="w")
        ctk.CTkLabel(profil, text=NAMA_TOKO, font=T.font(11),
                     text_color=T.MUTED, anchor="w").grid(row=1, column=1,
                                                          sticky="w")

        judul = ctk.CTkFrame(panel, fg_color="transparent")
        judul.grid(row=1, column=0, sticky="ew", padx=22, pady=(6, 8))
        judul.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(judul, text=f"{T.IK['kasir']}  Keranjang",
                     font=T.font(20, True),
                     text_color=T.TEXT).grid(row=0, column=0, sticky="w")
        self.jumlah_lbl = ctk.CTkLabel(judul, text="0 item", font=T.font(12),
                                       text_color=T.MUTED)
        self.jumlah_lbl.grid(row=0, column=1, padx=(0, 8))
        ctk.CTkButton(judul, text=f"{T.IK['hapus']} Kosongkan", width=104,
                      height=26,
                      fg_color="transparent", hover_color=T.DANGER_LIGHT,
                      text_color=T.DANGER, font=T.font(12, True),
                      corner_radius=13, command=self._kosongkan
                      ).grid(row=0, column=2)

        metode = ctk.CTkFrame(panel, fg_color="transparent")
        metode.grid(row=2, column=0, sticky="w", padx=22, pady=(0, 8))
        for nama in METODE_BAYAR:
            ikon = {"Tunai": T.IK["uang"], "QRIS": T.IK["qris"],
                    "Debit": T.IK["debit"]}.get(nama, "")
            b = T.chip(metode, f"{ikon}  {nama}".strip(),
                       nama == self.metode_var.get(),
                       lambda n=nama: self._ganti_metode(n), tinggi=32,
                       width=100)
            b.pack(side="left", padx=(0, 8))
            self._chip_metode[nama] = b

        self.scroll_item = T.ScrollFrame(panel, bg=T.CARD)
        self.scroll_item.grid(row=3, column=0, sticky="nsew", padx=10)
        self.daftar_item = self.scroll_item.isi
        self.daftar_item.grid_columnconfigure(0, weight=1)

        bawah = ctk.CTkFrame(panel, fg_color="transparent")
        bawah.grid(row=4, column=0, sticky="ew", padx=22, pady=(4, 20))
        bawah.grid_columnconfigure(0, weight=1)
        self._bangun_ringkasan(bawah)

    def _bangun_ringkasan(self, bawah) -> None:
        tabel = ctk.CTkFrame(bawah, fg_color="transparent")
        tabel.grid(row=0, column=0, sticky="ew")
        tabel.grid_columnconfigure(1, weight=1)

        def baris(r, teks):
            ctk.CTkLabel(tabel, text=teks, font=T.font(13), text_color=T.MUTED,
                         anchor="w").grid(row=r, column=0, sticky="w", pady=2)
            nilai = ctk.CTkLabel(tabel, text="Rp 0", font=T.font(13, True),
                                 text_color=T.TEXT, anchor="e")
            nilai.grid(row=r, column=2, sticky="e", pady=2)
            return nilai

        self.subtotal_lbl = baris(0, "Subtotal")
        ctk.CTkLabel(tabel, text="Diskon (%)", font=T.font(13),
                     text_color=T.MUTED, anchor="w").grid(
            row=1, column=0, sticky="w", pady=2)
        self.diskon_entry = T.entri(tabel, textvariable=self.diskon_var,
                                    width=60, height=28, justify="center")
        self.diskon_entry.grid(row=1, column=1, sticky="w", padx=10)
        self.diskon_lbl = ctk.CTkLabel(tabel, text="- Rp 0", font=T.font(13, True),
                                       text_color=T.TEXT, anchor="e")
        self.diskon_lbl.grid(row=1, column=2, sticky="e", pady=2)
        self.pajak_lbl = baris(2, f"PPN {PPN_PERSEN}%")

        ctk.CTkFrame(bawah, height=1, fg_color=T.BORDER).grid(
            row=1, column=0, sticky="ew", pady=8)
        total = ctk.CTkFrame(bawah, fg_color="transparent")
        total.grid(row=2, column=0, sticky="ew")
        total.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(total, text="Total", font=T.font(14), text_color=T.MUTED
                     ).grid(row=0, column=0, sticky="w")
        self.total_lbl = ctk.CTkLabel(total, text="Rp 0", font=T.font(26, True),
                                      text_color=T.PRIMARY)
        self.total_lbl.grid(row=0, column=1, sticky="e")

        self.bayar_entry = T.entri(bawah, "Uang diterima (Rp)", height=42,
                                   corner_radius=21)
        self.bayar_entry.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        self.bayar_entry.bind("<Return>", lambda _e: self._bayar())
        self.bayar_entry.bind("<KeyRelease>", lambda _e: self._hitung())

        cepat = ctk.CTkFrame(bawah, fg_color="transparent")
        cepat.grid(row=4, column=0, sticky="ew", pady=6)
        self.tombol_cepat = []
        for c in range(4):
            cepat.grid_columnconfigure(c, weight=1, uniform="cepat")
        for c, (teks, nominal) in enumerate(
                (("Uang Pas", None), ("20rb", 20_000), ("50rb", 50_000),
                 ("100rb", 100_000))):
            b = T.tombol_netral(cepat, teks,
                                lambda n=nominal: self._uang_cepat(n),
                                tinggi=30)
            b.grid(row=0, column=c, sticky="ew", padx=2)
            self.tombol_cepat.append(b)

        self.kembali_lbl = ctk.CTkLabel(bawah, text="Kembalian: -",
                                        font=T.font(14, True),
                                        text_color=T.MUTED, anchor="w")
        self.kembali_lbl.grid(row=5, column=0, sticky="w", pady=(0, 8))

        self.bayar_btn = T.tombol(bawah, f"{T.IK['ok']}  Bayar Sekarang", self._bayar,
                                  tinggi=52, font=T.font(16, True))
        self.bayar_btn.grid(row=6, column=0, sticky="ew")

    # ================== render keranjang ================================
    def _render_keranjang(self, paksa: bool = True) -> None:
        items = self.kasir.keranjang.daftar()
        sig = tuple((it.produk_id, it.nama, it.harga, it.qty) for it in items)
        if not paksa and sig == self._sig_keranjang:
            return                            # keranjang sama: tidak perlu digambar
        self._sig_keranjang = sig
        for w in self.daftar_item.winfo_children():
            w.destroy()
        self.jumlah_lbl.configure(text=f"{self.kasir.keranjang.jumlah_qty} item")
        if not items:
            T.lbl(self.daftar_item, "Keranjang kosong\nPilih produk di sebelah kiri",
                  13, False, T.MUTED, T.CARD, justify="center",
                  anchor="center").grid(row=0, column=0, pady=40)
        for i, it in enumerate(items):
            self._baris_item(i, it)
        self._segarkan_kartu()
        self._hitung()

    def _baris_item(self, i: int, it) -> None:
        r = tk.Frame(self.daftar_item, bg=T.CARD)
        r.grid(row=i, column=0, sticky="ew", pady=6, padx=8)
        r.grid_columnconfigure(0, weight=1)
        T.lbl(r, potong(it.nama, 28), 12, True).grid(row=0, column=0,
                                                     sticky="w")
        hapus = T.lbl(r, "✕", 11, True, T.DANGER, T.CARD, width=2,
                      anchor="center", cursor="hand2")
        hapus.bind("<Button-1>", lambda _e, p=it.produk_id: self._hapus(p))
        hapus.bind("<Enter>", lambda _e: hapus.configure(bg=T.DANGER_LIGHT))
        hapus.bind("<Leave>", lambda _e: hapus.configure(bg=T.CARD))
        hapus.grid(row=0, column=1)

        bawah = tk.Frame(r, bg=T.CARD)
        bawah.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        bawah.grid_columnconfigure(0, weight=1)
        T.lbl(bawah, format_rupiah(it.subtotal), 12, True, T.PRIMARY).grid(
            row=0, column=0, sticky="w")
        step = tk.Frame(bawah, bg=T.SURFACE)
        step.grid(row=0, column=1, sticky="e")
        self._tombol_kecil(
            step, "−", lambda p=it.produk_id, q=it.qty: self._ubah(p, q - 1),
            13).pack(side="left", padx=(4, 0))
        T.lbl(step, str(it.qty), 12, True, T.TEXT, T.SURFACE, width=3,
              anchor="center").pack(side="left")
        self._tombol_kecil(
            step, "+", lambda p=it.produk_id, q=it.qty: self._ubah(p, q + 1),
            13).pack(side="left", padx=(0, 4))

    def _ubah(self, produk_id: int, qty: int) -> None:
        try:
            self.kasir.ubah_qty(produk_id, qty)
        except ValidasiError as exc:
            self.status.tampil(str(exc), sukses=False)
        self._render_keranjang()

    def _hapus(self, produk_id: int) -> None:
        self.kasir.hapus_item(produk_id)
        self._render_keranjang()

    def _kosongkan(self) -> None:
        if self.kasir.keranjang.kosong:
            return
        if messagebox.askyesno("Kosongkan Keranjang",
                               "Hapus semua item dari keranjang ini?"):
            self.kasir.kosongkan()
            self._render_keranjang()

    # ================== hitung & bayar ==================================
    def _diskon_persen(self) -> int:
        try:
            nilai = self.kasir.parse_diskon(self.diskon_var.get())
            self.diskon_entry.configure(fg_color=T.SURFACE)
            return nilai
        except ValidasiError:
            self.diskon_entry.configure(fg_color=T.DANGER_LIGHT)
            raise

    def _hitung(self) -> None:
        try:
            persen = self._diskon_persen()
        except ValidasiError:
            persen = 0
        r = self.kasir.ringkasan(persen)
        self.subtotal_lbl.configure(text=format_rupiah(r.subtotal))
        self.diskon_lbl.configure(text=f"- {format_rupiah(r.diskon)}")
        self.pajak_lbl.configure(text=format_rupiah(r.pajak))
        self.total_lbl.configure(text=format_rupiah(r.total))

        if self.metode_var.get() != "Tunai":
            if self.bayar_entry.get() != str(r.total):
                self._tulis_bayar(str(r.total))
            self.kembali_lbl.configure(text="Pembayaran non-tunai: uang pas",
                                       text_color=T.MUTED)
            return
        try:
            bayar = parse_angka(self.bayar_entry.get(), "Uang bayar")
        except ValidasiError:
            self.kembali_lbl.configure(text="Kembalian: -", text_color=T.MUTED)
            return
        selisih = bayar - r.total
        if r.total == 0:
            self.kembali_lbl.configure(text="Kembalian: -", text_color=T.MUTED)
        elif selisih >= 0:
            self.kembali_lbl.configure(
                text=f"Kembalian: {format_rupiah(selisih)}",
                text_color=T.SUCCESS)
        else:
            self.kembali_lbl.configure(
                text=f"Kurang: {format_rupiah(-selisih)}", text_color=T.DANGER)

    def _ganti_metode(self, metode: str) -> None:
        tunai = metode == "Tunai"
        status = "normal" if tunai else "disabled"
        self.metode_var.set(metode)
        for nama, b in self._chip_metode.items():
            T.gaya_chip(b, nama == metode)
        self._tulis_bayar("")
        for b in self.tombol_cepat:
            b.configure(state=status)
        self._hitung()

    def _tulis_bayar(self, teks: str) -> None:
        """Isi kolom uang bayar (kolom dikunci untuk metode non-tunai)."""
        self.bayar_entry.configure(state="normal")
        self.bayar_entry.delete(0, "end")
        if teks:
            self.bayar_entry.insert(0, teks)
        if self.metode_var.get() != "Tunai":
            self.bayar_entry.configure(state="disabled")

    def _uang_cepat(self, nominal) -> None:
        if nominal is None:
            persen = 0
            try:
                persen = self._diskon_persen()
            except ValidasiError:
                pass
            nominal = self.kasir.ringkasan(persen).total
        self._tulis_bayar(str(nominal))
        self._hitung()

    def _bayar(self) -> None:
        if self._sedang_bayar:
            return
        self._sedang_bayar = True
        try:
            try:
                persen = self._diskon_persen()
                tid = self.kasir.checkout(self.metode_var.get(), persen,
                                          self.bayar_entry.get())
            except ValidasiError as exc:
                messagebox.showwarning("Pembayaran Gagal", str(exc))
                return
            self._selesai_bayar(tid)
        finally:
            self._sedang_bayar = False

    def _selesai_bayar(self, transaksi_id: int) -> None:
        struk = self.laporan.buat_struk(transaksi_id)
        try:
            path = self.laporan.simpan_struk(transaksi_id)
            ket = f"Struk tersimpan di {path.name}"
        except OSError:
            ket = "Struk tidak dapat disimpan ke berkas."
        self.diskon_var.set("0")
        self._tulis_bayar("")
        self._render_keranjang()
        self._muat_produk()               # stok berubah setelah transaksi
        self._render_produk()
        StrukDialog(self.winfo_toplevel(), struk, ket)
        self.cari_entry.focus_set()

    # ================== siklus halaman ==================================
    def refresh(self) -> None:
        """Dipanggil setiap tab Kasir dibuka. Hanya bekerja bila ada yang
        berubah (produk diubah di tab lain, stok berkurang, dst.), sehingga
        berpindah tab terasa instan."""
        t = time.perf_counter()
        self.kasir.sinkronkan()
        t = T.catat("kasir: sinkronkan keranjang", t)
        berubah = self._muat_produk()
        t = T.catat("kasir: muat produk (DB)", t)
        daftar = sorted({p.kategori for p in self._semua})
        if self.kategori_var.get() not in ["Semua"] + daftar:
            self.kategori_var.set("Semua")
            berubah = True
        self._bangun_chip(daftar)
        t = T.catat("kasir: chip kategori", t)
        if berubah or self._tampil is None:
            self._render_produk()
            t = T.catat("kasir: bangun kartu katalog", t)
        self._render_keranjang(paksa=False)
        t = T.catat("kasir: render keranjang", t)
        self.cari_entry.focus_set()
