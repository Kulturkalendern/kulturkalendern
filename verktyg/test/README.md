# Tester för Kulturkalendern

Testerna kör kalenderns riktiga kod i Chrome mot en låtsad plattform. Databas, Google Drive och kalkylark finns bara i minnet. All data är påhittad. Lägg aldrig in riktiga namn, telefonnummer, koder eller priser här: repot är publikt.

## Köra

1. Spara kalenderns index.html som `verktyg/data/kalender.html`.
2. Spara kalenderns databasregler (listan `rules`) som `verktyg/data/regler.json`.
3. Kör `python3 verktyg/test/kor.py`. Lägg till en del av ett testnamn för att bara köra några, till exempel `kor.py synk`.

Mappen `verktyg/data/` ignoreras av git. Det behövs Python med playwright och cryptography, git, Chrome, node och pdftotext. jsPDF och pdf.js hämtas från npm första gången.

## Filer

- `plattform.js`: den låtsade plattformen
- `rigg.py`: öppnar kalendern som Admin, Projektledare eller Tekniker, och innehåller testdatan
- `test_*.py`: testerna (`test_uppdatering.py` gäller kön, länkarna, namnbyten och uppdateringen av teknikervyn)
- `kor.py`: kör allt och avslutar med fel om något test inte går igenom

## Regler

- Alla tester ska gå igenom innan kalendern eller teknikervyn publiceras.
- Rättas ett fel ska det få ett test som misslyckas före rättningen och går igenom efter.
