# Dokumen Manajemen Risiko — Aplikasi Kasir Sederhana

Dokumen ini mengidentifikasi, menganalisis, dan memitigasi risiko selama pengembangan
dan pemakaian aplikasi. Setiap mitigasi di tabel punya **bukti** (berkas / tes) di repositori.

## 1. Metode penilaian

- **Kemungkinan (K)** dan **Dampak (D)** diberi skala 1–3 (1 = rendah, 2 = sedang, 3 = tinggi).
- **Skor = K × D**. Skor 1–2 = rendah, 3–4 = sedang, 6–9 = tinggi.
- Risiko diprioritaskan dari skor tertinggi.

## 2. Daftar risiko (risk register)

| ID | Risiko | K | D | Skor | Tingkat | Mitigasi | Bukti di proyek |
|----|--------|---|---|------|---------|----------|-----------------|
| R01 | Kehilangan kode program | 2 | 3 | 6 | Tinggi | Simpan kode di GitHub, commit kecil & sering, gunakan branch | `.github/`, `.gitignore`, `docs/DevOps.md` |
| R02 | Kesalahan program (bug) pada logika hitung/stok | 2 | 3 | 6 | Tinggi | Pengujian otomatis (pytest) + CI di setiap push | `Test/`, `.github/workflows/ci_pipeline.yml` |
| R03 | Keterlambatan pengerjaan | 2 | 2 | 4 | Sedang | Susun jadwal per fase (bagian 4), kerjakan fitur inti dulu | bagian 4 dokumen ini |
| R04 | Transaksi gagal di tengah jalan sehingga stok/uang tidak konsisten | 1 | 3 | 3 | Sedang | Penyimpanan transaksi **atomik** (commit/rollback), stok dikurangi dengan syarat `stok >= qty` | `Model/Transaksi.py`, `test_uang_kurang_membatalkan_semuanya` |
| R05 | Stok menjadi negatif / penjualan melebihi stok | 2 | 2 | 4 | Sedang | Cek stok di keranjang dan sekali lagi saat bayar; `CHECK (stok >= 0)` di database | `Model/Keranjang.py`, `Config/Database.py`, `test_tidak_boleh_melebihi_stok` |
| R06 | Salah input data produk (kosong, huruf pada harga, ganda) | 3 | 2 | 6 | Tinggi | Validasi di controller + constraint database | `Controllers/ProdukController.py`, `Test/test_produk.py` |
| R07 | Database `kasir.db` hilang/rusak | 2 | 3 | 6 | Tinggi | Salin berkala `kasir.db` (backup manual/terjadwal); skema dibuat otomatis bila file hilang | `Config/Database.py` (`buat_tabel`) |
| R08 | Riwayat transaksi rusak saat produk dihapus | 2 | 3 | 6 | Tinggi | Detail transaksi menyimpan salinan kode/nama/harga; relasi `ON DELETE SET NULL` | `test_hapus_produk_yang_pernah_terjual_tidak_merusak_riwayat` |
| R09 | Perubahan harga/stok saat keranjang terbuka menimbulkan total salah | 2 | 2 | 4 | Sedang | Harga & stok dibaca ulang dari database saat bayar; keranjang disinkronkan saat halaman dibuka | `KasirController.sinkronkan`, `test_sinkronkan_...` |
| R10 | Aplikasi tidak jalan di komputer lain (versi Python / library berbeda) | 2 | 2 | 4 | Sedang | `requirements.txt`, matriks CI Python 3.10 & 3.12, build `.exe` di CI | `requirements*.txt`, `ci_pipeline.yml` |
| R11 | Perubahan baru merusak fitur lama (regresi) | 2 | 2 | 4 | Sedang | Tes regresi otomatis; `pull request` wajib hijau di CI sebelum merge | `Test/`, `ci_pipeline.yml` |
| R12 | Kebocoran kredensial/data ke GitHub | 1 | 3 | 3 | Sedang | Aplikasi tidak memakai kredensial; `kasir.db`, `struk/`, `laporan/` masuk `.gitignore` | `.gitignore` |
| R13 | Anggota tim tidak sinkron (konflik kode) | 2 | 2 | 4 | Sedang | Branch per fitur + pull request + review | `docs/DevOps.md` bagian 3 |

## 3. Rencana respons

- **Skor tinggi (R01, R02, R06, R07, R08)** — mitigasi sudah diterapkan di kode/pipeline;
  pantau tiap rilis.
- **Skor sedang** — dipantau lewat CI; tindak lanjut bila tes gagal.
- **Risiko sisa (residual)** yang *belum* dimitigasi otomatis: **R07** (backup `kasir.db`
  masih manual) dan **R03** (jadwal bergantung pada tim). Keduanya perlu tindakan manual.

## 4. Jadwal proyek (templat — isi tanggal sesuai kalender kuliah)

| Fase | Isi pekerjaan | Keluaran | Tanggal target |
|------|---------------|----------|----------------|
| 1. Perencanaan & desain | Kebutuhan, struktur MVC, skema database, desain layar | Struktur folder, skema SQL | ……… |
| 2. Implementasi | Model → Controller → View | Aplikasi dapat dijalankan | ……… |
| 3. Pengujian & analisis bug | Tes otomatis, perbaikan bug | `Test/`, `docs/Analisis_Bug.md` | ……… |
| 4. CI/CD (GitHub) | Workflow Actions, branch, PR | `ci_pipeline.yml` hijau | ……… |
| 5. Deployment | Paket `.exe` / instruksi pasang | Artifact `KasirSederhana-windows` | ……… |
| 6. Evaluasi & laporan | Laporan, presentasi, demo | Dokumen & slide | ……… |

## 5. Risiko yang muncul selama pengembangan

Risiko nyata yang ditemukan saat membangun aplikasi ini dicatat di
[`Analisis_Bug.md`](Analisis_Bug.md) bagian 2.
