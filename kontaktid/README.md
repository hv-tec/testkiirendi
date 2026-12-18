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

Selle repo avalehel: roheline nupp **Code** → **Download ZIP**. Paki fail lahti allalaadimiste kaustas. Tekib kaust `testkiirendi-main`.

## 3. Käivita

Ava terminal (Macis rakendus Terminal, Windowsis PowerShell). Kopeeri kaks rida ükshaaval ja vajuta kummagi järel Enter. Esimene rida viib programmi kausta, teine käivitab selle.

Mac ja Linux:

```
cd ~/Downloads/testkiirendi-main/kontaktid
python3 kontaktid.py ~/Downloads/contacts.csv
```

Windows (PowerShell):

```
cd $HOME\Downloads\testkiirendi-main\kontaktid
py kontaktid.py $HOME\Downloads\contacts.csv
```

Brauseris avaneb leht sinu kontaktidega. Kui ei avane, kopeeri terminalist rida, mis algab `http://127.0.0.1`. Terminali aken peab jääma lahti, kuni lehte kasutad.

Kui midagi läheb valesti:

- **`can't open file ... kontaktid.py`**: terminal ei ole programmi kaustas. Tee esimene rida (`cd ...`) uuesti. Windowsis pakib lahtipakkimine kausta vahel kahekordselt; siis on tee `testkiirendi-main\testkiirendi-main\kontaktid`.
- **`Faili ei leitud`**: kontaktifail on teise nimega või teises kohas. Kirjuta `contacts.csv` asemele faili õige nimi. Kõige lihtsam on fail hiirega terminali aknasse lohistada, siis tuleb tee ise.
- **Kasutad Git'i?** Siis sobib ka `git clone https://github.com/hv-tec/testkiirendi.git` ja edasi sama kahe reaga, kaustast `testkiirendi/kontaktid`.

Kui Pythonit ei ole: Macis pakub `python3` esimesel käivitamisel paigaldust ise, Windowsis laadi see alla aadressilt [python.org/downloads](https://www.python.org/downloads/).

Järgmine kord piisab käsust ilma failita (`python3 kontaktid.py`). Kui laadid sama või uuema faili uuesti, jäävad sinu märgitud liik, firma ja sildid alles.

## 4. Korrasta

Avaneb tabel, mis käitub nagu arvutustabel:

- **Otsing** otsib kõigist veergudest. Iga veeru pealkirja all on oma **filter**: `tekst` sisaldab, `!tekst` ei sisalda, `=tekst` täpselt, `-` tühi, `*` täidetud, `a|b` üks või teine.
- **Veeru pealkiri** reastab. Nupust **Veerud** saad veerge peita.
- **Valimine:** märgi kastid (Shift + klõps valib vahemiku) või „vali kõik nähtavad“. Valik jääb alles ka siis, kui filtrit muudad.
- **Alumine riba** muudab kõiki valitud ridu korraga: lisa või eemalda silt, määra **Kuhu** (era, firma, mõlemad, kustutada) ja **milline firma**, muuda firmat või ametit.
- **Sildid vasakul:** klõps näitab selle sildiga ridu, pliiats nimetab sildi ümber või liidab teisega.
- **Lahtris muutmine:** topeltklõps eesnimel, perenimel, firmal või ametil.
- **Võta tagasi:** nupp või Cmd+Z (Ctrl+Z).
- **Hele või tume vaade:** nupp üleval paremal, valik jääb meelde.

Soovitus: vali ülalt **Otsustamata (Kuhu tühi)** ja tee see tühjaks.

Kui tabel tundub liiga tihe, on üleval link **Lihtne vaade**: sama andmebaas, vähem nuppe.

## 5. Mis edasi

Nupp **Laadi korrastatud CSV** annab tabeli sinu märgetega. Andmebaas ise on fail `kontaktid-andmed/kontaktid.db` (SQLite).

Tagasi Google'isse see programm midagi ei kirjuta. Seda saad hiljem teha oma tehisaru abiga (Claude, ChatGPT või muu), näiteks nii:

> Mul on korrastatud kontaktide tabel (lisatud). Veerus „Liik“ on era või firma, veerus „Firma“ firma nimi, veerus „Minu sildid“ minu sildid. Tee sellest plaan, kuidas need muudatused minu Google'i kontaktidesse viia nii, et olemasolevad kontaktid ei läheks topelt. Enne iga muudatust näita mulle, mis muutub, ja ära muuda midagi ilma minu kinnituseta.

Enne tagasi laadimist tee Google'i kontaktidest uus eksport varukoopiaks.

## Tähele panna

- Sinu kontaktid on teiste inimeste isikuandmed. Ära pane oma CSV-faili ega andmebaasi GitHubi, vestlusse ega veateate juurde.
- Tehisarule tabelit andes otsusta ise, kas ja mida jagad. Firma kontaktid ja erakontaktid võivad vajada eri otsust.
- See on töötoa näidisprogramm. Hooldust ega garantiid ei ole (vt [LICENSE](../LICENSE)).
