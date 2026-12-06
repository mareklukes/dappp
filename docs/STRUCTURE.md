# Struktura projektu DAPPP

Krátký přehled pro prezentaci: co dělá která složka a soubor, jak se počítá skóre a jak vypadá databáze.

## Architektura ve třech vrstvách

```
  UI (Qt okna a widgety)      dappp/app, dappp/ui
          │  volá
          ▼
  Logika (čistý Python)       dappp/core          ← žádné Qt, jde testovat pytestem
          │  volá
          ▼
  Data (SQLite)               dappp/data          ← jediné místo, kde je SQL
```

- **UI** jen zobrazuje a reaguje na kliknutí. Pravidla (např. „nejde spustit dva časovače“) neřeší samo.
- **core** obsahuje všechna pravidla a výpočty. Nezávisí na Qt, takže se dá testovat bez okna.
- **data** ukládá a načítá data. Ostatní vrstvy SQL nikdy nepíšou.
- **platforms** a **camera** jsou připravená rozhraní pro 2. a 3. výstup.

## Složky a soubory

### Kořen repozitáře

| Soubor | Účel |
|---|---|
| `run.sh` / `run.ps1` | Spuštění jedním příkazem (vytvoří `.venv`, nainstaluje závislosti, spustí aplikaci). |
| `requirements.txt` | Závislosti: PySide6 (Qt) a pytest. |
| `pyproject.toml` | Název projektu a nastavení pytestu. |
| `docs/` | Dokumentace. |
| `tools/screenshots.py` | Vykreslí všechny obrazovky do PNG s ukázkovými daty (skutečnou databázi nepoužívá). |
| `DESIGN_LOG.md`, `design/` | Záznam o návrhu vzhledu a snímky obrazovek z jednotlivých kol. |
| `tests/` | Automatické testy. |

### `dappp/` – samotná aplikace

| Soubor | Účel |
|---|---|
| `__main__.py` | Vstupní bod: `python -m dappp`. |
| `__init__.py` | Název a verze aplikace. |

### `dappp/app/` – start aplikace a hlavní okno

| Soubor | Účel |
|---|---|
| `application.py` | Vytvoří databázi, controller, hlavní okno, ikonu v liště a panel. Po pádu uzavře rozběhnuté session. Řeší ukončení aplikace. |
| `controller.py` | `AppController` propojuje UI s logikou. Má signály `data_changed` (obnov okna), `session_changed` a `tick` (každou sekundu). Každých 30 s zapisuje heartbeat. |
| `main_window.py` | Hlavní okno Today: skóre, streak, časovač, heatmapa 30 dní, cíle, spodní lišta s dalšími okny. Zavření okno jen skryje. |
| `tray.py` | Ikona v horní liště macOS (ve Windows v oznamovací oblasti). Na macOS ukazuje běžící čas přímo v liště. Kliknutí otevře panel (`ui/island.py`). |

### `dappp/ui/` – vzhled, widgety a další okna

Design systém (společný vzhled pro celou aplikaci):

| Soubor | Účel |
|---|---|
| `theme.py` | Jediné místo s barvami (světlý a tmavý režim), velikostmi písma a rozestupy. Převod skóre na odstín heatmapy. |
| `style.py` | Z hodnot v `theme.py` vytvoří styl celé aplikace (Qt style sheet) a při změně světlý / tmavý ho vymění. |
| `components.py` | Společné prvky: karty a seznamy, přepínače, posuvník, horní lišta s velkým nadpisem, dialogy (Cancel · Title · Save). |
| `icons.py` | Čárové ikony jako SVG, barví se podle režimu. |

Panel, okna a widgety:

| Soubor | Účel |
|---|---|
| `island.py` | Panel z horní lišty: časovač, skóre, streak, cíle a úkoly na dnešek, graf 30 dní, tlačítka do oken. |
| `heatmap_widget.py` | Heatmapa ve dvou podobách: kalendář (hlavní okno) a ve stylu GitHubu (History; sloupce = týdny, řádky = dny). Tooltip s datem a skóre, kliknutí otevře detail. |
| `timer_widget.py` | Časovač: kategorie, popis, čas, Start / Pause / Stop. |
| `today_goals_widget.py` | Stálé cíle na dnešek a krátkodobé úkoly na dnešek. |
| `long_term_goals_widget.py` | Dlouhodobé cíle s termínem a progress barem (kliknutí = změna procenta posuvníkem). |
| `history_window.py` | Okno History: přepínač 30 dní / 90 dní / rok, heatmapa a souhrn období. |
| `day_detail_dialog.py` | Detail dne: rozpad skóre, čas podle kategorií, cíle, záznamy. |
| `entries_window.py` | Okno Entries: seznam záznamů vybraného dne, kliknutí = úprava, „+“ = nový záznam. |
| `entry_dialog.py` | Formulář jednoho záznamu (od–do, kategorie, popis) s kontrolou překryvu a smazáním. |
| `goals_window.py` | Okno Goals: správa stálých a dlouhodobých cílů. |
| `settings_window.py` | Okno Settings: kategorie (název, barva, produktivní, archivace) a hranice streaku. |

### `dappp/core/` – logika (bez Qt)

| Soubor | Účel |
|---|---|
| `models.py` | Datové třídy: `Category`, `Session`, `Pause`, `Goal`, `DailyTask`, `LongTermGoal`, `ScoreAdjustment` a výčty (mód, stav, zdroj, typ cíle). |
| `timeutils.py` | Práce s časem: ukládání v UTC, převod na místní den, rozdělení intervalu přes půlnoc, formátování. |
| `session_service.py` | Pravidla časovače: start, pauza, stop, heartbeat, obnova po pádu, ruční záznamy a jejich kontrola. |
| `day_stats.py` | Ze session spočítá čas po dnech a kategoriích (bez pauz, s rozdělením přes půlnoc). |
| `goals.py` | Vyhodnotí stálé cíle pro daný den (časový = automaticky, odškrtávací = ručně). |
| `scoring.py` | **Výpočet denního skóre.** Rozhraní `ScoringStrategy` a první vzorec `PlaceholderScoring`. |
| `streak.py` | Výpočet aktuální série dní nad hranicí. |
| `summary.py` | `SummaryService` spojí vše dohromady: pro rozsah dní vrátí čas, cíle a skóre. |

### `dappp/data/` – databáze

| Soubor | Účel |
|---|---|
| `database.py` | Otevře SQLite soubor (cesta podle systému), zapne cizí klíče, spustí migrace, vytvoří repository. |
| `migrations.py` | Schéma databáze a číslované migrace. Verze je uložená v `PRAGMA user_version`. |
| `repositories.py` | Repository třídy: jediné místo s SQL dotazy (kategorie, session, cíle, úkoly, nastavení…). |

### `dappp/platforms/` – závislé na operačním systému (připraveno)

| Soubor | Účel |
|---|---|
| `activity_monitor.py` | Rozhraní `ActivityMonitor` (která aplikace je aktivní) + prázdná implementace. |
| `app_blocker.py` | Rozhraní `AppBlocker` (blokování aplikací v Trestacím módu) + prázdná implementace. |
| `macos.py`, `windows.py` | Místa pro budoucí implementace (macOS přes pyobjc / `NSWorkspace`). |
| `factory.py` | Podle systému vybere správnou implementaci. |

Složka se jmenuje `platforms`, ne `platform`, protože `platform` je modul standardní knihovny Pythonu
a stejný název by ho zastínil.

### `dappp/camera/` – kamerová kontrola (připraveno pro 3. výstup)

| Soubor | Účel |
|---|---|
| `presence_checker.py` | Rozhraní `PresenceChecker` (je uživatel u počítače a dívá se?), výsledky `present / absent / not_looking / error`. |
| `check_policy.py` | Náhodný interval kontroly (5–20 min) a reakce: 1. přestupek = varování, další = výraznější reakce. |

Kamera se bude používat **jen v Trestacím módu**, nikdy v normálním.

### `tests/`

| Soubor | Co testuje |
|---|---|
| `test_database.py` | Migrace (nová verze nesmaže data, chybná migrace se vrátí), repository. |
| `test_scoring.py` | Vzorec skóre, bonusy a penalizace, streak. |
| `test_summary.py` | Celý řetězec: záznamy + cíle v DB → skóre dne. |
| `test_session_service.py` | Časovač, pauzy, obnova po pádu, Trestací mode nejde ukončit předčasně, ruční záznamy. |
| `test_prepared_interfaces.py` | Připravená rozhraní pro další výstupy. |
| `test_ui_smoke.py` | Otevře všechna okna bez obrazovky a ověří, že nic nespadne. |

## Výpočet skóre

Kód: `dappp/core/scoring.py`.

```
skóre = 0,7 × (produktivní čas / celkový zaznamenaný čas × 100)
      + 0,3 × (procento splněných stálých cílů)
      + bonusy − penalizace
```

Pravidla:

- **Den bez záznamů nemá skóre** (vrací se `None`, v heatmapě šedá). Není to 0.
- Den, kdy byl celý čas v neproduktivní kategorii, má skóre 0 (to není totéž jako žádná data).
- Pokud ten den neplatí žádný stálý cíl, počítá se jen časová část (váha 100 %).
- Skóre může být **přes 100** díky bonusům (Trestací mode). Nikdy neklesne pod 0.
- Krátkodobé úkoly na dnešek se do skóre nepočítají, jen stálé cíle.
- Stálý cíl platí ode dne vytvoření. Archivace ho přestane počítat od dneška, minulé dny zůstanou stejné.

Příklad: 3 h produktivně ze 4 h (75 %) a 1 ze 2 cílů (50 %) → 0,7 × 75 + 0,3 × 50 = **67,5**.

**Vyměnitelnost:** zbytek aplikace volá jen rozhraní `ScoringStrategy.score_day(DayInput) -> DayScore | None`.
Nový vzorec = nová třída se stejnou metodou a změna jednoho řádku ve funkci `default_strategy()`.
`DayScore` obsahuje i textové vysvětlení (`explanation`), které se ukáže po najetí myší na skóre.

**Streak** (`streak.py`): počet dní v řadě se skóre ≥ hranice (výchozí 60, mění se v Settings).
Den bez dat sérii přeruší. Dnešek ji nepřeruší, dokud neskončí (ráno nespadne streak na 0).

**Heatmapa:** šedá = žádná data, pak 4 odstíny podle skóre (< 25, < 50, < 75, ≤ 100) a nejsytější pro bonusový den (> 100).

## Datový model

Časy se ukládají v UTC jako text ISO 8601 (`2026-12-03T09:15:00+00:00`), den jako `YYYY-MM-DD`.
„Den“ se vždy počítá v místním čase.

```
categories ─┬─< sessions ─┬─< pauses
            │             ├─< camera_checks ─< violations      (3. výstup)
            │             └─< score_adjustments
            ├─< goals ─< goal_checks
            └─< app_category_rules                              (2. výstup)

daily_tasks   long_term_goals   settings   activity_samples (2. výstup)
```

| Tabulka | Co obsahuje | Důležité sloupce |
|---|---|---|
| `categories` | Kategorie času | `name`, `color`, `is_productive`, `is_archived` |
| `sessions` | Záznamy času | `category_id`, `start_at`, `end_at` (NULL = běží), `mode` (`normal` / `trestaci`), `status` (`running` / `completed` / `failed`), `source` (`timer` / `manual` / `auto`), `planned_duration_s`, `last_heartbeat_at`, `uuid` |
| `pauses` | Pauzy uvnitř session | `session_id`, `start_at`, `end_at` (NULL = pauza trvá) |
| `goals` | Stálé cíle | `kind` (`time` / `check`), `category_id` + `target_minutes` (časový cíl), `active_from`, `archived_at` |
| `goal_checks` | Odškrtnutí cíle v daný den | `goal_id`, `day` |
| `daily_tasks` | Krátkodobé úkoly na jeden den | `day`, `title`, `is_done` |
| `long_term_goals` | Dlouhodobé cíle | `deadline`, `progress_percent` (0–100) |
| `score_adjustments` | Bonusy (+) a penalizace (−) | `day`, `points`, `reason`, `session_id` |
| `settings` | Nastavení (klíč → JSON) | `streak_threshold`, `save_violation_snapshots`, interval kamery… |
| `app_category_rules` | *2. výstup:* aplikace → kategorie | `platform`, `app_id` (bundle id), `category_id`, `block_in_trestaci` |
| `activity_samples` | *2. výstup:* záznam aktivní aplikace | `app_id`, `start_at`, `end_at` |
| `camera_checks` | *3. výstup:* kontroly kamerou | `session_id`, `checked_at`, `result`, `snapshot_path` (jen když je ukládání zapnuté) |
| `violations` | *3. výstup:* přestupky | `kind`, `ordinal` (kolikátý), `reaction` (`warning` / `flash`), `penalty_points` |

### Migrace

- Verze schématu je v `PRAGMA user_version` (prázdná databáze = 0).
- `migrations.py` obsahuje seznam `MIGRATIONS`. Při startu se spustí všechny novější než verze v souboru,
  každá v transakci. Když migrace selže, nic se nezmění.
- Nová tabulka = přidat `Migration(2, "popis", "CREATE TABLE …")` na konec seznamu. Stará data zůstanou.

### Na co je datový model připravený

- **Trestací mode:** sloupce `mode`, `status`, `planned_duration_s`, `last_heartbeat_at`. Když se aplikace
  násilně vypne, při dalším startu `SessionService.recover_after_crash()` najde běžící session.
  Normální session uloží do posledního heartbeatu, trestací označí jako `failed` (stržení bodů přijde ve 3. výstupu
  přes `score_adjustments`). `SessionService.stop()` už teď nedovolí trestací session ukončit předčasně.
- **Automatické sledování:** `source = 'auto'` odliší automatické záznamy od ručních (ruční má přednost).
- **Server a soutěž s kamarády:** každý důležitý záznam má `uuid`, podle kterého jde později synchronizovat.

## Jak běží časovač

1. **Start** vytvoří řádek v `sessions` se `status = running` a `end_at = NULL`.
2. **Pauza** vloží řádek do `pauses` bez konce, **pokračování** ho uzavře.
3. Každých 30 s se zapíše `last_heartbeat_at` (aplikace ještě žije).
4. **Stop** uzavře případnou pauzu, nastaví `end_at` a `status = completed`.
5. Odpracovaný čas = `end_at − start_at − pauzy`. Session přes půlnoc se rozdělí mezi oba dny.
