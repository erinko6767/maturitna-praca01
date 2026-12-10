"""
REŠTAURÁCIA U ERIKA – Hlavný súbor FastAPI aplikácie (main.py)
Spúšťa webový server, registruje smerovače, generuje lokálne SVG obrázky jedál
a pri prvom spustení automaticky naplní databázu restaurant.db úvodnými dátami.
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from auth import AuthRedirectException, hash_password
from database import BASE_DIR, SessionLocal, init_db_tables
from models import DiningTable, Employee, MenuItem
from routers import auth, dashboard, employees, menu, orders, reports, tables


def _ensure_menu_images() -> None:
    """
    Vygeneruje čisté vektorové SVG obrázky jedál a nápojov do static/images/,
    aby jedálny lístok vyzeral profesionálne aj bez pripojenia na internet.
    """
    images_dir: Path = BASE_DIR / "static" / "images"
    images_dir.mkdir(parents=True, exist_ok=True)

    svgs = {
        "polievka.svg": ("#fff7ed", "#f97316", "#9a3412", "POLIEVKA", "M110 132 C110 164 210 164 210 132 Z M95 130 H225 M138 112 Q144 96 138 84 M160 110 Q166 92 160 80 M182 112 Q188 96 182 84"),
        "hlavne.svg": ("#ecfdf5", "#10b981", "#065f46", "HLAVNÉ JEDLO", "M160 76 A54 54 0 1 0 160 184 A54 54 0 1 0 160 76 M160 94 A36 36 0 1 0 160 166 A36 36 0 1 0 160 94 M84 84 V176 M236 84 V176"),
        "pizza.svg": ("#fef2f2", "#ef4444", "#991b1b", "PIZZA", "M160 72 L222 178 Q160 198 98 178 Z M148 122 A6 6 0 1 0 160 122 A6 6 0 1 0 148 122 M170 146 A7 7 0 1 0 184 146 A7 7 0 1 0 170 146 M136 154 A6 6 0 1 0 148 154 A6 6 0 1 0 136 154"),
        "dezert.svg": ("#fdf2f8", "#ec4899", "#9d174d", "DEZERT", "M108 126 L212 126 L204 176 L116 176 Z M104 126 Q160 82 216 126 M160 84 A8 8 0 1 0 160 100 A8 8 0 1 0 160 84"),
        "nealko.svg": ("#eff6ff", "#3b82f6", "#1e40af", "NEALKO NÁPOJ", "M128 96 H192 L182 180 H138 Z M168 96 L186 68 H204 M134 126 H186"),
        "teple.svg": ("#fefce8", "#ca8a04", "#713f12", "TEPLÝ NÁPOJ", "M114 106 H196 V154 C196 174 114 174 114 154 Z M196 116 H212 C222 116 222 146 212 146 H196 M104 180 H206"),
    }

    for filename, (bg, accent, dark, label, path_data) in svgs.items():
        filepath = images_dir / filename
        if not filepath.exists():
            svg_content = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 220" width="320" height="220">
  <defs>
    <linearGradient id="g_{filename}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{bg}"/>
      <stop offset="100%" stop-color="#ffffff"/>
    </linearGradient>
  </defs>
  <rect width="320" height="220" rx="16" fill="url(#g_{filename})"/>
  <circle cx="272" cy="36" r="46" fill="{accent}" opacity="0.10"/>
  <circle cx="42" cy="196" r="56" fill="{accent}" opacity="0.08"/>
  <path d="{path_data}" fill="none" stroke="{dark}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
  <rect x="20" y="18" width="118" height="24" rx="12" fill="{accent}" opacity="0.16"/>
  <text x="79" y="34" font-family="Segoe UI, Arial, sans-serif" font-size="10" font-weight="700" fill="{dark}" text-anchor="middle" letter-spacing="0.8">{label}</text>
  <text x="300" y="204" font-family="Segoe UI, Arial, sans-serif" font-size="11" font-weight="700" fill="{dark}" opacity="0.45" text-anchor="end">U ERIKA</text>
</svg>'''
            filepath.write_text(svg_content, encoding="utf-8")


def _seed_initial_data() -> None:
    """Pri prvom spustení naplní databázu zamestnancami, stolmi a jedálnym lístkom."""
    db = SessionLocal()
    try:
        # 1. Predvolení zamestnanci (admin / admin123, casnik / casnik123)
        if db.query(Employee).count() == 0:
            db.add_all(
                [
                    Employee(
                        full_name="Erik Kováč (Administrátor)",
                        username="admin",
                        password_hash=hash_password("admin123"),
                        role="admin",
                        is_active=True,
                    ),
                    Employee(
                        full_name="Martin Novák (Čašník)",
                        username="casnik",
                        password_hash=hash_password("casnik123"),
                        role="casnik",
                        is_active=True,
                    ),
                ]
            )

        # 2. Minimálne 8 reštauračných stolov
        if db.query(DiningTable).count() == 0:
            initial_tables = [
                (1, "Stôl 1", 2, "Pri okne"),
                (2, "Stôl 2", 2, "Pri okne"),
                (3, "Stôl 3", 4, "Hlavná sála"),
                (4, "Stôl 4", 4, "Hlavná sála"),
                (5, "Stôl 5", 4, "Hlavná sála"),
                (6, "Stôl 6", 6, "Rodinná zóna"),
                (7, "Stôl 7", 6, "Rodinná zóna"),
                (8, "Stôl 8", 8, "Salónik U Erika"),
            ]
            for num, name, cap, zone in initial_tables:
                db.add(
                    DiningTable(
                        table_number=num,
                        name=name,
                        capacity=cap,
                        zone=zone,
                        status="volny",
                    )
                )

        # 3. 18 realistických jedál a nápojov v 6 kategóriách
        if db.query(MenuItem).count() == 0:
            initial_menu = [
                # Polievky
                ("Domáci slepačí vývar", "Poctivý vývar s domácimi rezancami, koreňovou zeleninou a petržlenovou vňaťou.", "Polievky", 3.90, "/static/images/polievka.svg"),
                ("Cesnaková krémová polievka", "Jemná cesnaková polievka podávaná so syrom a chrumkavými bylinkovými krutónmi.", "Polievky", 4.20, "/static/images/polievka.svg"),
                ("Tradičná kapustnica U Erika", "Kyslá kapusta, údené mäso, klobása, sušené hríby a čerstvý domáci chlieb.", "Polievky", 5.40, "/static/images/polievka.svg"),
                # Hlavné jedlá
                ("Bryndzové halušky so slaninou", "Ručne robené zemiakové halušky s pravou ovčou bryndzou a opraženou oravskou slaninou.", "Hlavné jedlá", 10.90, "/static/images/hlavne.svg"),
                ("Vyprážaný kurací rezeň", "Chrumkavý kurací rezeň s maslovým zemiakovým pyré a domácim uhorkovým šalátom.", "Hlavné jedlá", 11.50, "/static/images/hlavne.svg"),
                ("Grilovaná bravčová panenka", "Šťavnatá panenka v hríbovej omáčke s pečenými rozmarínovými zemiakmi.", "Hlavné jedlá", 14.90, "/static/images/hlavne.svg"),
                ("Vyprážaný syr s hranolkami", "Klasický eidam v zlatistom trojobale, chrumkavé hranolky a domáca tatárska omáčka.", "Hlavné jedlá", 9.80, "/static/images/hlavne.svg"),
                # Pizza
                ("Pizza Margherita", "Paradajkový základ San Marzano, čerstvá mozzarella fior di latte a bazalka.", "Pizza", 8.90, "/static/images/pizza.svg"),
                ("Pizza Prosciutto e Funghi", "Paradajkový základ, mozzarella, dusená šunka a čerstvé šampiňóny.", "Pizza", 10.50, "/static/images/pizza.svg"),
                ("Pizza U Erika Špeciál", "Paradajkový základ, mozzarella, saláma, slanina, červená cibuľa a feferóny.", "Pizza", 11.90, "/static/images/pizza.svg"),
                # Dezerty
                ("Domáce palacinky s Nutellou", "Dve nadýchané palacinky s lieskovoorieškovým krémom, banánom a šľahačkou.", "Dezerty", 5.50, "/static/images/dezert.svg"),
                ("Tiramisu podľa šéfkuchára", "Taliansky mascarpone dezert s espressom a kvalitným holandským kakaom.", "Dezerty", 5.90, "/static/images/dezert.svg"),
                ("Jablková štrúdľa s vanilkovou zmrzlinou", "Teplá ťahaná štrúdľa so škoricou, vlašskými orechmi a kopčekom zmrzliny.", "Dezerty", 5.20, "/static/images/dezert.svg"),
                # Nealkoholické nápoje
                ("Čapovaná Kofola 0,5 l", "Osviežujúca originálna čapovaná Kofola podávaná s plátkom citróna.", "Nealkoholické nápoje", 2.40, "/static/images/nealko.svg"),
                ("Domáca malinová limonáda 0,5 l", "Čerstvé maliny, mäta, limetka, perlivá voda a ľad.", "Nealkoholické nápoje", 3.60, "/static/images/nealko.svg"),
                ("Minerálna voda Rajec 0,33 l", "Jemne sýtená alebo nesýtená pramenitá voda v skle.", "Nealkoholické nápoje", 2.10, "/static/images/nealko.svg"),
                # Teplé nápoje
                ("Espresso 100 % Arabica", "Čerstvo pražená talianska káva s bohatou cremou, podávaná s vodou.", "Teplé nápoje", 2.30, "/static/images/teple.svg"),
                ("Cappuccino U Erika", "Dvojitá porcia jemnej mliečnej mikropeny a aromatického espressa.", "Teplé nápoje", 2.90, "/static/images/teple.svg"),
            ]
            for name, desc, cat, price, img in initial_menu:
                db.add(
                    MenuItem(
                        name=name,
                        description=desc,
                        category=cat,
                        price=price,
                        image_url=img,
                        is_available=True,
                    )
                )

        db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Inicializuje tabuľky, obrázky a testovacie dáta pri štarte servera."""
    init_db_tables()
    _ensure_menu_images()
    _seed_initial_data()
    yield


app = FastAPI(
    title="Reštaurácia U Erika – Informačný systém",
    version="1.0.0",
    lifespan=lifespan,
)

# Pripojenie statických súborov (CSS, JS, obrázky)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.middleware("http")
async def disable_protected_cache(request: Request, call_next):
    """
    Zabraňuje prehliadaču zobrazovať chránené stránky z vyrovnávacej pamäte
    po stlačení tlačidla Späť po odhlásení zamestnanca.
    """
    response = await call_next(request)
    if not request.url.path.startswith("/static"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    return response


@app.exception_handler(AuthRedirectException)
async def auth_redirect_handler(_request: Request, _exc: AuthRedirectException):
    """Presmeruje neprihláseného používateľa na prihlasovaciu stránku."""
    return RedirectResponse(url="/login", status_code=303)


# Registrácia všetkých modulov aplikácie
app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(tables.router)
app.include_router(menu.router)
app.include_router(orders.router)
app.include_router(reports.router)
app.include_router(employees.router)