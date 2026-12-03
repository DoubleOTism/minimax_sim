# minimax_sim

Simulátor minimaxu a alfa-beta prořezávání. Semestrální práce 4IZ504.

Python 3.12+ a PySide6. Testováno na Arch Linuxu + KDE Plasma + Wayland a na Windows (včetně instalace Pythonu skriptem).

## Spuštění

Se systémovým Pythonem:

```sh
sudo pacman -S pyside6
./scripts/run.sh --system
```

S Pythonem z pipu (vytvoří `.venv`, stačí jednou):

```sh
./scripts/setup.sh
./scripts/run.sh
```

Na X11 je dle všeho ještě potřeba `sudo pacman -S xcb-util-cursor xcb-util-wm xcb-util-image xcb-util-keysyms xcb-util-renderutil`.
Na X11 zatím nevyzkoušeno.

Nastavení se mění v `scripts/run.sh`.

### Windows

```bat
scripts\windows\setup.cmd
scripts\windows\run.cmd
```

`setup.cmd` vytvoří `.venv` a nainstaluje do něj aplikaci, stačí jednou. Když ve Windows chybí Python 3.12 nebo novější, stáhne nejdřív instalátor z python.org a nainstaluje Python jen pro aktuálního uživatele. Oba soubory jdou spustit i dvojklikem.

S Pythonem nainstalovaným ve Windows, bez `.venv`:

```bat
py -m pip install pyside6
scripts\windows\run.cmd -System
```

Skripty jsou napsané v PowerShellu (`scripts\windows\setup.ps1`, `scripts\windows\run.ps1`), soubory `.cmd` je jen spouští s `-ExecutionPolicy Bypass`. Ten platí jen pro to jedno spuštění, nastavení Windows se nemění. Nastavení aplikace se mění v `scripts\windows\run.ps1`.

## Ovládání

Šipky krokují, Home a End skočí na začátek a konec, mezerník spustí přehrávání. Ctrl + kolečko přibližuje, Ctrl + 0 přizpůsobí strom oknu, F9 schová panel.

Vlastní strom se zadává v panelu vpravo v Rosenově zápisu a načte se přes Ctrl + Enter:

```
( (((3 17) (2 12)) ((15) (25 0))) (((2 5) (3)) ((2 14))) )
```

## Vlastní předvolby

Vlastní stromy i pozice piškvorek se dají přidat do JSON souboru, vzor je v `presets.example.json`:

```json
{
  "trees": {
    "Název stromu v nabídce": "((3 12 8) (2 4 6) (14 5 2))"
  },
  "tictactoe": {
    "Název pozice v nabídce": {
      "board": "O.. .X. ...",
      "depth_limit": 3,
      "prefer_fast": true,
      "merge_symmetric": false
    }
  }
}
```

Obě části jsou nepovinné. V `trees` je strom zapsaný stejně jako v panelu. V `tictactoe` je pozice piškvorek:

- `board` je deska po řádcích, `.` je prázdné pole, mezery se ignorují
- `depth_limit` je limit hloubky, `null` znamená bez limitu
- `prefer_fast` je „rychlejší výhra má vyšší hodnotu“, když chybí, je zapnuté
- `merge_symmetric` je „sloučit symetrické tahy“, když chybí, je vypnuté

Soubor se zapne v `scripts/run.sh` přes `MINIMAX_PRESETS`.

## Testy

Se systémovým Pythonem:

```sh
sudo pacman -S python-pytest
PYTHONPATH=src python -m pytest
```

S Pythonem z pipu:

```sh
.venv/bin/python -m pytest
```

Na Windows:

```powershell
.\.venv\Scripts\python.exe -m pytest
```
