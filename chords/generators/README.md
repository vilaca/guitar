# Guitar shapes reference generator

[Back to the chords README](../README.md)

Creates the seven-page [guitar shapes reference](../guitar-shapes-reference.pdf): 31 two- to four-note shapes on strings 6 to 3 in standard tuning, plus a practice page.

## Run

Use Python 3.9 or newer. In this folder run:

```sh
python -m pip install -r requirements.txt
python generate_guitar_shapes.py --output ../guitar-shapes-reference.pdf
```

Use `python3` instead of `python` if that is the command on your system. Without `--output` the PDF is written to the current directory. Running it again overwrites the file.

## Edit

Each shape is one `shape(...)` entry in `PAGES`: name, frets for strings 6 to 3 (`X` = muted), tags, fingers and the expected note names. Interval dots, note names and the visible fret window are worked out from the frets. Assertions check the note names, the number of fingers and the tags (reach, small barre, skipped string), so a typo in a fret number fails the build. The practice page text is in `PRACTICE`. Text refers to pages with placeholders such as `{ascending}` (the `key` of a page in `PAGES`), never with literal page numbers. Page numbers and the total in the footers are counted from the pages drawn. Colors and layout sizes are named constants below the data. The generator runs offline with the fonts bundled with ReportLab.
