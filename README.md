# DAPPP – Desktopová aplikace pro podporu produktivity

Desktopová aplikace, která má člověka reálně dotlačit k tomu, aby pracoval víc a soustředěněji.
Měří čas práce podle kategorií, hlídá denní cíle, počítá denní skóre a sérii (streak)
a zobrazuje historii jako heatmapu ve stylu GitHub aktivity.

Školní projekt předmětu STP, Smíchovská střední škola · autor Marek Lukeš (3.B) · konzultant Petr Šic.

| Panel z horní lišty (tmavý) | Panel za běhu časovače (světlý) | Hlavní okno |
|---|---|---|
| <img src="docs/images/panel-dark.png" width="260" alt="Panel z horní lišty v tmavém režimu"> | <img src="docs/images/panel-running-light.png" width="260" alt="Panel ve světlém režimu s běžícím časovačem"> | <img src="docs/images/main-window.png" width="230" alt="Hlavní okno Today"> |

*Snímky jsou s ukázkovými daty.*

## Stav projektu

| Výstup | Obsah | Stav |
|---|---|---|
| 1 | Základ desktopové aplikace (časovač, heatmapa, cíle, historie, záznamy, nastavení, tray ikona) | ✅ hotovo |
| 2 | Automatické sledování aktivní aplikace (macOS `NSWorkspace`) | připraveno rozhraní a tabulky |
| 3 | Trestací mode (pevná délka, kamera, blokování aplikací, bonusy a penalizace) | připraveno rozhraní a tabulky |
| 4 | Dokončení a prezentace | – |

## Funkce (1. výstup)

- **Ikona v horní liště:** ukazuje stav a na macOS i běžící čas. Zavření okna aplikaci neukončí.
- **Panel z horní lišty:** hlavní ovládání aplikace. Otevře se kliknutím na ikonu a obsahuje časovač
  (Start / Pauza / Stop, kategorie, popis), dnešní skóre a streak, cíle a úkoly na dnešek, graf posledních
  30 dní a tlačítka do ostatních oken.
- **Hlavní okno Today:** časovač, skóre a streak, heatmapa posledních 30 dní jako kalendář, stálé cíle,
  úkoly na dnešek a dlouhodobé cíle s postupem.
- **History:** heatmapa za 30 dní / 90 dní / rok se souhrnem, detail dne (rozpad skóre, čas podle kategorií,
  záznamy, cíle).
- **Entries:** přidání záznamu zpětně, úprava, smazání (s upozorněním na překryv).
- **Goals:** stálé cíle (časové plněné automaticky, odškrtávací) a dlouhodobé cíle.
- **Settings:** kategorie (název, barva, produktivní / neproduktivní, archivace) a hranice pro streak.
- **Spolehlivost:** po pádu se běžící záznam uloží do posledního známého okamžiku (nejvýš 30 s zpět).
- Vzhled podle systému (světlý / tmavý režim). Všechna data zůstávají lokálně v SQLite.

## Požadavky

- Python **3.11+**
- macOS (hlavní platforma) nebo Windows

Python 3.12 na macOS přes Homebrew:

```bash
brew install python@3.12
```

Nebo bez Homebrew a bez hesla správce přes [uv](https://docs.astral.sh/uv/):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
~/.local/bin/uv python install 3.12
```

## Spuštění

macOS / Linux:

```bash
./run.sh
```

Když skript hlásí starý Python (macOS má jako `python3` verzi 3.9), řekni mu, který má použít:

```bash
PYTHON=python3.12 ./run.sh                                        # Python z Homebrew
PYTHON="$(~/.local/bin/uv python find --system 3.12)" ./run.sh    # Python z uv
```

Windows (PowerShell):

```powershell
.\run.ps1
```

Skript při prvním spuštění vytvoří virtuální prostředí `.venv`, nainstaluje závislosti z `requirements.txt`
a spustí aplikaci (`python -m dappp`).

Po spuštění se **neotevře okno, ale panel u ikony v horní liště** (ve Windows v oznamovací oblasti).
Hlavní okno se otevírá tlačítkem okna v panelu vpravo dole, aplikace se ukončuje tlačítkem vedle něj.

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
- [DESIGN_LOG.md](DESIGN_LOG.md) – jak vznikal vzhled aplikace (anglicky), snímky jsou v [design/](design)

## Licence

[MIT](LICENSE)
