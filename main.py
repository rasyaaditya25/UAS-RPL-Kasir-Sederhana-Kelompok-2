"""Titik masuk aplikasi Kasir Sederhana.

Jalankan:  python main.py
"""
import customtkinter as ctk

from Config.Database import Database
from Views.MainView import AplikasiKasir


def main() -> None:
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")
    db = Database(seed=True)      # database baru otomatis berisi produk contoh
    app = AplikasiKasir(db)
    app.mainloop()


if __name__ == "__main__":
    main()
