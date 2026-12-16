Shared documentation assets

pq-tokens.css: exact copy of @molarverse/pq-design 0.5.0 tokens.css.
Archive: https://github.com/MolarVerse/PQDesign/releases/download/v0.5.0/molarverse-pq-design-0.5.0.tgz
Archive SHA256: 3aa17d8738fa0bdf37233afb3db80f88263b9082af783b675fb4a3685daa953a
Token SHA256: 12ea7ad3d39114fae0868d0c70935eac4a4d3137028516806f255d388e86c368

pq-docs.css: shared Furo mapping maintained in MolarVerse/PQDesign,
https://github.com/MolarVerse/PQDesign/blob/main/docs/_static/pq-docs.css
Copy changes to all PQ manuals together. Load tokens before this stylesheet.
Both files are distributed under PQDesign's MIT license.
Body text uses the reader's system sans-serif font; headings and code use the
token mono stack. No webfont is bundled or downloaded. Light and dark both use
the token colors. Classes for manuals: pq-hero (lead sentence and screenshot)
and pq-cards (a list of links shown as cards).

pq-logo.png: existing PQ family mark from MolarVerse/PQSetup,
docs/assets/pq-logo.png.

pq-docs.js: maintained alongside pq-docs.css in MolarVerse/PQDesign. It copies
Furo's light or dark choice to the page root so the tokens follow it, and
links unlinked article figures to their original size.
