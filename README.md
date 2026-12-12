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
# Monitor da controllare: "all" oppure numeri separati da virgola (es. 1, 2)
monitors = all

[screen_sizes]
# Aree dello schermo da controllare (se nessuna è attiva, le controlla tutte)
small = false
medium = false
large = true

[search_strings]
# Testi da cercare, separati da virgola
default = Salta, Ignora sondaggio
```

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
  il monitor che usi davvero (es. `monitors = 1` e solo `large = true`) per
  restare sotto l'intervallo di 2 secondi.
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
