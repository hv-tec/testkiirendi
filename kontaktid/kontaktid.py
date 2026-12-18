#!/usr/bin/env python3
"""Kontaktide korrastaja.

Loeb Google Contactsist alla laaditud CSV-faili, teeb sellest andmebaasi sinu
arvutisse ja avab brauseris lehe, kus saad kontakte otsida, filtreerida,
sildistada ning märkida, kas kontakt on era või firma oma ja milline firma.

Kasutus:
    python3 kontaktid.py contacts.csv     (Windowsis: py kontaktid.py contacts.csv)
    python3 kontaktid.py                  (avab juba olemasoleva andmebaasi)

Andmed jäävad kausta ~/kontaktid-andmed. Programm ei saada midagi internetti
ega muuda sinu Google'i kontakte. Vajab ainult Pythonit (3.8+), lisapakette ei ole.
"""
import csv
import hashlib
import io
import json
import os
import secrets
import sqlite3
import sys
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

KAUST = Path(os.environ.get("KONTAKTID_KAUST") or Path.home() / "kontaktid-andmed")
BAAS = KAUST / "kontaktid.db"
LEHED = {"/": "tabel.html", "/lihtne": "leht.html"}
TOKEN = secrets.token_urlsafe(16)
ERALDAJA = " ::: "


VALJAD = ("ees", "pere", "firma", "amet", "epost", "tel", "spv", "markus")


def baas():
    KAUST.mkdir(parents=True, exist_ok=True)
    yhendus = sqlite3.connect(BAAS)
    yhendus.row_factory = sqlite3.Row
    # alg = Google'ist tulnud seis (ei muutu), seis = sinu muudatused lehel
    yhendus.execute(
        """CREATE TABLE IF NOT EXISTS kontakt (
            voti TEXT PRIMARY KEY, jrk INTEGER, alg TEXT, google_sildid TEXT, toores TEXT,
            seis TEXT, muudetud TEXT)"""
    )
    return yhendus


def tykid(vaartus):
    return [t.strip() for t in (vaartus or "").split(ERALDAJA) if t.strip()]


def mitu(rida, eesliide):
    """Kõik väärtused veergudest nagu 'Phone 1 - Value', 'Phone 2 - Value'."""
    leitud = []
    for veerg, vaartus in rida.items():
        if veerg and veerg.startswith(eesliide + " ") and veerg.endswith("- Value"):
            leitud += tykid(vaartus)
    return leitud


def esimene(rida, *veerud):
    for veerg in veerud:
        if (rida.get(veerg) or "").strip():
            return rida[veerg].strip()
    return ""


def loe_csv(tee):
    """Google Contactsi CSV (nii uus kui vana veerunimedega kuju) -> kontaktide loend."""
    with open(tee, newline="", encoding="utf-8-sig") as fail:
        read = list(csv.DictReader(fail))
    kontaktid = {}
    for rida in read:
        telefonid = mitu(rida, "Phone")
        epostid = [e.lower() for e in mitu(rida, "E-mail")]
        ees = " ".join(x for x in (esimene(rida, "First Name", "Given Name"),
                                   esimene(rida, "Middle Name", "Additional Name")) if x)
        pere = esimene(rida, "Last Name", "Family Name")
        if not ees and not pere and esimene(rida, "Name"):
            ees, _, pere = esimene(rida, "Name").rpartition(" ")
            if not ees:
                ees, pere = pere, ""
        firma = esimene(rida, "Organization Name", "Organization 1 - Name")
        if not (ees or pere or firma or epostid or telefonid):
            continue
        sildid = [s.lstrip("* ").strip() for s in tykid(rida.get("Labels") or rida.get("Group Membership"))]
        sildid = sorted({s for s in sildid if s and s != "myContacts"})
        alg = {"ees": ees, "pere": pere, "firma": firma,
               "amet": esimene(rida, "Organization Title", "Organization 1 - Title"),
               "epost": ", ".join(epostid), "tel": ", ".join(telefonid),
               "spv": esimene(rida, "Birthday"), "markus": esimene(rida, "Notes")}
        alus = "|".join([f"{ees} {pere}".strip().lower() or firma.lower()] + sorted(epostid) + sorted(telefonid))
        voti = hashlib.sha1(alus.encode("utf-8")).hexdigest()[:16]
        kontaktid[voti] = (voti, json.dumps(alg, ensure_ascii=False),
                           json.dumps(sildid, ensure_ascii=False), json.dumps(rida, ensure_ascii=False))
    return list(kontaktid.values()), len(read)


def impordi(tee):
    kontaktid, ridu = loe_csv(tee)
    yhendus = baas()
    enne = yhendus.execute("SELECT COUNT(*) FROM kontakt").fetchone()[0]
    jrk = yhendus.execute("SELECT COALESCE(MAX(jrk), 0) FROM kontakt").fetchone()[0]
    # Uuesti laadimisel jäävad sinu muudatused (veerg seis) ja rea number alles.
    for voti, alg, sildid, toores in kontaktid:
        if yhendus.execute("SELECT 1 FROM kontakt WHERE voti=?", (voti,)).fetchone():
            yhendus.execute("UPDATE kontakt SET alg=?, google_sildid=?, toores=? WHERE voti=?",
                            (alg, sildid, toores, voti))
        else:
            jrk += 1
            yhendus.execute("INSERT INTO kontakt (voti, jrk, alg, google_sildid, toores) VALUES (?,?,?,?,?)",
                            (voti, jrk, alg, sildid, toores))
    yhendus.commit()
    parast = yhendus.execute("SELECT COUNT(*) FROM kontakt").fetchone()[0]
    yhendus.close()
    print(f"Failis {ridu} rida, andmebaasis nüüd {parast} kontakti (uusi {parast - enne}).")


def koik():
    yhendus = baas()
    read = yhendus.execute("SELECT voti, jrk, alg, google_sildid, seis FROM kontakt ORDER BY jrk").fetchall()
    yhendus.close()
    return [{"voti": r["voti"], "nr": r["jrk"], "v": json.loads(r["alg"]),
             "gs": json.loads(r["google_sildid"] or "[]"),
             "seis": json.loads(r["seis"]) if r["seis"] else None} for r in read]


def puhas_seis(x):
    """Lehelt tulnud rea seis: s = sildid, k = kuhu, kf = milline firma, m = muudetud lahtrid."""
    if not isinstance(x, dict):
        return None
    m = x.get("m") if isinstance(x.get("m"), dict) else {}
    return {"s": [str(s)[:60] for s in x.get("s", []) if str(s).strip()][:50],
            "k": x.get("k") if x.get("k") in ("era", "firma", "mõlemad", "kustutada") else "",
            "kf": str(x.get("kf") or "")[:200],
            "m": {v: str(m[v])[:500] for v in ("ees", "pere", "firma", "amet") if v in m}}


def salvesta(keha):
    yhendus = baas()
    nyyd = datetime.now().isoformat(timespec="seconds")
    arv = 0
    for voti, x in (keha.get("read") or {}).items():
        seis = puhas_seis(x)
        tekst = json.dumps(seis, ensure_ascii=False) if seis else None
        arv += yhendus.execute("UPDATE kontakt SET seis=?, muudetud=? WHERE voti=?",
                               (tekst, nyyd, str(voti))).rowcount
    yhendus.commit()
    yhendus.close()
    return {"ok": True, "salvestatud": arv}


def eksport():
    puhver = io.StringIO()
    kirjutaja = csv.writer(puhver)
    kirjutaja.writerow(["Nr", "Eesnimi", "Perenimi", "Firma", "Amet", "E-post", "Telefon", "Sünnipäev",
                        "Sildid", "Kuhu", "Milline firma", "Märkus"])
    for k in koik():
        v, seis = dict(k["v"]), k["seis"] or {}
        v.update(seis.get("m") or {})
        sildid = seis["s"] if "s" in seis else k["gs"]
        kirjutaja.writerow([k["nr"], v["ees"], v["pere"], v["firma"], v["amet"], v["epost"], v["tel"],
                            v["spv"], ERALDAJA.join(sildid), seis.get("k", ""), seis.get("kf", ""), v["markus"]])
    return "﻿" + puhver.getvalue()


class Paring(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def vasta(self, kood, sisu, tyyp="application/json; charset=utf-8", lisa=None):
        andmed = sisu if isinstance(sisu, bytes) else sisu.encode("utf-8")
        self.send_response(kood)
        self.send_header("Content-Type", tyyp)
        self.send_header("Content-Length", str(len(andmed)))
        self.send_header("Cache-Control", "no-store")
        for nimi, vaartus in (lisa or {}).items():
            self.send_header(nimi, vaartus)
        self.end_headers()
        self.wfile.write(andmed)

    def lubatud(self, paring):
        """Ainult see arvuti ja ainult leht, mille programm ise avas."""
        port = self.server.server_address[1]
        if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"):
            return False
        antud = self.headers.get("X-Token") or (parse_qs(paring.query).get("t") or [""])[0]
        return secrets.compare_digest(antud, TOKEN)

    def do_GET(self):
        paring = urlparse(self.path)
        if not self.lubatud(paring):
            return self.vasta(403, "Keelatud. Ava leht aadressilt, mille programm terminali kirjutas.",
                              "text/plain; charset=utf-8")
        if paring.path in LEHED:
            leht = Path(__file__).with_name(LEHED[paring.path]).read_text(encoding="utf-8").replace("__TOKEN__", TOKEN)
            return self.vasta(200, leht, "text/html; charset=utf-8")
        if paring.path == "/api/kontaktid":
            return self.vasta(200, json.dumps(koik(), ensure_ascii=False))
        if paring.path == "/eksport.csv":
            return self.vasta(200, eksport(), "text/csv; charset=utf-8",
                              {"Content-Disposition": 'attachment; filename="kontaktid-korrastatud.csv"'})
        self.vasta(404, "Ei leitud", "text/plain; charset=utf-8")

    def do_POST(self):
        paring = urlparse(self.path)
        if not self.lubatud(paring) or not self.headers.get("X-Token"):
            return self.vasta(403, "Keelatud", "text/plain; charset=utf-8")
        if paring.path != "/api/salvesta":
            return self.vasta(404, "Ei leitud", "text/plain; charset=utf-8")
        try:
            pikkus = int(self.headers.get("Content-Length") or 0)
            keha = json.loads(self.rfile.read(pikkus).decode("utf-8"))
            self.vasta(200, json.dumps(salvesta(keha)))
        except (ValueError, KeyError, TypeError) as viga:
            self.vasta(400, f"Vigane päring: {viga}", "text/plain; charset=utf-8")


def main():
    if len(sys.argv) > 1:
        fail = Path(sys.argv[1]).expanduser()
        if not fail.is_file():
            sys.exit(f"Faili ei leitud: {fail}")
        impordi(fail)
    elif not BAAS.exists():
        sys.exit("Andmebaasi veel ei ole. Käivita koos failiga: python3 kontaktid.py contacts.csv")
    server = None
    for port in range(8765, 8776):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), Paring)
            break
        except OSError:
            continue
    if server is None:
        sys.exit("Ühtegi vaba porti vahemikus 8765–8775 ei leitud.")
    aadress = f"http://127.0.0.1:{server.server_address[1]}/?t={TOKEN}"
    print(f"Andmebaas: {BAAS}", flush=True)
    print(f"Leht: {aadress}", flush=True)
    print("Lõpetamiseks vajuta Ctrl+C.", flush=True)
    if not os.environ.get("KONTAKTID_ILMA_BRAUSERITA"):
        webbrowser.open(aadress)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nLõpetatud. Andmed on alles.")


if __name__ == "__main__":
    main()
