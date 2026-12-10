# Reštaurácia U Erika – Webový informačný systém (Maturitná práca)

Kompletný databázový informačný a pokladničný systém pre **Reštauráciu U Erika** postavený na technológiách **Python, FastAPI, SQLAlchemy, SQLite, Jinja2, HTML5, CSS3 a JavaScript**.

## Hlavné funkcie systému
- **Prihlasovanie zamestnancov** s bezpečným hashovaním hesiel (`PBKDF2-HMAC-SHA256`) a podpísaným `HttpOnly` cookie.
- **Dashboard (Prehľad)** so skutočnými dennými štatistikami priamo z databázy `restaurant.db`.
- **Správa stolov** – 8 predvolených stolov s farebným rozlíšením (zelená – voľný, červená – obsadený, oranžová – čaká na zaplatenie).
- **Grafický jedálny a nápojový lístok** – 18 predvolených položiek v 6 kategóriách, filtrovanie, vyhľadávanie, pridanie do objednávky a plná správa (pridanie, úprava, odstránenie).
- **Pokladňa a objednávky (POS)** – výber stola, pridávanie/úprava položiek, automatický prepočet ceny, uloženie do databázy, uzavretie účtu, úhrada (hotovosť / karta) a automatické uvoľnenie stola.
- **Tlač pokladničného dokladu (bloček)** – demonštračný pokladničný doklad pre školský projekt s podporou tlače prehliadača (`Ctrl + P` / tlačidlo *Vytlačiť bloček*).
- **Denný sumár** – prehľad všetkých dnešných objednávok, celkovej tržby, zaplatených aj nezaplatených účtov.
- **Správa zamestnancov** – pridávanie, úprava a odstraňovanie účtov (Administrátor / Čašník).

## Testovacie prihlasovacie údaje
Databáza `restaurant.db` sa vytvorí a naplní automaticky pri prvom spustení:

- **Administrátor:** používateľské meno `admin`, heslo `admin123`
- **Čašník:** používateľské meno `casnik`, heslo `casnik123`

## Návod na inštaláciu a spustenie vo Visual Studio Code (Windows 10/11)

1. Uistite sa, že máte nainštalovaný **Python 3.10 alebo novší** (pri inštalácii zaškrtnite *Add Python to PATH*).
2. Otvorte priečinok `U_Erika` vo **Visual Studio Code** (`File -> Open Folder...`).
3. Otvorte integrovaný terminál (`Ctrl + ;` alebo menu `Terminal -> New Terminal`).
4. Vytvorte a aktivujte virtuálne prostredie:

    python -m venv venv
    venv\Scripts\activate

   *(Ak PowerShell zablokuje aktiváciu, spustite príkaz nižšie a zopakujte aktiváciu:)*

    Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

5. Nainštalujte potrebné knižnice:

    pip install -r requirements.txt

6. Spustite aplikáciu:

    uvicorn main:app --reload

7. Otvorte webový prehliadač na adrese:

    http://127.0.0.1:8000

## Odporúčaný postup predvedenia na maturitnej obhajobe
1. Prihláste sa ako `admin` / `admin123`.
2. Ukážte **Prehľad (Dashboard)** so živými štatistikami a hodinami.
3. Prejdite na **Stoly**, vyberte voľný stôl a kliknite na **+ Vytvoriť objednávku**.
4. V **Pokladni** vyberte niekoľko jedál a nápojov, upravte počet kusov a kliknite na **Uložiť objednávku** (stôl zčervenie).
5. Kliknite na **Uzavrieť účet** (stôl zoranžovie – čaká na zaplatenie).
6. Kliknite na **Zaplatiť a bloček**, vyberte spôsob platby a potvrďte – vygeneruje sa pokladničný bloček s možnosťou tlače a stôl sa automaticky uvoľní (zelená).
7. Otvorte **Denný sumár** a **Prehľad** a ukážte, že tržba aj počet objednávok sa okamžite aktualizovali z databázy SQLite.
