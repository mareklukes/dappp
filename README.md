# DAPPP – Desktopová aplikace pro podporu produktivity

Desktopová aplikace, která má člověka reálně dotlačit k tomu, aby pracoval víc a soustředěněji.
Měří čas práce podle kategorií, hlídá denní cíle, počítá denní skóre a sérii (streak)
a zobrazuje historii jako heatmapu ve stylu GitHub aktivity.

Školní projekt předmětu STP, Smíchovská střední škola · autor Marek Lukeš (3.B) · konzultant Petr Šic.

## Stav projektu

| Výstup | Obsah | Stav |
|---|---|---|
| 1 | Základ desktopové aplikace (časovač, heatmapa, cíle, historie, záznamy, nastavení, tray ikona) | ✅ hotovo |
| 2 | Automatické sledování aktivní aplikace (macOS `NSWorkspace`) | připraveno rozhraní a tabulky |
| 3 | Trestací mode (pevná délka, kamera, blokování aplikací, bonusy a penalizace) | připraveno rozhraní a tabulky |
| 4 | Dokončení a prezentace | – |

## Funkce (1. výstup)

- **Kompaktní hlavní okno:** časovač Start / Pauza / Stop s kategorií a popisem, heatmapa posledních 30 dní,
  stálé cíle a úkoly na dnešek, dlouhodobé cíle s progress barem, dnešní skóre a streak.
- **History:** heatmapa za 30 / 90 / 365 dní, detail dne (rozpad skóre, čas podle kategorií, záznamy, cíle).
- **Entries:** přidání záznamu zpětně, úprava, smazání (s upozorněním na překryv).
- **Goals:** stálé cíle (časové plněné automaticky, odškrtávací) a dlouhodobé cíle.
- **Settings:** kategorie (název, barva, produktivní / neproduktivní, archivace) a hranice pro streak.
- **Tray ikona:** běžící čas, Start/Stop, Pauza, otevření okna, ukončení. Zavření okna aplikaci neukončí.
- Vzhled podle systému (světlý / tmavý režim). Všechna data zůstávají lokálně v SQLite.

## Požadavky

- Python **3.11+**
- macOS (hlavní platforma) nebo Windows

Na macOS:

```bash
brew install python@3.12
```

## Spuštění

macOS / Linux:

```bash
./run.sh
```

Windows (PowerShell):

```powershell
.\run.ps1
```

Skript při prvním spuštění vytvoří virtuální prostředí `.venv`, nainstaluje závislosti z `requirements.txt`
a spustí aplikaci (`python -m dappp`).

## Testy

```bash
.venv/bin/python -m pytest        # macOS / Linux
.venv\Scripts\python -m pytest    # Windows
```

## Kde jsou data

| Systém | Cesta k databázi |
|---|---|
| macOS | `~/Library/Application Support/DAPPP/dappp.db` |
| Windows | `%APPDATA%\DAPPP\dappp.db` |

Jinou databázi (např. na zkoušku) lze zvolit proměnnou prostředí `DAPPP_DB=/cesta/k/souboru.db`.

## Dokumentace

- [docs/STRUCTURE.md](docs/STRUCTURE.md) – struktura projektu, výpočet skóre, datový model
- [docs/MANUAL_TESTS.md](docs/MANUAL_TESTS.md) – co ručně vyzkoušet

## Licence

[MIT](LICENSE)
