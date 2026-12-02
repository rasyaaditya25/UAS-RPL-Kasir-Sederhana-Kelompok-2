# Kasir Sederhana

Aplikasi kasir desktop berbasis **Python + CustomTkinter** dengan database SQLite.
Proyek UAS Rekayasa Perangkat Lunak: penerapan DevOps, manajemen risiko, CI/CD (GitHub), dan analisis bug.

## Fitur

- **Dashboard** — pendapatan, jumlah transaksi, item terjual, grafik 7 hari, produk terlaris, stok menipis
- **Kasir** — katalog produk berupa kartu, pencarian, filter kategori, scan kode + Enter,
  keranjang (+/−/hapus), diskon %, PPN 11%, metode Tunai/QRIS/Debit, tombol uang cepat,
  kembalian otomatis, struk (disimpan ke `struk/`)
- **Produk** — tambah, ubah, hapus dengan validasi (data kosong, format salah, data ganda)
- **Riwayat** — filter tanggal, lihat/cetak ulang struk, ekspor CSV ke `laporan/`
- Transaksi **atomik**: bila gagal, stok dan data tidak berubah

Pintasan: `F1` Dashboard · `F2` Kasir · `F3` Produk · `F4` Riwayat · `Enter` pada kolom cari/bayar.

## Menjalankan

```bash
pip install -r requirements.txt
python main.py
```

Saat pertama dijalankan, `kasir.db` dibuat otomatis berisi 14 produk contoh.

## Struktur

```
main.py
Config/       Database.py, Settings.py
Model/        Produk.py, Keranjang.py, Transaksi.py, Errors.py
Controllers/  ProdukController.py, KasirController.py, LaporanController.py
Views/        MainView.py, DashboardView.py, KasirView.py, ProdukView.py,
              RiwayatView.py, StrukDialog.py, Theme.py
Test/         pytest
docs/         Manajemen_Risiko.md, Analisis_Bug.md, DevOps.md
.github/workflows/ci_pipeline.yml
```

## Pengujian

```bash
pip install -r requirements-dev.txt
python -m pytest -v
flake8 .
```

## Dokumentasi

- [Manajemen Risiko](docs/Manajemen_Risiko.md)
- [Analisis & Perbaikan Bug](docs/Analisis_Bug.md)
- [Penerapan DevOps, Git, dan CI/CD](docs/DevOps.md)

Pengaturan toko (nama, alamat, PPN, batas stok menipis) ada di `Config/Settings.py`.
