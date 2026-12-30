# APIfinder

APIfinder adalah tools CLI sederhana untuk mencari dan merekam endpoint API dari sebuah website. Tools ini cocok untuk pemula karena bisa dijalankan hanya dengan menjawab pertanyaan di terminal.

## Cara Kerja

1. Tools membuka website memakai browser Chromium melalui Playwright.
2. Setiap respons jaringan direkam. Request bertipe `xhr`, `fetch`, atau yang mengembalikan JSON dianggap endpoint API.
3. File JavaScript yang dimuat ikut dibaca untuk mencari string yang mirip endpoint, misalnya `/api/...` atau `graphql`.
4. Pada mode otomatis, tools membuka link di dalam domain yang sama satu per satu tanpa batas halaman, kecuali kamu memberi `--halaman`.
5. Pada mode manual, kamu menjelajah sendiri. Endpoint yang terekam langsung muncul di terminal.
6. Tools juga mengecek beberapa alamat dokumentasi API umum, seperti `/openapi.json`, `/swagger.json`, dan `/wp-json/`.
7. Data sensitif seperti token, password, cookie, dan session disamarkan menjadi `***`.
8. Di akhir, tools bertanya apakah hasil mau disimpan ke `hasil_api.json`.
9. Jika kamu menekan Ctrl+C, tools berhenti dengan rapi dan tetap menyimpan hasil yang sudah terekam.

## Fitur

- Banner tampil dengan jeda singkat saat tools dijalankan.
- Tag berwarna: `[INFO]`, `[DONE]`, `[EROR]`, `[INPU]`, `[WAIT]`.
- Mode interaktif: cukup masukkan domain, contoh `situs.com`.
- Mode argumen: langsung jalan tanpa ditanya ulang.
- Mode manual (`--manual`): kamu klik dan login sendiri, hasil tampil realtime.
- Jeda waktu di beberapa bagian agar tampilan lebih nyaman dibaca.
- Batas halaman opsional lewat `--halaman`.
- Perintah `--update` untuk mengambil versi terbaru dari GitHub.

## Kebutuhan

- Python 3.8 atau lebih baru
- Playwright (`playwright>=1.40.0`)
- Browser Chromium

## Instalasi

```bash
git clone https://github.com/YogaRmdn/APIfinder.git
cd APIfinder
pip install -r requirements.txt
playwright install chromium
```

Jika browser bawaan Playwright gagal dipasang, tools akan mencoba memakai Chromium sistem (`/usr/bin/chromium`, `chromium-browser`, `google-chrome`, atau `google-chrome-stable`).

## Cara Pakai

### Mode interaktif

```bash
python apifinder.py
```

Kamu akan diminta:

1. Domain website, contoh: `situs.com` (tanda `https://` ditambahkan otomatis).
2. Mau mode manual atau tidak (`y`/`n`).

### Langsung pakai argumen

```bash
python apifinder.py situs.com
```

### Mode manual

```bash
python apifinder.py situs.com --manual
```

Browser akan terbuka. Kamu menjelajah atau login sendiri. Hasil langsung muncul di terminal. Tekan Enter kalau sudah selesai.

### Batasi jumlah halaman

```bash
python apifinder.py situs.com --halaman 5
```

Tanpa `--halaman`, tools menjelajah tanpa batas sampai antrean link habis.

### Perbarui tools

```bash
python apifinder.py --update
```

Jika folder ini hasil `git clone`, tools menjalankan `git pull`. Jika bukan, tools mengunduh ZIP versi terbaru dari GitHub lalu mengganti file tools. File `hasil_api.json` milikmu tidak disentuh.

## Hasil

Di akhir proses, tools menanyakan apakah hasil disimpan ke `hasil_api.json`. Isi file tersebut:

```json
{
  "terekam": {
    "GET https://situs.com/api/{id}": {
      "jumlah": 2,
      "status": 200,
      "tipe": "application/json",
      "contoh_url": "https://situs.com/api/***",
      "header": {},
      "body_kirim": null,
      "contoh_respons": "..."
    }
  },
  "dari_file_js": ["/api/login", "/api/user"],
  "dokumentasi": ["https://situs.com/openapi.json"]
}
```

- `terekam`: endpoint API yang terlihat saat website berjalan.
- `dari_file_js`: kandidat endpoint yang ditemukan di file JavaScript.
- `dokumentasi`: alamat dokumentasi API yang ditemukan.

## Struktur Folder

```
APIfinder/
├── apifinder.py
├── requirements.txt
├── README.md
└── assets/
    ├── banner.py
    └── colors.py
```

## Catatan

Gunakan tools ini hanya pada website yang kamu miliki atau yang kamu izin untuk diperiksa.
