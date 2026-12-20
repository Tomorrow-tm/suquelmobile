# Revisione dei test di SuQuelMobile

## Quali test eliminare

Conserverei tutti gli scenari dei 66 test in [showroom/tests.py](showroom/tests.py). Si possono eliminare **due metodi** dopo aver trasferito i loro controlli in altri test, usando `subTest` per distinguere i casi.

| Metodo da eliminare | Dove trasferire i controlli | Motivo |
|---|---|---|
| `test_base_price` | `test_price` | Entrambi calcolano il prezzo dello stesso articolo, con e senza personalizzazioni. |
| `test_complete_unpaid` | `test_complete_errors` | Entrambi verificano il blocco di un ordine non saldato, con merce disponibile o mancante. |

Terrei `test_low_stock` perché verifica il filtro sottoscorta direttamente nel servizio, indipendentemente dalla pagina del catalogo.

## Quali test inserire

Propongo **sette nuovi test e due estensioni**. I nomi dei nuovi metodi sono indicativi.

| Priorità | Test | Risultato atteso |
|---|---|---|
| Alta | `test_future_delivery_date` | Una consegna con data effettiva futura viene rifiutata. La spedizione resta in transito. |
| Alta | `test_duplicate_shipment` | Il sistema impedisce di pianificare una seconda spedizione per lo stesso ordine. |
| Alta | `test_shipment_with_lines_to_order` | La pianificazione è bloccata se ci sono articoli ancora da ordinare al produttore. |
| Alta | `test_remove_line_restrictions` | Si può rimuovere una riga solo dalla bozza a cui appartiene. |
| Alta | `test_invalid_payment_form` | Il form rifiuta importi pari a zero, negativi o superiori al residuo e metodi non validi. Il saldo resta invariato. |
| Alta | Estendere `test_complete_errors` | Se manca la merce, anche un ordine saldato resta nello stato `CONFIRMED`. |
| Media | `test_past_supply_date` | Una data di arrivo prevista già trascorsa viene rifiutata. |
| Media | `test_company_customer` | Si può registrare e modificare un'azienda. Una partita IVA duplicata viene rifiutata. |
| Media | Estendere `test_catalog_and_order_use_filters_without_article_search` | Un articolo di un altro ambiente viene escluso sia dal catalogo filtrato sia dalla selezione per l'ordine. |
