"""Substack bülteni: yayının RSS akışı (https://<ad>.substack.com/feed). Kota, anahtar gerekmez."""

import html
import logging
import re

import feedparser
import requests

log = logging.getLogger("substack")

ZAMAN_ASIMI = 20
TARAYICI = {"User-Agent": "Mozilla/5.0 (YouTube-Telegram-Bildirim-Botu)"}
OZET_UZUNLUK = 220


class SubstackHatasi(Exception):
    """Geçici olabilecek hata; bot bir sonraki turda tekrar dener."""


def _duz_metin(metin: str) -> str:
    metin = re.sub(r"<[^>]+>", " ", metin or "")
    metin = " ".join(html.unescape(metin).split())
    if len(metin) > OZET_UZUNLUK:
        metin = metin[:OZET_UZUNLUK].rsplit(" ", 1)[0] + "…"
    return metin


def bultenler(adres: str) -> list[dict]:
    """Son sayılar, en yeniden eskiye: [{'id', 'baslik', 'ozet', 'link', 'resim'}]"""
    url = adres.rstrip("/") + "/feed"
    try:
        r = requests.get(url, headers=TARAYICI, timeout=ZAMAN_ASIMI)
    except requests.RequestException as e:
        raise SubstackHatasi(f"Substack akışına ulaşılamadı: {e}") from None
    if r.status_code != 200:
        raise SubstackHatasi(f"Substack akışı hata verdi (HTTP {r.status_code}). SUBSTACK_ADRESI doğru mu?")

    akis = feedparser.parse(r.content)
    if not akis.entries:
        raise SubstackHatasi("Substack akışı boş ya da okunamadı.")

    sonuc = []
    for e in akis.entries:
        link = e.get("link", "")
        resim = None
        for ek in e.get("enclosures", []):
            if ek.get("type", "").startswith("image") or ek.get("href", "").lower().split("?")[0].endswith(
                    (".jpg", ".jpeg", ".png", ".webp", ".gif")):
                resim = ek.get("href")
                break
        sonuc.append({
            "id": e.get("id") or link,
            "baslik": e.get("title", "(başlıksız)"),
            "ozet": _duz_metin(e.get("summary", "")),
            "link": link,
            "resim": resim,
        })
    return sonuc
