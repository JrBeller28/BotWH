# JasperBot — GitHub Actions + VPS Indonesia

Project ini menjalankan `jasper_bot.py` melalui **GitHub Actions**, tetapi proses Selenium/Python dieksekusi pada VPS Indonesia memakai **GitHub Self-Hosted Runner**. Source code tetap berada di GitHub.

> **Penting:** repository sebaiknya berstatus **Private**. Self-hosted runner menjalankan kode pada server milik sendiri; jangan izinkan workflow dari pull request/fork yang tidak dipercaya.

## 1. Yang disiapkan

- VPS Ubuntu 22.04/24.04 atau Debian x86_64 di lokasi datacenter Indonesia.
- Rekomendasi awal: 2 vCPU, RAM 4 GB, SSD 40 GB. Tingkatkan jika beberapa bot akan berjalan bersamaan.
- Akses SSH dan hak `sudo`.
- Repository GitHub private dengan workflow Actions diaktifkan.
- Kredensial JasperServer, ERP (untuk Cell 5), Google Service Account, dan ID spreadsheet yang benar.

Workflow diarahkan ke runner dengan label `self-hosted`, `linux`, `x64`, dan `indonesia`. Label `indonesia` hanya label pemilihan runner, bukan pemeriksaan lokasi IP. Pastikan saat membeli VPS kamu benar-benar memilih datacenter Indonesia/Jakarta dan konfirmasi lokasi IP publik ke penyedia VPS. Runner harus online agar job dapat dieksekusi.

## 2. Pasang dependency di VPS

Salin/clone repository ke komputer kerja atau cukup gunakan instruksi ini setelah repository tersedia di GitHub. Masuk ke VPS melalui SSH, lalu jalankan:

```bash
sudo apt-get update
sudo apt-get install -y git
```

Unduh repository (ganti placeholder):

```bash
git clone https://github.com/OWNER/REPOSITORY.git
cd REPOSITORY
chmod +x scripts/install_vps.sh
./scripts/install_vps.sh
```

Script tersebut memasang Google Chrome, dependency Linux yang diperlukan, Python, Git, dan mengatur timezone sistem ke `Asia/Jakarta`.

## 3. Daftarkan Self-Hosted Runner

1. Buka repository GitHub → **Settings** → **Actions** → **Runners**.
2. Pilih **New self-hosted runner** → **Linux** → **x64**.
3. Jalankan perintah unduh dan ekstrak yang ditampilkan GitHub pada VPS. GitHub menampilkan token registrasi sementara; token ini kedaluwarsa, jadi gunakan token yang baru dibuat saat konfigurasi.
4. Pada perintah konfigurasi (`config.sh`), tambahkan label `indonesia`, misalnya:

```bash
./config.sh --url https://github.com/OWNER/REPOSITORY --token TOKEN_DARI_GITHUB --labels indonesia
```

5. Saat konfigurasi menanyakan nama runner, gunakan misalnya `vps-jakarta-01`. Jangan aktifkan runner sebagai service dengan akun root. Ikuti perintah GitHub, lalu pasang service:

```bash
sudo ./svc.sh install
sudo ./svc.sh start
sudo ./svc.sh status
```

6. Kembali ke halaman GitHub **Settings → Actions → Runners**. Pastikan runner terlihat **Online** dan memiliki label `indonesia`.

Runner membutuhkan koneksi keluar HTTPS port 443 ke GitHub. Tidak perlu membuka port masuk ke runner untuk menerima pekerjaan Actions.

## 4. Atur GitHub Secrets

Buka **Settings → Secrets and variables → Actions → New repository secret**. Tambahkan:

| Secret | Isi |
|---|---|
| `JASPER_BASE_URL` | `https://report.penguin.co.id/jasperserver` |
| `JASPER_USERNAME` | Username JasperServer |
| `JASPER_PASSWORD` | Password JasperServer yang baru/aktif |
| `GSHEET_ID` | ID spreadsheet Google Sheets tujuan yang benar |
| `GSHEET_CREDENTIALS_B64` | Isi file Service Account JSON yang sudah di-encode Base64 |
| `ERP_URL` | URL login ERP; gunakan `https://erp.tangki.id/webui/index.zul` bila masih benar |
| `ERP_USERNAME` | Username ERP (dibutuhkan untuk Cell 5) |
| `ERP_PASSWORD` | Password ERP (dibutuhkan untuk Cell 5) |

Untuk membuat Base64 dari file JSON Service Account di Linux:

```bash
base64 -w 0 service-account.json
```

Salin hasilnya ke secret `GSHEET_CREDENTIALS_B64`. Share spreadsheet tujuan kepada nilai `client_email` dari Service Account dengan akses Editor. Jangan commit file JSON Service Account ke repository.

**Catatan spreadsheet:** source lama dan README lama memiliki ID spreadsheet yang berbeda. Project hasil perbaikan tidak menebak mana yang benar; isi `GSHEET_ID` dengan spreadsheet tujuan yang memang ingin diperbarui.

## 5. Jalankan JasperBot

Buka tab **Actions** → workflow **JasperBot - Indonesia Runner** → **Run workflow**.

- Cell dikosongkan: menjalankan semua cell yang tersedia (2, 3, 4, 5, 6, 7).
- Isi `2 4`: hanya menjalankan Cell 2 dan Cell 4.
- Deadline opsional: isi format `14:30` (WIB).

Workflow juga dijadwalkan otomatis **Senin–Jumat pukul 07.00 WIB**. Jadwal berjalan pada branch default repository. Untuk mengubah jam, ubah bagian `schedule` pada `.github/workflows/jasper_bot.yml`.

Hasil unduhan, export, dan screenshot dapat dilihat pada bagian **Artifacts** di halaman detail run. Artifact disimpan selama 3 hari.

Untuk uji manual langsung di VPS (bukan melalui Actions), salin `.env.example` menjadi `.env`, isi nilainya, lalu jalankan:

```bash
set -a
source .env
set +a
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -u jasper_bot.py --cell 2
```

Workflow produksi GitHub Actions tetap menggunakan GitHub Secrets dan Self-Hosted Runner; file `.env` lokal tidak diperlukan oleh Actions.

## 6. Pengaturan keamanan yang wajib

- Ganti password JasperServer/ERP yang pernah ditulis langsung pada source code/README lama.
- Hapus/revoke recovery code atau credential lama yang pernah dimasukkan ke file repository/chat; jangan gunakan ulang.
- Pastikan repository Private dan batasi akses ke orang yang dipercaya.
- Jangan menaruh `.env`, JSON Service Account, PAT, password, atau token ke GitHub.
- Gunakan GitHub Secrets untuk workflow. Jangan mencetak nilai secret ke log.
- Jangan jalankan self-hosted runner untuk workflow dari fork atau pull request yang tidak dipercaya.

## 7. Opsional: perintah dari WhatsApp

`whatsapp_webhook.py` sudah dibersihkan agar valid Python dan mengirim `workflow_dispatch` ke workflow `jasper_bot.yml`. Ini komponen opsional; workflow GitHub Actions tetap dapat dipakai tanpa WhatsApp.

Untuk mengaktifkannya, siapkan layanan webhook HTTPS publik di VPS (misalnya reverse proxy HTTPS), lalu atur environment variable berikut pada service webhook:

- `GITHUB_TOKEN`: fine-grained token repository yang mempunyai **Actions: Read and write**.
- `GITHUB_OWNER`: username/organisasi pemilik repository.
- `GITHUB_REPO`: nama repository.
- `GITHUB_REF`: branch default, biasanya `main`.
- `GITHUB_WF_FILE`: `jasper_bot.yml`.
- `ALLOWED_NUMBERS`: nomor yang boleh mengirim perintah, format internasional, pisahkan dengan koma.
- `TWILIO_AUTH_TOKEN`: auth token Twilio untuk validasi signature.
- `PUBLIC_WEBHOOK_URL`: URL HTTPS lengkap endpoint Twilio, misalnya `https://bot.domainanda.id/webhook/whatsapp`.

Arahkan Twilio WhatsApp Sandbox/nomor WhatsApp Business ke endpoint `/webhook/whatsapp`. Jangan mengekspos webhook tanpa HTTPS, daftar nomor yang diizinkan, dan validasi signature Twilio.

## 8. Troubleshooting

- **Job menunggu lama / queued:** runner offline, label `indonesia` tidak cocok, atau service runner berhenti.
- **`google-chrome: command not found`:** ulangi `./scripts/install_vps.sh` pada VPS.
- **ChromeDriver error:** pastikan VPS dapat mengakses internet keluar agar Selenium Manager dapat mencocokkan Chrome dengan driver.
- **Login Jasper gagal:** pastikan URL tepat `https://report.penguin.co.id/jasperserver`, akun aktif, dan VPS dapat mengakses domain tersebut.
- **Google Sheets permission denied:** pastikan `GSHEET_ID` benar dan spreadsheet telah dibagikan ke Service Account sebagai Editor.
- **Cell 5 gagal login ERP:** periksa tiga secret `ERP_URL`, `ERP_USERNAME`, dan `ERP_PASSWORD`.
- **Lihat rincian error:** buka Actions → run terkait → log step dan unduh artifact screenshot.

## File utama

- `jasper_bot.py` — proses utama pengambilan laporan.
- `.github/workflows/jasper_bot.yml` — workflow yang menarget VPS Indonesia.
- `scripts/install_vps.sh` — pemasangan Chrome dan dependency VPS.
- `whatsapp_webhook.py` — webhook opsional untuk memicu GitHub Actions.
- `Jasper1.py` — versi lama/legacy; workflow produksi hanya menjalankan `jasper_bot.py`.
