# Ruční testy (1. výstup)

Automatické testy (`pytest`) kontrolují logiku a databázi. Tyhle věci je potřeba vyzkoušet ručně na Macu.
Tip: pro zkoušení použij čistou databázi, ať si nezaneseš skutečná data:

```bash
DAPPP_DB=/tmp/dappp-test.db ./run.sh
```

## Spuštění

- [ ] `./run.sh` na čistém klonu vytvoří `.venv`, nainstaluje závislosti a otevře okno.
- [ ] Druhé spuštění už nic neinstaluje a startuje rychle.

## Tray ikona v horní liště macOS

- [ ] Po spuštění je v horní liště ikona (kroužek s hodinami).
- [ ] Po Startu se v liště ukazuje ▶ a běžící čas (např. `▶ 0:42`), čas přibývá každou sekundu.
- [ ] Při pauze je v liště ❚❚ a čas stojí.
- [ ] Ikona a text jsou dobře vidět ve **světlé i tmavé** horní liště (macOS je sám přebarví).
- [ ] Kliknutí na ikonu otevře menu: první řádek ukazuje stav a čas, dál Start/Stop, Pause/Resume, Open DAPPP, Quit DAPPP.
- [ ] Start a Stop z menu fungují a hlavní okno se hned aktualizuje.
- [ ] Zavření hlavního okna (červené tlačítko) aplikaci **neukončí**: ikona zůstane, časovač běží dál.
- [ ] „Open DAPPP“ okno znovu ukáže.
- [ ] „Quit DAPPP“ při běžícím časovači se zeptá, jestli ho zastavit. Po „Yes“ se aplikace ukončí a záznam je uložený.
- [ ] Cmd+Q (nebo Quit v Docku) při otevřeném okně: aplikace se opravdu ukončí a běžící záznam se uloží (bez dotazu).
- [ ] Násilné ukončení (Activity Monitor → Force Quit) při běžícím časovači: po dalším spuštění se objeví hláška,
      že session byla uložena do posledního známého okamžiku (max. 30 s zpět).

> ⚠️ Text v liště jsem nemohl vyzkoušet (vyvíjel jsem na Windows). Kdyby se čas v liště zobrazoval zmáčknutý nebo
> nečitelný, dej vědět. Náhradní řešení je text přes pyobjc (`NSStatusItem`), které stejně budeme potřebovat ve 2. výstupu.

## Tmavý režim

- [ ] Přepni Předvolby systému → Vzhled → Tmavý **za běhu aplikace**. Hlavní okno, heatmapa a všechna další okna se přebarví.
- [ ] Heatmapa v tmavém režimu: lepší dny jsou jasnější zelená, dny bez dat jsou tmavě šedé, ale viditelné.
- [ ] Šedé popisky („Today's score“, „No data“…) jsou čitelné v obou režimech.
- [ ] Barevné tečky kategorií jsou vidět v obou režimech.
- [ ] Režim „Automaticky“ (přepínání podle denní doby) funguje stejně.

## Časovač a skóre

- [ ] Start bez popisu i s popisem. Enter v poli popisu spustí časovač.
- [ ] Pauza a Resume: čas během pauzy nepřibývá.
- [ ] Změna kategorie nebo popisu za běhu se uloží (viz Entries).
- [ ] Po Stopu se dnešní skóre přepočítá a dnešní čtvereček v heatmapě se obarví.
- [ ] Neproduktivní kategorie (Distraction) skóre sníží.

## Heatmapa, History a detail dne

- [ ] Najetí myší na den ukáže datum a skóre (nebo „No data“).
- [ ] Kliknutí na den otevře detail: rozpad skóre, čas podle kategorií, cíle, záznamy.
- [ ] History: přepnutí 30 / 90 dní / rok, okno se přizpůsobí šířce.
- [ ] Z detailu dne „Edit entries…“ otevře Entries na správném dni.

## Entries

- [ ] Přidání záznamu zpětně (včera 9:00–10:00) se projeví ve včerejším čtverečku heatmapy.
- [ ] Záznam přes půlnoc (23:30–00:30) se rozdělí na dva dny.
- [ ] Konec před začátkem nebo záznam v budoucnosti vyhodí chybu.
- [ ] Překrývající se záznam vyvolá dotaz, jestli uložit.
- [ ] Úprava a smazání fungují. Běžící záznam nejde upravit ani smazat.

## Goals

- [ ] Časový cíl („Math 10 min“ v kategorii School) se po 10 minutách v School sám odškrtne.
- [ ] Odškrtávací cíl jde odškrtnout v hlavním okně a ovlivní skóre.
- [ ] Archivace cíle: zmizí z dneška, minulé dny mají stejné skóre.
- [ ] Dlouhodobý cíl: termín a procento. Dvojklik v hlavním okně změní procento.
- [ ] Úkoly na dnešek: přidat (Enter), odškrtnout, smazat (✕).

## Settings

- [ ] Přidání vlastní kategorie, přejmenování (dvojklik), změna barvy, přepnutí produktivní / neproduktivní.
- [ ] Duplicitní název kategorie vyhodí hlášku.
- [ ] Archivovaná kategorie zmizí z výběru v časovači, ale staré záznamy ji pořád ukazují.
- [ ] Změna hranice streaku se hned projeví v hlavním okně.

## Data

- [ ] Po restartu aplikace jsou všechna data zpátky.
- [ ] Databáze leží v `~/Library/Application Support/DAPPP/dappp.db`.
