# Teknikervyns verktyg

Teknikervyn kör kalenderns egen kod, men får sina data ur en krypterad fil i stället för databasen. Varje personlig länk låser bara upp sin egen del. Inga scheman, kontaktuppgifter eller koder får ligga okrypterade i repot.

| Fil | Uppgift |
| --- | --- |
| `build.py` | Bygger sidan i `verktyg/dist` |
| `teknikervy.js` | Låser upp länkens data och startar kalenderns kod |
| `kontroll.py` | Låser upp alla länkar, jämför med databasen och letar efter klartext |
| `publicera.py` | Kör kontrollen och publicerar `index.html` och `bilder/` |
| `test/` | Tester med påhittad data |

## Uppdatera teknikervyn

1. Skriv tiden i `verktyg/data/last.txt` precis innan databasen läses: `date -u +%s > verktyg/data/last.txt`.
2. Spara kalenderns index.html som `verktyg/orig.html`.
3. Spara databasens export av `events` och `lists` som `verktyg/data/events.jsonl` och `verktyg/data/lists.jsonl`, en JSON-rad per dokument. Skriv antalen som databasen uppgav i `verktyg/data/antal.json`: `{"events": 0, "lists": 0}`.
4. Kör `python3 verktyg/build.py`. Saknas en bild säger skriptet vilken. Spara den som `verktyg/data/bilder/<id>` och kör igen.
5. Kör `python3 verktyg/publicera.py`. Med `--prova` görs allt utom själva publiceringen.

`publicera.py` publicerar inget om kontrollen hittar ett fel, om en version med nyare data redan ligger ute eller om verktygen har ändrats under tiden. Har antalet pass halverats med flit används `--godkann-minskning`.

## Ändra vad teknikerna ser

Bara fälten som räknas upp överst i `build.py` följer med. Ett nytt fält måste läggas till både där och i `TILLATET` i `kontroll.py`.
