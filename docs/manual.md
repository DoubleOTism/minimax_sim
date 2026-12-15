# Technický manuál

[English version](manual.en.md)

Instalace a ovládání jsou v [readme](../readme.md).

Každá funkce a třída má v kódu krátký komentář v angličtině.

## Vývoj

Potřeba je Python 3.12 nebo novější a PySide6. `scripts/setup.sh` (na Windows `scripts\windows\setup.cmd`) vytvoří `.venv` a nainstaluje projekt jako editovatelný s pytestem a ruffem. Změny v `src` se pak projeví bez další instalace.

```sh
.venv/bin/python -m pytest
.venv/bin/python -m ruff check
```

Testy se pouští z kořene projektu. Testy GUI běží bez displeje, `tests/conftest.py` jim nastaví `QT_QPA_PLATFORM=offscreen`.

## Struktura

```
minimax_sim/
├── .github/workflows/
│   └── release.yml             sestavení pro Windows a Linux po pushnutí tagu
├── deploy/
│   ├── main.py                 vstupní bod sestavení, nejdřív spustí launcher
│   ├── pysidedeploy.spec       nastavení pyside6-deploy
│   └── icon.ico, icon.png      ikona souboru sestavení
├── docs/
│   ├── manual.md               tento manuál
│   └── manual.en.md            anglická verze manuálu
├── scripts/
│   ├── setup.sh                vytvoří .venv a nainstaluje projekt
│   ├── run.sh                  spuštění a nastavení na Linuxu
│   └── windows/
│       ├── setup.ps1           totéž pro Windows, případně stáhne Python
│       ├── setup.cmd           spustí setup.ps1
│       ├── run.ps1             spuštění a nastavení na Windows
│       └── run.cmd             spustí run.ps1
├── src/minimax_sim/
│   ├── __main__.py             vstupní bod, python -m minimax_sim
│   ├── config.py               čte nastavení z proměnných prostředí
│   ├── settings.py             jména, výchozí a povolené hodnoty nastavení
│   ├── launcher.py             okno s nastavením u sestavení
│   ├── icon.svg                ikona okna
│   ├── numbers.py              zápis čísel, nekonečna, ≤ a ≥
│   ├── presets.py              vestavěné předvolby a čtení JSON
│   ├── core/
│   │   ├── events.py           události prohledávání
│   │   ├── game.py             rozhraní Game
│   │   ├── search.py           minimax a alfa-beta
│   │   └── games/
│   │       ├── abstract_tree.py    abstraktní strom a parser Rosenova zápisu
│   │       └── tictactoe.py        piškvorky a symetrie
│   ├── session/
│   │   ├── trace.py            odložené čtení událostí
│   │   ├── snapshot.py         stav stromu v daném kroku
│   │   ├── layout.py           pozice uzlů
│   │   ├── narration.py        věta do sekce Aktuální krok
│   │   ├── stats.py            čítače pro porovnání algoritmů
│   │   └── controller.py       kontroler jedné záložky
│   ├── gui/
│   │   ├── main_window.py      okno, záložky, lišta a stavový řádek
│   │   ├── simulator_page.py   jedna záložka
│   │   ├── tree_view.py        kreslení stromu
│   │   ├── side_panel.py       boční panel
│   │   ├── tree_source.py      vstup abstraktního stromu
│   │   ├── board_source.py     vstup piškvorek
│   │   ├── board_view.py       kreslení desky piškvorek
│   │   ├── help_button.py      tlačítko s otazníkem
│   │   └── theme.py            světlá a tmavá paleta
│   └── texts/
│       ├── __init__.py         výběr jazyka
│       ├── cs.py               české texty
│       └── en.py               anglické texty
├── tests/
│   ├── conftest.py             Qt bez displeje
│   ├── helpers.py              pomocné funkce testů
│   └── test_*.py               testy po jednom souboru na modul
├── presets.example.json        vzor vlastních předvoleb
├── pyproject.toml              balíček, závislosti, nastavení pytestu a ruffu
├── .gitattributes              soubory .cmd s konci řádků CRLF
├── LICENSE
├── readme.md
└── readme.en.md                anglická verze readme
```

Kód v `src/minimax_sim` je rozdělený do balíčků `core`, `session` a `gui`. V `core` jsou pravidla her a algoritmy, v `session` krokování jednoho běhu a v `gui` všechno, co používá Qt. Importuje se jen shora dolů, takže `core` a `session` jdou testovat bez okna.

Nastavení z proměnných prostředí čte `config.py`, jména proměnných, výchozí a povolené hodnoty jsou v `settings.py`. Texty v češtině a angličtině jsou v balíčku `texts`, předvolby v `presets.py` a zápis čísel, nekonečna a znaků ≤ a ≥ v `numbers.py`.

Každá záložka má vlastní `SimulatorPage` a `Controller`. Lišta dole ovládá tu, která je zrovna vidět. Při přepnutí záložky se zastaví přehrávání a nabídky v liště převezmou volby kontroleru nové záložky. Signály nabídek jsou při tom zablokované, jinak by se běh spustil znovu.

## Tok dat

Vstup hry (`TreeSource` nebo `BoardSource`) sestaví hru a pošle ji signálem `game_requested(game, depth_limit)`. `SimulatorPage` ji předá `Controller.load()`, ten spočítá rozložení stromu a založí `Trace` nad generátorem `minimax()` nebo `alphabeta()`.

Krok potom jen posune `Controller.position`, tedy index poslední provedené události. Generátor algoritmu mezi kroky stojí a `Trace` z něj přes `next()` přečte jen tolik událostí, kolik daný krok potřebuje, a jednu navíc, aby bylo poznat, jestli je krok poslední. Po pěti krocích je tak z generátoru přečtených asi šest událostí a zbytek stromu ještě není prohledaný. Celý běh se přečte až při skoku na konec.

Nakonec `SimulatorPage.refresh()` vezme z kontroleru snímek, vysvětlení a čítače a pošle je stromu a panelu.

## Algoritmy a události

Minimax i alfa-beta v `core/search.py` jsou rekurzivní generátory. Hodnoty nevrací rovnou, ale vydávají události z `core/events.py`. `Enter` přijde při vstupu do uzlu a nese meze α a β od rodiče. `Leaf` nese hodnotu listu. `BoundUpdate` přijde, když se změní α nebo β, a `Prune`, když se zbytek potomků přeskočí. `Exit` uzel uzavírá s hodnotou, nejlepším tahem a údajem, jestli je hodnota přesná, nebo jen horní či dolní mez. Na konci generátor vrátí hodnotu kořene a nejlepší tah, rekurze se skládá přes `yield from`.

Jeden krok v aplikaci je jedna událost. Uzel se pozná podle cesty indexů tahů od kořene, `()` je kořen a `(0, 1)` druhý potomek prvního potomka. Při procházení zprava doleva se indexy nemění, mění se jen pořadí návštěv.

Konvenci prořezávání určuje `prune_on_equal`, s `True` se prořezává při α ≥ β, s `False` až při α > β. Když už žádný potomek nezbývá, `Prune` se nevydá.

Alfa-beta je fail-soft, takže vrací nejlepší nalezenou hodnotu i tehdy, když leží mimo meze. Při vstupu do uzlu si zapamatuje α a β, se kterými přišel. Pokud se pod uzlem nic neprořízlo, nebo výsledek leží mezi těmi vstupními mezemi, je hodnota přesná. Pokud je menší nebo rovna vstupní α, je to horní mez, jinak dolní mez. Jestli se v podstromu něco prořízlo, posílá `_alphabeta` nahoru jako druhou část návratové hodnoty. Strom pak mez ukáže s ≤ nebo ≥.

U abstraktního stromu lze v panelu zvolit, jestli v kořeni začíná MAX, nebo MIN. Hra si to drží ve stavu `TreeState(node, is_max)`, kde se `is_max` s každým tahem otočí, a volba se předá jako `AbstractTree(tree, root_is_max=False)`. Po přepnutí se znovu načte naposledy načtený strom, ne text, který je v poli rozepsaný a nenačtený. U piškvorek tato možnost není. Kdo je na tahu, vyplývá z desky, takže pohled druhého hráče se dělá pozicí, ve které táhne O.

Směr procházení se volí ve spodní liště okna, výchozí je zleva doprava. V `minimax()` i `alphabeta()` ho řídí parametr `right_to_left` a pořadí potomků vrací `_move_order()`. Zprava doleva se jen obrátí pořadí, ve kterém se potomci zkoušejí. Indexy tahů, identifikátory uzlů i kreslení stromu zůstanou stejné, takže stejný uzel je pořád na stejném místě. Při stejné hodnotě dvou potomků zůstane nejlepší ten, který se zkoušel dřív, zprava doleva je to tedy ten více vpravo. `Prune` vypíše přeskočené indexy v pořadí, ve kterém by se zkoušely.

## Krokování

`Trace` čte události z generátoru odloženě (lazy evaluation) a ukládá si je kvůli kroku zpět. Po `MAX_EVENTS` událostech čtení zastaví a uloží chybu, kterou panel zobrazí.

Stav stromu skládá `Snapshot.build()` tak, že přehraje události od začátku. Při tom si vede zásobník otevřených uzlů. `Enter` uzel přidá na vrchol a jeho rodiče označí jako uzel na cestě. `Leaf` a `Exit` uzel ze zásobníku odeberou a aktivním se znovu stane rodič. `Prune` označí přeskočené přímé potomky jako prořezané. Že je prořezaný i celý jejich podstrom, dopočítá až kreslení. Po posledním kroku snímek sestaví optimální linii tak, že od kořene sleduje nejlepší tahy z událostí `Exit`.

Krok zpět proto nic nevrací, jen se přehraje o jednu událost míň. Kontroler si poslední snímek pamatuje pod klíčem z pozice a z toho, jestli je běh dočtený. Poslední krok totiž vypadá jinak, až je jisté, že po něm nic nepřijde, a ukáže se optimální linie.

Pozice uzlů počítá `layout()` jednou při načtení hry, a to pro celý strom do limitu hloubky. Strom se kreslí celý, aby byly vidět i neprošlé a prořezané větve. Listy dostanou x 0, 1, 2 zleva, rodič je uprostřed nad svými potomky a y je hloubka. Strom větší než `MAX_DRAWN_NODES` se nerozloží a nekreslí.

Větu do sekce Aktuální krok skládá `explain()` v `narration.py` jen z předchozích událostí. U hotového potomka čte události pozpátku až k `Enter` rodiče a sbírá hodnoty potomků, které skončily dřív. Když žádný není, rodič si hodnotu dočasně přebere. Jinak ji porovná s dosavadní nejlepší a napíše, jestli si ji rodič přebere, nechá si starou, nebo má případně stejnou. U prořezání bere meze z posledního `BoundUpdate` nebo `Enter` uzlu. Nic si nepamatuje, takže funguje pro každou hru i oba směry procházení.

Změna algoritmu, konvence prořezávání nebo směru zahodí běh a začne od nuly. Čítače v tabulce Porovnání algoritmů si pustí oba algoritmy celé zvlášť, nezávisle na krokování. Počítají se jednou a znovu jen při načtení hry nebo změně konvence či směru. Když běh narazí na `MAX_EVENTS`, čítač daného algoritmu zůstane prázdný a v tabulce je otazník.

## Vykreslení

`TreeView` nakreslí strom jednou a v dalších krocích mění jen uzly, které vypadají jinak než minule. Vzhled uzlu je jeho stav, to jestli leží na optimální linii, text hodnoty a to jestli je skrytý. `_update` ho porovnává s `_looks` z předchozího kroku a uzly se stejným vzhledem přeskočí. Krok proto stojí na velkém stromu zhruba stejně jako na malém. Meze α a β se kreslí v každém kroku znovu, jen u aktivního uzlu a jeho předků, a u listů se nekreslí.

Hrana a popisek tahu patří potomku, do kterého vedou. Nejdříve se vykreslí hrany, následně popisky a nakonec uzly, aby uzly zakryly konce hran.

Dvojklik nahradí dosažený uzel obrázkem pozice, který dodá vstup hry v `node_picture`. Když se uzel krokem zpět stane znovu nedosaženým, sbalí se. Nová hra rozbalení zruší. Volba Zobrazit desky v uzlech v panelu piškvorek (`expand_all`) rozbalí hned všechny uzly stromu, ale jen ve stromu do `MAX_EXPANDED_NODES` uzlů, jinak je zašedlá. Uzel, kam prohledávání nedošlo, má prázdnou desku (`BoardItem.set_blank`), pozice se v něm ukáže, až do něj prohledávání dojde. Dvojklik je s ní bez účinku a její vypnutí sbalí všechny uzly. Předvolba piškvorek ji s `boards_in_nodes` zapne (`true`) nebo vypne (`false`), bez toho klíče ji nechá, jak je.

Po ručním přiblížení se plocha pro posouvání rozšíří o polovinu okna na každou stranu, takže jde dostat doprostřed i krajní list. Se zapnutým sledováním drží pohled aktivní uzel v záběru, po konci běhu konec optimální linie.

Při změně barevné palety systému se spuštěnou aplikací se celý strom vykresluje znovu. Rozměry uzlů, rozestupy a barva optimální linie jsou konstanty nahoře v `tree_view.py`.

## Piškvorky

Deska je n-tice devíti polí po řádcích od levého horního rohu, pole obsahuje `"X"`, `"O"` nebo prázdný řetězec. Tah je index prázdného pole a na hraně se ukáže jako `a1` až `c3`, sloupce jdou zleva a řádky shora. Na tahu je X, když mají oba hráči stejně značek. `TicTacToe` odmítne pozici, která ve hře nastat nemůže, třeba výhru obou hráčů nebo tah po výhře.

Výhra má hodnotu 10, s `prefer_fast` 10 a počet volných polí, takže dřívější výhra má vyšší hodnotu. Výhra O je záporná, remíza 0. Na limitu hloubky `evaluate` vrátí počet linií, které X ještě může zaplnit, minus počet linií pro O. Vyjde nejvýš 8 v absolutní hodnotě, takže odhad nikdy nepřebije skutečnou výhru.

Symetrie řeší funkce `canonical()`. Desku osmkrát přeskládá podle permutací z `SYMMETRIES` (čtyři otočení, každé i zrcadlené) a vrátí nejmenší výsledek. S `merge_symmetric` si `moves()` pro každý tah spočítá kanonický tvar pozice po tahu a tah nechá, jen když takovou pozici ještě nemá.

## Formáty

V Rosenově zápisu jsou potomci vnitřního uzlu v závorkách a list je číslo:

```
( (((3 17) (2 12)) ((15) (25 0))) (((2 5) (3)) ((2 14))) )
```

Mezery a nové řádky nevadí. Čísla můžou být záporná i desetinná, `inf` a `nan` parser odmítne. Případná chyba parsování obsahuje ve svém textu pozici, kde nastala.

Deska piškvorek se zapisuje jako 9 znaků po řádcích shora, `X`, `O` nebo `.` pro prázdné pole. Mezery se ignorují, takže jde psát třeba `X.. .O. ..X`.

Soubor s vlastními předvolbami popisuje readme. Pokud je v něm chyba, aplikace se nespustí a vypíše, co je špatně.

## Nastavení

| Proměnná                  | Výchozí   | Co dělá                                 |
| ------------------------- | --------- | --------------------------------------- |
| `MINIMAX_LANG`            | `cs`      | jazyk, `cs` nebo `en`                   |
| `MINIMAX_MAX_EVENTS`      | `2000000` | limit událostí jednoho běhu             |
| `MINIMAX_MAX_DRAWN_NODES` | `100000`  | největší strom, který se kreslí         |
| `MINIMAX_WINDOW_MODE`     | `window`  | `window`, `maximized` nebo `fullscreen` |
| `MINIMAX_WINDOW_SCALE`    | `0.8`     | kolik obrazovky zabere okno             |
| `MINIMAX_THEME`           | `system`  | `system`, `light` nebo `dark`           |
| `MINIMAX_PRESETS`         | nic       | JSON s vlastními předvolbami            |

Proměnné se nastavují v `scripts/run.sh` a `scripts\windows\run.ps1`, kde jsou připravené zakomentované. Špatná hodnota skončí při startu chybou s vysvětlením problému.

Sestavení z `deploy/` místo toho ukáže při startu okno z `launcher.py` se stejnými volbami. Uloží je přes `QSettings` do profilu uživatele (`%APPDATA%\minimax_sim\minimax_sim.ini` na Windows, `~/.config/minimax_sim/minimax_sim.ini` na Linuxu) a před importem `config.py` je zapíše do proměnných prostředí, takže zbytek aplikace o launcheru neví. Okno se ukazuje při každém startu, dokud se nezaškrtne Příště nezobrazovat, Shift při startu ho vrátí. Na Waylandu se stav kláves dozví jen okno s fokusem, proto se tam před čtením Shiftu na chvíli ukáže malé okno Spouštím…, nejdéle na sekundu. `launcher.py` nesmí importovat `config.py`, hlídá to `test_launcher.py`. Spuštění ze zdrojového kódu okno nikdy neukáže.

Celá hra piškvorek od prázdné desky má 549 946 uzlů, takže se nekreslí. Se sloučenými symetriemi má 58 524 uzlů a nakreslit jde.

## Přidání hry

Algoritmy, krokování, kreslení, vysvětlení i čítače pracují jen s rozhraním `Game` z `core/game.py` a s událostmi. Nová hra potřebuje tohle:

1. Pravidla v `core/games/`. Třída musí mít metody `initial_state`, `is_max_turn`, `moves`, `apply`, `is_terminal`, `utility`, `evaluate` a `move_label`, dědit od ničeho nemusí. Stavy musí být neměnné a `moves()` musí pro stejný stav vracet tahy vždy ve stejném pořadí, protože index tahu je součástí identifikátoru uzlu.
2. Vstup hry v `gui/`, vzorem je `board_source.py`. Stránka od něj chce signál `game_requested` a metody `request_load`, `show_message`, `show_node`, `node_tooltip` a `node_picture`. Hra bez obrázku pozice vrací z `node_picture` `None`, jako `tree_source.py`.
3. Záložku v `MainWindow.__init__` přes `_add_page(SimulatorPage(...), ...)`.
4. Texty do `texts/cs.py` i `texts/en.py`.
5. Testy podle `test_tictactoe.py`. Pokud jde napsat nezávislý solver, je možné ho použít k ověření stejně jako v `test_tictactoe_reference.py`.

## Přidání algoritmu

Algoritmus, který vydává stejné události, potřebuje nový generátor v `search.py`, hodnotu v `Algorithm`, větev v `Controller._new_search()`, položku v liště a texty.

U algoritmu s novým druhem uzlu, třeba u expectimaxu s uzly náhody, je práce víc. Nová událost v `events.py` musí projít přes `Snapshot.build()`, `explain()` a `count()`. `Game` musí říct, že v uzlu táhne náhoda a s jakou pravděpodobností. `LayoutNode` a `TreeView` zatím rozlišují jen MAX a MIN, takže potřebují třetí tvar uzlu.

## Texty

Jazyk vybere `texts/__init__.py` podle `MINIMAX_LANG` až při prvním použití textu, launcher tak může použít `texts.cs` a `texts.en` dřív, než se přečte `config.py`. Nový text patří do obou souborů pod stejným jménem a se stejnými `{...}`, jinak spadne `test_texts.py`.

## Testy

Testy jsou ve složce `tests` po jednom souboru na modul. `test_search.py` hlídá přesné pořadí událostí na Rosenově příkladu, ručně spočítané, pro obě konvence i pro MIN v kořeni.

`test_tictactoe_reference.py` má vlastní solver piškvorek, který nepoužívá nic z projektu. Deska je v něm řetězec devíti znaků, linie i pravidla si píše sám a hodnotu počítá obyčejným rekurzivním minimaxem. Test projde všech 3^9 vyplnění desky a zkontroluje, že `TicTacToe` přijme právě 5 478 dosažitelných pozic. Pak ve všech otevřených pozicích se třemi a čtyřmi značkami porovná hodnotu se solverem pro minimax, pro alfa-betu s oběma konvencemi v obou směrech a pro oba algoritmy se sloučenými symetriemi, vždy s `prefer_fast` zapnutým i vypnutým.

`test_tree_view.py` kreslí strom po krocích a po každém kroku i po několika skocích tam a zpět ho porovná jako obrázek se stromem nakresleným od nuly. Přírůstkové kreslení tak nemůže ukázat nic jiného než kreslení celého stromu.
