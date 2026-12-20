# SuQuelMobile | Modifiche prima della consegna

Per Enterprise Architect vale `Model_REPORT_V2.pdf`. Per la tesina i riferimenti seguono la numerazione stampata.

## 1. Tesina

### Correzioni prioritarie

- [ ] **RF14, modalità di consegna (pp. 3-4 e 28).** Indica il ritiro in negozio come scelta predefinita. Si può cambiare in bozza o a ordine confermato, fino alla pianificazione della spedizione.
- [ ] **RF18, conferma (p. 32).** Aggiungi le postcondizioni del rifiuto. L’ordine resta in bozza e le giacenze restano invariate.
- [ ] **RF20, completamento (pp. 4, 8 e 34).** Precisa che un ordine confermato, saldato e con tutte le righe disponibili si può chiudere senza spedizione solo per il ritiro. Per il domicilio serve una spedizione consegnata.
- [ ] **RF24, pianificazione (p. 40).** Aggiungi la richiesta di consegna a casa alle precondizioni.
- [ ] **RF25, avanzamento (p. 41).** Riscrivi il blocco `If/Else` distinguendo tre casi.
  1. **Pianificata, merce mancante.** Segnala il problema e mantieni lo stato.
  2. **Pianificata, merce disponibile.** Passa a “In transito”.
  3. **In transito.** Registra la consegna se la data effettiva è oggi o precedente. Se è futura, chiedi di correggerla.
- [ ] **RF27 e RF28, giacenza (pp. 45-46).** Descrivi il modulo visibile solo nel catalogo filtrato per “Sottoscorta”. Il nuovo totale sostituisce la giacenza. Se raggiunge o supera la soglia, l’articolo esce dall’elenco.\

### Rifiniture

- [ ] **Requisiti non funzionali (p. 10).** Distingui i vincoli tecnologici (RNF1-2) dalle regole di dominio (RNF3-7). Rinomina RNF8 “Memorizzazione delle password tramite hash”.
- [ ] **Interfaccia (pp. 24, 35, 37 e 73-76).** Segnala le differenze dai requisiti. Il catalogo omette la tipologia, il dettaglio mostra il subtotale e il modulo di approvvigionamento omette la quantità. Affianca ai mockup le schermate aggiornate.
- [ ] **Presentazione e test.** Completa “Progettazione …” in copertina. Alle pp. 76-81 separa i test delle regole di dominio da quelli delle viste e chiudi con una breve conclusione.

## 2. Enterprise Architect | Modifiche ancora utili nella V2

### Regole da rendere esplicite

- [ ] **Ordine (pp. 173, 194 e 267).** La flag `homeDeliveryRequested` è già presente. Aggiungi `setDeliveryPreference` a `Order` e `ShipmentController`. Esplicita le condizioni di RF20 in una nota su `canBeCompleted()`.
- [ ] **Spedizione (pp. 25, 96 e 275).** Allinea attività, sequenza e macchina a stati. Per pianificare servono consegna a casa, ordine confermato, nessuna spedizione esistente e nessuna riga “Da ordinare”. Confronta la data prevista solo con gli arrivi delle righe `Ordered`. Per `deliver` esplicita `actualDate <= oggi`.
- [ ] **Conferma ordine (pp. 10 e 87).** Il rifiuto è già rappresentato. Specifica che un errore su una riga annulla anche le modifiche alle giacenze delle righe precedenti.
- [ ] **Login e inserimenti errati (pp. 2, 21, 25 e 93).** Verifica che l’account esista prima di chiamare `checkPassword`. Dopo credenziali, quantità o data errate, fai tornare il flusso all’inserimento come previsto nei casi d’uso.

### Rifiniture del modello

- [ ] **Classi e package (pp. 163, 173, 194 e 208-209).** Usa `Decimal` per gli importi. Per rispecchiare il codice, orienta le dipendenze da `Order` verso `People` e `Catalog`.
- [ ] **Componenti ed ER (pp. 221 e 236).** Riduci gli incroci tra connettori. Nello schema ER dai un nome alle relazioni, evidenzia gli identificatori e indica che ogni coppia articolo-opzione è unica.

## 3. Figure da sostituire nella tesina

Esporta le figure dal modello aggiornato. La V2 contiene già le correzioni indicate nell’ultima colonna.

| Figura | Tesina | Report V2 | Già presente nella V2 |
|---|---|---|---|
| Classe `Order`, analisi e progetto | 50, 62 | 41, 194 | Preferenza di consegna |
| Conferma ordine, sequenza e attività | 54, 58 | 87, 10 | Controlli e rifiuto della conferma |
| Controller e schema ER | 64, 70 | 173, 236 | Attributo `homeDeliveryRequested` |
| Stati di `Order` e `Shipment` | 67, 69 | 267, 275 | Controlli su conferma e partenza |
| Deployment | 71 | 159 | MySQL e Workbench separati dall’ambiente Python |

Riesporta anche i diagrammi modificati al punto 2. Controlla la leggibilità della matrice (p. 47), dei controller (p. 64) e dello schema ER (p. 70).
