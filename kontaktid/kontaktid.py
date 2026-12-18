#!/usr/bin/env python3
"""Kontaktide korrastaja.

Loeb Google Contactsist alla laaditud CSV-faili, teeb sellest andmebaasi sinu
arvutisse ja avab brauseris lehe, kus saad kontakte otsida, filtreerida,
sildistada ning märkida, kas kontakt on era või firma oma.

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
LEHT = Path(__file__).with_name("leht.html")
TOKEN = secrets.token_urlsafe(16)
ERALDAJA = " ::: "


def baas():
    KAUST.mkdir(parents=True, exist_ok=True)
    yhendus = sqlite3.connect(BAAS)
    yhendus.row_factory = sqlite3.Row
    yhendus.execute(
        """CREATE TABLE IF NOT EXISTS kontaktid (
            voti TEXT PRIMARY KEY, nimi TEXT, telefonid TEXT, epostid TEXT, org TEXT,
            google_sildid TEXT, toores TEXT,
            liik TEXT DEFAULT '', firma TEXT DEFAULT '', sildid TEXT DEFAULT '[]',
            muudetud TEXT)"""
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


def loe_csv(tee):
    """Google Contactsi CSV (nii uus kui vana veerunimedega kuju) -> kontaktide loend."""
    with open(tee, newline="", encoding="utf-8-sig") as fail:
        read = list(csv.DictReader(fail))
    kontaktid = {}
    for rida in read:
        telefonid = mitu(rida, "Phone")
        epostid = [e.lower() for e in mitu(rida, "E-mail")]
        org = rida.get("Organization Name") or rida.get("Organization 1 - Name") or ""
        osad = [rida.get(v) or "" for v in ("First Name", "Middle Name", "Last Name")]
        if not any(osad):
            osad = [rida.get(v) or "" for v in ("Given Name", "Additional Name", "Family Name")]
        nimi = " ".join(o.strip() for o in osad if o.strip()) or (rida.get("Name") or "").strip()
        nimi = nimi or org or (epostid[0] if epostid else "") or (telefonid[0] if telefonid else "")
        if not nimi:
            continue
        sildid = tykid(rida.get("Labels") or rida.get("Group Membership"))
        sildid = [s.lstrip("* ").strip() for s in sildid]
        sildid = [s for s in sildid if s and s != "myContacts"]
        alus = "|".join([nimi.lower()] + sorted(epostid) + sorted(telefonid))
        voti = hashlib.sha1(alus.encode("utf-8")).hexdigest()[:16]
        kontaktid[voti] = (voti, nimi, json.dumps(telefonid), json.dumps(epostid), org.strip(),
                           json.dumps(sildid), json.dumps(rida, ensure_ascii=False))
    return list(kontaktid.values()), len(read)


def impordi(tee):
    kontaktid, ridu = loe_csv(tee)
    yhendus = baas()
    enne = yhendus.execute("SELECT COUNT(*) FROM kontaktid").fetchone()[0]
    # Uuesti laadimisel jäävad sinu märgitud liik, firma ja sildid alles.
    yhendus.executemany(
        """INSERT INTO kontaktid (voti, nimi, telefonid, epostid, org, google_sildid, toores)
           VALUES (?,?,?,?,?,?,?)
           ON CONFLICT(voti) DO UPDATE SET nimi=excluded.nimi, telefonid=excluded.telefonid,
             epostid=excluded.epostid, org=excluded.org, google_sildid=excluded.google_sildid,
             toores=excluded.toores""",
        kontaktid,
    )
    yhendus.commit()
    parast = yhendus.execute("SELECT COUNT(*) FROM kontaktid").fetchone()[0]
    yhendus.close()
    print(f"Failis {ridu} rida, andmebaasis nüüd {parast} kontakti (uusi {parast - enne}).")


def koik():
    yhendus = baas()
    read = yhendus.execute(
        "SELECT voti, nimi, telefonid, epostid, org, google_sildid, liik, firma, sildid "
        "FROM kontaktid ORDER BY nimi COLLATE NOCASE").fetchall()
    yhendus.close()
    valjund = []
    for r in read:
        k = dict(r)
        for vali in ("telefonid", "epostid", "google_sildid", "sildid"):
            k[vali] = json.loads(k[vali] or "[]")
        valjund.append(k)
    return valjund


def muuda(keha):
    votmed = [str(v) for v in keha.get("votmed", [])][:20000]
    yhendus = baas()
    nyyd = datetime.now().isoformat(timespec="seconds")
    for voti in votmed:
        rida = yhendus.execute("SELECT liik, firma, sildid FROM kontaktid WHERE voti=?", (voti,)).fetchone()
        if not rida:
            continue
        liik, firma, sildid = rida["liik"], rida["firma"], json.loads(rida["sildid"] or "[]")
        if keha.get("liik") in ("", "era", "firma"):
            liik = keha["liik"]
        if "firma" in keha:
            firma = str(keha["firma"]).strip()[:200]
        if liik != "firma":
            firma = ""
        lisa = str(keha.get("lisa_silt") or "").strip()[:60]
        if lisa and lisa not in sildid:
            sildid.append(lisa)
        if keha.get("eemalda_silt") in sildid:
            sildid.remove(keha["eemalda_silt"])
        yhendus.execute("UPDATE kontaktid SET liik=?, firma=?, sildid=?, muudetud=? WHERE voti=?",
                        (liik, firma, json.dumps(sildid, ensure_ascii=False), nyyd, voti))
    yhendus.commit()
    yhendus.close()
    return {"ok": True, "muudetud": len(votmed)}


def eksport():
    puhver = io.StringIO()
    kirjutaja = csv.writer(puhver)
    kirjutaja.writerow(["Nimi", "Telefonid", "E-postid", "Organisatsioon", "Google'i sildid",
                        "Liik", "Firma", "Minu sildid"])
    for k in koik():
        kirjutaja.writerow([k["nimi"], ERALDAJA.join(k["telefonid"]), ERALDAJA.join(k["epostid"]),
                            k["org"], ERALDAJA.join(k["google_sildid"]), k["liik"], k["firma"],
                            ERALDAJA.join(k["sildid"])])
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
        if paring.path == "/":
            leht = LEHT.read_text(encoding="utf-8").replace("__TOKEN__", TOKEN)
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
        if paring.path != "/api/muuda":
            return self.vasta(404, "Ei leitud", "text/plain; charset=utf-8")
        try:
            pikkus = int(self.headers.get("Content-Length") or 0)
            keha = json.loads(self.rfile.read(pikkus).decode("utf-8"))
            self.vasta(200, json.dumps(muuda(keha)))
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
