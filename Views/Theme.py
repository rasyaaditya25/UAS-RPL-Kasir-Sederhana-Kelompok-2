"""Tema visual, komponen kecil, dan gaya tabel yang dipakai semua halaman."""
from __future__ import annotations

import os
import time
import tkinter as tk
from tkinter import ttk

import customtkinter as ctk

# ---- palet warna: oranye-peach hangat + netral terang -------------------
NAVY = "#2B2B2B"            # teks utama / chip gelap
NAVY_HOVER = "#3A3A3A"
BG = "#F7F7F7"              # latar area konten
CARD = "#FFFFFF"
SURFACE = "#F3F3F3"        # kolom input & stepper
BORDER = "#EBEBEB"
TEXT = "#2B2B2B"
MUTED = "#8A8A8A"
PRIMARY = "#F7894A"         # oranye utama
PRIMARY_HOVER = "#EA7430"
PRIMARY_LIGHT = "#FFF0E6"
PRIMARY_SOFT = "#FFD5BD"
ON_PRIMARY = "#FFFFFF"
SUCCESS = "#16A34A"
SUCCESS_HOVER = "#15803D"
DANGER = "#DC2626"
DANGER_HOVER = "#B91C1C"
DANGER_LIGHT = "#FEE2E2"
WARNING = "#D97706"
WARNING_LIGHT = "#FEF3C7"
INFO = "#3B82F6"
ZEBRA = "#FFFAF6"            # selang-seling baris tabel (peach sangat tipis)

# pasangan (latar, huruf) untuk thumbnail produk per kategori
WARNA_KATEGORI = (("#FFF0E6", "#F7894A"), ("#E8F1FF", "#3B82F6"),
                  ("#EAF8EE", "#16A34A"), ("#F3EDFF", "#8B5CF6"),
                  ("#FFF6D9", "#D99A00"), ("#FFE9EE", "#E11D48"))

FONT = "Segoe UI"
FONT_MONO = "Consolas"
FONT_IKON = "Segoe UI Symbol"

# Ikon berupa karakter Unicode (BMP saja) -- tanpa gambar, jadi ringan dan
# ikut warna teks. Tk otomatis memakai font cadangan bila glyph tak ada.
IK = dict(
    dashboard="\u2302", kasir="\u25A3", produk="\u2630", riwayat="\u21BA",
    cari="\u2315", tambah="\u271A", ubah="\u270E", hapus="\u2716",
    ok="\u2714", awas="\u26A0", bintang="\u2605", muat="\u27F3",
    unduh="\u21E9", jam="\u25F7", grafik="\u25A5", struk="\u25A4",
    tabel="\u25A6", uang="Rp", transaksi="\u21C4", kode="\u25A4",
    kategori="\u25C8", qris="\u25A6", debit="\u25AD",
)

# Profiling ringan: jalankan dengan  KASIR_PROFIL=1 python main.py
# (Windows PowerShell:  $env:KASIR_PROFIL=1; python main.py)
PROFIL = bool(os.environ.get("KASIR_PROFIL"))


def catat(label: str, mulai: float) -> float:
    """Cetak lama (ms) sejak ``mulai`` bila profiling aktif; kembalikan
    waktu sekarang agar bisa dirantai untuk tahap berikutnya."""
    sekarang = time.perf_counter()
    if PROFIL:
        print(f"[profil] {label:<28} {(sekarang - mulai) * 1000:7.1f} ms")
    return sekarang


def font(ukuran: int = 13, tebal: bool = False) -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT, size=ukuran,
                       weight="bold" if tebal else "normal")


def kartu(master, **kw) -> ctk.CTkFrame:
    """Panel putih berpinggir bulat."""
    opsi = dict(fg_color=CARD, corner_radius=14, border_width=1,
                border_color=BORDER)
    opsi.update(kw)
    return ctk.CTkFrame(master, **opsi)


def tombol(master, teks, perintah, warna=PRIMARY, hover=PRIMARY_HOVER,
           tinggi=40, **kw) -> ctk.CTkButton:
    """Tombol utama berbentuk pil."""
    opsi = dict(text=teks, command=perintah, fg_color=warna, hover_color=hover,
                height=tinggi, corner_radius=tinggi // 2, font=font(13, True),
                text_color="white")
    opsi.update(kw)
    return ctk.CTkButton(master, **opsi)


def tombol_netral(master, teks, perintah, tinggi=36, **kw) -> ctk.CTkButton:
    opsi = dict(text=teks, command=perintah, fg_color="white",
                hover_color=PRIMARY_LIGHT, text_color=TEXT, border_width=1,
                border_color=BORDER, height=tinggi, corner_radius=tinggi // 2,
                font=font(12, True))
    opsi.update(kw)
    return ctk.CTkButton(master, **opsi)


def entri(master, placeholder="", **kw) -> ctk.CTkEntry:
    opsi = dict(placeholder_text=placeholder, height=40, corner_radius=12,
                border_width=0, fg_color=SURFACE, text_color=TEXT,
                font=font(13))
    opsi.update(kw)
    return ctk.CTkEntry(master, **opsi)


def chip(master, teks, aktif, perintah, tinggi=34, **kw) -> ctk.CTkButton:
    """Tombol pil untuk kategori / metode bayar; ``aktif`` menentukan warnanya."""
    b = ctk.CTkButton(master, text=teks, command=perintah, height=tinggi,
                      corner_radius=tinggi // 2, font=font(12, True),
                      border_width=1, **kw)
    gaya_chip(b, aktif)
    return b


def gaya_chip(b, aktif: bool) -> None:
    if aktif:
        b.configure(fg_color=PRIMARY, hover_color=PRIMARY_HOVER,
                    text_color="white", border_color=PRIMARY)
    else:
        b.configure(fg_color=CARD, hover_color=PRIMARY_LIGHT,
                    text_color=TEXT, border_color=BORDER)


def warna_kategori(kategori: str) -> tuple[str, str]:
    return WARNA_KATEGORI[sum(map(ord, kategori)) % len(WARNA_KATEGORI)]


def inisial(nama: str) -> str:
    huruf = [k[0] for k in nama.split() if k]
    return "".join(huruf[:2]).upper() or "?"


def potong(teks: str, panjang: int) -> str:
    """Pangkas teks panjang dengan elipsis."""
    return teks if len(teks) <= panjang else teks[:panjang - 1] + "\u2026"


def lbl(master, teks: str = "", ukuran: int = 12, tebal: bool = False,
        warna: str = TEXT, bg: str = CARD, **kw) -> tk.Label:
    """Label tk biasa. Jauh lebih ringan daripada ``CTkLabel`` (tanpa canvas),
    dipakai di daftar/kartu yang jumlahnya banyak agar perpindahan tab cepat.

    ``bg`` harus sama dengan warna wadahnya karena label ini tidak transparan.
    """
    opsi = dict(text=teks, font=(FONT, ukuran, "bold" if tebal else "normal"),
                fg=warna, bg=bg, bd=0, highlightthickness=0, padx=0, pady=0,
                anchor="w")
    opsi.update(kw)
    return tk.Label(master, **opsi)


def kotak(master, bg: str = CARD, garis: str = BORDER, **kw) -> tk.Frame:
    """Panel persegi berbingkai tipis (tk murni, tanpa canvas)."""
    return tk.Frame(master, bg=bg, highlightthickness=1,
                    highlightbackground=garis, highlightcolor=garis, **kw)


def tombol_teks(master, teks: str, perintah, normal: str = CARD,
                hover: str = PRIMARY_LIGHT, fg: str = PRIMARY,
                garis: str = PRIMARY_SOFT, ukuran: int = 11,
                pady: int = 9) -> tk.Label:
    """Tombol teks datar berbingkai (tk murni). Warna dasar/hover disimpan
    di ``b.normal`` / ``b.hover`` agar mudah diganti belakangan."""
    b = lbl(master, teks, ukuran, True, fg, normal, anchor="center",
            cursor="hand2", pady=pady, highlightthickness=1,
            highlightbackground=garis, highlightcolor=garis)
    b.normal, b.hover = normal, hover
    b.bind("<Button-1>", lambda _e: perintah())
    b.bind("<Enter>", lambda _e: b.configure(bg=b.hover))
    b.bind("<Leave>", lambda _e: b.configure(bg=b.normal))
    return b


class ScrollFrame(tk.Frame):
    """Area gulir vertikal ringan (tk murni) pengganti ``CTkScrollableFrame``.

    Taruh isi di ``self.isi``. Roda mouse hanya menggulir bila kursor
    berada di atas area ini.
    """

    def __init__(self, master, bg: str = BG) -> None:
        super().__init__(master, bg=bg)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self._kanvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0,
                                 yscrollincrement=24)
        self._bar = tk.Scrollbar(self, orient="vertical",
                                 command=self._kanvas.yview)
        self._kanvas.configure(yscrollcommand=self._bar.set)
        self._kanvas.grid(row=0, column=0, sticky="nsew")
        self._bar.grid(row=0, column=1, sticky="ns")
        self.isi = tk.Frame(self._kanvas, bg=bg)
        self._jendela = self._kanvas.create_window(0, 0, window=self.isi,
                                                   anchor="nw")
        self.isi.bind("<Configure>", lambda _e: self._kanvas.configure(
            scrollregion=self._kanvas.bbox("all")))
        self._kanvas.bind("<Configure>", lambda e: self._kanvas.itemconfigure(
            self._jendela, width=e.width))
        for peristiwa in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.bind_all(peristiwa, self._roda, add="+")

    def ke_atas(self) -> None:
        self._kanvas.yview_moveto(0)

    def _roda(self, e) -> None:
        if not self.winfo_ismapped():
            return
        w = self.winfo_containing(e.x_root, e.y_root)
        while w is not None and w is not self:
            w = getattr(w, "master", None)
        if w is None:
            return                            # kursor di luar area ini
        if self.isi.winfo_reqheight() <= self._kanvas.winfo_height():
            return                            # isi muat; tak perlu gulir
        if getattr(e, "num", None) == 4 or e.delta > 0:
            arah = -3
        else:
            arah = 3
        self._kanvas.yview_scroll(arah, "units")


def ikon_chip(master, glyph: str, warna: str = PRIMARY,
              latar: str = PRIMARY_LIGHT, ukuran: int = 11,
              bg: str = CARD, **kw) -> tk.Label:
    """Kotak kecil berisi ikon berwarna (tk murni, ringan)."""
    opsi = dict(text=glyph, font=(FONT_IKON, ukuran, "bold"), fg=warna,
                bg=latar, bd=0, highlightthickness=0, padx=7, pady=3)
    opsi.update(kw)
    return tk.Label(master, **opsi)


def judul_kartu(master, glyph: str, teks: str, warna: str = PRIMARY,
                latar: str = PRIMARY_LIGHT, ukuran: int = 14,
                bg: str = CARD) -> tk.Frame:
    """Judul kartu: ikon berwarna + teks tebal. Atur posisi lewat
    ``.grid()`` / ``.pack()`` pada hasilnya."""
    f = tk.Frame(master, bg=bg)
    ikon_chip(f, glyph, warna, latar, ukuran - 3, bg).pack(
        side="left", padx=(0, 10))
    lbl(f, teks, ukuran, True, TEXT, bg).pack(side="left")
    return f


def judul_halaman(master, judul: str, subjudul: str = "",
                  glyph: str = "") -> ctk.CTkFrame:
    bingkai = ctk.CTkFrame(master, fg_color="transparent")
    kolom = 0
    if glyph:
        chip = ctk.CTkFrame(bingkai, width=52, height=52, corner_radius=16,
                            fg_color=PRIMARY_LIGHT)
        chip.grid(row=0, column=0, rowspan=2, padx=(0, 14), sticky="w")
        chip.grid_propagate(False)
        lbl(chip, glyph, 18, True, PRIMARY, PRIMARY_LIGHT,
            anchor="center").place(relx=0.5, rely=0.5, anchor="center")
        kolom = 1
    ctk.CTkLabel(bingkai, text=judul, font=font(26, True),
                 text_color=TEXT).grid(row=0, column=kolom, sticky="w")
    bingkai.sub = ctk.CTkLabel(bingkai, text=subjudul, font=font(13),
                               text_color=MUTED)
    bingkai.sub.grid(row=1, column=kolom, sticky="w")
    return bingkai


class LabelStatus(ctk.CTkLabel):
    """Label umpan balik yang hilang sendiri (pengganti popup untuk info kecil)."""

    def __init__(self, master, **kw) -> None:
        opsi = dict(text="", font=font(12, True), height=22, anchor="w",
                    justify="left")
        opsi.update(kw)
        super().__init__(master, **opsi)
        self._job_hapus = None

    def tampil(self, teks: str, sukses: bool = True, ms: int = 4000) -> None:
        self.configure(text=teks, text_color=SUCCESS if sukses else DANGER)
        if self._job_hapus is not None:
            try:
                self.after_cancel(self._job_hapus)
            except tk.TclError:
                pass
        self._job_hapus = self.after(ms, self.bersihkan)

    def bersihkan(self) -> None:
        self._job_hapus = None
        try:
            self.configure(text="")
        except tk.TclError:   # widget sudah dihancurkan
            pass


class Halaman(ctk.CTkFrame):
    """Kelas dasar halaman; ``refresh`` dipanggil setiap halaman ditampilkan."""

    def __init__(self, master) -> None:
        super().__init__(master, fg_color=BG, corner_radius=0)

    def refresh(self) -> None:  # pragma: no cover - diisi subclass
        pass


# ---- tabel (ttk.Treeview yang diberi gaya) -----------------------------
def terapkan_gaya_tabel() -> None:
    gaya = ttk.Style()
    gaya.theme_use("clam")
    # tanpa bingkai/garis fokus bawaan agar tampil bersih
    gaya.layout("Kasir.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    gaya.configure("Kasir.Treeview", background="white",
                   fieldbackground="white", foreground=TEXT, rowheight=46,
                   borderwidth=0, relief="flat", font=(FONT, 11))
    gaya.configure("Kasir.Treeview.Heading", background=PRIMARY_LIGHT,
                   foreground=PRIMARY_HOVER, font=(FONT, 9, "bold"),
                   relief="flat", borderwidth=0, padding=(10, 12))
    gaya.map("Kasir.Treeview",
             background=[("selected", PRIMARY_SOFT)],
             foreground=[("selected", TEXT)])
    gaya.map("Kasir.Treeview.Heading",
             background=[("active", PRIMARY_SOFT)])


def pad(teks) -> str:
    """Sisipkan jarak kiri pada sel pertama (Treeview tak punya padding sel)."""
    return f"   {teks}"


def _pasang_hover(tree: ttk.Treeview) -> None:
    """Sorot baris di bawah kursor. Hanya mengubah tag dua baris per gerakan."""
    ada = {"iid": None}

    def lepas() -> None:
        iid = ada["iid"]
        ada["iid"] = None
        if iid is None or not tree.exists(iid):
            return
        tags = [t for t in (tree.item(iid, "tags") or ()) if t != "hover"]
        if tree.index(iid) % 2 and "ganjil" not in tags:
            tags.append("ganjil")             # kembalikan belang aslinya
        tree.item(iid, tags=tuple(tags))

    def gerak(e) -> None:
        iid = tree.identify_row(e.y) or None
        if iid == ada["iid"]:
            return
        lepas()
        if iid is not None:
            tags = [t for t in (tree.item(iid, "tags") or ())
                    if t != "ganjil"]
            tree.item(iid, tags=tuple(tags + ["hover"]))
            ada["iid"] = iid

    tree.bind("<Motion>", gerak, add="+")
    tree.bind("<Leave>", lambda _e: lepas(), add="+")


def atur_kosong(tree: ttk.Treeview, teks: str = "") -> None:
    """Tampilkan pesan di tengah tabel bila kosong; sembunyikan bila ``teks``
    kosong."""
    if teks:
        tree.kosong.configure(text=teks)
        tree.kosong.place(relx=0.5, rely=0.45, anchor="center")
    else:
        tree.kosong.place_forget()


def buat_tabel(master, kolom: list[tuple[str, str, int, str]]):
    """Bangun tabel + scrollbar. ``kolom`` = (id, judul, lebar, anchor).

    Kembalikan (bingkai, treeview).
    """
    bingkai = ctk.CTkFrame(master, fg_color="transparent")
    bingkai.grid_rowconfigure(0, weight=1)
    bingkai.grid_columnconfigure(0, weight=1)
    tree = ttk.Treeview(bingkai, columns=[k[0] for k in kolom],
                        show="headings", style="Kasir.Treeview",
                        selectmode="browse")
    for kid, judul, lebar, anchor in kolom:
        tree.heading(kid, text=judul.upper(),
                     anchor="w" if anchor == "w" else
                     ("e" if anchor == "e" else "center"))
        tree.column(kid, width=lebar, minwidth=50, anchor=anchor,
                    stretch=(kid == kolom[1][0]))
    tree.tag_configure("ganjil", background=ZEBRA)
    tree.tag_configure("menipis", foreground=WARNING)
    tree.tag_configure("habis", foreground=DANGER)
    tree.tag_configure("hover", background=PRIMARY_LIGHT)
    tree.kosong = tk.Label(tree, text="", font=(FONT, 12), fg=MUTED,
                           bg="white", justify="center")
    _pasang_hover(tree)
    sb = ctk.CTkScrollbar(bingkai, command=tree.yview)
    tree.configure(yscrollcommand=sb.set)
    tree.grid(row=0, column=0, sticky="nsew")
    sb.grid(row=0, column=1, sticky="ns", padx=(4, 0))
    return bingkai, tree


def singkat_rupiah(nilai: int) -> str:
    """Format ringkas untuk label grafik: 1.250.000 -> '1,3jt'."""
    if nilai >= 1_000_000:
        return f"{nilai / 1_000_000:.1f}jt".replace(".", ",")
    if nilai >= 1_000:
        return f"{nilai // 1_000}rb"
    return str(nilai)
