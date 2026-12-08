# Prompt da usare con la skill

## FPV urbano

> Usa cinematic-kikkoderiso-previs-blender-skills. Genera un piano sequenza clay di 10 s a 24 fps. Parti basso tra due edifici, attraversa al centro un varco con spazio per la camera, piega a destra attorno alla torre e sali fino allo skyline. Parti da urban-fpv. Fammi vedere i frame del passaggio e della salita, controlla il margine minimo e consegna il progetto Blender con la clip guida LTX.

## Mirrorless esplosa

> Parti da mirrorless. In 8 s, apri il gruppo ottico lungo l'asse, mostra singolarmente anelli, barilotto, otturatore, sensore, PCB, pannello e viti. Mantieni l'esploso per un breve intervallo e richiudilo in ordine inverso durante l'orbita continua. Verifica le coppie animate e mostrami il frame in cui i componenti sono più separati. Usa un prototipo generico in scala metrica.

## Cella robotica

> Parti da industrial. Crea una ripresa continua a 24 fps in cui la pinza afferra un blocco dal nastro, lo solleva, ruota e lo posa sul secondo nastro. Usa il medesimo clock per camera, presa, pezzo e ingranaggi. Rallenta attorno alla presa e torna a velocità normale durante il trasferimento. Verifica camera e pezzo rispetto alle attrezzature fisse della cella.

## Villa e terrazza

> Parti da villa. Crea un piano sequenza in cui la camera si avvicina al portale, attraversa il soggiorno, sale le scale e passa tra gli stipiti per terminare sulla terrazza con la piscina in vista. Mantieni la camera sopra ogni gradino e controlla la distanza dai soffitti e dalle soglie. Consegna un clay neutro con una sola camera.

## Modulo industriale per Qwen4

> Leggi il risultato di python scripts/previs.py --preset custom --print-spec e restituisci soltanto un JSON di override valido. Voglio una base, una slitta e un carter come tre box indipendenti. La slitta va a sinistra e il carter sale a destra. Nel mezzo mantieni una breve pausa comune a camera e componenti. Usa 121 fotogrammi a 24 fps, una camera diagonale e un margine minimo di 18 cm. Mantieni il nome del preset custom. Se hai un terminale, valida l'override, genera gli still in una cartella nuova e correggi solo le cause riportate da qa.json.
