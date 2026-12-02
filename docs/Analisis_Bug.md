# Laporan Analisis dan Perbaikan Bug — Aplikasi Kasir Sederhana

Alur: **uji → identifikasi bug → analisis penyebab → perbaikan → tes regresi**.
Semua tes dijalankan dengan `python -m pytest` dan otomatis di GitHub Actions.

## 1. Bug kelas "contoh" dari instruksi dan penanganannya

Tiga contoh bug pada instruksi project dianalisis sebagai kelas bug yang rawan terjadi pada
aplikasi data. Ketiganya **dicegah sejak desain** dan dijaga oleh tes regresi.

| ID | Bug | Penyebab | Solusi di kode | Tes regresi |
|----|-----|----------|----------------|-------------|
| BUG-01 | Data kosong dapat disimpan | Tidak ada validasi input; kolom hanya diteruskan ke database | `ProdukController.validasi` menolak kode/nama kosong, harga/stok kosong atau bukan angka, harga ≤ 0, stok negatif; database punya `NOT NULL` dan `CHECK (harga > 0)`, `CHECK (stok >= 0)` | `test_data_kosong_ditolak`, `test_harga_tidak_valid_ditolak`, `test_stok_negatif_atau_huruf_ditolak`, `test_constraint_database_menolak_data_buruk` |
| BUG-02 | Tombol hapus tidak berfungsi | Fungsi hapus tidak tahu produk mana yang dipilih / id tidak terbawa; atau hapus gagal karena relasi data | `ProdukView` menyimpan `_id_terpilih` saat baris dipilih; `ProdukController.hapus` menolak id kosong/tidak ada; konfirmasi sebelum hapus; relasi `ON DELETE SET NULL` agar produk yang pernah terjual tetap bisa dihapus | `test_hapus_produk_berfungsi`, `test_hapus_tanpa_pilihan_atau_id_tidak_ada`, `test_hapus_produk_yang_pernah_terjual_tidak_merusak_riwayat` |
| BUG-03 | Data ganda | Tidak ada pengecekan duplikasi; "A-1" dan "a-1" dianggap berbeda | Kode dinormalisasi ke huruf besar; `kode` `UNIQUE` di database; nama dicek tanpa peka huruf besar/kecil dan spasi ganda; saat *ubah*, produk itu sendiri dikecualikan dari pengecekan | `test_kode_ganda_ditolak_tanpa_peduli_huruf_besar`, `test_nama_ganda_ditolak`, `test_ubah_produk_sendiri_tidak_dianggap_ganda`, `test_ubah_menjadi_kode_milik_produk_lain_ditolak` |

## 2. Bug yang benar-benar ditemukan saat pengembangan

Bug berikut ditemukan saat peninjauan kode dan pengujian dalam pembuatan aplikasi ini, lalu diperbaiki.

| ID | Bug | Penyebab | Perbaikan |
|----|-----|----------|-----------|
| DEV-01 | Tanggal di judul Dashboard tidak muncul | Label subjudul tidak dibuat bila teksnya kosong, padahal dashboard mengambil label itu untuk mengisi tanggal | `judul_halaman` selalu membuat label subjudul dan menyediakannya lewat atribut `.sub` |
| DEV-02 | Petunjuk (placeholder) pada kolom cari dan uang bayar tidak tampil | `CTkEntry` tidak menampilkan placeholder bila memakai `textvariable` | Kolom tersebut tidak lagi memakai `textvariable`; nilai dibaca dengan `.get()` dan diisi dengan `insert()` |
| DEV-04 | Kolom waktu pada hasil ekspor CSV tampil `#########` di Excel | Excel membaca `2026-12-02 13:35:00` sebagai tanggal-jam; kolom default terlalu sempit untuk menampilkannya sehingga tampil `####` (datanya sendiri benar) | Waktu di CSV diawali tab agar dibaca sebagai teks; ditambah ekspor `.xlsx` dengan lebar kolom diatur, format rupiah, dan baris total | `test_csv_waktu_diawali_tab_...`, `test_ekspor_xlsx_lebar_kolom_dan_isi` |
| DEV-03 | Satu tes dashboard memakai assertion `... or True` sehingga selalu lulus | Assertion ditulis asal saat menyusun tes | Diganti dengan pemeriksaan nilai sebenarnya (pendapatan hari ini dan 2 hari lalu) |
| DEV-05 | Berpindah ke tab Kasir terasa berat dan patah-patah | Setiap tab dibuka, katalog dihancurkan lalu dibangun ulang: sampai 60 kartu x sekitar 14 widget CustomTkinter (masing-masing berisi canvas) ditambah chip kategori dan keranjang, semuanya serentak di thread UI; halaman yang tersembunyi juga ikut di-layout | Katalog di-cache dan hanya dibangun ulang bila data/filter berubah; katalog dan keranjang memakai widget Tk murni berbasis teks (tanpa canvas/gambar) dan area gulir sendiri, 24 kartu per halaman + tombol *Tampilkan lebih banyak*, dibangun sekaligus saat halaman tersembunyi lalu ditampilkan dalam satu kali gambar; halaman tidak aktif dilepas dari grid | `test_pindah_tab_tidak_membangun_ulang_katalog`, `test_katalog_diperbarui_bila_stok_berubah` |

## 3. Bug potensial lain yang dicegah

| Skenario | Risiko | Penanganan | Tes |
|----------|--------|------------|-----|
| Uang bayar kurang dari total | Transaksi tersimpan dengan kembalian negatif | Ditolak; seluruh transaksi dibatalkan, stok tidak berubah | `test_uang_kurang_membatalkan_semuanya` |
| Stok berubah setelah barang masuk keranjang | Stok negatif | Stok dicek ulang saat bayar dan dikurangi dengan syarat `stok >= qty` | `test_stok_berubah_setelah_masuk_keranjang_...` |
| Pencarian memakai karakter `%` atau `_` | Semua produk ikut tampil | Karakter wildcard di-escape | `test_pencarian_karakter_wildcard_diperlakukan_literal` |
| Input harga `-5000`, `12,5`, `1e3` | Dibaca sebagai angka lain | Hanya angka bulat positif (boleh titik pemisah ribuan dan awalan `Rp`) | `test_harga_tidak_valid_ditolak` |
| Pembulatan pajak | Selisih Rp 1 pada total | Aritmetika bilangan bulat dengan pembulatan ke rupiah terdekat | `test_pembulatan_pajak_ke_rupiah_terdekat` |
| Diskon di luar 0–100 | Total negatif | Ditolak di controller dan model | `test_diskon_di_luar_rentang_ditolak`, `test_parse_diskon` |
| Nomor faktur bentrok | Transaksi gagal disimpan | Nomor urut = nomor terbesar hari itu + 1 | `test_nomor_faktur_berurutan_per_hari` |
| Produk dihapus saat masih di keranjang | Error saat bayar | Keranjang disinkronkan; saat bayar, produk hilang ditolak dengan pesan jelas | `test_sinkronkan_memperbarui_harga_dan_membuang_produk_terhapus` |

## 4. Batas pengujian yang perlu diketahui

- Logika (Model & Controller) diuji otomatis dengan **62 tes** pytest.
- Tampilan GUI diuji dengan `Test/test_views_smoke.py`, yang berjalan bila ada display
  (di CI memakai `xvfb`) dan otomatis dilewati bila tidak ada.
- Tampilan visual (warna, jarak, kenyamanan) perlu dicek mata langsung saat menjalankan `python main.py`.
