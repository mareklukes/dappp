# Ruční testy (1. výstup)

Automatické testy (`pytest`) kontrolují logiku, databázi a to, že se všechna okna otevřou bez chyby.
Tyhle věci je potřeba vyzkoušet ručně na Macu.
Tip: pro zkoušení použij čistou databázi, ať si nezaneseš skutečná data:

```bash
DAPPP_DB=/tmp/dappp-test.db ./run.sh
```

## Spuštění

- [ ] `./run.sh` na čistém klonu vytvoří `.venv`, nainstaluje závislosti a spustí aplikaci.
- [ ] Po spuštění se pod ikonou v horní liště sám otevře panel. Hlavní okno se neotevře.
- [ ] Druhé spuštění už nic neinstaluje a startuje rychle.

## Ikona v horní liště macOS

- [ ] Po spuštění je v horní liště ikona (kroužek s hodinami).
- [ ] Po Startu se v liště ukazuje ▶ a běžící čas (např. `▶ 0:42`), čas přibývá každou sekundu.
- [ ] Při pauze je v liště ❚❚ a čas stojí.
- [ ] Ikona a text jsou dobře vidět ve **světlé i tmavé** horní liště (macOS je sám přebarví).
- [ ] Kliknutí na ikonu otevře panel, kliknutí mimo panel ho zavře.

> Kdyby se čas v liště zobrazoval zmáčknutý nebo nečitelný, náhradní řešení je text přes pyobjc (`NSStatusItem`),
> které stejně bude potřeba ve 2. výstupu.

## Panel z horní lišty

- [ ] Velké kulaté tlačítko spustí časovač, pak funguje jako Pause / Resume. Za běhu se objeví i Stop a „Recording“.
- [ ] Kliknutí na název kategorie nabídne ostatní kategorie. Změna za běhu se uloží.
- [ ] Popis: Enter spustí časovač, za běhu uloží změněný popis.
- [ ] Odškrtávací cíl a úkol jdou odškrtnout kliknutím kamkoliv na řádek. Časový cíl ručně odškrtnout nejde.
- [ ] „+“ u Today ukáže pole pro nový úkol, Enter ho přidá.
- [ ] Dlouhý název úkolu končí „…“ a celý je v tooltipu. Při více než 7 položkách se zbytek úkolů shrne do „N more“.
- [ ] Najetí na sloupec v „Last 30 days“ ukáže den a skóre, kliknutí na score, days nebo graf otevře History.
- [ ] Tlačítka dole otevřou History, Entries, Goals, Settings a hlavní okno.
- [ ] Vypínač (Quit) se při běžícím časovači zeptá, jestli ho zastavit. Po „Yes“ se aplikace ukončí a záznam je uložený.

## Zavření a ukončení

- [ ] Zavření hlavního okna (červené tlačítko) aplikaci **neukončí**: ikona zůstane, časovač běží dál.
- [ ] Cmd+Q (nebo Quit v Docku) při otevřeném okně: aplikace se opravdu ukončí a běžící záznam se uloží (bez dotazu).
- [ ] Násilné ukončení (Activity Monitor → Force Quit) při běžícím časovači: po dalším spuštění se objeví hláška,
      že session byla uložena do posledního známého okamžiku (max. 30 s zpět).

## Windows

Nový vzhled byl zatím spuštěný jen na macOS.

- [ ] Levé tlačítko na ikoně v oznamovací oblasti otevře panel nad ikonou, dvojklik hlavní okno, pravé tlačítko menu.
- [ ] Menu: první řádek ukazuje stav a čas, dál Start/Stop, Pause/Resume, Open DAPPP, Quit DAPPP.
- [ ] Všechna okna a panel vypadají stejně jako na macOS.

## Tmavý režim

- [ ] Přepni Nastavení systému → Vzhled → Tmavý **za běhu aplikace**. Panel, hlavní okno a všechna další okna se přebarví.
- [ ] Heatmapa v tmavém režimu: lepší dny jsou jasnější zelená, dny bez dat jsou tmavě šedé, ale viditelné.
- [ ] Šedé popisky a barevné tečky kategorií jsou čitelné v obou režimech.
- [ ] Režim „Automaticky“ (přepínání podle denní doby) funguje stejně.

## Hlavní okno: časovač a skóre

- [ ] Start bez popisu i s popisem. Enter v poli popisu spustí časovač.
- [ ] Pause a Stop jsou vidět jen za běhu. Čas během pauzy nepřibývá.
- [ ] Změna kategorie nebo popisu za běhu se uloží (viz Entries).
- [ ] Časovač spuštěný v panelu je vidět v hlavním okně a naopak.
- [ ] Po Stopu se dnešní skóre přepočítá a dnešní čtvereček v heatmapě se obarví.
- [ ] Neproduktivní kategorie (Distraction) skóre sníží.
- [ ] Při scrollování se velký nadpis „Today“ schová do horní lišty okna.

## Heatmapa, History a detail dne

- [ ] Najetí myší na den ukáže datum a skóre (nebo „No data“).
- [ ] „See All“ v hlavním okně otevře History.
- [ ] History: přepínač 30 Days / 90 Days / Year změní heatmapu i souhrn. Rok jde posouvat do strany.
- [ ] Kliknutí na den otevře detail: rozpad skóre, čas podle kategorií, cíle, záznamy.
- [ ] Z detailu dne „Edit“ otevře Entries na správném dni, „Done“ detail zavře.

## Entries

- [ ] Šipky přepínají dny, kliknutí na datum otevře kalendář, „Today“ se vrátí na dnešek.
- [ ] „+“ přidá záznam zpětně (včera 9:00–10:00) a ten se projeví ve včerejším čtverečku heatmapy.
- [ ] Záznam přes půlnoc (23:30–00:30) se rozdělí na dva dny.
- [ ] Konec před začátkem nejde uložit (tlačítko je neaktivní), záznam v budoucnosti vyhodí chybu.
- [ ] Překrývající se záznam vyvolá dotaz, jestli uložit.
- [ ] Kliknutí na záznam otevře úpravu, „Delete Entry“ ho po potvrzení smaže. Běžící záznam nejde upravit ani smazat.

## Goals

- [ ] Přepínač Standing / Long-term, „+“ přidá cíl, kliknutí na cíl otevře úpravu.
- [ ] Časový cíl („Math 10 min“ v kategorii School) se po 10 minutách v School sám odškrtne.
- [ ] Odškrtávací cíl jde odškrtnout v hlavním okně i v panelu a ovlivní skóre.
- [ ] Archivace cíle (v úpravě cíle): zmizí z dneška, minulé dny mají stejné skóre. „Show Archived“ ho znovu ukáže.
- [ ] Dlouhodobý cíl: termín a procento. Kliknutí v hlavním okně otevře posuvník postupu.
- [ ] Úkoly na dnešek v hlavním okně: přidat (Enter), odškrtnout, smazat (✕).

## Settings

- [ ] „Add Category“ přidá kategorii. Kliknutí na kategorii otevře úpravu názvu, barvy, produktivity a archivace.
- [ ] Duplicitní název kategorie vyhodí hlášku.
- [ ] Archivovaná kategorie zmizí z výběru v časovači, ale staré záznamy ji pořád ukazují.
- [ ] Změna hranice streaku („Minimum score“) se hned projeví v hlavním okně.

## Data

- [ ] Po restartu aplikace jsou všechna data zpátky.
- [ ] Databáze leží v `~/Library/Application Support/DAPPP/dappp.db`.
