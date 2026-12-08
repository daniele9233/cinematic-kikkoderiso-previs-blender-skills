# Handoff al generatore video

Consegna la ripresa Blender dopo aver ispezionato i passaggi critici a velocità normale e fotogramma per fotogramma. Mantieni identici formato, posizione camera, prospettiva e silhouette quando crei le immagini di look a partire dai PNG di riferimento. Usa i marker di `manifest.json` per localizzare gli eventi.

| Destinazione | Input |
| --- | --- |
| LTX 2.5 Layout to Render | `layout.mp4` nel campo clay/source video. Usa come Look Still un'immagine con il look finale che corrisponde al frame 1. Se il workflow gestisce keyframe aggiuntivi, usa un'immagine coerente con il preciso frame guida. |
| MiniMax H3 Ref2VA | Passa la clip come riferimento video e l'immagine o le immagini del look come riferimenti visivi. Nel prompt indica quale input determina camera, tempi e composizione e quale determina identità, materiali e luce. Segui i limiti di durata e formato del client. |
| MiniMax H3 FL2VA | Usa primo e ultimo frame art-directed. Questa modalità riceve immagini agli estremi. Per fornire l'intero percorso come clip usa Ref2VA. |

Per LTX a 24 fps usa 121, 193 o 241 fotogrammi per circa 5, 8 o 10 secondi. Il profilo `ltx` esporta 1024×576, `ltx-hd` 1920×1088. Segui dimensioni, checkpoint e impostazioni del workflow installato. I PNG clay iniziale, centrale e finale sono riferimenti di composizione. Per l'immagine di look usa la stessa inquadratura con materiali e illuminazione finali. Descrivi nel prompt inglese l'aspetto finale e l'ordine delle azioni. Esempio:

> A single continuous FPV shot starts low in a narrow street, passes through the center of the concrete gateway, banks right around a tall office tower, and rises to a high angle revealing the skyline. Maintain the route, timing and spatial relationships of the motion reference. Glass and stone facades, soft late-afternoon light, realistic proportions.

Il passaggio Blender produce la guida di movimento. La fedeltà della generazione successiva dipende dalla modalità di condizionamento e dal workflow del modello. Verifica tagli inattesi, deformazioni, cambi d'identità, passaggi coperti e differenze di timing confrontando le due clip sugli stessi marker.

Fonti: [LTX Layout to Render](https://docs.ltx.io/open-source-model/vfx-post-production/layout-to-render) · [LTX Model Card](https://huggingface.co/Lightricks/LTX-2.5-22b-IC-LoRA-Layout-To-Render) · [MiniMax H3 Model Card](https://huggingface.co/MiniMaxAI/MiniMax-H3).
