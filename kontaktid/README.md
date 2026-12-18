# Kontaktide korrastaja

Väike programm, millega teed oma Google'i kontaktidest andmebaasi **oma arvutisse** ja korrastad need brauseris: otsid, filtreerid, lisad silte ning märgid iga kontakti juurde, kas see on era või firma oma ja milline firma.

- Andmed jäävad sinu arvutisse, kausta `kontaktid-andmed` sinu kodukaustas.
- Programm ei saada midagi internetti ega muuda sinu Google'i kontakte.
- Vaja on ainult Pythonit (3.8 või uuem). Lisapakette ei ole.

## 1. Laadi kontaktid Google'ist alla

1. Ava [contacts.google.com](https://contacts.google.com).
2. Vasakul menüüs vali **Ekspordi** (Export).
3. Vali **Kontaktid** ja vorming **Google CSV**, vajuta **Ekspordi**.
4. Fail `contacts.csv` tuleb sinu allalaadimiste kausta.

Kui sul on mitu Google'i kontot (era ja töö), tee sama mõlemaga ja nimeta failid ümber, näiteks `era.csv` ja `too.csv`.

## 2. Laadi programm alla

Selle repo avalehel: roheline nupp **Code** → **Download ZIP**. Paki lahti.

## 3. Käivita

Ava terminal (Macis Terminal, Windowsis PowerShell) ja mine lahti pakitud kausta alamkausta `kontaktid`.

Mac ja Linux:

```
python3 kontaktid.py ~/Downloads/contacts.csv
```

Windows:

```
py kontaktid.py %USERPROFILE%\Downloads\contacts.csv
```

Brauseris avaneb leht sinu kontaktidega. Kui ei avane, kopeeri terminalist rida, mis algab `http://127.0.0.1`.

Kui Pythonit ei ole: Macis pakub `python3` esimesel käivitamisel paigaldust ise, Windowsis laadi see alla aadressilt [python.org/downloads](https://www.python.org/downloads/).

Järgmine kord piisab käsust ilma failita (`python3 kontaktid.py`). Kui laadid sama või uuema faili uuesti, jäävad sinu märgitud liik, firma ja sildid alles.

## 4. Korrasta

- **Otsing** leiab nime, telefoni, e-posti, firma ja sildi järgi. Mitu sõna kitsendavad tulemust.
- **Era või firma:** vali iga kontakti real. Firma puhul kirjuta, milline firma.
- **Sildid:** kirjuta lahtrisse „+ silt“ ja vajuta Enter. Hallid sildid tulid Google'ist kaasa.
- **Mitu korraga:** märgi kastid (või „vali kõik nähtavad“) ja kasuta ülal ilmuvat riba.
- **Filtrid:** näita ainult märkimata kontakte, ühte firmat või ühte silti.

Soovitus: alusta filtrist **Märkimata** ja tee see tühjaks.

## 5. Mis edasi

Nupp **Laadi korrastatud CSV** annab tabeli sinu märgetega. Andmebaas ise on fail `kontaktid-andmed/kontaktid.db` (SQLite).

Tagasi Google'isse see programm midagi ei kirjuta. Seda saad hiljem teha oma tehisaru abiga (Claude, ChatGPT või muu), näiteks nii:

> Mul on korrastatud kontaktide tabel (lisatud). Veerus „Liik“ on era või firma, veerus „Firma“ firma nimi, veerus „Minu sildid“ minu sildid. Tee sellest plaan, kuidas need muudatused minu Google'i kontaktidesse viia nii, et olemasolevad kontaktid ei läheks topelt. Enne iga muudatust näita mulle, mis muutub, ja ära muuda midagi ilma minu kinnituseta.

Enne tagasi laadimist tee Google'i kontaktidest uus eksport varukoopiaks.

## Tähele panna

- Sinu kontaktid on teiste inimeste isikuandmed. Ära pane oma CSV-faili ega andmebaasi GitHubi, vestlusse ega veateate juurde.
- Tehisarule tabelit andes otsusta ise, kas ja mida jagad. Firma kontaktid ja erakontaktid võivad vajada eri otsust.
- See on töötoa näidisprogramm. Hooldust ega garantiid ei ole (vt [LICENSE](../LICENSE)).
