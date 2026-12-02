# Dokumentasi Penerapan DevOps — Aplikasi Kasir Sederhana

## 1. Siklus DevOps pada proyek ini

| Tahap | Penerapan | Wujud di proyek |
|-------|-----------|-----------------|
| **Plan** | Kebutuhan, jadwal, daftar risiko | `docs/Manajemen_Risiko.md`, GitHub Issues/Projects |
| **Code** | Struktur MVC, commit kecil, branch per fitur | `Config/`, `Model/`, `Controllers/`, `Views/` |
| **Build** | Cek kompilasi seluruh modul, pasang dependensi | langkah `compileall` di CI, `requirements.txt` |
| **Test** | Tes otomatis + lint di setiap push/PR | `Test/`, `flake8`, `pytest` |
| **Release** | Merge ke `main` setelah CI hijau, beri tag versi | `git tag v1.0.0` |
| **Deploy** | Paket `.exe` Windows dibuat otomatis | job `package` di `ci_pipeline.yml` |
| **Operate** | Aplikasi dipakai kasir; data di `kasir.db` | backup berkala `kasir.db` |
| **Monitor** | Status CI, laporan coverage, bug baru → issue | tab *Actions*, `docs/Analisis_Bug.md` |

Siklus berulang: bug yang ditemukan saat *Operate/Monitor* kembali ke *Plan* sebagai issue.

## 2. Struktur proyek (MVC)

```
Kasir-Sederhana/
├── main.py                      # titik masuk
├── Config/   Database.py, Settings.py      # koneksi SQLite, konstanta
├── Model/    Produk.py, Keranjang.py, Transaksi.py, Errors.py
├── Controllers/ ProdukController.py, KasirController.py, LaporanController.py
├── Views/    MainView.py, DashboardView.py, KasirView.py, ProdukView.py,
│             RiwayatView.py, StrukDialog.py, Theme.py
├── Test/     test_*.py          # pytest
├── docs/     Manajemen_Risiko.md, Analisis_Bug.md, DevOps.md
└── .github/workflows/ci_pipeline.yml
```

Aturan: **View** hanya menampilkan dan meneruskan aksi; **Controller** memvalidasi
dan mengatur alur; **Model** satu-satunya yang menyentuh database. Karena itu Model dan
Controller bisa diuji tanpa GUI.

## 3. Alur kerja Git & GitHub

### 3.1 Inisialisasi dan push pertama

```bash
git init -b main
git add .
git commit -m "chore: struktur awal proyek kasir (MVC)"
git remote add origin https://github.com/<username>/Kasir-Sederhana.git
git push -u origin main
```

### 3.2 Branch

| Branch | Fungsi |
|--------|--------|
| `main` | Kode stabil, selalu lolos CI |
| `develop` | Integrasi fitur |
| `feature/<nama>` | Satu fitur / perbaikan, mis. `feature/validasi-produk` |

```bash
git checkout -b develop
git checkout -b feature/validasi-produk
# ... kerjakan, lalu:
git add -A && git commit -m "fix: tolak data kosong pada form produk (BUG-01)"
git push -u origin feature/validasi-produk
# buka Pull Request ke develop -> tunggu CI hijau -> merge
```

### 3.3 Contoh riwayat commit yang disarankan

```
chore: struktur awal proyek kasir (MVC)
feat: skema database dan koneksi SQLite
feat: model produk dan transaksi
feat: controller kasir, validasi produk, laporan
feat: tampilan kasir, produk, riwayat, dashboard
test: tes otomatis logika dan regresi bug
ci: workflow GitHub Actions (lint, test, package)
docs: manajemen risiko, analisis bug, DevOps
```

Gunakan awalan `feat`, `fix`, `test`, `ci`, `docs`, `chore` agar riwayat mudah dibaca.

### 3.4 Aturan merge (disarankan)

Di *Settings → Branches → Branch protection rules* untuk `main`: wajib Pull Request dan
wajib status check **Lint, Build & Test** lolos.

## 4. Pipeline CI/CD (`.github/workflows/ci_pipeline.yml`)

```
Coding & Commit → Push ke GitHub → GitHub Actions (Lint → Build → Test) → Deployment
```

| Job | Pemicu | Langkah |
|-----|--------|---------|
| `build-test` | push `main`/`develop`, PR ke `main`, manual | checkout → setup Python 3.10 & 3.12 → pasang Tk/xvfb → pasang dependensi → `flake8` → `compileall` → `pytest` + coverage (min. 85%) |
| `package` | hanya push ke `main`, setelah `build-test` hijau | PyInstaller di Windows → artifact `KasirSederhana-windows` |

Hasil `.exe` diunduh dari tab **Actions → (run terbaru) → Artifacts**.

## 5. Menjalankan secara lokal

```bash
python -m venv env
env\Scripts\activate            # Windows   (Linux/Mac: source env/bin/activate)
pip install -r requirements-dev.txt
python main.py                  # jalankan aplikasi
python -m pytest -v             # jalankan tes
flake8 .                        # cek gaya kode
```

## 6. Status keluaran project

| Keluaran | Status |
|----------|--------|
| Aplikasi sederhana yang dapat dijalankan | ✅ `python main.py` |
| Repository GitHub (commit, branch, workflow CI/CD) | ⚙️ workflow sudah ada; **repo, commit, dan branch dibuat oleh tim** dengan perintah bagian 3 |
| Dokumen manajemen risiko | ✅ `docs/Manajemen_Risiko.md` |
| Laporan analisis & perbaikan bug | ✅ `docs/Analisis_Bug.md` |
| Dokumentasi penerapan DevOps | ✅ dokumen ini |
| Presentasi dan demo aplikasi | ⚙️ belum dibuat; skenario demo di bagian 7 |

## 7. Skenario demo (±5 menit)

1. **Dashboard** (F1): tunjukkan ringkasan dan stok menipis.
2. **Produk** (F3): tambah produk baru; coba simpan form kosong dan kode ganda → ditolak (BUG-01, BUG-03); hapus produk (BUG-02).
3. **Kasir** (F2): scan kode `MNM-001` + Enter, tambah produk lewat kartu, atur diskon, bayar tunai dengan *Uang Pas* → struk tampil.
4. Coba bayar dengan uang kurang → ditolak dan stok tidak berubah.
5. **Riwayat** (F4): filter *Hari Ini*, lihat struk, ekspor CSV.
6. Tunjukkan tab **Actions** di GitHub: pipeline lint → build → test → package.
