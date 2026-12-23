# Security

Report a problem privately through **Security → Report a vulnerability** on this repository.

- **Pinned data.** The source file is downloaded only from a fixed commit of a public GitHub copy, read up to 8 MB, and refused unless its SHA-256 checksum matches. `tariq check` compares it with a second, independent copy.
- **No code in model files.** The model ships as plain JSON: numbers, not pickles. Before use, Python and the page both check that every tree's lists agree in length and that every node points only forward, so walking a tree always ends.
- **A static page.** The dashboard loads two JSON files from its own site under a content policy that blocks other scripts, styles and connections. All text is inserted as text, never as markup. The address only selects a day and view, and is checked against a fixed list.
- **Command line.** `tariq` reads the pinned file and prints text. The only network access is `fetch` and `check`.

These forecasts are for studying traffic, not for operating roads or making safety decisions.
