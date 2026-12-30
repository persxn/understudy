# The look

A workbook with real controls. Reading is flat ink on warm paper. Whatever the reader can press, drag or play is a raised block. One light theme; there is no dark one.

**The rule everything follows: if it has a shadow, you can press it or play with it.** If it has none, it is there to be read. `tests/test_pages.py` checks it.

## Colour has one job each, in pages and in figures
| Colour | Means |
|---|---|
| yellow | look here; the thing you hold; the library itself |
| green | go, done, right |
| red | wrong, lost, collided |
| blue, pink, orange, violet, teal | tell things apart, never good or bad |

A book owns one of the last five. It colours the frame only: top bar, cover, chapter opener, the current line of the contents, title strips, progress. The reading column stays paper and ink.

## Reading column
- One left edge for text, code, tables, figures and boxes. Boxes fill 44 rem; running text stops at about 75 characters.
- Source Serif for reading, Archivo for headings and controls, JetBrains Mono for code, data and labels in figures.
- More room above a heading than below it.
- Boxes differ by weight, not by decoration:

| Part | Look |
|---|---|
| definition | the one strong box: 3 px frame, name on the book's colour |
| worked example | 2 px frame |
| do it for real | 2 px frame with a solid ink title: here you leave the page |
| inside | tinted ground, no frame |
| why it exists | a thick rule in the book's colour at the left, no frame: it is read like the text around it |
| professional habit | 2 px frame with a thick edge in the book's colour on top |
| words, tables | ruled lines, no frame |
| mistake | red label |
| from memory, reminder, note | dashed |
| keep | ink ground, large type. Once or twice in a section, so that it is found again |
| live graph, film, player, try | 3 px frame and shadow: raised |

## Controls
- 3 px frame, hard shadow of 3 px. Pressing moves the block into its shadow in 120 ms. Hover changes the ground, only where there is a pointer.
- At least 40 px high. Focus is a 4 px ring. A disabled control loses its shadow.
- Motion only answers the reader or shows a mechanism. Nothing plays by itself; whoever asks for less motion gets steps.

## The phone (640 px and narrower)
Its own layout, not a small desktop. The desktop look was approved on 2026-12-26 and is not touched by phone work: every rule for the phone stands in one block of `style.css`, and the desktop pages must stay the same pixel for pixel.
- **Top bar:** where you are. **Bottom bar:** Back, Contents, Search, Next, under the thumb. It leaves while you read on and returns at the first move up. Contents and search fill the screen.
- **Everything runs from edge to edge.** Text has one left edge, 18 px in. A box never costs a word of width.
- **Figures fit, they do not slide.** The engines draw every wide figure a second time for a narrow screen: networks run downwards, plots are redrawn smaller, 32 bits stand in two rows. No words under 9 px.
- **Live graphs:** the task, then the picture, then the controls. The picture and its values stay in sight while a finger moves a slider. A swipe over a graph scrolls the page; only its handles hold on.
- **Films:** picture, words and controls in one screen; settings below.
- **Maps are lists** that open in place.
- Everything to press is at least 44 px high. Input text is at least 16 px, or an iPhone zooms in. No hover effects. Room for the notch and the home bar.

## Never
Gradients, blur, soft shadows, rounded cards, shadows on things that cannot be pressed, a dark theme, capitals for shouting, an ornament that carries no information. The drawing on a cover is the book's own map of chapters: filled squares are written.
