# Bygga om teknikervyn

Används av Claude när teknikervyn ska uppdateras. Inga scheman, kontaktuppgifter eller länkkoder får läggas i repot: de ligger bara krypterade i index.html.

1. Hämta Kulturkalenderns sida (index.html) från artefakten och spara som `verktyg/orig.html`.
2. Hämta från kalenderns databas och spara i `verktyg/data/` (ignoreras av git):
   - `events.json`: alla evenemang i collection `events` (lista med dokumentens data)
   - `lists.json`: collection `lists` som `{id: items}`, inklusive `crew` med personliga länkkoder
   - `img_map_web.json`: `{gammalt bild-id: "bilder/<fil>.jpg"}` för bilder i Venue-fliken
3. Kör `python3 verktyg/build.py --web` och kopiera `verktyg/dist/index.html` till repots rot.
4. Publicera med en ny commit som ersätter den gamla (håll historiken kort så att gamla krypterade versioner inte ligger kvar).
