"""
06b - Scraping Views untuk Set Komentar Final (709 video)
=========================================================
Perbaikan sumber data views. Logika scraping diambil dari
01_pengumpulan_data/08_scrape_viewers_tambahan/scrape_views.ipynb (Blok A-F),
dijadikan satu skrip .py. Yang diganti hanya:

1. INPUT: comments.csv set final (putaran 2), bukan hasil_07_comments_01 (putaran 1).
       01_pengumpulan_data/05_scrap_komentar/hasil_07_comments/comments.csv
       (709 video, 45 influencer, 27.073 komentar; isinya sama dengan
        final_scripts/output/06_scraping_komentar/comments.csv)
2. USERNAME tiap video diambil dari kolom `username` di comments.csv itu sendiri,
   bukan dari metadata_video.csv, supaya tidak ada video yang gagal dicocokkan.
3. OUTPUT ke folder baru final_scripts/output/06b_scraping_views/, file views lama
   (yang dari putaran 1) tidak disentuh.
4. Path relatif terhadap lokasi skrip (bukan C:\\Users\\... hardcode).

Sama seperti notebook:
- (beda dari notebook) drrichardlee TIDAK dikecualikan, supaya konsisten dengan tahap 13 & 14.
- Views dibaca dari grid profil (data-e2e="video-views"), tidak membuka tiap video.
- 2 worker paralel, 2 akun TikTok (cookies akun1 & akun2), tulis CSV pakai lock.
- Video yang tidak ketemu di grid dicek eksistensinya (maks 5 per influencer per run).
- Captcha: bunyi warning.mp3 + Telegram, tunggu sampai 10 menit untuk di-solve manual.
- Resume otomatis: video yang sudah ada di video_views.csv / video_tidak_ada.csv dilewati.
- Di akhir, sisa video yang gagal ditulis ke video_gagal_cek_manual.csv.

Jalankan dari folder seleksi-influencer pakai venv:
    venv\\Scripts\\python.exe final_scripts\\06b_scraping_views_set_final.py          # scraping
    venv\\Scripts\\python.exe final_scripts\\06b_scraping_views_set_final.py --cek    # progres saja
"""

import asyncio
import csv
import json as jsonlib
import os
import random
import re
import sys
from datetime import datetime

import pandas as pd

# =========================================================================
# BLOK A -- Config
# =========================================================================
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SCRIPT_DIR)
DATA_DIR = os.path.join(ROOT_DIR, "01_pengumpulan_data")

# INPUT: set komentar final (putaran 2)
PATH_COMMENTS = os.path.join(DATA_DIR, "05_scrap_komentar", "hasil_07_comments", "comments.csv")

WARNING_MP3 = os.path.join(DATA_DIR, "03_videoid_perakun", "warning.mp3")

# 2 akun TikTok untuk scraping paralel (sama dengan notebook)
FINAL_COOKIE_DIR = os.path.join(DATA_DIR, "00_akun_playwright", "final_cookie")
PROFILE_DIR_1 = os.path.join(DATA_DIR, "00_akun_playwright", "tiktok_browser_profile_akun1")
PROFILE_DIR_2 = os.path.join(DATA_DIR, "00_akun_playwright", "tiktok_browser_profile_akun2")
COOKIES_FILE_1 = os.path.join(FINAL_COOKIE_DIR, "tiktok_cookies_akun1.json")
COOKIES_FILE_2 = os.path.join(FINAL_COOKIE_DIR, "tiktok_cookies_akun2.json")

# OUTPUT: folder baru
OUTPUT_DIR = os.path.join(SCRIPT_DIR, "output", "06b_scraping_views")
OUTPUT_VIEWS = os.path.join(OUTPUT_DIR, "video_views.csv")
OUTPUT_TIDAK_ADA = os.path.join(OUTPUT_DIR, "video_tidak_ada.csv")
OUTPUT_GAGAL = os.path.join(OUTPUT_DIR, "video_gagal_cek_manual.csv")

VIEWS_FIELDS = ["username", "video_id", "video_url", "views", "scraped_at"]
TIDAK_ADA_FIELDS = ["username", "video_id", "video_url", "alasan", "checked_at"]

EXCLUDE_USERNAMES = []   # 5 Des 2026: drrichardlee ikut diambil views-nya (konsisten dengan tahap 13 & 14)

DELAY_BETWEEN_SCROLL = (1.5, 3.0)
DELAY_WHEN_NO_NEW = (3.0, 6.0)
DELAY_BETWEEN_INFLUENCER = (20, 60)
NO_NEW_CARD_LIMIT = 20
MAX_SCROLL_PER_USER = 400
MAX_CEK_PER_RUN = 5

REALISTIC_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
)

FILE_LOCK = None  # dibuat di dalam event loop (lihat main)


class CaptchaTimeoutError(Exception):
    """Dilempar saat captcha/login wall tidak di-solve dalam batas waktu (10 menit)."""
    pass


# --- Telegram & audio alert (Cell A2) ---
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)
try:
    from credentials import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
    TELEGRAM_ENABLED = bool(TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID)
except ImportError:
    TELEGRAM_BOT_TOKEN = TELEGRAM_CHAT_ID = None
    TELEGRAM_ENABLED = False


def send_telegram_alert(message: str):
    if not TELEGRAM_ENABLED:
        print(f"   [Telegram disabled] pesan tidak dikirim: {message[:60]}...")
        return
    try:
        import requests
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        resp = requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": message}, timeout=10)
        if not resp.json().get("ok"):
            print(f"   Telegram API menolak pesan: {resp.text[:200]}")
    except Exception as e:
        print(f"   Gagal kirim Telegram alert: {e}")


def play_warning():
    if not os.path.exists(WARNING_MP3):
        print(f"   File {WARNING_MP3} tidak ketemu")
        return
    try:
        import pygame
        pygame.mixer.init()
        pygame.mixer.music.load(WARNING_MP3)
        pygame.mixer.music.play()
    except Exception as e:
        print(f"   Gagal memutar audio: {e}")


def stop_warning():
    try:
        import pygame
        if pygame.mixer.get_init():
            pygame.mixer.music.stop()
            pygame.mixer.quit()
    except Exception:
        pass


# =========================================================================
# BLOK B -- Target: {username: set(video_id)}
# =========================================================================
def _load_video_id_set(path):
    if not os.path.exists(path):
        return set()
    with open(path, "r", encoding="utf-8", newline="") as f:
        return {row["video_id"] for row in csv.DictReader(f)}


def buat_target():
    df = pd.read_csv(PATH_COMMENTS, dtype=str, keep_default_na=False, encoding="utf-8")
    df = df[(df["video_id"].str.strip() != "") & (df["username"].str.strip() != "")]
    df = df[~df["username"].isin(EXCLUDE_USERNAMES)]
    target = {}
    for uname, vid in df[["username", "video_id"]].drop_duplicates().itertuples(index=False):
        target.setdefault(uname, set()).add(vid)
    return target


def cetak_progres(target):
    semua = set().union(*target.values()) if target else set()
    ada = _load_video_id_set(OUTPUT_VIEWS) & semua
    tidak_ada = _load_video_id_set(OUTPUT_TIDAK_ADA) & semua
    catatan = f" (tanpa {', '.join(EXCLUDE_USERNAMES)})" if EXCLUDE_USERNAMES else ""
    print(f"Target        : {len(semua)} video dari {len(target)} influencer{catatan}")
    print(f"Dapat views   : {len(ada)}")
    print(f"Video dihapus : {len(tidak_ada)}")
    print(f"Belum         : {len(semua) - len(ada | tidak_ada)}")


# =========================================================================
# BLOK C -- Tulis CSV, cookies, captcha, cek eksistensi video
# =========================================================================
def _append_rows(path, fields, rows):
    if not rows:
        return
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    file_exists = os.path.exists(path)
    with open(path, "a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        if not file_exists:
            writer.writeheader()
        writer.writerows(rows)
        f.flush()
        os.fsync(f.fileno())


async def append_views_rows_locked(rows):
    async with FILE_LOCK:
        _append_rows(OUTPUT_VIEWS, VIEWS_FIELDS, rows)


async def append_tidak_ada_rows_locked(rows):
    async with FILE_LOCK:
        _append_rows(OUTPUT_TIDAK_ADA, TIDAK_ADA_FIELDS, rows)


def load_cookies_from_json(cookies_path, label=""):
    if not os.path.exists(cookies_path):
        print(f"   [{label}] Cookies file tidak ketemu: {cookies_path}")
        return None
    try:
        with open(cookies_path, "r", encoding="utf-8") as f:
            cookies = jsonlib.load(f)
        print(f"   [{label}] {len(cookies)} cookies ke-load")
        return cookies
    except Exception as e:
        print(f"   [{label}] Gagal load cookies: {e}")
        return None


async def wait_for_login_wall_clear(page, timeout=600, context_label=""):
    blocker_selectors = [
        'text="Log in to TikTok"', '[data-e2e="login-modal"]',
        'div[role="dialog"]:has-text("Log in")', 'div[role="dialog"]:has-text("Continue with")',
        'text="Drag the slider to fit the puzzle"', '[id*="captcha"]', '[class*="captcha"]',
        'iframe[src*="captcha"]', 'img[alt="Captcha" i]', 'img[alt*="captcha" i]',
    ]
    ALERT_REPEAT_EVERY = 30
    loop = asyncio.get_event_loop()
    start = loop.time()
    was_found = alert_sent = False
    last_alert_at = None

    while loop.time() - start < timeout:
        found = False
        for sel in blocker_selectors:
            try:
                elem = await page.query_selector(sel)
                if elem and await elem.is_visible():
                    found = True
                    break
            except Exception:
                continue

        if not found:
            if was_found:
                print(f"   Captcha/login wall hilang, lanjut. {context_label}")
                stop_warning()
                if alert_sent:
                    send_telegram_alert(f"Captcha solved! Lanjut scraping views!\n{context_label}")
                await asyncio.sleep(random.uniform(2, 4))
            return True

        now = loop.time()
        remaining = int(timeout - (now - start))
        if not was_found:
            print("\n" + "=" * 70)
            print(f"   CAPTCHA / LOGIN WALL TERDETEKSI {context_label}")
            print(f"   Timeout dalam {remaining} detik")
            print("=" * 70)
            play_warning()
        if last_alert_at is None or (now - last_alert_at) >= ALERT_REPEAT_EVERY:
            send_telegram_alert(f"CAPTCHA DETECTED (scraping views)!\n{context_label}\nSisa waktu: {remaining}s")
            alert_sent, last_alert_at = True, now
        was_found = True
        await asyncio.sleep(3)

    print(f"\nTIMEOUT 10 MENIT - CAPTCHA TIDAK DI-SOLVE. {context_label}")
    stop_warning()
    send_telegram_alert(f"CAPTCHA TIMEOUT!\n{context_label}\nData aman di CSV, jalankan ulang untuk resume.")
    raise CaptchaTimeoutError("Captcha/login wall tidak di-solve dalam 10 menit.")


async def is_video_unavailable_text(page):
    selectors = [
        'text=/can\\s*only\\s*be\\s*viewed\\s*in\\s*the\\s*tiktok\\s*app/i',
        'text=/only\\s*available\\s*(on|in)\\s*the\\s*tiktok\\s*app/i',
        'text=/hanya\\s*(dapat|bisa)\\s*dilihat\\s*di\\s*aplikasi\\s*tiktok/i',
        'text=/video\\s*(is\\s*)?not\\s*available/i',
        'text=/video\\s*ini\\s*tidak\\s*tersedia/i',
        'text=/this\\s*video\\s*is\\s*unavailable/i',
        'text=/page\\s*not\\s*found/i',
        'text=/couldn.?t\\s*find\\s*this\\s*account\\s*or\\s*video/i',
    ]
    for sel in selectors:
        try:
            elem = await page.query_selector(sel)
            if elem and await elem.is_visible():
                return True
        except Exception:
            continue
    return False


async def cek_video_exists(page, username, vid):
    """Return ('ada' | 'tidak_ada' | 'tidak_pasti', alasan)."""
    try:
        await page.goto(f"https://www.tiktok.com/@{username}/video/{vid}", wait_until="load", timeout=30000)
    except Exception as e:
        return "tidak_pasti", f"gagal_load: {e}"
    await asyncio.sleep(random.uniform(1.5, 2.5))
    await wait_for_login_wall_clear(page, context_label=f"cek eksistensi @{username}/{vid[:10]}")
    if await is_video_unavailable_text(page):
        return "tidak_ada", "pesan_video_unavailable"
    try:
        await page.wait_for_selector('[data-e2e="like-count"]', timeout=8000)
        return "ada", "valid_tapi_belum_ketemu_di_grid"
    except Exception:
        return "tidak_pasti", "timeout_nunggu_elemen_video"


# =========================================================================
# BLOK E -- Extract dari grid + scroll loop
# =========================================================================
async def extract_grid_pairs(page):
    pairs = {}
    anchors = await page.query_selector_all('a[href*="/video/"]')
    for a in anchors:
        try:
            href = await a.get_attribute("href")
            if not href:
                continue
            m = re.search(r"/video/(\d+)", href)
            if not m:
                continue
            views_elem = await a.query_selector('[data-e2e="video-views"]')
            if views_elem:
                views_text = (await views_elem.text_content() or "").strip()
                if views_text:
                    pairs[m.group(1)] = views_text
        except Exception:
            continue
    return pairs, anchors


async def scroll_dan_kumpulkan(page, target_video_ids, label="",
                               max_scroll=MAX_SCROLL_PER_USER, no_new_limit=NO_NEW_CARD_LIMIT):
    kumpulan, no_new_count = {}, 0
    for i in range(max_scroll):
        pairs, anchors = await extract_grid_pairs(page)
        ada_baru = False
        for vid, views in pairs.items():
            if vid not in kumpulan:
                kumpulan[vid] = views
                ada_baru = True

        target_ketemu = target_video_ids & set(kumpulan.keys())
        if (i + 1) % 10 == 0:
            print(f"      [{label}] [scroll #{i + 1}] card: {len(kumpulan)}, "
                  f"target ketemu: {len(target_ketemu)}/{len(target_video_ids)}, "
                  f"streak-no-new: {no_new_count}/{no_new_limit}")

        if target_video_ids <= set(kumpulan.keys()):
            print(f"      [{label}] Semua {len(target_video_ids)} video target ketemu di scroll #{i + 1}.")
            break
        if not ada_baru:
            no_new_count += 1
            if no_new_count >= no_new_limit:
                print(f"      [{label}] Mentok bawah di scroll #{i + 1}. "
                      f"Target ketemu: {len(target_ketemu)}/{len(target_video_ids)}.")
                break
            await asyncio.sleep(random.uniform(*DELAY_WHEN_NO_NEW))
        else:
            no_new_count = 0

        # scroll dengan 3 cara sekaligus (sama dengan notebook)
        if anchors:
            try:
                await anchors[-1].scroll_into_view_if_needed(timeout=5000)
            except Exception:
                pass
        try:
            await page.evaluate("window.scrollBy(0, 2200)")
        except Exception:
            pass
        try:
            await page.mouse.move(700, 450)
            await page.mouse.wheel(0, 2200)
        except Exception:
            pass
        await asyncio.sleep(random.uniform(*DELAY_BETWEEN_SCROLL))
    else:
        print(f"      [{label}] Kena batas MAX_SCROLL_PER_USER={max_scroll}. "
              f"Target ketemu: {len(target_video_ids & set(kumpulan.keys()))}/{len(target_video_ids)}.")
    return kumpulan


# =========================================================================
# BLOK F -- Worker paralel (2 akun)
# =========================================================================
async def run_worker_views(p, worker_label, profile_dir, cookies_path, usernames_subset,
                           target_per_user, scraped_views_set):
    cookies = load_cookies_from_json(cookies_path, label=worker_label)
    if not cookies:
        print(f"[{worker_label}] Tidak ada cookies, worker ini SKIP.")
        return 0

    os.makedirs(profile_dir, exist_ok=True)
    context = await p.chromium.launch_persistent_context(
        profile_dir, headless=False,
        viewport={"width": 1400, "height": 900}, user_agent=REALISTIC_UA,
        args=["--disable-blink-features=AutomationControlled"],
    )
    await context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined});")
    await context.add_cookies(cookies)
    page = context.pages[0] if context.pages else await context.new_page()
    try:
        await page.goto("https://www.tiktok.com", wait_until="load", timeout=30000)
        await asyncio.sleep(2)
    except Exception:
        pass

    total_baru = 0
    try:
        for idx, username in enumerate(usernames_subset, start=1):
            sisa_target = target_per_user[username] - scraped_views_set
            if not sisa_target:
                continue

            print(f"\n[{worker_label}] [{idx}/{len(usernames_subset)}] @{username}: "
                  f"{len(sisa_target)} video target tersisa")
            try:
                await page.goto(f"https://www.tiktok.com/@{username}", wait_until="load", timeout=60000)
            except Exception as e:
                print(f"   [{worker_label}] Gagal buka profil: {e}")
                continue
            await asyncio.sleep(random.uniform(2, 4))
            await wait_for_login_wall_clear(page, context_label=f"[{worker_label}] @{username}")

            hasil = await scroll_dan_kumpulkan(page, sisa_target, label=worker_label)
            rows = [{"username": username, "video_id": vid,
                     "video_url": f"https://www.tiktok.com/@{username}/video/{vid}",
                     "views": views, "scraped_at": datetime.now().isoformat()}
                    for vid, views in hasil.items() if vid in sisa_target]
            if rows:
                await append_views_rows_locked(rows)
                scraped_views_set.update(r["video_id"] for r in rows)
                total_baru += len(rows)
                print(f"   [{worker_label}] Tersimpan {len(rows)} video baru.")

            tidak_ketemu = sisa_target - set(hasil.keys())
            if tidak_ketemu:
                vids_to_check = list(tidak_ketemu)[:MAX_CEK_PER_RUN]
                print(f"   [{worker_label}] {len(tidak_ketemu)} video tidak ketemu di grid, "
                      f"cek eksistensi (maks {MAX_CEK_PER_RUN}/run)...")
                rows_tidak_ada, gagal_beruntun = [], 0
                for vid in vids_to_check:
                    status, alasan = await cek_video_exists(page, username, vid)
                    print(f"      [{worker_label}] {vid[:10]}: {status} ({alasan})")
                    if status == "tidak_ada":
                        rows_tidak_ada.append({"username": username, "video_id": vid,
                                               "video_url": f"https://www.tiktok.com/@{username}/video/{vid}",
                                               "alasan": alasan, "checked_at": datetime.now().isoformat()})
                        gagal_beruntun = 0
                    elif status == "tidak_pasti":
                        gagal_beruntun += 1
                    else:
                        gagal_beruntun = 0
                    if gagal_beruntun >= 2:
                        print(f"      [{worker_label}] 2x gagal beruntun, cek eksistensi dihentikan dulu.")
                        break
                    await asyncio.sleep(random.uniform(10, 20))
                if rows_tidak_ada:
                    await append_tidak_ada_rows_locked(rows_tidak_ada)
                    print(f"   [{worker_label}] {len(rows_tidak_ada)} video dicatat TIDAK ADA.")

            if idx < len(usernames_subset):
                delay = random.uniform(*DELAY_BETWEEN_INFLUENCER)
                print(f"   [{worker_label}] Jeda {delay:.0f}s sebelum username berikutnya...")
                await asyncio.sleep(delay)

        print(f"\n[{worker_label}] SELESAI. Total video baru: {total_baru}")
    except CaptchaTimeoutError as e:
        print(f"\n[{worker_label}] DIHENTIKAN: {e}. Jalankan ulang untuk resume.")
    finally:
        await context.close()
    return total_baru


def tulis_video_gagal(target):
    ada = _load_video_id_set(OUTPUT_VIEWS)
    tidak_ada = _load_video_id_set(OUTPUT_TIDAK_ADA)
    rows = [{"username": u, "video_id": v, "video_url": f"https://www.tiktok.com/@{u}/video/{v}"}
            for u, vids in target.items() for v in sorted(vids - ada - tidak_ada)]
    if rows:
        pd.DataFrame(rows).to_csv(OUTPUT_GAGAL, index=False)
        print(f"\n{len(rows)} video masih gagal -> {OUTPUT_GAGAL} (cek manual satu-satu)")
    else:
        if os.path.exists(OUTPUT_GAGAL):
            os.remove(OUTPUT_GAGAL)
        print("\nTidak ada video gagal: semua sudah dapat views atau dikonfirmasi tidak ada.")


async def main():
    global FILE_LOCK
    FILE_LOCK = asyncio.Lock()
    from playwright.async_api import async_playwright

    target = buat_target()
    cetak_progres(target)

    scraped_views = _load_video_id_set(OUTPUT_VIEWS)
    tidak_ada = _load_video_id_set(OUTPUT_TIDAK_ADA)
    sisa = {u: v - scraped_views - tidak_ada for u, v in target.items()}
    sisa = {u: v for u, v in sisa.items() if v}
    if not sisa:
        print("Semua target sudah selesai.")
        tulis_video_gagal(target)
        return

    usernames_all = list(sisa.keys())
    random.shuffle(usernames_all)
    half = len(usernames_all) // 2
    print(f"\nWorker 1: {half} username, Worker 2: {len(usernames_all) - half} username")
    send_telegram_alert(f"[06b] Scraping views set final mulai. {len(usernames_all)} username, "
                        f"{sum(len(v) for v in sisa.values())} video.")

    async with async_playwright() as p:
        hasil = await asyncio.gather(
            run_worker_views(p, "WORKER-1", PROFILE_DIR_1, COOKIES_FILE_1,
                             usernames_all[:half], sisa, scraped_views),
            run_worker_views(p, "WORKER-2", PROFILE_DIR_2, COOKIES_FILE_2,
                             usernames_all[half:], sisa, scraped_views),
            return_exceptions=True,
        )
    for h in hasil:
        if isinstance(h, Exception):
            print(f"Salah satu worker error: {h!r}")
    total = sum(h for h in hasil if isinstance(h, int))
    print(f"\nSEMUA WORKER SELESAI. Total video baru: {total}\n")
    send_telegram_alert(f"[06b] Scraping views set final selesai. Total baru: {total}")

    cetak_progres(target)
    tulis_video_gagal(target)


if __name__ == "__main__":
    if "--cek" in sys.argv:
        cetak_progres(buat_target())
    else:
        asyncio.run(main())
