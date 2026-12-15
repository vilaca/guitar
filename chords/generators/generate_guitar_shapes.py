#!/usr/bin/env python3
"""Generate the guitar shapes reference: two- to four-note shapes on strings 6 to 3."""
import argparse
import io
import math
import re
from pathlib import Path

import reportlab
from reportlab.lib.colors import Color, HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfdoc import PDFPageLabel
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

VERSION = '2.0'
REPO_URL = 'https://github.com/vilaca/guitar'

# ---------------------------------------------------------------------------
# Music data
# ---------------------------------------------------------------------------

# Open strings 6 to 3 in standard tuning, as MIDI numbers (E2 A2 D3 G3).
OPEN = [40, 45, 50, 55]
STRING_LABELS = [('6', 'E'), ('5', 'A'), ('4', 'D'), ('3', 'G')]
NOTE_NAMES = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'G#', 'A', 'Bb', 'B']
INTERVALS = ['R', 'b9', '9', 'b3', '3', '4', 'b5', '5', 'b6', '6', 'b7', '7']
INTERVAL_NAMES = {
    'R': 'root', '8': 'octave', '3': 'major third', 'b3': 'minor third', '4': 'fourth', '5': 'fifth',
    'b5': 'diminished fifth', 'b6': 'minor sixth', '6': 'major sixth', 'b7': 'minor seventh',
    '7': 'major seventh', '9': 'major ninth', 'b9': 'minor ninth',
}
A, B, D = 9, 11, 2

HOW_TO_READ = [
    'Standard tuning: 6 = E (thickest, at the bottom), 5 = A, 4 = D, 3 = G.',
    'Mute strings 1 and 2. x = muted string. Numbers above = frets.',
    'Dots = intervals from the chord root, colored by role.',
    'Chips = note name and suggested finger, thickest string first.',
    'Fingers: 1 index, 2 middle, 3 ring, 4 pinky.',
    'Repeated finger numbers indicate a small barre.',
]
INTERVAL_FOOTNOTE = 'Other intervals use simple degrees across octaves.'

ADJ = 'adjacent strings / '
SKIP = 'skipped string / '


def shape(name, frets, tag, fingers, notes, root=A):
    return dict(name=name, frets=frets, tag=tag, fingers=fingers, notes=notes, root=root)


X = None
PAGES = [
    dict(
        key='ascending',
        nav='Ascending',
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
        notes=[
            'Fret numbers rise from the thickest string to the thinnest. The final two shapes span three frets.',
            'Tritones and b9 shapes sound tense; that describes their sound, not how difficult they are to fret.',
        ],
    ),
    dict(
        key='level',
        nav='Level',
        title='Level frets and a longer reach',
        subtitle='Same-fret options first; the last ascending shape is an optional wider stretch.',
        shapes=[
            shape('Perfect fourth', [5, 5, X, X], ADJ + 'small barre / compact', '1 - 1', 'A - D'),
            shape('Stacked fourths', [5, 5, 5, X], ADJ + 'small barre / compact', '1 - 1 - 1', 'A - D - G'),
            shape('Fourth + octave', [5, 5, 7, X], ADJ + 'small barre / compact', '1 - 1 - 3', 'A - D - A'),
            shape('A5 / power chord + octave', [5, 7, 7, X], ADJ + 'compact', '1 - 3 - 4', 'A - E - A'),
            shape('Asus2', [5, 7, 9, X], ADJ + 'wide stretch', '1 - 2 - 4', 'A - E - B'),
        ],
        notes=[
            'For same-fret notes, use separate fingers or a small barre. Pick whichever feels easier.',
            'Asus2 at 5-7-9 spans four frets. Save it for later if needed, or move it higher up the neck.',
        ],
    ),
    dict(
        key='backward',
        nav='Backward',
        title='Change direction later',
        subtitle='Two-note backward reaches, then three-note shapes whose fret numbers rise and fall.',
        shapes=[
            shape('Major third', [5, 4, X, X], ADJ + 'compact', '2 - 1', 'A - C#'),
            shape('Minor third', [5, 3, X, X], ADJ + 'compact', '3 - 1', 'A - C'),
            shape('A7 - no third', [5, 7, 5, X], ADJ + 'small barre / compact', '1 - 3 - 1', 'A - E - G'),
            shape('Amaj7 - no third', [5, 7, 6, X], ADJ + 'compact', '1 - 3 - 2', 'A - E - G#'),
        ],
        # Each pair names two shapes on this page that differ by exactly one fret (checked at build time).
        panel=dict(
            heading='One fret changes the sound',
            pairs=[
                ('Major third', 'Minor third',
                 'Major third 5-4 and minor third 5-3 differ by one note: C# on fret 4 becomes C on fret 3.'),
                ('A7 - no third', 'Amaj7 - no third',
                 'A7 5-7-5 and Amaj7 5-7-6 differ by one note: G on fret 5 becomes G# on fret 6.'),
            ],
            lines=[
                'Play each pair back to back, then listen for the change between bright (major, maj7) and '
                'darker (minor, dominant 7) sounds.',
            ],
        ),
        notes=[
            'These have few notes, but the fret direction differs from the ascending shapes.',
            'The two seventh voicings omit the third, leaving the major/minor quality open.',
        ],
    ),
    dict(
        key='skipped',
        nav='Skipped',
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
        notes=[
            'All six omit the fifth. The third and seventh can still give a clear chord identity.',
            'Mute string 5 with light contact from the finger on string 6. Play only strings 6, 4 and 3.',
        ],
    ),
    dict(
        key='triads',
        nav='Triads',
        title='Triads and inversions',
        subtitle='Four complete major/minor triads with backward reaches. Learn these after the ascending shapes.',
        shapes=[
            shape('A major', [5, 4, 2, X], ADJ + 'stretch', '4 - 3 - 1', 'A - C# - E'),
            shape('A minor', [5, 3, 2, X], ADJ + 'stretch', '4 - 2 - 1', 'A - C - E'),
            shape('D major / A bass', [5, 5, 4, X], ADJ + 'compact', '2 - 3 - 1', 'A - D - F#', root=D),
            shape('D minor / A bass', [5, 5, 3, X], ADJ + 'compact', '3 - 4 - 1', 'A - D - F', root=D),
        ],
        panel=dict(
            heading='How the four triads relate',
            pairs=[
                ('A major', 'A minor',
                 'A major 5-4-2 becomes A minor 5-3-2: the third drops one fret, from C# to C.'),
                ('D major / A bass', 'D minor / A bass',
                 'D major / A bass 5-5-4 becomes D minor / A bass 5-5-3: F# drops to F.'),
            ],
            lines=[
                'A major and A minor have the root in the bass. In the D/A shapes the bass is A, the fifth of D '
                '(second inversion); the R dot marks the actual root, D.',
                'Play the A major and A minor frets on strings 5-4-3 (mute string 6) and they become D major '
                'and D minor.',
            ],
        ),
        notes=[
            'For an easier stretch, move the whole shape higher up the neck.',
        ],
    ),
    dict(
        key='four_string',
        nav='Four-string',
        title='Optional four-string chords',
        subtitle='A later step: add chord color to the power-chord shape on strings 6-5-4-3.',
        shapes=[
            shape('A major', [5, 7, 7, 6], ADJ + 'compact', '1 - 3 - 4 - 2', 'A - E - A - C#'),
            shape('A minor', [5, 7, 7, 5], ADJ + 'small barre / compact', '1 - 3 - 4 - 1', 'A - E - A - C'),
            shape('Asus4', [5, 7, 7, 7], ADJ + 'small barre / compact', '1 - 3 - 3 - 3', 'A - E - A - D'),
            shape('A7', [5, 7, 5, 6], ADJ + 'small barre / compact', '1 - 3 - 1 - 2', 'A - E - G - C#'),
            shape('Am7', [5, 7, 5, 5], ADJ + 'small barre / compact', '1 - 3 - 1 - 1', 'A - E - G - C'),
            shape('Amaj7', [5, 7, 6, 6], ADJ + 'compact', '1 - 4 - 2 - 3', 'A - E - G# - C#'),
        ],
        notes=[
            'Try these after the two- and three-note shapes. Four strings and partial barres add hand coordination.',
            'For Asus4, flatten the ring finger across strings 5-4-3 at fret 7. Other fingerings work too.',
        ],
    ),
]

# Text may refer to pages only through {key} placeholders (keys of PAGES), so references follow the layout.
PRACTICE = dict(
    nav='Practice',
    title='Practice, then move it',
    subtitle='Small changes make the intervals easier to hear and remember.',
    routine=[
        'Pick a two-note shape from page {ascending}. Play notes separately, then together; mute unused strings.',
        'Use the interval dots to name each note: root, third, fifth, seventh, or extension.',
        'Try one of the changes below. Use a slow, steady pulse and let each shape ring.',
        'Move the entire shape up two frets. Check the new root and chord name.',
    ],
    # Every step must be a shape listed in PAGES (checked at build time).
    changes=[
        dict(title='Start here: ascending two-note shapes', strings='strings 6-5',
             steps=[[5, 6, X, X], [5, 7, X, X], [5, 8, X, X]],
             note='Keep the low A steady. Hear b5 > 5 > b6 while the fret numbers keep ascending.'),
        dict(title='Next: ascending three-note shapes', strings='strings 6-5-4',
             steps=[[5, 6, 7, X], [5, 6, 8, X], [5, 7, 8, X]],
             note='Each shape rises toward the thinner strings. Change one note between shapes.'),
        dict(title='Optional skipped-string colors', strings='strings 6-5-4-3',
             steps=[[5, X, 5, 5], [5, X, 5, 6], [5, X, 6, 6]],
             note='Am7(no5) > A7(no5) > Amaj7(no5). Change one note at a time.'),
    ],
    # Each move shows two shapes with the same interval pattern (checked at build time).
    transposition=[
        # The boards show A major 5-7-7-6 becoming B major 7-9-9-8 on strings 6-5-4-3.
        dict(heading='Along the neck', move='+2 frets', same_window=False,
             boards=[('A major 5-7-7-6', [5, 7, 7, 6], A), ('B major 7-9-9-8', [7, 9, 9, 8], B)],
             lines=[
                 'Every fret is one semitone. Up two frets raises every note by a whole tone.',
                 'Keep four-string shapes on 6-5-4-3 within this guide; move along the neck to change key.',
             ]),
        dict(heading='Across strings', move='one string over', same_window=True,
             boards=[('A5 on 6-5-4', [5, 7, 7, X], A), ('D5 on 5-4-3', [X, 5, 7, 7], D)],
             lines=[
                 '5-7-7 on 6-5-4 is A5; on 5-4-3 it is D5.',
                 'The interval pattern survives because all these adjacent strings are tuned in fourths.',
             ]),
    ],
    diagrams=[
        'Fret numbers are positions; dot labels are intervals; finger numbers are optional suggestions.',
        'R is the chord root, which can be different from the lowest note in an inversion.',
        'Learning order: ascending frets, level frets, then backward reaches (pages {ascending} to {backward}).',
        'If a fingering feels awkward, try another or move the shape higher, where frets are closer.',
    ],
    # Shown after the computed number of shapes, as "Scope: N unique shapes, ...".
    scope='unique shapes, each diagram shown once. Only strings 6 through 3 are used.',
)

# Meaning of each tag pill, shown in the free card slot (checked against the frets and fingers at build time).
TAG_KEY = [
    ('compact', 'notes span two frets or fewer'),
    ('stretch', 'notes span three frets'),
    ('wide stretch', 'notes span four frets'),
    ('small barre', 'one finger on two strings or more'),
    ('skipped string', 'mute the string in between'),
]

# ---------------------------------------------------------------------------
# Colors
# ---------------------------------------------------------------------------

INK = HexColor('#1E2A36')
MUTED = HexColor('#55636F')
SOFT = HexColor('#8A96A0')
ACCENT = HexColor('#2F7A74')
ACCENT_DARK = HexColor('#215C57')
ACCENT_TINT = HexColor('#E5F1EF')
CARD_FILL = HexColor('#FFFFFF')
CARD_EDGE = HexColor('#D3DCE0')
PANEL_FILL = HexColor('#F1F5F6')
BOARD_FILL = HexColor('#F7F1E6')
FRET_LINE = HexColor('#BFB29C')
STRING_LINE = HexColor('#6F7A84')
MUTED_STRING = HexColor('#B4BCC2')

# Interval dot colors by role. Labels inside the dots keep the shapes readable in grayscale.
INTERVAL_GROUPS = [
    ('root', ('R', '8'), HexColor('#C8432B')),
    ('third', ('3', 'b3'), HexColor('#1F6AAE')),
    ('fifth', ('5',), HexColor('#13836A')),
    ('fourth, ninth, sixth', ('4', '9', '6'), HexColor('#A06C0B')),
    ('seventh', ('b7', '7'), HexColor('#8A479A')),
    ('tension', ('b5', 'b6', 'b9'), HexColor('#36424D')),
]
INTERVAL_COLORS = {label: color for _, labels, color in INTERVAL_GROUPS for label in labels}

# Tag pills: (text color, fill color). Every tag used in PAGES must be listed here.
PILL_STYLES = {
    'adjacent strings': (HexColor('#55636F'), HexColor('#ECF0F2')),
    'skipped string': (HexColor('#6B3E8E'), HexColor('#F0E8F6')),
    'compact': (HexColor('#1D6F4E'), HexColor('#E1F2E8')),
    'small barre': (HexColor('#23598C'), HexColor('#E2EDF8')),
    'stretch': (HexColor('#7D5200'), HexColor('#FAEFD6')),
    'wide stretch': (HexColor('#9B341B'), HexColor('#FBE4DC')),
}

# ---------------------------------------------------------------------------
# Layout (points; y is measured from the top of the page)
# ---------------------------------------------------------------------------

W, H = A4
MARGIN = 28
CONTENT_W = W - 2 * MARGIN
GUTTER = 11
CARD_W = (CONTENT_W - GUTTER) / 2
ROW_GAP = 10
BLOCK_GAP = 12
HEADER_TOP, HEADER_H = 20, 74
NAV_TOP, NAV_H = 100, 14
BODY_TOP = NAV_TOP + NAV_H + 9
CONTENT_BOTTOM = 794
FOOTER_RULE, FOOTER_BASELINE = 806, 820
CARD_PAD = 12
CARD_RADIUS = 8
CARD_H_MIN, CARD_H_MAX = 164, 200
STRING_GAP_MAX = 24
BOARD_PAD = 0.5  # board margin above and below the outer strings, as a fraction of the string gap
STRING_WIDTHS = [1.9, 1.5, 1.15, 0.85]  # strings 6, 5, 4, 3


# ---------------------------------------------------------------------------
# Analysis and checks
# ---------------------------------------------------------------------------

def intervals(frets, root):
    """Return note names and interval labels per string (None for muted strings)."""
    played = [s for s, f in enumerate(frets) if f is not None]
    lowest_root = next(s for s in played if (OPEN[s] + frets[s]) % 12 == root)
    names, labels = [None] * 4, [None] * 4
    for s in played:
        pitch = OPEN[s] + frets[s]
        names[s] = NOTE_NAMES[pitch % 12]
        pc = (pitch - root) % 12
        labels[s] = ('R' if s == lowest_root else '8') if pc == 0 else INTERVALS[pc]
    return names, labels


def analyse(item):
    """Return the notes and dot labels computed from the frets, checking the listed notes and fingers."""
    names, labels = intervals(item['frets'], item['root'])
    played = [n for n in names if n is not None]
    assert ' - '.join(played) == item['notes'], (item['name'], played, item['notes'])
    assert len(item['fingers'].split(' - ')) == len(played), item['name']
    return names, labels


def page_refs():
    """Page number of each section key, for {key} placeholders in the text."""
    return {page['key']: number for number, page in enumerate(PAGES, 1)}


def find_shape(frets):
    """Return (page number, shape) for the listed shape with these frets."""
    found = [(n, s) for n, p in enumerate(PAGES, 1) for s in p['shapes'] if s['frets'] == frets]
    assert len(found) == 1, ('practice step must match exactly one shape', frets)
    return found[0]


def page_shape(page, name):
    found = [s for s in page['shapes'] if s['name'] == name]
    assert len(found) == 1, ('panel pair must name one shape on its page', name)
    return found[0]


def check_tags(item):
    """The tags must agree with the frets and fingers, as described in TAG_KEY."""
    tags = item['tag'].split(' / ')
    assert all(tag in PILL_STYLES for tag in tags), ('unknown tag', item['name'], tags)
    played = [s for s, f in enumerate(item['frets']) if f is not None]
    frets = [item['frets'][s] for s in played]
    fingers = item['fingers'].split(' - ')
    span = max(frets) - min(frets)
    skipped = played[-1] - played[0] + 1 > len(played)
    reach = 'compact' if span <= 2 else 'stretch' if span == 3 else 'wide stretch'
    assert [t for t in tags if t in ('compact', 'stretch', 'wide stretch')] == [reach], ('reach tag', item['name'])
    assert ('skipped string' in tags) == skipped, ('string tag', item['name'])
    assert ('adjacent strings' in tags) == (not skipped), ('string tag', item['name'])
    assert ('small barre' in tags) == (len(set(fingers)) < len(fingers)), ('barre tag', item['name'])


def validate():
    count = sum(len(p['shapes']) for p in PAGES)
    names = [s['name'] + ' ' + str(s['frets']) for p in PAGES for s in p['shapes']]
    assert len(set(names)) == count, 'duplicate shape'
    assert len({p['key'] for p in PAGES}) == len(PAGES), 'duplicate page key'
    assert all(tag in PILL_STYLES for tag, _ in TAG_KEY), 'tag key lists an unknown tag'
    for page in PAGES:
        for item in page['shapes']:
            analyse(item)
            check_tags(item)
        for first, second, _ in page.get('panel', {}).get('pairs', []):
            a, b = page_shape(page, first)['frets'], page_shape(page, second)['frets']
            assert sum(x != y for x, y in zip(a, b)) == 1, ('pair must differ by one fret', first, second)
    for change in PRACTICE['changes']:
        assert len({find_shape(f)[0] for f in change['steps']}) == 1, 'change steps must share a page'
    for move in PRACTICE['transposition']:
        (_, a, ra), (_, b, rb) = move['boards']
        la, lb = intervals(a, ra)[1], intervals(b, rb)[1]
        assert [x for x in la if x] == [x for x in lb if x], ('transposed shape changed', move['heading'])
    assert set(INTERVALS) | {'8'} <= set(INTERVAL_COLORS), 'interval without a color'
    # Page references must be placeholders, never literal numbers.
    texts = [str(PAGES), str(PRACTICE)]
    assert not any(re.search(r'\bpages? \d', t) for t in texts), 'hard-coded page reference'
    return count


# ---------------------------------------------------------------------------
# Drawing primitives
# ---------------------------------------------------------------------------

def fonts():
    directory = Path(reportlab.__file__).resolve().parent / 'fonts'
    pdfmetrics.registerFont(TTFont('Body', str(directory / 'Vera.ttf')))
    pdfmetrics.registerFont(TTFont('Bold', str(directory / 'VeraBd.ttf')))


def tw(s, font, size):
    return pdfmetrics.stringWidth(s, font, size)


def fit(s, font, size, width, smallest):
    """Largest font size up to size at which s fits width."""
    while tw(s, font, size) > width and size > smallest:
        size -= 0.25
    assert tw(s, font, size) <= width, ('text too wide', s)
    return size


def wrap(s, font, size, width):
    lines = simpleSplit(s, font, size, width)
    assert all(tw(line, font, size) <= width for line in lines), ('word too wide', s)
    return lines


def measure(draw, *args):
    """Height a drawing function would use, from a scratch canvas."""
    return draw(canvas.Canvas(io.BytesIO(), pagesize=A4), *args)


def tint(color, amount):
    """Mix a color with white: amount 1 keeps the color, 0 gives white."""
    return Color(*(1 - amount * (1 - v) for v in (color.red, color.green, color.blue)))


def text(c, x, y, s, font='Body', size=9, color=INK, align='left', spacing=0):
    c.setFont(font, size)
    c.setFillColor(color)
    if align == 'left':
        c.drawString(x, H - y, s, charSpace=spacing)
    else:
        width = tw(s, font, size) + spacing * max(len(s) - 1, 0)
        c.drawString(x - (width / 2 if align == 'center' else width), H - y, s, charSpace=spacing)


def box(c, x, y, w, h, r=6, fill=None, stroke=None, width=0.8):
    if fill is not None:
        c.setFillColor(fill)
    if stroke is not None:
        c.setStrokeColor(stroke)
        c.setLineWidth(width)
    c.roundRect(x, H - y - h, w, h, r, stroke=int(stroke is not None), fill=int(fill is not None))


def arrow(c, x1, x2, y, color=MUTED, width=1.1, head=3.2):
    """Horizontal arrow from x1 to x2."""
    sign = 1 if x2 > x1 else -1
    c.setStrokeColor(color)
    c.setFillColor(color)
    c.setLineWidth(width)
    c.line(x1, H - y, x2 - sign * head * 1.5, H - y)
    p = c.beginPath()
    p.moveTo(x2, H - y)
    p.lineTo(x2 - sign * head * 1.8, H - y + head)
    p.lineTo(x2 - sign * head * 1.8, H - y - head)
    p.close()
    c.drawPath(p, stroke=0, fill=1)


def dot(c, cx, cy, r, label, size):
    color = INTERVAL_COLORS[label]
    if label == '8':
        c.setFillColor(white)
        c.setStrokeColor(color)
        c.setLineWidth(max(1.0, r * 0.2))
        c.circle(cx, H - cy, r - 0.7, stroke=1, fill=1)
        text(c, cx, cy + size * 0.36, label, 'Bold', size, color, 'center')
    else:
        c.setFillColor(color)
        c.circle(cx, H - cy, r, stroke=0, fill=1)
        text(c, cx, cy + size * 0.36, label, 'Bold', size, white, 'center')


def pill(c, x, y, label, size=6.8, height=13):
    """Draw a tag pill with its top-left corner at (x, y); return its width."""
    color, fill = PILL_STYLES[label]
    w = tw(label, 'Bold', size) + 11
    box(c, x, y, w, height, r=height / 2, fill=fill)
    text(c, x + w / 2, y + height / 2 + size * 0.36, label, 'Bold', size, color, 'center')
    return w


def chip(c, x, y, label, size=8.5, height=16, fill=ACCENT_TINT, color=ACCENT_DARK, width=None):
    w = width or tw(label, 'Bold', size) + 14
    box(c, x, y, w, height, r=height / 2, fill=fill)
    text(c, x + w / 2, y + height / 2 + size * 0.36, label, 'Bold', size, color, 'center')
    return w


def section_heading(c, x, y, title, size=12.5):
    """Accent bar plus heading; return the y below it."""
    box(c, x, y, 4, size + 3, r=2, fill=ACCENT)
    text(c, x + 11, y + size, title, 'Bold', size)
    return y + size + 10


def bullets(c, x, y, w, lines, size=8.8, leading=11.6, gap=4):
    """Draw wrapped bullet lines; return the y below them."""
    for line in lines:
        c.setFillColor(ACCENT)
        c.circle(x + 2.2, H - (y - size * 0.33), 2, stroke=0, fill=1)
        for part in wrap(line, 'Body', size, w - 11):
            text(c, x + 11, y, part, 'Body', size)
            y += leading
        y += gap
    return y - gap


def fret_code(frets, trim=False):
    shown = list(frets)
    while trim and shown[-1] is None:
        shown.pop()
    return '-'.join('x' if f is None else str(f) for f in shown)


def window(*fret_lists):
    """First fret and number of columns that show every played fret."""
    played = [f for frets in fret_lists for f in frets if f is not None]
    first = min(played)
    return first, max(4, max(played) - first + 1)


def fretboard(c, left, top, width, gap, frets, labels, first, columns, radius, label_size,
              number_size=8.5, ghost=None):
    """Strings 6 to 3 as horizontal lines, string 6 at the bottom. top is the y of string 3.

    ghost = (string, fret, label) draws a dashed dot where a note was before a one-fret change.
    """
    pad = gap * BOARD_PAD
    cell = width / columns

    def y_of(s):
        return top + gap * (3 - s)

    def x_of(f):
        return left + (f - first + .5) * cell

    box(c, left, top - pad, width, 3 * gap + 2 * pad, r=2.5, fill=BOARD_FILL)
    c.setStrokeColor(FRET_LINE)
    for k in range(columns + 1):
        c.setLineWidth(1.0)
        x = left + k * cell
        c.line(x, H - (top - pad), x, H - (top + 3 * gap + pad))
    for k in range(columns):
        text(c, left + (k + .5) * cell, top - pad - 4, str(first + k), 'Bold', number_size, MUTED, 'center')
    for s in range(4):
        muted = frets[s] is None
        c.setStrokeColor(MUTED_STRING if muted else STRING_LINE)
        c.setLineWidth(0.7 if muted else STRING_WIDTHS[s])
        c.setDash(2, 2) if muted else c.setDash()
        c.line(left, H - y_of(s), left + width, H - y_of(s))
        c.setDash()
        number, letter = STRING_LABELS[s]
        size = min(8.5, gap * 0.42)
        if radius >= 8:  # full-size diagrams show string numbers and letters, small ones letters only
            text(c, left - 33, y_of(s) + size * 0.36, number, 'Bold', size, MUTED)
            text(c, left - 24, y_of(s) + size * 0.36, letter, 'Body', size, SOFT)
        else:
            text(c, left - 17, y_of(s) + size * 0.36, letter, 'Body', size, SOFT)
        if muted:
            mx, my, k = left - (8 if radius >= 8 else 6), y_of(s), min(3, radius * 0.35)
            c.setStrokeColor(MUTED)
            c.setLineWidth(1.1)
            c.line(mx - k, H - my - k, mx + k, H - my + k)
            c.line(mx - k, H - my + k, mx + k, H - my - k)
    if ghost:
        s, f, label = ghost
        color = INTERVAL_COLORS[label]
        c.setFillColor(white)
        c.setStrokeColor(color)
        c.setLineWidth(1)
        c.setDash(1.6, 1.4)
        c.circle(x_of(f), H - y_of(s), radius - 0.5, stroke=1, fill=1)
        c.setDash()
        text(c, x_of(f), y_of(s) + label_size * 0.36, label, 'Bold', label_size, color, 'center')
        target = x_of(frets[s])
        sign = 1 if target > x_of(f) else -1
        arrow(c, x_of(f) + sign * (radius + 1.5), target - sign * (radius + 1.5), y_of(s) - radius - 3.5,
              INK, 0.9, 2.4)
    for s, f in enumerate(frets):
        if f is not None:
            dot(c, x_of(f), y_of(s), radius, labels[s], label_size)


# ---------------------------------------------------------------------------
# Page furniture
# ---------------------------------------------------------------------------

def motif(c, right, top):
    """Six strings with 6 to 3 highlighted and 1, 2 muted: the strings this guide uses."""
    width, gap = 100, 8.4
    left = right - width
    box(c, left, top - 5, width, 5 * gap + 10, r=3, fill=white)
    c.setStrokeColor(tint(FRET_LINE, 0.7))
    c.setLineWidth(0.8)
    for k in range(1, 5):
        x = left + 14 + k * (width - 14) / 5
        c.line(x, H - (top - 5), x, H - (top + 5 * gap + 5))
    for string in range(1, 7):
        y = top + (string - 1) * gap
        used = string >= 3
        c.setStrokeColor(ACCENT if used else MUTED_STRING)
        c.setLineWidth(0.5 + 0.28 * string if used else 0.7)
        c.setDash() if used else c.setDash(1.6, 1.6)
        c.line(left + 14, H - y, right - 4, H - y)
        c.setDash()
        text(c, left + 6, y + 2.3, str(string), 'Bold', 6.4, ACCENT_DARK if used else SOFT, 'center')
    text(c, right - 4, top + 5 * gap + 15, 'STRINGS 6-3 / MUTE 1-2', 'Bold', 5.6, ACCENT_DARK, 'right', 0.4)


def header(c, title, subtitle):
    box(c, MARGIN, HEADER_TOP, CONTENT_W, HEADER_H, r=10, fill=ACCENT_TINT)
    box(c, MARGIN, HEADER_TOP, 7, HEADER_H, r=3.5, fill=ACCENT)
    c.setFillColor(ACCENT_TINT)
    c.rect(MARGIN + 4, H - HEADER_TOP - HEADER_H, 4, HEADER_H, stroke=0, fill=1)
    x = MARGIN + 22
    text_w = CONTENT_W - 22 - 126
    text(c, x, HEADER_TOP + 17, 'GUITAR SHAPES  ·  STRINGS 6 TO 3', 'Bold', 7, ACCENT_DARK, spacing=0.9)
    size = fit(title, 'Bold', 21, text_w, 17)
    text(c, x, HEADER_TOP + 41, title, 'Bold', size)
    lines = wrap(subtitle, 'Body', 9.4, text_w)
    assert len(lines) <= 2, ('subtitle too long', subtitle)
    while len(lines) == 2 and len(wrap(subtitle, 'Body', 9.4, text_w - 5)) == 2:
        text_w -= 5  # balance two-line subtitles instead of leaving one word on the second line
        lines = wrap(subtitle, 'Body', 9.4, text_w)
    for k, line in enumerate(lines):
        text(c, x, HEADER_TOP + 56 + 11.2 * k, line, 'Body', 9.4, MUTED)
    motif(c, MARGIN + CONTENT_W - 14, HEADER_TOP + 13)


def nav(c, number, labels):
    gap = 4
    w = (CONTENT_W - gap * (len(labels) - 1)) / len(labels)
    for k, label in enumerate(labels, 1):
        x = MARGIN + (k - 1) * (w + gap)
        current = k == number
        if current:
            box(c, x, NAV_TOP, w, NAV_H, r=NAV_H / 2, fill=ACCENT)
        else:
            box(c, x, NAV_TOP, w, NAV_H, r=NAV_H / 2, fill=white, stroke=CARD_EDGE, width=0.7)
        s = f'{k}  {label}'
        font = 'Bold' if current else 'Body'
        assert tw(s, font, 7.2) < w - 8, ('nav label too wide', s)
        text(c, x + w / 2, NAV_TOP + NAV_H / 2 + 2.6, s, font, 7.2, white if current else MUTED, 'center')


def footer(c, number, total):
    c.setStrokeColor(CARD_EDGE)
    c.setLineWidth(0.6)
    c.line(MARGIN, H - FOOTER_RULE, W - MARGIN, H - FOOTER_RULE)
    text(c, MARGIN, FOOTER_BASELINE, f'Version {VERSION}  |  {REPO_URL}', 'Body', 7.6, MUTED)
    label = f'Page {number} / {total}'
    w = tw(label, 'Bold', 7.6) + 16
    box(c, W - MARGIN - w, FOOTER_BASELINE - 11, w, 15, r=7.5, fill=ACCENT_TINT)
    text(c, W - MARGIN - w / 2, FOOTER_BASELINE, label, 'Bold', 7.6, ACCENT_DARK, 'center')


def used_labels():
    seen = set()
    for page in PAGES:
        for item in page['shapes']:
            seen.update(label for label in analyse(item)[1] if label)
    return seen


def legend_full(c, y):
    """Page 1 legend: how to read a diagram and the interval colors. Return the y below it."""
    labels = [label for _, group, _ in INTERVAL_GROUPS for label in group if label in used_labels()]
    left_w = 292
    right_x = MARGIN + left_w + 18
    right_w = MARGIN + CONTENT_W - 12 - right_x
    rows = math.ceil(len(labels) / 3)
    leading = 9.8
    h = 26 + max(len(HOW_TO_READ) * leading, rows * 12.5 + 12) + 4
    box(c, MARGIN, y, CONTENT_W, h, r=CARD_RADIUS, fill=PANEL_FILL)
    text(c, MARGIN + 14, y + 15, 'HOW TO READ A DIAGRAM', 'Bold', 6.8, ACCENT_DARK, spacing=0.8)
    ly = y + 28
    for line in HOW_TO_READ:
        assert tw(line, 'Body', 7.6) <= left_w - 24, ('legend line too wide', line)
        c.setFillColor(ACCENT)
        c.circle(MARGIN + 16, H - (ly - 2.6), 1.7, stroke=0, fill=1)
        text(c, MARGIN + 23, ly, line, 'Body', 7.6)
        ly += leading
    c.setStrokeColor(CARD_EDGE)
    c.setLineWidth(0.6)
    c.line(right_x - 10, H - (y + 10), right_x - 10, H - (y + h - 10))
    text(c, right_x, y + 15, 'INTERVAL COLORS', 'Bold', 6.8, ACCENT_DARK, spacing=0.8)
    col_w = right_w / 3
    for k, label in enumerate(labels):
        cx = right_x + (k // rows) * col_w + 6
        cy = y + 28 + (k % rows) * 12.5
        dot(c, cx, cy - 2.6, 5.8, label, 5.6)
        name = INTERVAL_NAMES[label]
        assert tw(name, 'Body', 7.3) < col_w - 14, name
        text(c, cx + 9.5, cy, name, 'Body', 7.3)
    text(c, right_x, y + h - 7, INTERVAL_FOOTNOTE, 'Body', 6.8, MUTED)
    return y + h


def legend_strip(c, y):
    """Slim interval legend for the later pages. Return the y below it."""
    seen = used_labels()
    x = MARGIN + 2
    text(c, x, y + 2.6, 'INTERVALS', 'Bold', 6.6, ACCENT_DARK, spacing=0.7)
    x += 52
    for group, labels, _ in INTERVAL_GROUPS:
        shown = [label for label in labels if label in seen]
        if not shown:
            continue
        for label in shown:
            dot(c, x + 6.2, y, 6.2, label, 5.9)
            x += 14
        text(c, x + 1, y + 2.6, group, 'Body', 7.2, MUTED)
        x += tw(group, 'Body', 7.2) + 12
    sample = 'A'
    x += 2
    chip_w = note_chip(c, x, y - 7.5, sample, '1', ACCENT)
    text(c, x + chip_w + 4, y + 2.6, 'note, finger', 'Body', 7.2, MUTED)
    end = x + chip_w + 4 + tw('note, finger', 'Body', 7.2)
    assert end <= MARGIN + CONTENT_W, ('legend strip too wide', end)
    return y + 14


def note_chip(c, x, y, note, finger, color, height=15):
    """Note name on a tint of its interval color, with the finger in a white circle. Return the width."""
    w = tw(note, 'Bold', 8) + 22
    box(c, x, y, w, height, r=height / 2, fill=tint(color, 0.16))
    text(c, x + 7, y + height / 2 + 2.9, note, 'Bold', 8, color)
    cx, cy = x + w - height / 2, y + height / 2
    c.setFillColor(white)
    c.setStrokeColor(tint(color, 0.45))
    c.setLineWidth(0.6)
    c.circle(cx, H - cy, height / 2 - 2, stroke=1, fill=1)
    text(c, cx, cy + 2.5, finger, 'Bold', 7, INK, 'center')
    return w


# ---------------------------------------------------------------------------
# Cards and panels
# ---------------------------------------------------------------------------

def shape_card(c, x, y, w, h, item):
    names, labels = analyse(item)
    frets = item['frets']
    box(c, x, y, w, h, r=CARD_RADIUS, fill=CARD_FILL, stroke=CARD_EDGE)
    left, right = x + CARD_PAD, x + w - CARD_PAD
    size = fit(item['name'], 'Bold', 12.5, right - left, 10)
    text(c, left, y + 23, item['name'], 'Bold', size)
    px = left + chip(c, left, y + 31, fret_code(frets), size=8, height=14) + 5
    for tag in item['tag'].split(' / '):
        px += pill(c, px, y + 31.5, tag) + 4
    assert px - 4 <= right, ('tags too wide', item['name'])
    chips_top = y + h - 25
    board_left = left + 36
    board_w = right - board_left
    top_limit, bottom_limit = y + 63, chips_top - 7
    gap = min(STRING_GAP_MAX, (bottom_limit - top_limit) / (3 + 2 * BOARD_PAD))
    board_h = gap * (3 + 2 * BOARD_PAD)
    board_top = top_limit + (bottom_limit - top_limit - board_h) / 2
    first, columns = window(frets)
    radius = min(10, gap * 0.47)
    fretboard(c, board_left, board_top + gap * BOARD_PAD, board_w, gap, frets, labels, first, columns,
              radius, 8 if radius > 9 else 7.4)
    cx = left
    fingers = item['fingers'].split(' - ')
    for s in range(4):
        if names[s] is not None:
            cx += note_chip(c, cx, chips_top, names[s], fingers.pop(0), INTERVAL_COLORS[labels[s]]) + 5
    hint = 'thickest string first'
    assert cx + tw(hint, 'Body', 6.6) < right, ('chips too wide', item['name'])
    text(c, right, chips_top + 10.4, hint, 'Body', 6.6, SOFT, 'right')


def info_icon(c, cx, cy, r=8.5):
    c.setFillColor(ACCENT)
    c.circle(cx, H - cy, r, stroke=0, fill=1)
    text(c, cx, cy + r * 0.42, 'i', 'Bold', r * 1.15, white, 'center')


def tips_box(c, x, y, w, lines, fill=PANEL_FILL):
    """Box with the page notes beside an info icon; return its height."""
    wrapped = [wrap(line, 'Body', 8.6, w - 58) for line in lines]
    content = sum(len(p) for p in wrapped) * 11.4 + 3 * (len(lines) - 1)
    h = content + 17
    if fill is not None:
        box(c, x, y, w, h, r=CARD_RADIUS, fill=fill)
    info_icon(c, x + 22, y + h / 2)
    ty = y + (h - content) / 2 + 8.4
    for parts in wrapped:
        for part in parts:
            text(c, x + 40, ty, part, 'Body', 8.6, INK)
            ty += 11.4
        ty += 3
    return h


def tips_card(c, x, y, w, h, lines):
    """Notes in the free card slot of a page with an odd number of shapes."""
    box(c, x, y, w, h, r=CARD_RADIUS, fill=PANEL_FILL)
    text(c, x + CARD_PAD, y + 23, 'Tips', 'Bold', 12.5)
    info_icon(c, x + w - CARD_PAD - 9, y + 19)
    ty = bullets(c, x + CARD_PAD, y + 44, w - 2 * CARD_PAD, lines, size=8.8, leading=11.8, gap=6)
    # Tag key, pinned to the bottom of the card.
    row = 14.5
    ky = y + h - CARD_PAD - row * len(TAG_KEY) + 4
    assert ky - 22 > ty, ('tips card too full', lines)
    c.setStrokeColor(CARD_EDGE)
    c.setLineWidth(0.6)
    c.line(x + CARD_PAD, H - (ky - 17), x + w - CARD_PAD, H - (ky - 17))
    text(c, x + CARD_PAD, ky - 5, 'TAGS', 'Bold', 6.8, ACCENT_DARK, spacing=0.8)
    key_x = x + CARD_PAD + 78
    for k, (tag, meaning) in enumerate(TAG_KEY):
        pill(c, key_x - 4 - (tw(tag, 'Bold', 6.8) + 11), ky + k * row - 8, tag)
        assert key_x + tw(meaning, 'Body', 8) <= x + w - CARD_PAD, meaning
        text(c, key_x, ky + k * row + 1, meaning, 'Body', 8, INK)


def change_tile(c, x, y, w, page, first, second, caption):
    """One-fret change: the second shape with the moved note shown as a dashed dot. Return the height."""
    a, b = page_shape(page, first), page_shape(page, second)
    _, labels_a = analyse(a)
    _, labels_b = analyse(b)
    s = next(k for k in range(4) if a['frets'][k] != b['frets'][k])
    pad = 12
    tx = x + pad
    t1 = tw(first, 'Bold', 9.4)
    text(c, tx, y + 20, first, 'Bold', 9.4)
    arrow(c, tx + t1 + 6, tx + t1 + 22, y + 16.6, ACCENT, 1.1, 2.6)
    text(c, tx + t1 + 28, y + 20, second, 'Bold', 9.4)
    assert tx + t1 + 28 + tw(second, 'Bold', 9.4) < x + w - pad, ('tile title too wide', first)
    first_fret, columns = window(a['frets'], b['frets'])
    gap = 13.5
    board_left = x + pad + 22
    board_w = w - 2 * pad - 22
    top = y + 44
    fretboard(c, board_left, top, board_w, gap, b['frets'], labels_b, first_fret, columns, 6.4, 6.2,
              number_size=7.4, ghost=(s, a['frets'][s], labels_a[s]))
    cy = top + 3 * gap + gap * BOARD_PAD + 15
    for part in wrap(caption, 'Body', 8.4, w - 2 * pad):
        text(c, x + pad, cy, part, 'Body', 8.4, INK)
        cy += 11
    return cy - y + 2


def panel(c, x, y, w, page):
    """Panel with one-fret change tiles and notes. Return its height."""
    spec = page['panel']
    pad = 14
    text(c, x + pad, y + 24, spec['heading'], 'Bold', 13)
    text(c, x + w - pad, y + 24, 'dashed dot = before, solid dot = after', 'Body', 7.4, MUTED, 'right')
    tile_w = (w - 2 * pad - 10) / 2
    ty = y + 36
    tile_h = max(measure(change_tile, 0, 0, tile_w, page, *pair) for pair in spec['pairs'])
    for k, (first, second, caption) in enumerate(spec['pairs']):
        tx = x + pad + k * (tile_w + 10)
        box(c, tx, ty, tile_w, tile_h, r=CARD_RADIUS, fill=CARD_FILL, stroke=CARD_EDGE)
        change_tile(c, tx, ty, tile_w, page, first, second, caption)
    by = ty + tile_h + 18
    by = bullets(c, x + pad, by, w - 2 * pad, spec['lines'], size=9, leading=12, gap=5)
    # The page notes close the panel, below a thin rule.
    c.setStrokeColor(CARD_EDGE)
    c.setLineWidth(0.6)
    c.line(x + pad, H - (by + 4), x + w - pad, H - (by + 4))
    by += 8 + tips_box(c, x + pad - 8, by + 8, w - 2 * pad + 8, page['notes'], fill=None)
    return by - y + 4


def shape_page(c, page, number, total, labels):
    header(c, page['title'], page['subtitle'])
    nav(c, number, labels)
    y = legend_full(c, BODY_TOP) if number == 1 else legend_strip(c, BODY_TOP + 7)
    y += BLOCK_GAP
    shapes = page['shapes']
    tip_slot = len(shapes) % 2 == 1
    rows = math.ceil((len(shapes) + tip_slot) / 2)
    # Below the cards: the panel (which carries the page notes) or a notes box, unless a card slot is free.
    if 'panel' in page:
        below = ('panel', measure(panel, MARGIN, 0, CONTENT_W, page))
    elif not tip_slot:
        below = ('tips', measure(tips_box, MARGIN, 0, CONTENT_W, page['notes']))
    else:
        below = None
    below_h = below[1] + BLOCK_GAP if below else 0
    free = CONTENT_BOTTOM - y - below_h - ROW_GAP * (rows - 1)
    card_h = min(CARD_H_MAX, free / rows)
    assert card_h >= CARD_H_MIN, ('page too full', page['title'], card_h)
    row_gap = ROW_GAP + (free - card_h * rows) / rows  # spread any spare space between the rows
    slots = [(MARGIN + (k % 2) * (CARD_W + GUTTER), y + (k // 2) * (card_h + row_gap)) for k in range(rows * 2)]
    for (x, top), item in zip(slots, shapes):
        shape_card(c, x, top, CARD_W, card_h, item)
    if tip_slot:
        tips_card(c, *slots[len(shapes)], CARD_W, card_h, page['notes'])
    y += rows * card_h + (rows - 1) * row_gap
    if below:
        kind, h = below
        y += BLOCK_GAP
        if kind == 'panel':
            box(c, MARGIN, y, CONTENT_W, h, r=CARD_RADIUS + 2, fill=PANEL_FILL)
            panel(c, MARGIN, y, CONTENT_W, page)
        else:
            tips_box(c, MARGIN, y, CONTENT_W, page['notes'])
        y += h
    assert y <= CONTENT_BOTTOM + 0.01, ('page overflows', page['title'], y)
    footer(c, number, total)


# ---------------------------------------------------------------------------
# Practice page
# ---------------------------------------------------------------------------

def mini_board(c, x, y, w, title, frets, root, first, columns):
    """Small fretboard with a title; return the y below it."""
    _, labels = intervals(frets, root)
    text(c, x + w / 2 + 9, y + 9, title, 'Bold', 8.4, INK, 'center')
    gap = 11
    top = y + 31
    fretboard(c, x + 20, top, w - 20, gap, frets, labels, first, columns, 5.4, 5.6, number_size=6.8)
    return top + 3 * gap + gap * BOARD_PAD


def transposition_block(c, x, y, w, move):
    """Two mini fretboards joined by an arrow, then the notes. Return the height."""
    text(c, x, y + 12, move['heading'], 'Bold', 10.5, ACCENT_DARK)
    (t1, f1, r1), (t2, f2, r2) = move['boards']
    w1 = window(f1, f2) if move['same_window'] else window(f1)
    w2 = window(f1, f2) if move['same_window'] else window(f2)
    arrow_w = 64
    board_w = (w - arrow_w) / 2
    top = y + 22
    bottom = mini_board(c, x, top, board_w, t1, f1, r1, *w1)
    mini_board(c, x + w - board_w, top, board_w, t2, f2, r2, *w2)
    mid = x + board_w + arrow_w / 2
    arrow(c, mid - 17, mid + 17, top + 47, ACCENT, 1.4, 3)
    assert tw(move['move'], 'Bold', 6.2) < arrow_w - 8, move['move']
    text(c, mid, top + 40, move['move'], 'Bold', 6.2, ACCENT_DARK, 'center')
    by = bullets(c, x, bottom + 18, w, move['lines'], size=8.4, leading=10.8, gap=4)
    return by - y


def change_card(c, y, change):
    """Fret chips joined by arrows, the interval dots of each shape and a note. Return the height."""
    found = [find_shape(f) for f in change['steps']]
    codes = [fret_code(f, trim=True) for f in change['steps']]
    chip_w = max(tw(code, 'Bold', 9) for code in codes) + 16
    arrow_w = 20
    rx = MARGIN + CONTENT_W - 14 - (len(codes) * chip_w + (len(codes) - 1) * arrow_w)
    tx = MARGIN + 14
    note = wrap(change['note'], 'Body', 8.5, rx - 18 - tx)
    h = max(39 + len(note) * 11, 58)
    box(c, MARGIN, y, CONTENT_W, h, r=CARD_RADIUS, fill=CARD_FILL, stroke=CARD_EDGE)
    text(c, tx, y + 20, change['title'], 'Bold', 10)
    px = tx + tw(change['title'], 'Bold', 10) + 8
    px += chip(c, px, y + 10, change['strings'], size=6.8, height=13, fill=PANEL_FILL, color=MUTED) + 4
    px += chip(c, px, y + 10, f'page {found[0][0]}', size=6.8, height=13)
    assert px < rx - 8, ('change title too wide', change['title'])
    ny = y + 37
    for part in note:
        text(c, tx, ny, part, 'Body', 8.5, MUTED)
        ny += 11
    for k, ((_, item), code) in enumerate(zip(found, codes)):
        cx = rx + k * (chip_w + arrow_w)
        chip(c, cx, y + 10, code, size=9, height=19, width=chip_w)
        dots = [label for label in analyse(item)[1] if label]
        start = cx + chip_w / 2 - (len(dots) * 15 - 3) / 2
        for j, label in enumerate(dots):
            dot(c, start + 6 + j * 15, y + 42, 6, label, 5.7)
        if k < len(codes) - 1:
            arrow(c, cx + chip_w + 4, cx + chip_w + arrow_w - 4, y + 19.5, ACCENT, 1.3, 3)
    return h


def scope_tile(c, x, y, w, count):
    """The computed number of shapes, large, with the scope sentence. Return the height."""
    h = 46
    box(c, x, y, w, h, r=CARD_RADIUS, fill=CARD_FILL, stroke=CARD_EDGE)
    number = str(count)
    text(c, x + 12, y + 33, number, 'Bold', 26, ACCENT)
    tx = x + 12 + tw(number, 'Bold', 26) + 10
    text(c, tx, y + 13, 'SCOPE', 'Bold', 6.6, ACCENT_DARK, spacing=0.8)
    lines = wrap(PRACTICE['scope'], 'Body', 8.2, x + w - 10 - tx)
    assert len(lines) <= 2, 'scope text too long'
    for k, line in enumerate(lines):
        text(c, tx, y + 25.5 + 10.5 * k, line, 'Body', 8.2, INK)
    return h


def step_card(c, x, y, w, number, lines, h=None):
    """Numbered routine step; return its height."""
    h = h or len(lines) * 11.2 + 15
    box(c, x, y, w, h, r=CARD_RADIUS, fill=CARD_FILL, stroke=CARD_EDGE)
    c.setFillColor(ACCENT)
    c.circle(x + 20, H - (y + h / 2), 10, stroke=0, fill=1)
    text(c, x + 20, y + h / 2 + 3.6, str(number), 'Bold', 10, white, 'center')
    ty = y + (h - len(lines) * 11.2) / 2 + 8.3
    for line in lines:
        text(c, x + 40, ty, line, 'Body', 8.6)
        ty += 11.2
    return h


def practice_body(c, refs, count, spare=0):
    """Draw the practice page below the navigation; return the y below the content."""
    p = PRACTICE
    extra = spare / 3  # spare space goes into the gaps between the sections
    y = BODY_TOP + 8
    right_x = MARGIN + CARD_W + GUTTER
    inner = CARD_W - 28

    # Top row: the routine (left) and notes on reading the diagrams with the scope (right).
    section_heading(c, MARGIN, y, 'A simple five-minute routine', 12)
    y = section_heading(c, right_x, y, 'Reading the diagrams', 12)
    steps = [wrap(step.format(**refs), 'Body', 8.6, CARD_W - 50) for step in p['routine']]
    step_h = [len(lines) * 11.2 + 15 for lines in steps]
    lines = [line.format(**refs) for line in p['diagrams']]
    notes_h = measure(bullets, 0, 0, inner, lines, 8.6, 11.2, 6)
    h = max(sum(step_h) + 6 * (len(steps) - 1), 20 + notes_h + 10 + 56) + extra
    stretch = (h - sum(step_h) - 6 * (len(steps) - 1)) / len(steps)
    sy = y
    for k, (lines_k, hk) in enumerate(zip(steps, step_h)):
        sy += step_card(c, MARGIN, sy, CARD_W, k + 1, lines_k, hk + stretch) + 6
    box(c, right_x, y, CARD_W, h, r=CARD_RADIUS, fill=PANEL_FILL)
    bullets(c, right_x + 14, y + 20, inner, lines, 8.6, 11.2, 6)
    scope_tile(c, right_x + 10, y + h - 56, CARD_W - 20, count)
    y += h + 12 + extra

    # Changes to hear.
    y = section_heading(c, MARGIN, y, 'Three changes to hear', 12)
    for change in p['changes']:
        y += change_card(c, y, change) + 8
    y += 4 + extra

    # Transposition: two tiles with mini fretboards.
    y = section_heading(c, MARGIN, y, 'Transposition: two different moves', 12)
    h = max(measure(transposition_block, 0, 0, inner, move) for move in p['transposition']) + 28
    for k, move in enumerate(p['transposition']):
        x = MARGIN + k * (CARD_W + GUTTER)
        box(c, x, y, CARD_W, h, r=CARD_RADIUS, fill=CARD_FILL, stroke=CARD_EDGE)
        transposition_block(c, x + 14, y + 14, inner, move)
    return y + h


def practice_page(c, number, total, labels, count):
    p = PRACTICE
    refs = dict(page_refs(), count=count)
    header(c, p['title'], p['subtitle'])
    nav(c, number, labels)
    spare = CONTENT_BOTTOM - measure(practice_body, refs, count)
    assert spare >= 0, ('practice page overflows', -spare)
    practice_body(c, refs, count, spare)
    footer(c, number, total)


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------

def build(path):
    fonts()
    count = validate()
    labels = [p['nav'] for p in PAGES] + [PRACTICE['nav']]
    titles = [p['title'] for p in PAGES] + [PRACTICE['title']]
    total = len(labels)
    c = canvas.Canvas(str(path), pagesize=A4)
    c.setTitle(f'Guitar shapes reference - {count} two- to four-note shapes on strings 6 to 3')
    c.setSubject('Interval shapes, power chords, triads and four-string chords in standard tuning')
    c.setKeywords('guitar, chord shapes, intervals, power chords, triads, standard tuning')
    c.setAuthor('')
    c.setCreator('generate_guitar_shapes.py')
    # Viewers show the same 1..N numbers as the printed footers.
    c.addPageLabel(0, PDFPageLabel.ARABIC, 1)
    for number, title in enumerate(titles, 1):
        c.bookmarkPage(f'page{number}')
        c.addOutlineEntry(f'{number}. {title}', f'page{number}')
        if number <= len(PAGES):
            shape_page(c, PAGES[number - 1], number, total, labels)
        else:
            practice_page(c, number, total, labels, count)
        c.showPage()
    assert c.getPageNumber() - 1 == total, 'page count does not match the footers'
    c.save()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', default='guitar-shapes-reference.pdf')
    build(Path(parser.parse_args().output).expanduser())
