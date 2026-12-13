# YT Skip-Add Tool

Piccolo tool Python che controlla lo schermo a intervalli regolari, legge il testo
con l'OCR (Tesseract) e, quando trova un pulsante come **"Salta"** o
**"Ignora sondaggio"**, ci clicca sopra automaticamente.

Il clic avviene sul punto esatto in cui è stato riconosciuto il testo, quindi
non servono coordinate fisse e funziona su più monitor.

## Uso rapido con l'eseguibile

Se hai già `SkipAddTool.exe` non serve installare niente, nemmeno Python o
Tesseract: sono inclusi nell'eseguibile.

1. Copia `SkipAddTool.exe` in una cartella qualsiasi.
2. Avvialo con doppio clic, oppure da terminale per usare le opzioni
   (es. `SkipAddTool.exe --dry-run --debug`).
3. Al primo avvio crea `config.ini` nella stessa cartella: modificalo e riavvia.
   Anche `output.txt` e la cartella `splits/` vengono creati lì.

> Al primo avvio Windows SmartScreen può mostrare "PC protetto da Windows",
> perché l'eseguibile non è firmato: clicca *Ulteriori informazioni* →
> *Esegui comunque*. L'avvio richiede qualche secondo, perché l'exe si
> scompatta in una cartella temporanea.

### Creare l'eseguibile

Su un PC con il progetto clonato e Tesseract installato (vedi sotto):

```bash
pip install -r requirements-dev.txt
python build.py
```

Il risultato è `dist\SkipAddTool.exe` (circa 90 MB). Se Tesseract non è nel
percorso standard: `python build.py --tesseract-dir "D:\Tesseract-OCR"`.

## Requisiti (per usarlo da sorgente)

- **Windows** (testato su Windows 11)
- **Python 3.10+**
- **Tesseract OCR** con la lingua italiana (`ita`)

### Installare Tesseract

1. Scarica l'installer per Windows da
   <https://github.com/UB-Mannheim/tesseract/wiki>.
2. Durante l'installazione, in *Additional language data*, seleziona **Italian**.
3. Aggiungi la cartella di installazione (di solito `C:\Program Files\Tesseract-OCR`)
   alla variabile d'ambiente `PATH`.
4. Verifica da terminale:

   ```
   tesseract --list-langs
   ```

   Nell'elenco deve comparire `ita`.

## Installazione

```bash
git clone https://github.com/BenettiFabio/YT-Skip-Add-Tool.git
cd YT-Skip-Add-Tool
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Uso

```bash
python main.py
```

Il tool resta in esecuzione e controlla lo schermo ogni 2 secondi.
Premi **CTRL+C** per terminarlo.

Ogni clic viene stampato a terminale e registrato in `output.txt`, per esempio:

```
2026-12-12 15:42:10 'Salta' trovato (monitor 1, area large) -> clic in (1795, 1010)
```

### Primo avvio: prova senza clic

Prima di lasciarlo cliccare, conviene verificare che riconosca il pulsante:

```bash
python main.py --dry-run --debug
```

- `--dry-run` segnala il pulsante ma **non clicca**.
- `--debug` stampa ogni ciclo e salva in `splits/` le immagini analizzate
  (`monitor1_small.png`, `monitor1_large.png`, ...). Aprile durante un annuncio
  per controllare che il pulsante sia dentro l'area ritagliata.

### Opzioni da riga di comando

| Opzione | Descrizione |
|---|---|
| `-c`, `--config FILE` | File di configurazione (default `config.ini`) |
| `--small` / `--medium` / `--large` | Controlla solo le aree indicate (sovrascrive il config) |
| `--monitors MONITOR ...` | Monitor da controllare, es. `--monitors primary` (sovrascrive il config) |
| `--list-monitors` | Mostra i monitor rilevati, con i loro ruoli, ed esce |
| `--strings TESTO ...` | Testi da cercare, es. `--strings Salta "Ignora sondaggio"` |
| `--output FILE` | File in cui registrare i clic (default `output.txt`) |
| `--dry-run` | Cerca e segnala senza cliccare |
| `--debug` | Salva i ritagli in `splits/` e stampa ogni ciclo |

## Configurazione (`config.ini`)

Se il file non esiste viene creato al primo avvio con i valori predefiniti.

```ini
[general]
# Intervallo tra un controllo e il successivo, in secondi
interval_seconds = 2
# Pausa dopo un clic, per non cliccare più volte lo stesso pulsante
cooldown_seconds = 5
# Monitor da controllare (vedi "Più monitor")
monitors = all

[screen_sizes]
# Aree dello schermo da controllare (se nessuna è attiva, le controlla tutte)
small = false
medium = false
large = true

# Facoltativo: aree diverse per un singolo monitor
# [monitor.internal]
# regions = small, medium

[search_strings]
# Testi da cercare, separati da virgola
default = Salta, Ignora sondaggio
```

### Più monitor

Numero, risoluzione e posizione dei monitor **non vanno configurati**: il tool li
legge da Windows a ogni ciclo. La stessa configurazione funziona quindi su PC
diversi, e collegare o scollegare un monitor mentre il tool è in esecuzione non
richiede di riavviarlo (a terminale compare il nuovo elenco dei monitor).

Anche la disposizione (monitor a destra o a sinistra) è gestita in automatico:
il clic viene calcolato sulla posizione reale del monitor nel desktop.

In `monitors` puoi indicare, separati da virgola, dei **ruoli** oppure dei numeri:

| Valore | Monitor |
|---|---|
| `all` | tutti |
| `primary` | il principale di Windows |
| `secondary` | tutti tranne il principale |
| `internal` | lo schermo integrato del portatile |
| `external` | i monitor esterni (HDMI, DisplayPort, VGA...) |
| `left` / `right` | quello più a sinistra / più a destra |
| `1`, `2`, ... | il monitor con quel numero |

I ruoli sono più affidabili dei numeri, che possono cambiare quando scolleghi o
ricolleghi uno schermo. Per esempio `monitors = primary` controlla il monitor
esterno quando è collegato (se è il principale) e lo schermo del portatile
quando lo scolleghi. Se nessun monitor corrisponde (es. `external` senza monitor
esterni), il tool resta in attesa.

Per vedere come il tool riconosce i tuoi monitor:

```
SkipAddTool.exe --list-monitors
```

```
Monitor rilevati:
  1: LG FULL HD - 1920x1080 in (0, 0), esterno [primary, external, right]
  2: Schermo integrato - 1920x1080 in (-1920, 0), integrato [secondary, internal, left]
Controllo: monitor 1 (large), monitor 2 (large)
```

#### Aree diverse per ogni monitor

Se guardi i video in modo diverso sui vari schermi (es. a schermo intero
sull'esterno e in finestra sul portatile), aggiungi una sezione
`[monitor.<ruolo o numero>]` con le aree da controllare:

```ini
[monitor.external]
regions = large

[monitor.internal]
regions = small, medium
```

Per ogni monitor vale la prima sezione che gli corrisponde, nell'ordine del
file; i monitor senza sezione usano `[screen_sizes]`. Le opzioni `--small`,
`--medium` e `--large` da riga di comando valgono per tutti i monitor e
ignorano queste sezioni.

### Aree dello schermo

Il tool non legge tutto lo schermo (sarebbe lento), ma solo alcune aree dove
compare il pulsante, a seconda di come guardi il video:

| Area | Modalità video |
|---|---|
| `small` | finestra normale |
| `medium` | modalità teatro |
| `large` | schermo intero |

Le aree sono definite in `src/defines.py` (`SPLIT_REGIONS`) come frazioni dello
schermo `(sinistra, alto, destra, basso)`. Se con `--debug` vedi che il pulsante
resta fuori dal ritaglio, allarga i valori dell'area corrispondente.

## Consigli

- **Prestazioni:** ogni area richiede circa 0,6 s di OCR. Attiva solo le aree e
  il monitor che usi davvero (es. `monitors = primary` e solo `large = true`)
  per restare sotto l'intervallo di 2 secondi.
- **Scala di Windows diversa tra i monitor** (es. portatile al 125% ed esterno
  al 100%): è supportata, perché il tool lavora in pixel reali su ogni monitor.
- **Falsi positivi:** il tool clicca solo se la riga letta contiene *esclusivamente*
  il testo cercato, così una parola "Salta" dentro un'altra frase viene ignorata.
- **Interrompere in emergenza:** oltre a CTRL+C, se il mouse si trova nell'angolo
  in alto a sinistra dello schermo quando il tool sta per cliccare, PyAutoGUI
  annulla il clic e interrompe il programma (fail-safe).

## Script di utilità

- `mouse-position.py` — mostra in tempo reale le coordinate del mouse.
- `mouse-move.py` — sposta il mouse in una posizione indicata, per fare prove.

## Struttura del progetto

```
main.py            avvio, configurazione e ciclo principale
src/screen.py      cattura dello schermo e ricerca del testo con l'OCR
src/monitors.py    rilevamento dei monitor e selezione per ruolo
src/click.py       clic e ripristino della posizione del mouse
src/defines.py     aree dello schermo e parametri OCR
src/paths.py       percorsi e Tesseract (sorgente o eseguibile)
build.py           crea l'eseguibile con PyInstaller
config.ini         configurazione utente
```

## Sviluppo

Per controllare il codice con i linter:

```bash
pip install ruff pylint
ruff check .
pylint main.py src
```
