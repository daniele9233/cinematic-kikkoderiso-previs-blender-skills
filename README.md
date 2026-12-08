# Cinematic Kikkoderiso Previs Blender Skills

Previsualizzazione Blender per piani sequenza, movimenti di camera e meccanica animata. Il progetto genera scene editabili, esegue controlli geometrici ed esporta una clip clay per **LTX 2.5 Layout to Render** o come riferimento video per **MiniMax H3 Ref2VA**.

![Tre fotogrammi per ciascuna delle cinque previsualizzazioni Blender](docs/clay-previews.jpg)

## Installazione

Richiede Python 3.10+ e Blender 4.5+ con Workbench. Per esportare MP4 servono FFmpeg con `libx264` e `ffprobe`. Il percorso completo è stato provato su Windows con Blender 5.3.0.

```bash
git clone https://github.com/daniele9233/cinematic-kikkoderiso-previs-blender-skills.git
cd cinematic-kikkoderiso-previs-blender-skills
python install.py --global
```

Per una singola applicazione usa `--agent codex`, `--agent claude`, `--agent antigravity` oppure `--agent opencode`. Per un solo progetto usa `--project /percorso/progetto`. `--dry-run` stampa le destinazioni e `--update` conserva la versione precedente in una cartella di backup quando il contenuto è diverso.

| Client | Attivazione | Destinazione globale |
| --- | --- | --- |
| Codex | `$cinematic-kikkoderiso-previs-blender-skills` | `~/.agents/skills/` |
| Claude Code | `/cinematic-kikkoderiso-previs-blender-skills` | `~/.claude/skills/` |
| Google Antigravity | `/cinematic-kikkoderiso-previs-blender-skills` | `~/.gemini/config/skills/` |
| OpenCode | `@cinematic-kikkoderiso-previs-blender-skills` o richiesta di caricare la skill | `~/.config/opencode/skills/` per installazione singola. L'installazione multipla riusa le directory compatibili. |
| Qwen4 35B-A3B locale | Dai al modello il brief e il JSON del preset. Passa l'override al comando qui sotto, direttamente o tramite l'agente che ospita Qwen. | Gestita dal client che esegue il modello. |

I riferimenti alle cartelle di scoperta provengono dalle guide dei singoli client. [Codex](https://learn.chatgpt.com/docs/build-skills) · [Claude Code](https://code.claude.com/docs/en/skills) · [Antigravity](https://antigravity.google/docs/skills/) · [OpenCode](https://opencode.ai/docs/skills/).

## Primo shot su Windows

```powershell
python scripts/previs.py --preset urban-fpv --blender "D:\programms\Blender\blender.exe" --out out/fpv-review --render stills
python scripts/previs.py --preset urban-fpv --blender "D:\programms\Blender\blender.exe" --out out/fpv-layout --render video
```

Su un altro sistema passa il percorso locale di Blender oppure ometti `--blender` se `blender` è nel PATH. Il comando usa un processo Blender separato. Per integrare il kit in un agente con Blender MCP, usa il processo batch per l'esportazione ripetibile e apri il `.blend` con Blender per rivedere la ripresa.

| Preset | Ripresa | Fotogrammi a 24 fps |
| --- | --- | ---: |
| `urban-fpv` | Tunnel tra volumi, passaggio nel portale, curva con roll, orbita parziale e salita sullo skyline | 241 |
| `mirrorless` | Orbita 360° con apertura, pausa e ricomposizione di ottica, otturatore, sensore, PCB, pannello e viti | 193 |
| `industrial` | Braccio con pinza, pick-and-place tra due nastri e ingranaggi sincronizzati | 193 |
| `villa` | Ingresso, soggiorno, scala, porta superiore e rivelazione della terrazza | 241 |
| `custom` | Geometria e parti animate da JSON, con una pausa comune tra camera e attori | 121 |

L'output contiene `shot.blend`, `qa.json`, `manifest.json` e i PNG clay iniziale, centrale e finale. `--render video` aggiunge `layout.mp4` e la sequenza PNG. `--render none` crea progetto e QA. Con `--profile ltx-hd` ottieni 1920×1088, con `--profile ltx` 1024×576, con `--profile draft` 640×360. La cartella di output deve essere vuota.

## Usarlo con Qwen4 locale

```powershell
python scripts/previs.py --preset villa --print-spec
python scripts/previs.py --spec villa-override.json --blender "D:\programms\Blender\blender.exe" --out out/villa-qwen --render stills
```

Dai al modello il JSON prodotto dal primo comando e chiedi un override minimale. Il runtime controlla campi, range, timeline e risoluzione. Passa al modello `qa.json` per correggere traiettoria o tempi. Un client con strumenti di shell può eseguire il ciclo. In chat puoi salvare l'override e passarlo al comando. [Cinque prompt pronti](references/prompts.md) · [Schema e funzioni Python](references/shot.md).

## Verifica e handoff

In Blender 5.3.0 sono stati renderizzati tutti i preset a 1024×576, 24 fps. Gli MP4 sono controllati con `ffprobe`. I `.blend` sono stati riaperti per verificare camera, chiusura dell'esploso, presa del pezzo e pausa sincronizzata. Una prova con ostacolo nella camera e due parti compenetrate ha verificato il blocco all'export. Le prove Python del clock e del loader si eseguono con `python -m unittest discover -s tests -v`.

Il controllo usa mesh e subframe. Nei preset sono inclusi il percorso camera, le coppie di parti esplose e il pezzo del robot rispetto alle attrezzature fisse. Controlla a vista leggibilità, inquadratura e contatti intenzionali. I PNG clay fissano la composizione. Per LTX prepara il Look Still con la stessa inquadratura del frame iniziale. Per H3 FL2VA usa i frame estremi art-directed. [Guida a LTX e MiniMax H3](references/handoff.md).

Le scene del kit sono generate proceduralmente. I riferimenti di lavorazione hanno ispirato il passaggio da geometria e coreografia a look finale. [Drovex](https://x.com/realdrovex/status/2129659643584454719/video/1) · [Ima Studio](https://x.com/ImaStudio_ai/status/2128797113748439478).
