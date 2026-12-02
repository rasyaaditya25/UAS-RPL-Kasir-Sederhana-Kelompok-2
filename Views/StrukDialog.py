"""Jendela pratinjau struk setelah pembayaran."""
from __future__ import annotations

import tkinter as tk

import customtkinter as ctk

from Views import Theme as T


class StrukDialog(ctk.CTkToplevel):
    def __init__(self, master, struk: str, keterangan: str = "") -> None:
        super().__init__(master)
        self.title("Struk Pembayaran")
        self.geometry("420x660")
        self.resizable(False, False)
        self.configure(fg_color=T.BG)
        self.transient(master)

        ctk.CTkLabel(self, text=f"{T.IK['ok']}  Pembayaran Berhasil", font=T.font(20, True),
                     text_color=T.SUCCESS).pack(pady=(18, 2))
        ctk.CTkLabel(self, text=keterangan, font=T.font(11),
                     text_color=T.MUTED, wraplength=380).pack()

        kotak = T.kartu(self)
        kotak.pack(fill="both", expand=True, padx=20, pady=14)
        teks = ctk.CTkTextbox(kotak, font=ctk.CTkFont(family=T.FONT_MONO, size=12),
                              fg_color="white", text_color=T.TEXT,
                              border_width=0, wrap="none")
        teks.pack(fill="both", expand=True, padx=8, pady=8)
        teks.insert("1.0", struk)
        teks.configure(state="disabled")

        T.tombol(self, f"{T.IK['ok']}  Selesai", self.destroy, warna=T.PRIMARY,
                 hover=T.PRIMARY_HOVER, tinggi=46).pack(
            fill="x", padx=20, pady=(0, 18))
        self.bind("<Escape>", lambda _e: self.destroy())
        self.bind("<Return>", lambda _e: self.destroy())
        self.after(150, self._fokus)

    def _fokus(self) -> None:
        try:
            self.lift()
            self.focus_force()
            self.grab_set()
        except tk.TclError:   # jendela sempat ditutup
            pass
