"""Halaman dashboard: ringkasan penjualan hari ini, tren, terlaris, stok."""
from __future__ import annotations

import math
import tkinter as tk
from datetime import datetime
from typing import Callable, Optional

import customtkinter as ctk

from Config.Settings import BATAS_STOK_MENIPIS, format_rupiah
from Controllers.LaporanController import LaporanController
from Views import Theme as T

NAMA_HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
HARI_PENDEK = ("Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min")
NAMA_BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
              "Agustus", "September", "Oktober", "November", "Desember")

MAKS_TERLARIS = 5
MAKS_MENIPIS = 5
# ruang di dalam kanvas grafik
PAD_KIRI, PAD_KANAN, PAD_ATAS, PAD_BAWAH = 46, 14, 30, 42


def tanggal_indonesia(d: datetime) -> str:
    return f"{NAMA_HARI[d.weekday()]}, {d.day} {NAMA_BULAN[d.month - 1]} {d.year}"


def salam(d: datetime) -> str:
    if d.hour < 11:
        return "Selamat pagi"
    if d.hour < 15:
        return "Selamat siang"
    if d.hour < 18:
        return "Selamat sore"
    return "Selamat malam"


def skala_sumbu(maks: int, garis: int = 4) -> float:
    """Langkah sumbu-Y yang 'bulat' (1, 2, 2,5, 5 x 10^n) agar garis bantu
    jatuh pada angka yang mudah dibaca. ``langkah * garis >= maks``."""
    if maks <= 0:
        return 25_000
    mentah = maks / garis
    pangkat = 10 ** math.floor(math.log10(mentah))
    for k in (1, 2, 2.5, 5, 10):
        if mentah <= k * pangkat:
            return k * pangkat
    return 10 * pangkat


def label_sumbu(n: float) -> str:
    """0 -> '0', 25000 -> '25rb', 2500 -> '2,5rb', 1500000 -> '1,5jt'."""
    if n >= 1_000_000:
        angka, satuan = n / 1_000_000, "jt"
    elif n >= 1_000:
        angka, satuan = n / 1_000, "rb"
    else:
        return str(int(n))
    return f"{angka:g}{satuan}".replace(".", ",")


def banding_kemarin(hari_ini: int, kemarin: int) -> tuple[str, str]:
    """Teks + warna perbandingan pendapatan hari ini dengan kemarin."""
    if kemarin > 0:
        persen = round((hari_ini - kemarin) * 100 / kemarin)
        if persen >= 0:
            return f"\u25B2 {persen}% dari kemarin", T.SUCCESS
        return f"\u25BC {abs(persen)}% dari kemarin", T.DANGER
    if hari_ini > 0:
        return "Kemarin belum ada penjualan", T.MUTED
    return "Belum ada penjualan hari ini", T.MUTED


def gambar_batang(k: tk.Canvas, x0: float, y0: float, x1: float,
                  dasar: float, r: float, warna: str) -> None:
    """Batang dengan sudut atas membulat."""
    if dasar - y0 <= 2 * r:
        k.create_rectangle(x0, y0, x1, dasar, fill=warna, outline="")
        return
    k.create_rectangle(x0, y0 + r, x1, dasar, fill=warna, outline="")
    k.create_rectangle(x0 + r, y0, x1 - r, y0 + r, fill=warna, outline="")
    k.create_oval(x0, y0, x0 + 2 * r, y0 + 2 * r, fill=warna, outline="")
    k.create_oval(x1 - 2 * r, y0, x1, y0 + 2 * r, fill=warna, outline="")


class KartuStatistik(ctk.CTkFrame):
    """Kartu angka: ikon berwarna, judul, nilai besar, dan keterangan kecil."""

    def __init__(self, master, judul: str, glyph: str, warna: str,
                 latar: str) -> None:
        super().__init__(master, fg_color=T.CARD, corner_radius=16,
                         border_width=1, border_color=T.BORDER)
        self.grid_columnconfigure(1, weight=1)
        ikon = ctk.CTkFrame(self, width=48, height=48, corner_radius=14,
                            fg_color=latar)
        ikon.grid(row=0, column=0, rowspan=3, padx=(18, 14), pady=18,
                  sticky="n")
        ikon.grid_propagate(False)
        tk.Label(ikon, text=glyph, font=(T.FONT_IKON, 16, "bold"), fg=warna,
                 bg=latar, bd=0, highlightthickness=0).place(
            relx=0.5, rely=0.5, anchor="center")
        T.lbl(self, judul, 11, False, T.MUTED).grid(
            row=0, column=1, sticky="w", padx=(0, 16), pady=(18, 0))
        self.nilai = T.lbl(self, "-", 22, True)
        self.nilai.grid(row=1, column=1, sticky="w", padx=(0, 16))
        self.sub = T.lbl(self, "", 10, False, T.MUTED)
        self.sub.grid(row=2, column=1, sticky="w", padx=(0, 16), pady=(0, 18))

    def set(self, nilai: str, sub: str = "", warna_sub: str = T.MUTED) -> None:
        self.nilai.configure(text=nilai)
        self.sub.configure(text=sub, fg=warna_sub)


class DashboardView(T.Halaman):
    def __init__(self, master, laporan: LaporanController,
                 nama_kasir: str = "Kasir",
                 buka_kasir: Optional[Callable[[], None]] = None) -> None:
        super().__init__(master)
        self.laporan = laporan
        self.nama_kasir = nama_kasir
        self._tren: list[tuple[str, int]] = []
        self._sorot: Optional[int] = None      # batang yang sedang di-hover
        self._job_gambar = None
        self._sig: Optional[tuple] = None      # penanda data terakhir

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self._bangun_kepala(buka_kasir)
        self._bangun_statistik()

        bawah = ctk.CTkFrame(self, fg_color="transparent")
        bawah.grid(row=2, column=0, sticky="nsew", padx=28, pady=(16, 24))
        bawah.grid_columnconfigure(0, weight=3, uniform="b")
        bawah.grid_columnconfigure(1, weight=2, uniform="b")
        bawah.grid_rowconfigure(0, weight=1)
        self._bangun_grafik(bawah)

        kolom = ctk.CTkFrame(bawah, fg_color="transparent")
        kolom.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        kolom.grid_columnconfigure(0, weight=1)
        kolom.grid_rowconfigure(0, weight=1)
        kolom.grid_rowconfigure(1, weight=1)
        self._bangun_terlaris(kolom)
        self._bangun_menipis(kolom)

    # ================== bagian-bagian layar =============================
    def _bangun_kepala(self, buka_kasir) -> None:
        kepala = ctk.CTkFrame(self, fg_color="transparent")
        kepala.grid(row=0, column=0, sticky="ew", padx=28, pady=(24, 14))
        kepala.grid_columnconfigure(0, weight=1)
        judul = T.judul_halaman(kepala, "Dashboard", "",
                                glyph=T.IK["dashboard"])
        judul.grid(row=0, column=0, sticky="w")
        self.sub = judul.sub
        aksi = ctk.CTkFrame(kepala, fg_color="transparent")
        aksi.grid(row=0, column=1, sticky="e")
        T.tombol_netral(aksi, f"{T.IK['muat']}  Muat Ulang",
                        lambda: self.refresh(paksa=True), tinggi=40,
                        width=132).pack(side="left", padx=(0, 10))
        if buka_kasir is not None:
            T.tombol(aksi, f"{T.IK['kasir']}  Buka Kasir  \u2192", buka_kasir,
                     tinggi=40, width=170).pack(side="left")

    def _bangun_statistik(self) -> None:
        baris = ctk.CTkFrame(self, fg_color="transparent")
        baris.grid(row=1, column=0, sticky="ew", padx=28)
        self.stat: dict[str, KartuStatistik] = {}
        daftar = (
            ("pendapatan", "Pendapatan Hari Ini", T.IK["uang"], T.PRIMARY,
             T.PRIMARY_LIGHT),
            ("jumlah", "Jumlah Transaksi", T.IK["transaksi"], T.SUCCESS,
             "#EAF8EE"),
            ("item", "Item Terjual", T.IK["tabel"], T.WARNING,
             T.WARNING_LIGHT),
            ("produk", "Total Produk", T.IK["kasir"], T.INFO, "#E8F1FF"),
        )
        for i, (kunci, judul, glyph, warna, latar) in enumerate(daftar):
            baris.grid_columnconfigure(i, weight=1, uniform="stat")
            k = KartuStatistik(baris, judul, glyph, warna, latar)
            k.grid(row=0, column=i, sticky="ew",
                   padx=(0 if i == 0 else 8, 0 if i == 3 else 8))
            self.stat[kunci] = k

    def _bangun_grafik(self, bawah) -> None:
        kartu = T.kartu(bawah, corner_radius=16)
        kartu.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        kartu.grid_columnconfigure(0, weight=1)
        kartu.grid_rowconfigure(1, weight=1)
        kepala = tk.Frame(kartu, bg=T.CARD)
        kepala.grid(row=0, column=0, sticky="ew", padx=22, pady=(18, 0))
        T.judul_kartu(kepala, T.IK["grafik"],
                      "Pendapatan 7 Hari Terakhir").pack(anchor="w")
        self.ringkas_tren = T.lbl(kepala, "", 10, False, T.MUTED)
        self.ringkas_tren.pack(anchor="w", pady=(2, 0))
        self.kanvas = tk.Canvas(kartu, bg=T.CARD, highlightthickness=0)
        self.kanvas.grid(row=1, column=0, sticky="nsew", padx=14,
                         pady=(8, 14))
        self.kanvas.bind("<Configure>", lambda _e: self._jadwalkan_gambar())
        self.kanvas.bind("<Motion>", self._gerak)
        self.kanvas.bind("<Leave>", self._keluar)

    def _bangun_terlaris(self, kolom) -> None:
        k = T.kartu(kolom, corner_radius=16)
        k.grid(row=0, column=0, sticky="nsew", pady=(0, 8))
        k.grid_columnconfigure(0, weight=1)
        T.judul_kartu(k, T.IK["bintang"], "Produk Terlaris", T.WARNING,
                      T.WARNING_LIGHT).grid(
            row=0, column=0, sticky="w", padx=22, pady=(18, 10))
        self.kosong_terlaris = T.lbl(k, "Belum ada penjualan.", 11, False,
                                     T.MUTED)
        self._baris_terlaris = []
        for rank in range(1, MAKS_TERLARIS + 1):
            r = tk.Frame(k, bg=T.CARD)
            r.grid(row=rank, column=0, sticky="ew", padx=22, pady=(0, 9))
            r.grid_columnconfigure(1, weight=1)
            utama = rank == 1
            badge = T.lbl(r, str(rank), 10, True,
                          "white" if utama else T.PRIMARY,
                          T.PRIMARY if utama else T.PRIMARY_LIGHT,
                          width=3, pady=3, anchor="center")
            badge.grid(row=0, column=0, rowspan=2, sticky="n", padx=(0, 10))
            nama = T.lbl(r, "", 11, True)
            nama.grid(row=0, column=1, sticky="w")
            qty = T.lbl(r, "", 10, False, T.MUTED)
            qty.grid(row=0, column=2, sticky="e")
            jalur = tk.Frame(r, bg=T.SURFACE, height=6)
            jalur.grid(row=1, column=1, columnspan=2, sticky="ew",
                       pady=(5, 0))
            isi = tk.Frame(jalur, bg=T.PRIMARY)
            isi.place(x=0, y=0, relheight=1.0, relwidth=0.0)
            r.grid_remove()
            self._baris_terlaris.append((r, nama, qty, isi))
        tk.Frame(k, bg=T.CARD, height=6).grid(row=MAKS_TERLARIS + 1,
                                              column=0)

    def _bangun_menipis(self, kolom) -> None:
        k = T.kartu(kolom, corner_radius=16)
        k.grid(row=1, column=0, sticky="nsew", pady=(8, 0))
        k.grid_columnconfigure(0, weight=1)
        T.judul_kartu(k, T.IK["awas"],
                      f"Stok Menipis (\u2264 {BATAS_STOK_MENIPIS})",
                      T.DANGER, T.DANGER_LIGHT).grid(
            row=0, column=0, sticky="w", padx=22, pady=(18, 10))
        self.kosong_menipis = T.lbl(k, "\u2713  Semua stok aman.", 11, True,
                                    T.SUCCESS)
        self._baris_menipis = []
        for i in range(MAKS_MENIPIS):
            r = tk.Frame(k, bg=T.CARD)
            r.grid(row=i + 1, column=0, sticky="ew", padx=22, pady=(0, 7))
            r.grid_columnconfigure(0, weight=1)
            nama = T.lbl(r, "", 11)
            nama.grid(row=0, column=0, sticky="w")
            badge = T.lbl(r, "", 10, True, T.DANGER, T.DANGER_LIGHT,
                          padx=9, pady=2, anchor="center")
            badge.grid(row=0, column=1, sticky="e")
            r.grid_remove()
            self._baris_menipis.append((r, nama, badge))
        self.sisa_menipis = T.lbl(k, "", 10, False, T.MUTED)
        self.sisa_menipis.grid(row=MAKS_MENIPIS + 1, column=0, sticky="w",
                               padx=22, pady=(0, 14))

    # ================== isi data ========================================
    def refresh(self, paksa: bool = False) -> None:
        sekarang = datetime.now()
        self.sub.configure(
            text=f"{salam(sekarang)}, {self.nama_kasir}  \u2022  "
                 f"{tanggal_indonesia(sekarang)}")
        d = self.laporan.data_dashboard()
        sig = (sekarang.date(), d["pendapatan"], d["jumlah"],
               d["item_terjual"], d["jumlah_produk"],
               tuple((r["nama"], r["qty"]) for r in d["terlaris"]),
               tuple((p.id, p.stok) for p in d["menipis"]),
               tuple(d["tren"]))
        if not paksa and sig == self._sig:       # tak ada yang berubah
            return
        self._sig = sig

        tren = d["tren"]
        kemarin = tren[-2][1] if len(tren) > 1 else 0
        teks, warna = banding_kemarin(d["pendapatan"], kemarin)
        self.stat["pendapatan"].set(format_rupiah(d["pendapatan"]), teks,
                                    warna)
        jumlah, item = d["jumlah"], d["item_terjual"]
        if jumlah:
            rata = d["pendapatan"] // jumlah
            per_trx = f"{item / jumlah:.1f}".replace(".", ",")
            sub_jumlah = f"Rata-rata {format_rupiah(rata)} / transaksi"
            sub_item = f"{per_trx} item / transaksi"
        else:
            sub_jumlah, sub_item = "Belum ada transaksi", "Belum ada penjualan"
        self.stat["jumlah"].set(str(jumlah), sub_jumlah)
        self.stat["item"].set(str(item), sub_item)
        menipis = len(d["menipis"])
        if menipis:
            self.stat["produk"].set(str(d["jumlah_produk"]),
                                    f"{menipis} produk stok menipis",
                                    T.WARNING)
        else:
            self.stat["produk"].set(str(d["jumlah_produk"]),
                                    "Semua stok aman", T.SUCCESS)

        self._tren = tren
        total = sum(v for _, v in tren)
        rata_hari = total // len(tren) if tren else 0
        self.ringkas_tren.configure(
            text=f"Total {format_rupiah(total)}  \u2022  "
                 f"Rata-rata {format_rupiah(rata_hari)} / hari")
        self._gambar_tren()
        self._isi_terlaris(list(d["terlaris"]))
        self._isi_menipis(list(d["menipis"]))

    def _isi_terlaris(self, data: list) -> None:
        if data:
            self.kosong_terlaris.grid_remove()
        else:
            self.kosong_terlaris.grid(row=1, column=0, sticky="w", padx=22,
                                      pady=(0, 10))
        puncak = max((r["qty"] for r in data), default=1) or 1
        for i, (r, nama, qty, isi) in enumerate(self._baris_terlaris):
            if i >= len(data):
                r.grid_remove()
                continue
            nama.configure(text=T.potong(data[i]["nama"], 28))
            qty.configure(text=f"{T.IK['ok']} {data[i]['qty']} terjual")
            isi.place_configure(relwidth=max(data[i]["qty"] / puncak, 0.04))
            r.grid()

    def _isi_menipis(self, data: list) -> None:
        if data:
            self.kosong_menipis.grid_remove()
        else:
            self.kosong_menipis.grid(row=1, column=0, sticky="w", padx=22,
                                     pady=(0, 10))
        for i, (r, nama, badge) in enumerate(self._baris_menipis):
            if i >= len(data):
                r.grid_remove()
                continue
            p = data[i]
            habis = p.stok <= 0
            nama.configure(text=T.potong(p.nama, 28))
            badge.configure(
                text=(f"{T.IK['hapus']} Habis" if habis
                      else f"{T.IK['awas']} Sisa {p.stok}"),
                fg=T.DANGER if habis else T.WARNING,
                bg=T.DANGER_LIGHT if habis else T.WARNING_LIGHT)
            r.grid()
        sisa = len(data) - MAKS_MENIPIS
        self.sisa_menipis.configure(
            text=f"+ {sisa} produk lainnya" if sisa > 0 else "")

    # ================== grafik ==========================================
    def _jadwalkan_gambar(self) -> None:
        """Gabungkan banyak event <Configure> (saat jendela diubah ukurannya)
        menjadi satu gambar ulang."""
        if self._job_gambar is not None:
            self.after_cancel(self._job_gambar)
        self._job_gambar = self.after(40, self._gambar_tren)

    def _gerak(self, e) -> None:
        n = len(self._tren)
        w = self.kanvas.winfo_width()
        idx = None
        if n and PAD_KIRI <= e.x < w - PAD_KANAN:
            idx = int((e.x - PAD_KIRI) // ((w - PAD_KIRI - PAD_KANAN) / n))
        if idx != self._sorot:
            self._sorot = idx
            self._gambar_tren()

    def _keluar(self, _e=None) -> None:
        if self._sorot is not None:
            self._sorot = None
            self._gambar_tren()

    def _gambar_tren(self) -> None:
        self._job_gambar = None
        k = self.kanvas
        k.delete("all")
        w, h = k.winfo_width(), k.winfo_height()
        if w < 140 or h < 120 or not self._tren:
            return
        n = len(self._tren)
        maks = max(v for _, v in self._tren)
        langkah = skala_sumbu(maks)
        puncak = langkah * 4
        area = h - PAD_ATAS - PAD_BAWAH
        dasar = h - PAD_BAWAH

        for i in range(5):                      # garis bantu + label sumbu-Y
            y = dasar - area * i / 4
            if i:
                k.create_line(PAD_KIRI, y, w - PAD_KANAN, y, fill=T.BORDER,
                              dash=(2, 4))
            else:
                k.create_line(PAD_KIRI, y, w - PAD_KANAN, y, fill="#D9D9D9")
            k.create_text(PAD_KIRI - 8, y, text=label_sumbu(langkah * i),
                          anchor="e", fill=T.MUTED, font=(T.FONT, 9))

        lebar_slot = (w - PAD_KIRI - PAD_KANAN) / n
        lebar_bar = min(52, lebar_slot * 0.55)
        radius = min(7, lebar_bar / 2)
        tooltip = None
        for i, (tgl, nilai) in enumerate(self._tren):
            cx = PAD_KIRI + lebar_slot * (i + 0.5)
            hari_ini = i == n - 1
            sorot = i == self._sorot
            y_atas = dasar - area * nilai / puncak
            if nilai > 0:
                gambar_batang(k, cx - lebar_bar / 2, y_atas,
                              cx + lebar_bar / 2, dasar, radius,
                              T.PRIMARY if (hari_ini or sorot)
                              else T.PRIMARY_SOFT)
                if not sorot:
                    k.create_text(cx, y_atas - 10,
                                  text=T.singkat_rupiah(nilai), fill=T.TEXT,
                                  font=(T.FONT, 9, "bold"))
            d = datetime.strptime(tgl, "%Y-%m-%d")
            k.create_text(cx, dasar + 14,
                          text="Hari ini" if hari_ini else HARI_PENDEK[d.weekday()],
                          fill=T.TEXT if hari_ini else T.MUTED,
                          font=(T.FONT, 9, "bold" if hari_ini else "normal"))
            k.create_text(cx, dasar + 28, text=d.strftime("%d/%m"),
                          fill=T.MUTED, font=(T.FONT, 8))
            if sorot:
                tooltip = (cx, y_atas, d, nilai)

        if maks == 0:
            k.create_text((PAD_KIRI + w - PAD_KANAN) / 2, dasar - area / 2,
                          text="Belum ada penjualan dalam 7 hari terakhir",
                          fill=T.MUTED, font=(T.FONT, 11))
        if tooltip is not None:
            self._gambar_tooltip(*tooltip, w)

    def _gambar_tooltip(self, cx: float, y_atas: float, d: datetime,
                        nilai: int, w: int) -> None:
        k = self.kanvas
        cx = min(max(cx, PAD_KIRI + 36), w - PAD_KANAN - 36)
        y = max(y_atas - 26, 24)
        teks = (f"{HARI_PENDEK[d.weekday()]}, {d.day} "
                f"{NAMA_BULAN[d.month - 1][:3]}\n{format_rupiah(nilai)}")
        t = k.create_text(cx, y, text=teks, fill="white", justify="center",
                          font=(T.FONT, 9, "bold"))
        x0, y0, x1, y1 = k.bbox(t)
        kotak = k.create_rectangle(x0 - 9, y0 - 5, x1 + 9, y1 + 5,
                                   fill=T.NAVY, outline="")
        k.tag_lower(kotak, t)
