"""Halaman manajemen produk: tabel + formulir tambah/ubah/hapus."""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
from typing import Optional

import customtkinter as ctk

from Config.Settings import (BATAS_STOK_MENIPIS, KATEGORI_DEFAULT,
                             format_rupiah)
from Controllers.ProdukController import ProdukController
from Model.Errors import ValidasiError
from Views import Theme as T

KOLOM = [("kode", "Kode", 110, "w"), ("nama", "Nama Produk", 240, "w"),
         ("kategori", "Kategori", 120, "w"), ("harga", "Harga", 120, "e"),
         ("stok", "Stok", 70, "center"), ("status", "Status", 120, "center")]
JUDUL_BARU = f"{T.IK['tambah']}  Produk Baru"
JUDUL_UBAH = f"{T.IK['ubah']}  Ubah Produk"


def status_stok(stok: int) -> tuple[str, str]:
    """Teks status + tag warna baris untuk jumlah stok."""
    if stok <= 0:
        return f"{T.IK['hapus']} Habis", "habis"
    if stok <= BATAS_STOK_MENIPIS:
        return f"{T.IK['awas']} Menipis", "menipis"
    return f"{T.IK['ok']} Aman", ""


class ProdukView(T.Halaman):
    def __init__(self, master, produk: ProdukController) -> None:
        super().__init__(master)
        self.produk = produk
        self._id_terpilih: Optional[int] = None
        self._debounce = None
        self._mengisi_form = False
        self.kategori_var = tk.StringVar(value="Semua")

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)
        self.grid_rowconfigure(0, weight=1)
        self._bangun_tabel()
        self._bangun_form()

    # ================== tabel ===========================================
    def _bangun_tabel(self) -> None:
        kiri = ctk.CTkFrame(self, fg_color="transparent")
        kiri.grid(row=0, column=0, sticky="nsew", padx=(28, 10), pady=24)
        kiri.grid_columnconfigure(0, weight=1)
        kiri.grid_rowconfigure(2, weight=1)

        T.judul_halaman(kiri, "Manajemen Produk",
                        "Tambah, ubah, dan hapus data produk",
                        glyph=T.IK["produk"]).grid(row=0, column=0, sticky="w", pady=(0, 12))

        bar = ctk.CTkFrame(kiri, fg_color="transparent")
        bar.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        bar.grid_columnconfigure(0, weight=1)
        self.cari_entry = T.entri(bar, f"{T.IK['cari']}  Cari kode atau nama produk…",
                                  height=42)
        self.cari_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.cari_entry.bind("<KeyRelease>", self._cari_berubah)
        self.kategori_menu = ctk.CTkOptionMenu(
            bar, values=["Semua"], variable=self.kategori_var,
            command=lambda _v: self._muat_tabel(), width=170, height=42,
            corner_radius=10, fg_color="white", button_color=T.PRIMARY,
            button_hover_color=T.PRIMARY_HOVER, text_color=T.TEXT,
            dropdown_fg_color="white", dropdown_text_color=T.TEXT,
            dropdown_hover_color=T.PRIMARY_LIGHT, font=T.font(13))
        self.kategori_menu.grid(row=0, column=1)

        kotak = T.kartu(kiri)
        kotak.grid(row=2, column=0, sticky="nsew")
        kotak.grid_columnconfigure(0, weight=1)
        kotak.grid_rowconfigure(0, weight=1)
        bingkai, self.tree = T.buat_tabel(kotak, KOLOM)
        bingkai.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        self.tree.bind("<<TreeviewSelect>>", self._dipilih)

        self.info_lbl = ctk.CTkLabel(kiri, text="", font=T.font(12),
                                     text_color=T.MUTED, anchor="w")
        self.info_lbl.grid(row=3, column=0, sticky="w", pady=(6, 0))

    def _cari_berubah(self, _event=None) -> None:
        if self._debounce is not None:
            self.after_cancel(self._debounce)
        self._debounce = self.after(180, self._muat_tabel)

    def _muat_tabel(self, pilih_id: Optional[int] = None) -> None:
        self._debounce = None
        data = self.produk.daftar(self.cari_entry.get(), self.kategori_var.get())
        self._mengisi_form = True      # cegah event pilih saat tabel dibangun ulang
        try:
            self.tree.delete(*self.tree.get_children())
            for i, p in enumerate(data):
                teks_status, tag_status = status_stok(p.stok)
                tags = []
                if i % 2:
                    tags.append("ganjil")
                if tag_status:
                    tags.append(tag_status)
                self.tree.insert("", "end", iid=str(p.id), tags=tuple(tags),
                                 values=(T.pad(p.kode), p.nama, p.kategori,
                                         format_rupiah(p.harga), p.stok,
                                         teks_status))
            target = pilih_id if pilih_id is not None else self._id_terpilih
            if target is not None and self.tree.exists(str(target)):
                self.tree.selection_set(str(target))
                self.tree.see(str(target))
        finally:
            self._mengisi_form = False
        T.atur_kosong(self.tree, "" if data else
                      f"{T.IK['cari']}\nProduk tidak ditemukan.")
        self.info_lbl.configure(
            text=f"{len(data)} produk  •  {T.IK['awas']} menipis = stok ≤ "
                 f"{BATAS_STOK_MENIPIS}  •  {T.IK['hapus']} habis = stok 0")

    def _dipilih(self, _event=None) -> None:
        if self._mengisi_form:
            return
        pilihan = self.tree.selection()
        if not pilihan:
            return
        p = self.produk.model.by_id(int(pilihan[0]))
        if p is None:
            self._muat_tabel()
            return
        self._id_terpilih = p.id
        self._isi_form(p.kode, p.nama, p.kategori, str(p.harga), str(p.stok))
        self.judul_form.configure(text=JUDUL_UBAH)
        self.hapus_btn.configure(state="normal")

    # ================== formulir ========================================
    def _bangun_form(self) -> None:
        panel = T.kartu(self, width=360)
        panel.grid(row=0, column=1, sticky="ns", padx=(10, 28), pady=24)
        panel.grid_propagate(False)
        panel.grid_columnconfigure(0, weight=1)

        self.judul_form = ctk.CTkLabel(panel, text=JUDUL_BARU,
                                       font=T.font(18, True), text_color=T.TEXT)
        self.judul_form.grid(row=0, column=0, sticky="w", padx=22, pady=(20, 8))

        def label(r, teks):
            ctk.CTkLabel(panel, text=teks, font=T.font(12, True),
                         text_color=T.MUTED, anchor="w").grid(
                row=r, column=0, sticky="w", padx=22, pady=(8, 2))

        label(1, f"{T.IK['kode']}  Kode Produk")
        self.kode_entry = T.entri(panel, "mis. MKN-001")
        self.kode_entry.grid(row=2, column=0, sticky="ew", padx=22)
        label(3, f"{T.IK['ubah']}  Nama Produk")
        self.nama_entry = T.entri(panel, "mis. Nasi Goreng")
        self.nama_entry.grid(row=4, column=0, sticky="ew", padx=22)
        label(5, f"{T.IK['kategori']}  Kategori")
        self.kategori_box = ctk.CTkComboBox(
            panel, values=list(KATEGORI_DEFAULT), height=40, corner_radius=10,
            border_width=1, border_color=T.BORDER, fg_color="white",
            button_color=T.PRIMARY, button_hover_color=T.PRIMARY_HOVER,
            text_color=T.TEXT, dropdown_fg_color="white",
            dropdown_text_color=T.TEXT, dropdown_hover_color=T.PRIMARY_LIGHT,
            font=T.font(13))
        self.kategori_box.grid(row=6, column=0, sticky="ew", padx=22)
        self.kategori_box.set("")
        label(7, f"{T.IK['uang']}  Harga (Rp)")
        self.harga_entry = T.entri(panel, "mis. 15000")
        self.harga_entry.grid(row=8, column=0, sticky="ew", padx=22)
        label(9, f"{T.IK['tabel']}  Stok")
        self.stok_entry = T.entri(panel, "mis. 25")
        self.stok_entry.grid(row=10, column=0, sticky="ew", padx=22)

        self.status = T.LabelStatus(panel, wraplength=300)
        self.status.grid(row=11, column=0, sticky="ew", padx=22, pady=(12, 4))

        T.tombol(panel, f"{T.IK['ok']}  Simpan", self._simpan, tinggi=44).grid(
            row=12, column=0, sticky="ew", padx=22, pady=(4, 6))
        T.tombol_netral(panel, f"{T.IK['tambah']}  Produk Baru / Bersihkan",
                        self._baru,
                        tinggi=40).grid(row=13, column=0, sticky="ew",
                                        padx=22, pady=6)
        self.hapus_btn = T.tombol(panel, f"{T.IK['hapus']}  Hapus Produk",
                                  self._hapus,
                                  warna=T.DANGER, hover=T.DANGER_HOVER,
                                  tinggi=40, state="disabled")
        self.hapus_btn.grid(row=14, column=0, sticky="ew", padx=22, pady=(6, 20))

        for e in (self.kode_entry, self.nama_entry, self.harga_entry,
                  self.stok_entry):
            e.bind("<Return>", lambda _e: self._simpan())

    def _isi_form(self, kode: str, nama: str, kategori: str, harga: str,
                  stok: str) -> None:
        for entry, teks in ((self.kode_entry, kode), (self.nama_entry, nama),
                            (self.harga_entry, harga), (self.stok_entry, stok)):
            entry.delete(0, "end")
            if teks:
                entry.insert(0, teks)
        self.kategori_box.set(kategori)

    def _baru(self) -> None:
        self._id_terpilih = None
        self._mengisi_form = True
        try:
            self.tree.selection_remove(*self.tree.selection())
        finally:
            self._mengisi_form = False
        self._isi_form("", "", "", "", "")
        self.judul_form.configure(text=JUDUL_BARU)
        self.hapus_btn.configure(state="disabled")
        self.kode_entry.focus_set()

    def _simpan(self) -> None:
        sedang_ubah = self._id_terpilih is not None
        try:
            pid = self.produk.simpan(
                self.kode_entry.get(), self.nama_entry.get(),
                self.kategori_box.get(), self.harga_entry.get(),
                self.stok_entry.get(), self._id_terpilih)
        except ValidasiError as exc:
            self.status.tampil(str(exc), sukses=False, ms=6000)
            return
        self._segarkan_kategori()
        if sedang_ubah:
            self._muat_tabel(pilih_id=pid)
            self._dipilih()
            self.status.tampil("Perubahan produk disimpan.")
        else:
            self._baru()
            self._muat_tabel()
            self.status.tampil("Produk baru berhasil ditambahkan.")

    def _hapus(self) -> None:
        if self._id_terpilih is None:
            self.status.tampil("Pilih produk pada tabel terlebih dahulu.",
                               sukses=False)
            return
        p = self.produk.model.by_id(self._id_terpilih)
        nama = p.nama if p else "produk ini"
        if not messagebox.askyesno(
                "Konfirmasi Hapus",
                f"Hapus produk '{nama}'?\n\nRiwayat transaksi tetap tersimpan."):
            return
        try:
            self.produk.hapus(self._id_terpilih)
        except ValidasiError as exc:
            self.status.tampil(str(exc), sukses=False)
            self._muat_tabel()
            return
        self._baru()
        self._segarkan_kategori()
        self._muat_tabel()
        self.status.tampil(f"'{nama}' telah dihapus.")

    # ================== siklus halaman ==================================
    def _segarkan_kategori(self) -> None:
        daftar = sorted(set(KATEGORI_DEFAULT) | set(self.produk.kategori()))
        self.kategori_box.configure(values=daftar)
        filter_ = ["Semua"] + self.produk.kategori()
        self.kategori_menu.configure(values=filter_)
        if self.kategori_var.get() not in filter_:
            self.kategori_var.set("Semua")

    def refresh(self) -> None:
        self._segarkan_kategori()
        self._muat_tabel()
