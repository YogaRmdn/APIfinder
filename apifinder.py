#!/usr/bin/env python3
"""Pencari API: rekam & temukan endpoint sebuah website secara otomatis.

Pasang : pip install -r requirements.txt && playwright install chromium
Pakai  : python apifinder.py                    (mode interaktif)
         python apifinder.py situs.com
         python apifinder.py situs.com --manual (klik/login sendiri)
         python apifinder.py situs.com --halaman 5 (opsional: batasi halaman)
         python apifinder.py --update            (perbarui tool ke versi terbaru)
"""
import argparse, json, re, time, os, sys, threading
import shutil, subprocess, tempfile, urllib.request, zipfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets"))
from colors import RED, GREEN, YELLOW, BLUE, CYAN, RESET
from urllib.parse import urljoin, urlsplit, urlunsplit, parse_qsl, urlencode
from playwright.sync_api import sync_playwright

RAHASIA = re.compile(r"auth|cookie|token|key|secret|pass|session|sig", re.I)
STRING_API = re.compile(
    r"""["'`]((?:https?://[^"'`\s]+|/)[^"'`\s]*?(?:/api/|/api\b|graphql|/rest/|/v\d+/|\.json)[^"'`\s]*)["'`]""")
DOKUMEN = ["/openapi.json", "/swagger.json", "/v3/api-docs", "/swagger/v1/swagger.json",
           "/api-docs", "/wp-json/"]
LEWATI = re.compile(r"logout|signout|keluar|delete|hapus|\.(pdf|zip|jpg|png|mp4)$", re.I)
REPO_WEB = "https://github.com/YogaRmdn/APIfinder"

hasil, dari_js, js_dibaca = {}, set(), set()

INFO = f"{BLUE}[INFO]{RESET}"
DONE = f"{GREEN}[DONE]{RESET}"
EROR = f"{RED}[EROR]{RESET}"
INPU = f"{YELLOW}[INPU]{RESET}"
WAIT = f"{CYAN}[WAIT]{RESET}"


def normalisasi_url(url):
    """Terima domain saja, lalu tambahkan https:// bila perlu."""
    url = url.strip()
    if not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    return url


def luncurkan_browser(pw, manual):
    """Pakai Chromium bawaan Playwright, atau pakai browser sistem sebagai cadangan."""
    try:
        return pw.chromium.launch(headless=not manual)
    except Exception:
        for exe in ("/usr/bin/chromium", "/usr/bin/chromium-browser",
                    "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable"):
            if os.path.exists(exe):
                try:
                    return pw.chromium.launch(headless=not manual, executable_path=exe)
                except Exception:
                    continue
    print(EROR, "Browser Chromium tidak ditemukan.")
    print(INFO, "Jalankan: playwright install chromium")
    raise SystemExit(1)


def redam_peringatan_driver(pw):
    """Sembunyikan peringatan asyncio saat driver Playwright ikut tertutup oleh Ctrl+C."""
    try:
        loop = pw._loop
    except Exception:
        try:
            loop = pw._impl_obj._loop
        except Exception:
            return
    def _handler(loop, context):
        pesan = str(context.get("message", ""))
        exc = context.get("exception")
        if ("Future exception was never retrieved" in pesan
                and exc is not None
                and "Connection closed while reading from the driver" in str(exc)):
            return  # wajar terjadi saat Ctrl+C menutup driver
        loop.default_exception_handler(context)
    loop.set_exception_handler(_handler)

def sensor(data):
    if isinstance(data, dict):
        return {k: "***" if RAHASIA.search(k) else sensor(v) for k, v in data.items()}
    if isinstance(data, list):
        return [sensor(v) for v in data[:3]]
    return data

def sensor_url(url):
    p = urlsplit(url)
    q = [(k, "***" if RAHASIA.search(k) else v) for k, v in parse_qsl(p.query, True)]
    return urlunsplit((p.scheme, p.netloc, p.path, urlencode(q, safe="*"), ""))

def isi_kirim(teks):
    if not teks:
        return None
    try:
        return sensor(json.loads(teks))
    except ValueError:
        form = dict(parse_qsl(teks))
        return sensor(form) if form else "(tidak ditampilkan)"

def catat(res):
    try:
        req = res.request
        tipe = res.headers.get("content-type", "")
        if req.resource_type == "script" and res.url not in js_dibaca:
            js_dibaca.add(res.url)
            for m in STRING_API.findall(res.text()):
                dari_js.add(sensor_url(m))
            return
        if req.resource_type not in ("xhr", "fetch") and "json" not in tipe:
            return
        p = urlsplit(req.url)
        pola = re.sub(r"/(\d+|[0-9a-f]{8}-[0-9a-f-]{27}|[0-9a-f]{24,})(?=/|$)", "/{id}", p.path)
        kunci = f"{req.method} {p.scheme}://{p.netloc}{pola}"
        if kunci in hasil:
            hasil[kunci]["jumlah"] += 1
            return
        data = hasil[kunci] = {
            "jumlah": 1, "status": res.status, "tipe": tipe,
            "contoh_url": sensor_url(req.url),
            "header": sensor(dict(req.headers)),
            "body_kirim": isi_kirim(req.post_data),
        }
        print(INFO, res.status, kunci, flush=True)
        if "json" in tipe:
            data["contoh_respons"] = json.dumps(sensor(res.json()), ensure_ascii=False)[:800]
    except Exception:
        pass  # respons hilang karena pindah halaman, biner, dsb.

def gulir(page):
    for _ in range(8):
        page.mouse.wheel(0, 2500)
        page.wait_for_timeout(500)

def simpan_hasil(dokumentasi):
    with open("hasil_api.json", "w", encoding="utf-8") as f:
        json.dump({"terekam": hasil, "dari_file_js": sorted(dari_js),
                   "dokumentasi": dokumentasi}, f, indent=2, ensure_ascii=False)


def perbarui_tool():
    """Ambil versi terbaru dari GitHub (git pull bila clone, atau unduh ZIP)."""
    akar = os.path.dirname(os.path.abspath(__file__))
    print(INFO, "Memeriksa pembaruan terbaru dari GitHub...")

    # 1) Bila folder ini hasil git clone, cukup git pull.
    if os.path.isdir(os.path.join(akar, ".git")) and shutil.which("git"):
        r = subprocess.run(["git", "-C", akar, "pull", "--ff-only"],
                           capture_output=True, text=True)
        if r.returncode == 0:
            print(DONE, "Tool sudah diperbarui (git pull).")
            if r.stdout.strip():
                print(r.stdout.strip())
            return
        print(EROR, "git pull gagal, mencoba unduh dari GitHub...")

    # 2) Unduh ZIP cabang utama dari GitHub.
    data = None
    for cabang in ("main", "master"):
        url = f"{REPO_WEB}/archive/refs/heads/{cabang}.zip"
        try:
            print(INFO, f"Mengunduh {url}")
            with urllib.request.urlopen(url, timeout=20) as resp:
                data = resp.read()
            break
        except Exception:
            data = None
    if not data:
        print(EROR, "Gagal mengunduh pembaruan. Periksa koneksi internet.")
        return

    try:
        with tempfile.TemporaryDirectory() as tmp:
            zip_path = os.path.join(tmp, "repo.zip")
            with open(zip_path, "wb") as f:
                f.write(data)
            with zipfile.ZipFile(zip_path) as z:
                z.extractall(tmp)
            isi = [d for d in os.listdir(tmp) if os.path.isdir(os.path.join(tmp, d))]
            sumber = os.path.join(tmp, isi[0]) if isi else tmp
            if not os.path.isfile(os.path.join(sumber, "apifinder.py")):
                print(EROR, "File apifinder.py tidak ada di repo.")
                return
            for item in os.listdir(sumber):
                if item in ("__pycache__", ".git", "hasil_api.json"):
                    continue
                asal = os.path.join(sumber, item)
                tujuan = os.path.join(akar, item)
                if os.path.isdir(asal):
                    shutil.copytree(asal, tujuan, dirs_exist_ok=True,
                                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
                else:
                    shutil.copy2(asal, tujuan)
                print(INFO, "Diperbarui:", item)
        print(DONE, "Tool sudah diperbarui ke versi terbaru.")
    except zipfile.BadZipFile:
        print(EROR, "File pembaruan rusak atau bukan ZIP.")
    except Exception as e:
        print(EROR, f"Gagal memperbarui: {e}")


def main():
    try:
        time.sleep(1)  # jeda dulu sebelum banner muncul
        import banner  # noqa: F401  (menampilkan banner)
        time.sleep(0.5)
    except KeyboardInterrupt:
        print(f"\n{WAIT} Dihentikan paksa oleh pengguna (Ctrl+C).")
        time.sleep(0.5)
        return
    ap = argparse.ArgumentParser()
    ap.add_argument("url", nargs="?", help="alamat website yang akan dicari API-nya")
    ap.add_argument("--halaman", type=int, default=None, help="batasi jumlah halaman (default tanpa batas)")
    ap.add_argument("--manual", action="store_true", help="kamu sendiri yang menjelajah")
    ap.add_argument("--update", action="store_true", help="perbarui tool ke versi terbaru dari GitHub")
    a = ap.parse_args()

    if a.update:
        try:
            time.sleep(0.5)
            perbarui_tool()
        except KeyboardInterrupt:
            print(f"\n\n{WAIT} Dihentikan paksa oleh pengguna (Ctrl+C).")
            time.sleep(0.5)
        return

    dokumentasi = []
    try:
        time.sleep(0.5)
        # Tanpa argumen URL: masuk mode interaktif untuk pemula.
        # Dengan argumen URL: langsung pakai argumen, tanpa tanya lagi.
        if not a.url:
            a.url = input(f"{INPU} Masukkan domain website (contoh situs.com): ").strip()
            if not a.url:
                print(EROR, "Domain tidak boleh kosong.")
                return
            jawab = input(f"{INPU} Mode manual? (y/n, Enter = n): ").strip().lower()
            a.manual = jawab in ("y", "ya", "yes")
            print()
            time.sleep(0.5)
        a.url = normalisasi_url(a.url)

        host = urlsplit(a.url).netloc
        print()
        time.sleep(0.5)

        with sync_playwright() as pw:
            redam_peringatan_driver(pw)
            browser = luncurkan_browser(pw, a.manual)
            try:
                ctx = browser.new_context()
                ctx.on("response", catat)
                ctx.on("page", lambda p: p.on("websocket",
                       lambda ws: hasil.setdefault("WS " + sensor_url(ws.url), {"jumlah": 1})))
                page = ctx.new_page()

                if a.manual:
                    page.goto(a.url)
                    print(INPU, "Jelajahi situsnya di browser. Hasil muncul realtime di sini.", flush=True)
                    print(INPU, "Tekan Enter kalau sudah selesai.", flush=True)
                    selesai = threading.Event()

                    def tunggu_enter():
                        try:
                            input()
                        finally:
                            selesai.set()

                    threading.Thread(target=tunggu_enter, daemon=True).start()
                    while not selesai.is_set():
                        try:
                            page.wait_for_timeout(200)  # tetap proses event agar hasil tampil
                        except Exception:
                            break
                else:
                    antre, sudah = [a.url], set()
                    while antre and (a.halaman is None or len(sudah) < a.halaman):
                        url = antre.pop(0)
                        if url in sudah:
                            continue
                        sudah.add(url)
                        print(INFO, "Membuka", url)
                        try:
                            page.goto(url, timeout=30000)
                            page.wait_for_timeout(2000)
                            gulir(page)
                            for link in page.eval_on_selector_all("a[href]", "e => e.map(x => x.href)"):
                                link = link.split("#")[0]
                                if urlsplit(link).netloc == host and not LEWATI.search(link):
                                    antre.append(link)
                        except Exception as e:
                            print(EROR, str(e).splitlines()[0])
                        print(WAIT, "menunggu sebentar...")
                        time.sleep(1)  # jangan membebani server

                for path in DOKUMEN:
                    try:
                        r = ctx.request.get(urljoin(a.url, path), timeout=10000)
                        if r.ok and "json" in r.headers.get("content-type", ""):
                            dokumentasi.append(r.url)
                    except Exception:
                        pass
            finally:
                try:
                    browser.close()
                except Exception:
                    pass

        time.sleep(0.5)
        print(f"\n{DONE} {len(hasil)} endpoint terekam, {len(dari_js)} kandidat dari JS, "
              f"{len(dokumentasi)} dokumentasi API.\n")
        jawab = input(f"{INPU} Simpan hasil ke hasil_api.json? (y/n, Enter = y): ").strip().lower()
        if jawab in ("", "y", "ya", "yes"):
            simpan_hasil(dokumentasi)
            print(DONE, "Hasil disimpan ke hasil_api.json")
        else:
            print(INFO, "Hasil tidak disimpan.")
    except KeyboardInterrupt:
        print(f"\n\n{WAIT} Dihentikan paksa oleh pengguna (Ctrl+C).")
        time.sleep(0.5)
        print(INFO, "Menyimpan hasil yang sudah terekam...")
        time.sleep(0.5)
        try:
            simpan_hasil(dokumentasi)
            print(DONE, f"{len(hasil)} endpoint tersimpan di hasil_api.json")
            time.sleep(0.5)
        except Exception:
            print(EROR, "Gagal menyimpan hasil.")
            time.sleep(0.5)

if __name__ == "__main__":
    main()