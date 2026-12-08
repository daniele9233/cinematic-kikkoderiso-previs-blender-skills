# Contratto del piano sequenza

Il preset definisce una scena in metri e un solo shot. Leggi la configurazione risolta prima di modificarla.

```bash
python scripts/previs.py --preset villa --print-spec
python scripts/previs.py --spec villa-override.json --out out/villa-v2 --render stills
```

Un override può contenere solo i campi da sostituire. `camera`, `options` e `limits` sono aggiornati per campo. Un nuovo `camera.path` sostituisce l'orbita e viceversa. `boxes` sostituisce l'elenco di box del preset. `--print-spec` risolve e valida il JSON prima di avviare Blender.

```json
{
  "preset": "urban-fpv",
  "frames": 193,
  "style": "color",
  "speed_ramp": [[0, 0], [0.26, 0.13], [0.45, 0.41], [0.75, 0.77], [1, 1]]
}
```

| Campo | Valori e comportamento |
| --- | --- |
| `fps`, `frames` | FPS intero 12–60 e 9–961 fotogrammi. La clip dura `frames / fps`, l'ultimo campione si trova a `(frames - 1) / fps`. Il profilo LTX richiede `8n+1` fotogrammi. |
| `camera.path` | Punti XYZ distinti tra vicini. La spline ha tangenti condivise e la progressione usa la lunghezza approssimata del percorso. |
| `camera.orbit` | `center`, `radius`, `elevation` e `start_degrees` facoltativo. L'elevazione è un offset Z in metri. L'orbita torna alla posizione di partenza. |
| `camera.aim` | Coppie `[progresso, [x, y, z]]`. Mantieni l'aim davanti alla camera. Vicino alla verticale controlla manualmente l'orientamento e le punte di velocità angolare. |
| `camera.bank`, `camera.lens` | Roll in gradi e focale in millimetri. La focale può essere costante o a coppie `[progresso, valore]`. Le tracce iniziano a 0 e finiscono a 1. |
| `speed_ramp` | Coppie `[tempo di riproduzione, progresso narrativo]`, normalizzate 0–1. I tempi crescono, il progresso è monotono. Due progressi uguali producono una pausa effettiva di rig e camera. |
| `beats` | Mappa nome → progresso narrativo. Blender posiziona il marker sul frame con progresso più vicino. |
| `clearance`, `limits` | Raggio di sicurezza in metri e soglie facoltative `max_speed_m_s` e `max_turn_deg_per_frame`. Clearance, velocità e rotazione sono riportate nel QA. |
| `style` | `neutral` per clay grigio, `color` per gruppi distinguibili. |
| `boxes` | Elementi con `name`, `center`, `size`, `color` RGB 0–1 facoltativo, `offset` XYZ facoltativo e `window` facoltativa. Gli elementi con offset si muovono indipendentemente. |
| `options` | `spread` amplifica l'exploded view mirrorless. `opening` e `closing` definiscono gli intervalli globali di apertura e chiusura. Usa `closing: null` per finire in esploso. `gear_turns` modifica la rotazione della ruota motrice nella cella. |

## QA e revisione

- Il raggio camera viene verificato sulla geometria registrata, includendo i mesh animati. Il controllo campiona almeno quattro volte per intervallo e aumenta la densità in base allo spostamento della camera. La sfera approssima il corpo camera. Per doorway stretti controlla anche il frame ottico e il clipping a vista.
- Le parti esplose sono verificate a quattro campioni per intervallo. Il preset `custom` include i box statici nel controllo; il preset industriale verifica il pezzo trasportato rispetto agli elementi fissi della cella. Contatti intenzionali di dita, giunti e ingranamento restano fuori da questa verifica. Un risultato positivo descrive i campioni e i corpi indicati nel report.
- Correggi prima la geometria o il percorso quando il QA segnala una distanza insufficiente. Regola il ramp o l'aim per velocità o rotazioni eccessive. Controlla che il soggetto sia leggibile nelle pose intermedie e rivedi la clip completa prima di passarla al modello video.
- La spline nel file Blender è una guida modificabile. L'animazione usa keyframe campionati. Per propagare una variazione della spline, aggiorna il JSON e rigenera oppure ribaka il percorso da Python.

## API Blender per scene personalizzate

Importa da `scripts/` durante l'esecuzione dentro Blender. `blender_job.py` mostra l'ordine completo di inizializzazione, baking, QA e salvataggio.

| Modulo | Funzioni |
| --- | --- |
| `timing.py` | `apply_speed_ramp()`, `sync_animation_clock()` |
| `camera.py` | `create_bezier_spline()`, `create_camera_path()`, `create_orbit_360()` |
| `scenes.py` | `create_exploded_view()`, `assemble_components()` |
| `qa.py` | `validate_camera_path()`, `validate_collisions()` |
| `export.py` | `configure_clay()`, `render_clay_preview()` |

Registra come collider mesh chiusi. `validate_collisions()` accetta `against` per i corpi fissi e `ignore_pairs` per contatti intenzionali espliciti. Usa `create_exploded_view(scene, clock, components)` o `assemble_components(scene, clock, components)` con oggetti indipendenti e `Component(obj, home, offset, window)`. Posiziona i componenti nel loro sistema locale. Per un rig guidato da vincoli, mantieni i punti di presa coerenti tra le pose e controlla i corpi in deformazione alla densità adatta alla scena.
