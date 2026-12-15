#!/usr/bin/env python3
"""Generate the guitar shapes reference: 31 two- to four-note shapes on strings 6 to 3."""
import argparse
from pathlib import Path

import reportlab
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

VERSION = '1.1'
REPO_URL = 'https://github.com/vilaca/guitar'

# Open strings 6 to 3 in standard tuning, as MIDI numbers (E2 A2 D3 G3).
OPEN = [40, 45, 50, 55]
STRING_LABELS = [('6', 'E'), ('5', 'A'), ('4', 'D'), ('3', 'G')]
NOTE_NAMES = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'G#', 'A', 'Bb', 'B']
INTERVALS = ['R', 'b9', '9', 'b3', '3', '4', 'b5', '5', 'b6', '6', 'b7', '7']
A, D = 9, 2

LEGEND = [
    'Standard tuning. Shown strings, thickest first: 6 = E, 5 = A, 4 = D, 3 = G. Mute strings 1 and 2.',
    'Dots = intervals from the chord root. Above the grid = fret numbers. x = muted string.',
    'R root | 8 octave | 3 major third | b3 minor third | 4 fourth | 5 fifth',
    'b5 diminished fifth | b6 minor sixth | b7 minor seventh | 7 major seventh',
    '9 major ninth | b9 minor ninth. Other intervals use simple degrees across octaves.',
]

ADJ = 'adjacent strings / '
SKIP = 'skipped string / '


def shape(name, frets, tag, fingers, notes, root=A):
    return dict(name=name, frets=frets, tag=tag, fingers=fingers, notes=notes, root=root)


X = None
PAGES = [
    dict(
        title='Start here: ascending frets',
        subtitle='Two or three notes. Read thicker to thinner strings: each fret number goes up.',
        shapes=[
            shape('Tritone', [5, 6, X, X], ADJ + 'compact', '1 - 2', 'A - Eb'),
            shape('Perfect fifth / power chord', [5, 7, X, X], ADJ + 'compact', '1 - 3', 'A - E'),
            shape('Minor sixth', [5, 8, X, X], ADJ + 'stretch', '1 - 4', 'A - F'),
            shape('Tritone + octave', [5, 6, 7, X], ADJ + 'compact', '1 - 2 - 3', 'A - Eb - A'),
            shape('Root + b5 + b9', [5, 6, 8, X], ADJ + 'stretch', '1 - 2 - 4', 'A - Eb - Bb'),
            shape('A5(add b9) - no third', [5, 7, 8, X], ADJ + 'stretch', '1 - 3 - 4', 'A - E - Bb'),
        ],
        footer=[
            'Suggested fingers: 1 index, 2 middle, 3 ring, 4 pinky. Repeated numbers indicate a small barre.',
            'Fret numbers rise from the thickest string to the thinnest. The final two shapes span three frets.',
            'Tritones and b9 shapes sound tense; that describes their sound, not how difficult they are to fret.',
        ],
    ),
    dict(
        title='Level frets and a longer reach',
        subtitle='Same-fret options first; the last ascending shape is an optional wider stretch.',
        shapes=[
            shape('Perfect fourth', [5, 5, X, X], ADJ + 'small barre / compact', '1 - 1', 'A - D'),
            shape('Stacked fourths', [5, 5, 5, X], ADJ + 'small barre / compact', '1 - 1 - 1', 'A - D - G'),
            shape('Fourth + octave', [5, 5, 7, X], ADJ + 'small barre / compact', '1 - 1 - 3', 'A - D - A'),
            shape('A5 / power chord + octave', [5, 7, 7, X], ADJ + 'compact', '1 - 3 - 4', 'A - E - A'),
            shape('Asus2', [5, 7, 9, X], ADJ + 'wide stretch', '1 - 2 - 4', 'A - E - B'),
        ],
        footer=[
            'For same-fret notes, use separate fingers or a small barre. Pick whichever feels easier.',
            'Asus2 at 5-7-9 spans four frets. Save it for later if needed, or move it higher up the neck.',
        ],
    ),
    dict(
        title='Change direction later',
        subtitle='Two-note backward reaches, then three-note shapes whose fret numbers rise and fall.',
        shapes=[
            shape('Major third', [5, 4, X, X], ADJ + 'compact', '2 - 1', 'A - C#'),
            shape('Minor third', [5, 3, X, X], ADJ + 'compact', '3 - 1', 'A - C'),
            shape('A7 - no third', [5, 7, 5, X], ADJ + 'small barre / compact', '1 - 3 - 1', 'A - E - G'),
            shape('Amaj7 - no third', [5, 7, 6, X], ADJ + 'compact', '1 - 3 - 2', 'A - E - G#'),
        ],
        panel=(
            'One fret changes the sound',
            [
                'Major third 5-4 and minor third 5-3 differ by one note: C# on fret 4 becomes C on fret 3.',
                'A7 5-7-5 and Amaj7 5-7-6 differ by one note: G on fret 5 becomes G# on fret 6.',
                'Play each pair back to back, then listen for the change between bright (major, maj7) and '
                'darker (minor, dominant 7) sounds.',
            ],
        ),
        footer=[
            'These have few notes, but the fret direction differs from the ascending shapes.',
            'The two seventh voicings omit the third, leaving the major/minor quality open.',
        ],
    ),
    dict(
        title='Optional skipped strings',
        subtitle='Six compact alternatives on strings 6, 4 and 3. Mute string 5.',
        shapes=[
            shape('A major - no fifth', [5, X, 7, 6], SKIP + 'compact', '1 - 3 - 2', 'A - A - C#'),
            shape('A minor - no fifth', [5, X, 7, 5], SKIP + 'compact', '2 - 4 - 1', 'A - A - C'),
            shape('A7 - no fifth', [5, X, 5, 6], SKIP + 'compact', '2 - 1 - 3', 'A - G - C#'),
            shape('Am7 - no fifth', [5, X, 5, 5], SKIP + 'small barre / compact', '2 - 1 - 1', 'A - G - C'),
            shape('Amaj7 - no fifth', [5, X, 6, 6], SKIP + 'compact', '1 - 2 - 3', 'A - G# - C#'),
            shape('A7sus4 - no fifth', [5, X, 5, 7], SKIP + 'compact', '2 - 1 - 4', 'A - G - D'),
        ],
        footer=[
            'All six omit the fifth. The third and seventh can still give a clear chord identity.',
            'Mute string 5 with light contact from the finger on string 6. Play only strings 6, 4 and 3.',
        ],
    ),
    dict(
        title='Triads and inversions',
        subtitle='Four complete major/minor triads with backward reaches. Learn these after the ascending shapes.',
        shapes=[
            shape('A major', [5, 4, 2, X], ADJ + 'stretch', '4 - 3 - 1', 'A - C# - E'),
            shape('A minor', [5, 3, 2, X], ADJ + 'stretch', '4 - 2 - 1', 'A - C - E'),
            shape('D major / A bass', [5, 5, 4, X], ADJ + 'compact', '2 - 3 - 1', 'A - D - F#', root=D),
            shape('D minor / A bass', [5, 5, 3, X], ADJ + 'compact', '3 - 4 - 1', 'A - D - F', root=D),
        ],
        panel=(
            'How the four triads relate',
            [
                'A major 5-4-2 becomes A minor 5-3-2: the third drops one fret, from C# to C.',
                'D major / A bass 5-5-4 becomes D minor / A bass 5-5-3: F# drops to F.',
                'A major and A minor have the root in the bass. In the D/A shapes the bass is A, the fifth of D '
                '(second inversion); the R dot marks the actual root, D.',
                'Play the A major and A minor frets on strings 5-4-3 (mute string 6) and they become D major '
                'and D minor.',
            ],
        ),
        footer=[
            'For an easier stretch, move the whole shape higher up the neck.',
        ],
    ),
    dict(
        title='Optional four-string chords',
        subtitle='A later step: add chord color to your power-chord shape on strings 6-5-4-3.',
        shapes=[
            shape('A major', [5, 7, 7, 6], ADJ + 'compact', '1 - 3 - 4 - 2', 'A - E - A - C#'),
            shape('A minor', [5, 7, 7, 5], ADJ + 'small barre / compact', '1 - 3 - 4 - 1', 'A - E - A - C'),
            shape('Asus4', [5, 7, 7, 7], ADJ + 'small barre / compact', '1 - 3 - 3 - 3', 'A - E - A - D'),
            shape('A7', [5, 7, 5, 6], ADJ + 'small barre / compact', '1 - 3 - 1 - 2', 'A - E - G - C#'),
            shape('Am7', [5, 7, 5, 5], ADJ + 'small barre / compact', '1 - 3 - 1 - 1', 'A - E - G - C'),
            shape('Amaj7', [5, 7, 6, 6], ADJ + 'compact', '1 - 4 - 2 - 3', 'A - E - G# - C#'),
        ],
        footer=[
            'Try these after the two- and three-note shapes. Four strings and partial barres add hand coordination.',
            'For Asus4, flatten the ring finger across strings 5-4-3 at fret 7. Adjust fingerings to suit your hand.',
        ],
    ),
]

PRACTICE = dict(
    title='Practice, then move it',
    subtitle='Small changes make the intervals easier to hear and remember.',
    routine=[
        '1. Pick a two-note shape from page 1. Play notes separately, then together; mute unused strings.',
        '2. Use the interval dots to name each note: root, third, fifth, seventh, or extension.',
        '3. Try one of the changes below. Use a slow, steady pulse and let each shape ring.',
        '4. Move the entire shape up two frets. Check the new root and chord name.',
    ],
    changes=[
        ('Start here: ascending two-note shapes / strings 6-5', '5-6  >  5-7  >  5-8',
         'Keep the low A steady. Hear b5 > 5 > b6 while the fret numbers keep ascending.'),
        ('Next: ascending three-note shapes / strings 6-5-4', '5-6-7  >  5-6-8  >  5-7-8',
         'Each shape rises toward the thinner strings. Change one note between shapes.'),
        ('Optional skipped-string colors / strings 6-5-4-3', '5-x-5-5  >  5-x-5-6  >  5-x-6-6',
         'Am7(no5) > A7(no5) > Amaj7(no5). Change one note at a time.'),
    ],
    transposition=[
        'Along the neck: A major 5-7-7-6 becomes B major 7-9-9-8 on strings 6-5-4-3.',
        'Every fret is one semitone. Up two frets raises every note by a whole tone.',
        'Across strings: 5-7-7 on 6-5-4 is A5; on 5-4-3 it is D5.',
        'The interval pattern survives because all these adjacent strings are tuned in fourths.',
        'Keep four-string shapes on 6-5-4-3 within this guide; move along the neck to change key.',
    ],
    diagrams=[
        'Fret numbers are positions; dot labels are intervals; finger numbers are optional suggestions.',
        'R is the chord root, which can be different from the lowest note in an inversion.',
        'Learning order: ascending frets, level frets, then backward reaches.',
        'If a fingering feels awkward, try another or move the shape higher, where frets are closer.',
        'Scope: {count} unique shapes, each diagram shown once. Only strings 6 through 3 are used.',
    ],
)

INK = HexColor('#2A3A4B')
TEAL = HexColor('#3E7A76')
TEAL_TEXT = HexColor('#2F7A74')
GREY = HexColor('#5B6670')
GRID = HexColor('#C5D3D6')
PANEL = HexColor('#EEF4F3')
W, H = A4
LEFT, RIGHT = 36, W - 36
COLUMN_X = [36, 306]
ROW_TOP = 178
ROW_PITCH = 190
GRID_OFFSET = 44
GRID_WIDTH = 203


def fonts():
    directory = Path(reportlab.__file__).resolve().parent / 'fonts'
    pdfmetrics.registerFont(TTFont('Body', str(directory / 'Vera.ttf')))
    pdfmetrics.registerFont(TTFont('Bold', str(directory / 'VeraBd.ttf')))


def analyse(item):
    """Return the notes and dot labels computed from the frets, checking the listed notes."""
    played = [(i, f) for i, f in enumerate(item['frets']) if f is not None]
    pitches = [OPEN[i] + f for i, f in played]
    names = [NOTE_NAMES[p % 12] for p in pitches]
    assert ' - '.join(names) == item['notes'], (item['name'], names, item['notes'])
    lowest_root = next(k for k, p in enumerate(pitches) if p % 12 == item['root'])
    labels = []
    for k, p in enumerate(pitches):
        pc = (p - item['root']) % 12
        if pc == 0:
            labels.append('R' if k == lowest_root else '8')
        else:
            labels.append(INTERVALS[pc])
    assert len(item['fingers'].split(' - ')) == len(played), item['name']
    return played, labels


def text(c, x, y_top, s, font='Body', size=9, color=INK, align='left'):
    c.setFont(font, size)
    c.setFillColor(color)
    {'left': c.drawString, 'center': c.drawCentredString, 'right': c.drawRightString}[align](x, H - y_top, s)


def header(c, page_title, subtitle):
    text(c, LEFT, 29, 'GUITAR SHAPES / STRINGS 6 TO 3', 'Bold', 8.5, TEAL_TEXT)
    text(c, LEFT, 62, page_title, 'Bold', 25)
    text(c, LEFT, 80, subtitle, 'Body', 10.5, GREY)


def footer(c, number, total):
    c.setStrokeColor(GRID)
    c.setLineWidth(0.6)
    c.line(LEFT, H - 806, RIGHT, H - 806)
    text(c, LEFT, 819, f'Version {VERSION} | {REPO_URL}', 'Body', 8, TEAL_TEXT)
    text(c, RIGHT, 819, f'{number} / {total}', 'Body', 8, GREY, 'right')


def diagram(c, x, y0, item):
    played, labels = analyse(item)
    frets = item['frets']
    text(c, x, y0, item['name'], 'Bold', 11.5)
    shown = '-'.join('x' if f is None else str(f) for f in frets)
    text(c, x, y0 + 15, f'Strings 6-5-4-3: {shown}', 'Body', 8.5, GREY)
    text(c, x, y0 + 28, item['tag'], 'Body', 8.5, TEAL_TEXT)
    numbers = [f for f in frets if f is not None]
    first = min(numbers)
    columns = 5 if max(numbers) - first >= 4 else 4
    left = x + GRID_OFFSET
    width = GRID_WIDTH
    cell = width / columns
    top, bottom = y0 + 54, y0 + 126
    c.setStrokeColor(GRID)
    c.setLineWidth(0.7)
    c.rect(left, H - bottom, width, bottom - top, stroke=1, fill=0)
    for k in range(1, columns):
        c.line(left + k * cell, H - top, left + k * cell, H - bottom)
    text(c, x, y0 + 43, 'String', 'Body', 7.5, GREY)
    for k in range(columns):
        text(c, left + (k + .5) * cell, y0 + 43, str(first + k), 'Body', 8.5, GREY, 'center')
    string_y = {s: y0 + 62 + 18 * (3 - s) for s in range(4)}
    for s in range(4):
        c.setStrokeColor(GRID)
        c.line(left, H - string_y[s], left + width, H - string_y[s])
        number, letter = STRING_LABELS[s]
        text(c, x, string_y[s] + 3, number, 'Body', 8.5)
        text(c, x + 11, string_y[s] + 3, letter, 'Body', 8.5)
        if frets[s] is None:
            text(c, x + 34, string_y[s] + 3, 'x', 'Body', 8.5, GREY, 'center')
    for (s, f), label in zip(played, labels):
        cx = left + (f - first + .5) * cell
        c.setFillColor(TEAL)
        c.circle(cx, H - string_y[s], 9.5, stroke=0, fill=1)
        text(c, cx, string_y[s] + 3, label, 'Bold', 8, white, 'center')
    text(c, x, y0 + 139, f"Notes: {item['notes']} (thickest first)", 'Body', 8.5)
    text(c, x, y0 + 151, f"Fingers: {item['fingers']} (played strings only)", 'Body', 8.5, GREY)


def panel(c, heading, lines):
    top = ROW_TOP - 4 + 2 * ROW_PITCH
    wrapped_lines = [simpleSplit(line, 'Body', 9.5, RIGHT - LEFT - 44) for line in lines]
    height = 46 + sum(13.5 * len(w) + 7 for w in wrapped_lines) + 6
    c.setFillColor(PANEL)
    c.roundRect(LEFT, H - top - height, RIGHT - LEFT, height, 6, stroke=0, fill=1)
    text(c, LEFT + 14, top + 24, heading, 'Bold', 12)
    y = top + 46
    for wrapped in wrapped_lines:
        c.setFillColor(TEAL)
        c.circle(LEFT + 17, H - y + 3, 2, stroke=0, fill=1)
        for part in wrapped:
            text(c, LEFT + 28, y, part, 'Body', 9.5)
            y += 13.5
        y += 7


def shape_page(c, page, number, total):
    header(c, page['title'], page['subtitle'])
    for k, line in enumerate(LEGEND):
        text(c, LEFT, 100 + 12 * k + 6, line, 'Body', 8.5, GREY)
    for k, item in enumerate(page['shapes']):
        diagram(c, COLUMN_X[k % 2], ROW_TOP + ROW_PITCH * (k // 2), item)
    if 'panel' in page:
        panel(c, *page['panel'])
    for k, line in enumerate(page['footer']):
        text(c, LEFT, 769 + 12.2 * k, line, 'Body', 8.5, GREY)
    footer(c, number, total)


def practice_page(c, number, total, count):
    p = PRACTICE
    header(c, p['title'], p['subtitle'])
    y = 128
    text(c, LEFT, y + 12, 'A simple five-minute routine', 'Bold', 13)
    y += 36
    for line in p['routine']:
        text(c, LEFT, y, line, 'Body', 9.5)
        y += 19
    y += 14
    text(c, LEFT, y, 'Three changes to hear', 'Bold', 13)
    y += 24
    for heading, frets, note in p['changes']:
        text(c, LEFT, y, heading, 'Bold', 9.5)
        text(c, LEFT, y + 19, frets, 'Bold', 12, TEAL_TEXT)
        text(c, LEFT, y + 36, note, 'Body', 8.5)
        y += 62
    y += 8
    text(c, LEFT, y, 'Transposition: two different moves', 'Bold', 13)
    y += 24
    for line in p['transposition']:
        text(c, LEFT, y, line, 'Body', 9)
        y += 18
    y += 14
    text(c, LEFT, y, 'Make the diagrams work for you', 'Bold', 13)
    y += 24
    for line in p['diagrams']:
        text(c, LEFT, y, line.format(count=count), 'Body', 9)
        y += 17
    footer(c, number, total)


def build(path):
    fonts()
    count = sum(len(p['shapes']) for p in PAGES)
    names = [s['name'] + ' ' + str(s['frets']) for p in PAGES for s in p['shapes']]
    assert len(set(names)) == count, 'duplicate shape'
    total = len(PAGES) + 1
    c = canvas.Canvas(str(path), pagesize=A4)
    c.setTitle('Guitar shapes reference - 31 two- to four-note shapes on strings 6 to 3')
    c.setSubject('Interval shapes, power chords, triads and four-string chords in standard tuning')
    c.setKeywords('guitar, chord shapes, intervals, power chords, triads, standard tuning')
    c.setAuthor('')
    c.setCreator('generate_guitar_shapes.py')
    for number, page in enumerate(PAGES, 1):
        shape_page(c, page, number, total)
        c.showPage()
    practice_page(c, total, total, count)
    c.showPage()
    c.save()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', default='guitar-shapes-reference.pdf')
    build(Path(parser.parse_args().output).expanduser())
