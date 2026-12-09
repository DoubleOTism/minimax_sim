# minimax_sim

[English version](readme.en.md)

Simulátor minimaxu a alfa-beta prořezávání. Semestrální práce 4IZ504.

Python 3.12+ a PySide6. Testováno na Arch Linuxu + KDE Plasma + Wayland a na Windows (včetně instalace Pythonu skriptem).

## Stažení

Hotová sestavení jsou v [Releases](https://github.com/DoubleOTism/minimax_sim/releases), nic se neinstaluje:

- Windows: `minimax_sim.exe`, spustí se dvojklikem. Exe není podepsané, takže Windows při prvním spuštění ukážou SmartScreen. Spustí se přes „Další informace“ a „Přesto spustit“.
- Linux: `minimax_sim-linux`, před prvním spuštěním `chmod +x minimax_sim-linux`. Potřebuje glibc 2.35 a novější (Ubuntu 22.04, Debian 12 a novější). Na X11 může chybět `libxcb-cursor0` (Ubuntu, Debian) nebo `xcb-util-cursor` (Arch).

Soubor se při každém spuštění nejdřív rozbalí do dočasné složky, start proto pár sekund trvá. Sestavení používá výchozí nastavení z `config.py`, jiné hodnoty jdou nastavit proměnnými prostředí jako v `scripts/run.sh`.

Sestavení vznikne samo po pushnutí tagu `v*` (třeba `v1.0`) na GitHub, viz `.github/workflows/release.yml`. Ručně jde stejné sestavení udělat pro systém, na kterém se spouští:

```sh
pip install . zstandard
cd deploy
pyside6-deploy -c pysidedeploy.spec -f
```

## Spuštění ze zdrojového kódu

Se systémovým Pythonem:

```sh
sudo pacman -S pyside6
./scripts/run.sh --system
```

S PySide6 z pipu ve virtuálním prostředí (vytvoří `.venv`, stačí jednou):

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

## Vlastní stromy a pozice

Strom se zapisuje v Rosenově zápisu, vnitřní uzel je seznam potomků v závorkách a list je číslo:

```
( (((3 17) (2 12)) ((15) (25 0))) (((2 5) (3)) ((2 14))) )
```

Jednorázově se strom vloží do panelu vpravo a načte přes Ctrl + Enter. Pozice piškvorek se naklikne na desce a načte tlačítkem Načíst pozici.

Aby se strom nebo pozice nabízely v předvolbách při každém spuštění, dají se přidat do JSON souboru, vzor je v `presets.example.json`:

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
      "merge_symmetric": false,
      "boards_in_nodes": false
    }
  }
}
```

Obě části jsou nepovinné. V `trees` je strom v Rosenově zápisu jako výše. V `tictactoe` je pozice piškvorek:

- `board` je deska po řádcích, `.` je prázdné pole, mezery se ignorují
- `depth_limit` je limit hloubky, `null` znamená bez limitu
- `prefer_fast` je „rychlejší výhra má vyšší hodnotu“, když chybí, je zapnuté
- `merge_symmetric` je „sloučit symetrické tahy“, když chybí, je vypnuté
- `boards_in_nodes` zapne volbu „Zobrazit desky v uzlech“ v panelu, když chybí, je vypnuté. Volbu jen zapíná, předvolba bez něj ji nevypne

Soubor se zapne v `scripts/run.sh` přes `MINIMAX_PRESETS`.

## Testy

Se systémovým Pythonem:

```sh
sudo pacman -S python-pytest
PYTHONPATH=src python -m pytest
```

Ve virtuálním prostředí `.venv`:

```sh
.venv/bin/python -m pytest
```

Na Windows:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

## Dokumentace

Jak je simulátor postavený, jak spolu části kódu komunikují a jak přidat novou hru nebo algoritmus, popisuje technický manuál v [`docs/manual.md`](docs/manual.md).

## Licence

MIT, viz [`LICENSE`](LICENSE).
