# GuildDraw

A focused, open-source 2D drafting application for acetate / horn eyewear
design. Draw a frame front, temples, and component pockets; verify them against a
calibrated face photo; export clean DXF for CNC machining (GuildModel) — and
nothing else.

Built with Python + PySide6 (Qt 6). Scene units are true millimeters (1 scene
unit = 1 mm) end to end: what you draw is what gets cut.

**Status: v2.3.2 — stable.** All drafting features are complete and tested,
and the full hardware round-trip is proven: physical frames have been cut on
GuildModel from GuildDraw-exported DXF. The 2.3.2 update makes a catalog of
your designs: *File ▸ Catalog…* keeps a folder of catalog pages, draws a
cover and a back with the Guild seal or takes your own, and exports the whole
as one PDF; the catalog page itself is filled or hatched now and no longer a
page of bare outlines; and the two temples' stock blanks are linked, so a
size set on one is the other's. The same release is about the mouse wheel and
about looking the same everywhere: the wheel scrolls the Properties panel and
Preferences and changes no value it passes over, not even a field left with
focus; click a number field or a slider and a blue outline shows the wheel is
its own, and Preferences can put a delay between the two. GuildDraw draws the
same controls in the same colors on Windows, macOS and Linux, as GuildModel
2.3.2 does, in a typeface that ships with the program; and it can tell you
when your copy is old, without ever connecting to the internet (see *New in
2.3.2*). The 2.3
round shows the frame after
the press: **View Formed** draws the front head-on as forming will leave it
and the temple with its tip bend, a **Forming** group sets the base curve,
the face form and the bridge projection (and travels to GuildModel), the
formed measurements read flat against formed with ISO's tolerance flagged,
**Flatten Lens Shape** gives the flat lens that forms to a traced one, and the
OMA trace describes the formed lens (see *New in 2.3*). It also carries the
bug hunt of 2.0.0: the Text dialog's font box types again, a file dropped on
the drawing opens, an offset of a cornered spline comes out clean, and
fronts GuildModel cannot build as drawn no longer read green (see *Fixes
since 2.0.0*). Use it with GuildModel 2.3. The 2.0 round is the drawing
side of the leap with GuildModel 2.0: an INLAY layer for seats, combination
frames with two rims on a metal bridge, the HINGE layer become COMPONENT
with a component library in folders, View Obverse, Inlay Fill, and
reference images that stay on your computer unless you store them in the
design (see *New in 2.0*); GuildModel 1.8.1 skips COMPONENT pockets.
The 1.3.1 update adds **File ▸ Import
▸ SVG…**, so a logo or a colleague's drawing from any editor comes in as exact
curves at the size you choose, and closes a hidden seam that closed shapes
from other programs could carry (see *New in 1.3.1*). The 1.3 round serves
the hand-made workflow and finishes engraving text as a first-class object:
*Print Front + Temples* lays the three pieces out at 1:1 on your own paper as
cutting templates, engraving text now copies, pastes, transforms and travels
with Mirror Copy (readable, not mirror-written), and Delete works from the
Layers panel (see *New in 1.3*). The 1.2 round is about
seeing the frame before it is cut: lens tints with a BPI color reference, the
frame profile filled with a real material swatch, and both of those printable
on the catalog sheet (see *New in 1.2*). The 1.1 round taught the outline layer
to carry decorative openings — an aviator's bridge keyhole, a cut-out temple —
so the readiness check and the frame-fill preview both understand multi-contour
frames, including a half-frame closed by the mirror (see *New in 1.1*). The 1.0
round rebuilt the offset engine on a curve-fitting core, added the Rebuild tool
for imported DXF outlines, made node drags stable under mid-drag zoom, and
finished the interchange story: print-quality PNG export, a catalog PDF sheet,
bevel-aware OMA import *and* export, and face photos embedded in shared project
files (see *New in 1.0*).

## Highlights

- **Four workspaces** — Frame Front, Temple R, Temple L, Component — in one
  `.gdraw` project file, each with its own layers, guides, and undo history.
- **Drawing tools**: line, spline (centripetal Catmull-Rom), circle, arc, with
  node/handle editing, trim, split, offset, join/explode, and a Transform
  dialog (scale/rotate about selection center or origin).
- **Mirror system**: live Ghost preview across the bridge axis, one-click bake
  (Mirror), Mirror Close, and Temple Copy between temple workspaces.
- **Snapping**: nodes, handles, midpoints, quadrants, on-curve nearest point,
  mirror axis, and origin.
- **Face-photo calibration**: load a reference photo, calibrate px-per-mm with
  two clicks, and design directly over the customer's face. A photo stays on
  your computer unless you store it in the design.
- **Inlays and components**: seats for plaques, laminates and stones on the
  INLAY layer, and hinge and bridge pockets on COMPONENT from a library you
  arrange in folders.
- **OMA/DCS lens-trace interchange**: import a frame tracer's `.oma` file as
  editable LENS geometry ("derive a frame from a traced lens"), export traces
  back to labs/edgers. Round-trips within 0.05 mm.
- **ENGRAVING text**: re-editable text objects on temples, converted to
  outline splines only at DXF export time.
- **Visualization**: frame fill overlay (outline minus lenses, over the photo),
  lens tint overlay with a two-color vertical gradient and a BPI tint color
  reference, print/PDF at exact 1:1 scale with a 100 mm verification ruler
  for paper test-fits.
- **A catalog**: each design's catalog page, filled or hatched, in a folder
  you manage from *File ▸ Catalog…*, with a cover and a back, exported as one
  PDF.
- **Cutting templates**: *Print Front + Temples* lays the frame front and both
  temples out at true size on US Letter, Legal, Tabloid, A3, A4, A5 or Half
  Letter, as vectors with a tick-marked ruler on every page — print, glue to
  the blank, saw to the line.
- **Clean DXF out**: R2000 SPLINE entities (exact Bézier → B-spline, never
  flattened), strict layer vocabulary, per-workspace validation, and batch
  export of all four workspaces in one go.

## New in 2.3.2

GuildDraw 2.3.2 ships beside GuildModel 2.3.2. It follows 2.3.0 directly:
2.3.1 was prepared and not published, and everything it held is here.

**A catalog of your designs**

- **File ▸ Catalog…** keeps a catalog as a folder of PDFs. Point it at a
  folder; every PDF there is a page. The pages are listed in the order they
  will be bound, by name at first; untick one to leave it out, drag one to
  move it. *Add Current Design* writes the open design's catalog page into
  the folder in one step, and so does *File ▸ Add This Design to the
  Catalog*; *Export ▸ PDF for Catalog…* starts in the folder. The order,
  the pages left out and the export's name are kept in your preferences,
  each folder's its own, so the folder holds nothing but PDFs. A page left
  out stays out while its file is away or cannot be read. A PDF locked with
  a password, or protected by encryption GuildDraw cannot open, is named as
  such. A second cover under another case, `Cover.PDF` beside `cover.pdf`,
  is named; `cover.pdf` is the one bound, on every system.
- **A cover and a back.** Leave your own `cover.pdf` and `back.pdf` in the
  folder, or have GuildDraw draw them: the Guild seal over a title and a
  subtitle on the cover, the seal and one line on the back, on the catalog
  page's own paper. They come in the interface's two schemes: a gray ground
  with yellow lettering, or the reverse.
- **Export Catalog…** writes one PDF: the cover, the pages in order, the
  back. A page on other paper, a letter-size cover for one, is fitted onto
  the catalog's paper, centered and whole; its gradients and material
  swatches are scaled with it, and a web address on it still answers a
  click. A PDF that cannot be read is named and left out; the rest are
  written. A catalog saved into its own folder is recognized and never
  becomes a page of the next one. The export refuses a name that is one of
  the catalog's own pages, ticked or not, or its cover or back, and in the
  catalog folder the names `cover.pdf` and `back.pdf`; a page or a cover is
  written beside its place and moved there whole. A long summary names five
  files of each kind and lists the rest under *Show Details…*.
- **The catalog page is filled, or hatched.** *Preferences ▸ Print & PDF ▸
  Frame* sets how the front and temples are drawn. *Filled*, the default,
  prints each workspace's own Frame Fill where it is on, color or material
  swatch, and a fill color of the catalog's where it is off, so every page is
  filled. *Hatched* draws fine diagonal lines in the frame's shape. *Line
  only* is the page as it was: outlines alone, for the cutting room. The
  page used to be outlines unless a box was ticked; a preferences file from
  before takes *Filled*, whichever way that box stood. The fill follows the
  page's own layers, as the line work does. Under *Filled* the line work
  inside the frame (components, sculpts, inlays, drill holes, engraving) is
  drawn in the paper's color over a dark fill and in ink over a light one.
- **The caption is the same on every computer.** It is drawn in Noto Sans,
  which ships with the program; the default was Courier New, which a Linux
  computer does not have. A font you chose is kept, and a character it lacks
  is taken from the shipped faces. A preferences file from before whose
  caption font is Courier New takes Noto Sans: Courier New was the default,
  and it is taken as the default, not as a choice.
- **Catalog PDFs for a Folder** draws its pages in the same frame style and
  no longer has to write a Frame Fill into every design to get filled pages;
  setting one is a box to tick. Its PDFs go to the catalog folder once one
  is chosen. A design named `cover` or `back` has no page written, since
  its PDF would be taken for the catalog's cover or back.
- ***Print the scale* prints again.** The note at the lower left of the
  catalog page was missing from every PDF: its box was sized in the
  printer's dots, 0.4 mm high at a PDF's resolution. It is sized in
  millimeters now.
- The catalog's pages are combined by **pypdf**, a pure-Python library with
  no dependencies of its own. Nothing in it connects to a network, and
  GuildDraw runs it with its one call to an outside program (a JBIG2
  decoder, where a computer has one) switched off; tests hold both, and the
  [IT notes](docs/IT-NOTES.md) list it.

**Quicker, and it says when it is working**

- **Preferences ▸ OK** applied the whole look again at every OK, changed or
  not, and Qt restyled every control: most of a second with the window
  still. The look is applied only when it differs; an OK that changes
  nothing about it takes about a tenth of a second.
- **A design opens with each fill built once.** Opening a design over one
  with its Frame Fill on computed the fill 25 times, against a scene half
  loaded; now once for each tab. *Catalog PDFs for a Folder* does a third of
  the fill work it did.
- **The Layers panel** wrapped the same tooltips again at every change, undo
  and tab switch; they are wrapped once, and the panel is rebuilt in a
  quarter of the time.
- **The Offset and Rebuild fit a dense curve several times faster.** The
  fitting engine worked one point at a time; its inner loops now work on
  whole arrays. An Offset of a 400-node trace takes 0.12 s instead of
  0.76 s, and one of 1,600 nodes 0.45 s instead of 3.1 s. On 1,466 fits from
  the test designs and lens traces, every curve came out with the same
  nodes in the same places.
- **View Formed bends only the curve that moves.** A drag on an engraved
  temple of 380 curves bent every curve again at each step: 66 ms a step,
  22 ms now. A drag that changes the bend itself, the temple's tip, still
  bends them all.
- **Undo keeps each step in a fifth of the memory.** A step was a copy of the
  whole tab; with an engraving study on a temple, 42 ms and 1.6 MB a step,
  157 MB at the limit of 100. Now 5 ms and 0.33 MB, 33 MB at the limit.
- **An outline in many loose pieces is checked at once, a stray piece
  included:** the readiness check took 1.3 s after every edit at 2,000
  pieces and 21 s at 8,000; now 0.05 s and 0.2 s, with the same findings.
- **A wait cursor** shows while a real change of look is applied, while
  *Export Catalog…* binds its pages, and while the Offset of a dense curve
  is worked out.

**The temples' blanks, linked**

- On a temple tab the **Stock Blank** section carries a chain switch, *Both
  temples: Linked*. While it is on, a width or height set on Temple R is
  Temple L's too, and the reverse. Unlinked, each temple keeps its own;
  linking again gives the other temple the size of the tab you are on, and
  the status bar says so. Linked from an empty temple's tab, the empty one
  takes the drawn one's size.
- A new design starts linked, and the link is saved with the design. A design
  whose two temple blanks differ opens unlinked, so opening a file changes
  nothing in it; a temple opened from an SVG beside an empty one starts
  linked only if the two blanks agree. GuildModel's temples have had a link
  of the same kind since 2.3.

**Import**

- **A dense polyline in a DXF is offered as a spline.** The import asks once
  for the file whether to fit a straight polyline of 200 vertices or more;
  a fitted curve keeps every vertex within 0.01 mm, and a 2,000-vertex lens
  that dragged at 37 frames a second drags at about 175.
- **A logo whose filled shapes overlap is named at import.** GuildModel
  carves a temple's ENGRAVING even-odd, so it cuts nothing where two filled
  shapes overlap or one lies inside another drawn the same way round; an
  SVG paints both as ink. *File ▸ Import ▸ SVG…* says how much of the
  logo's ink that is. The curves come in as drawn.

**The mouse wheel, and one look on every platform**

Both programs follow one rule for the mouse wheel, and both look the same on
Windows, macOS and Linux.

- **The mouse wheel scrolls; it does not change a value it passes over.**
  Over the Properties panel and in Preferences, a number field, a slider or a
  drop-down list under the pointer leaves the wheel to the panel. Since 2.0 a
  field took the wheel only once it had focus, which left one case: a value
  typed and entered kept focus, and rolling the wheel to move on, with the
  pointer still on the field, ran the value away and pushed an undo step per
  notch.
- **To turn a value with the wheel,** click its number field or its slider:
  a number field takes a blue outline, a slider a blue line under it, and the
  wheel turns that one value for as long as the pointer stays on it. A held
  slider at the end of its travel keeps the wheel and does not hand it to the
  panel.
- **Typing, clicking anywhere else, moving the pointer off the field or
  scrolling the panel** gives the wheel back to the panel, and the cue goes.
- **A delay, for whoever wants one:** *Preferences ▸ General ▸ Mouse Wheel ▸
  Field select delay* puts a wait of up to three seconds between the click
  and the wheel, so that a click made by mistake, followed at once by a
  scroll, changes nothing. The blue line then grows along the foot of the
  field while it waits. It ships off (*No delay*): a clicked field has the
  wheel at once; a field that was not clicked never takes it.
- **A drop-down list is never changed by the wheel;** its open list scrolls.
- **Number fields have their margins back.** 2.3.0 was built with Qt 6.11.3,
  which lays out a stylesheet's number field wrongly: on Windows and macOS a
  number ran from the edge of its field into the arrow buttons. 2.3.2 is
  built with Qt 6.11.2 again, as every release before 2.3.0 was;
  `requirements.txt` pins it, and `tests/test_spin_arrows.py` fails on a Qt
  that lays the field out that way.
- **One style and one palette on every platform.** What the stylesheet does
  not draw, Qt drew with the platform's own style and colored from the
  platform's own palette: scroll bars, disabled icons, a menu's check marks,
  the selection in a text field, and with them the size a field asks for and
  the spacing of a dialog. GuildDraw runs on Qt's Fusion style on Windows,
  macOS and Linux now, with a palette built from its own theme (your own
  colors from Preferences ▸ Appearance included), so the Linux window is the
  picture of the other two. Selected text in a field is blue, the blue of the
  wheel's cue. The title bar, the Mac's menu bar, the file dialogs and the
  order of OK and Cancel stay each platform's own.
- **One typeface on every platform.** The interface was drawn in whatever
  each computer had: Segoe UI on Windows, Helvetica Neue on a Mac, Noto Sans
  on the Linux it was designed on. GuildDraw now carries Noto Sans, and
  DejaVu Sans for the symbols it lacks (▸ ⚠ □ ✓ →), so every label, number
  and symbol is the same shape and width everywhere. Its digits are all one
  width, so a number does not shift as the wheel turns it. *Preferences ▸
  Appearance ▸ Typeface ▸ This computer's own* gives the interface back to
  your system's faces if Noto Sans does not read well on your screen.
- **A newer version, told without connecting.** GuildDraw makes no network
  connection of any kind, and that has not changed: it does not ask a server
  what the newest version is. *Help ▸ Check for a Newer Version…* opens
  guild.vision/software in your own browser. A copy more than 45 days old
  says so in one line at the foot of the window, with *Open
  guild.vision/software*, *Later* and *Don't remind me*; it goes by the date
  of its own release, so it tells you the copy's age, not that a newer one
  exists. *Preferences ▸ General ▸ Prompts* turns the reminder off or on.

## New in 2.3

GuildDraw 2.3 ships beside GuildModel 2.3, which builds the draft view, the
assembled and dimensioned drawing of the frame after forming, from the same
values. A 2.3 design opens in 2.0 as it did; the forming and the bends are
two blocks 2.0 does not read and does not keep.

- **View Formed** (toolbar, View menu, `W`): the front head-on as it will
  look after the press, over the flat drawing shown faintly beneath; on a
  temple, the temple with its tip bend, engraving included. A view only:
  every tool works on the flat drawing, and the file and the exports keep
  it, but for the OMA trace.
- **Forming** (Guides tab, Frame Front): **Show forming preview**, the same
  switch as View Formed; a preset, or the base curve in diopters and the face
  form in degrees per side; the bridge projection. Saved with the design, and
  read by GuildModel 2.3 as the default for its own forming. The old
  *Construction (Forming)* group is **Nose Fit** now: those were always the
  customer's nose measurements.
- **Forming in Preferences** (General tab): the tooling index, 1.53 by
  default; the sheet thickness; and the neutral surface, the layer of the
  sheet that keeps its length. Every design uses them.
- **Formed Measurements** (Properties tab): A head-on, in the lens plane
  (ISO 8624's number) and flat; B; DBL, boxed centers and frame width
  head-on; the circumference in the lens plane and in 3D; the edge sag; the
  per-eye tilt; the frame curve; the endpiece set. Flagged in red when a
  lens loses more than ISO's ±0.5 mm on A, reaches into the bridge band, or
  the sheet is thicker than the bend can carry.
- **Flatten Lens Shape**: the drawn lenses become the flat shapes that form
  back to them (within 0.015 mm all along the lens), so a traced lens, a lab
  shape or a design value is the finished size after the press. A box says
  what it will do first; Ctrl+Z takes it back.
- **Forming on a temple** (Guides tab, Temple R / L): **Show temple tip bend**,
  the same switch as View Formed; length to bend, downward angle and bend
  radius; the drop, the overall length and the reach as readouts;
  *out of range* when the bend does not fit. Each temple bends toward its
  own drop, and Temple Copy takes the bend with the temple.
- **The OMA trace of a formed front** carries the lens in its own plane,
  DBL head-on, and FCRV, ZTILT and CIRC, as a 3D tracer would.
- The forming math is GuildModel's own map, ported and held to it by a test,
  so the two apps show the same formed front.
- **A bug hunt and an interface review** of the whole app: a design whose
  archive lacked a tab it named no longer opens as if whole; Group takes
  whole groups; a click picks the nearest curve, not the later-drawn one
  beside it; a double-click keeps its last node; Offset refuses a distance
  past ten meters; Space cannot become a hotkey; tooltips throughout the dock.

## Fixes since 2.0.0

A bug hunt of 2.0.0: five reviews of the whole app, about fifty fixes, each
held by a test (`tests/test_v201_bug_hunt.py`). Files are unchanged, except
that an SVG exported from a temple or the Component tab now names its tab.

- **Typing.** The Text dialog's font box filters as you type (the first
  letter jumped to a font and nothing after it landed). Boxing A, B and DBL
  typed before *Snap to lens shape* survive un-snapping and a save. A click
  through the Scale field keeps a 2-point calibration. Ctrl+G, Ctrl+Shift+G
  and Ctrl+Y no longer act on the drawing while a text field has focus.
- **The drawing.** Dropping a file on the drawing opens it. A second click
  beside a selected curve keeps it selected at any zoom; a locked curve on
  top no longer takes the click meant for its neighbor. An open end beside
  the origin snaps to the end, not the origin. A tool switched mid-drag
  leaves no editable nodes behind.
- **The tools.** A double-click trims once and places no arc center. Fillet
  takes open lines only. Rebuild and Explode refuse a placed component, as
  Trim, Split and Fillet do, and a refusal is no longer followed by a success
  message; Mirror Close keeps the group. The Line tool places no zero-length
  segment, and a closed triangle keeps its three nodes. An offset of a spline
  with sharp corners no longer crosses itself at each inside corner (every
  shipped hinge pocket inward, most outlines): the pieces are trimmed where
  they cross. A large outline offsets about ten times faster. A distance
  too large for the curve, which could leave the window not responding for
  minutes (−10 mm on an open outline), now reads *out of range*: nothing of
  the shape would be left, or the offset folds over itself too often to
  untangle. The preview waits for a pause in the typing.
- **Large drawings and imports.** A pass for the Offset tool's kind of fault
  found more: the readiness check after an Explode or a large import froze
  every later edit (now a fraction of a second, findings unchanged); imports
  selected their curves one at a time; Rebuild fitted on every digit with no
  cap; dense curves were slow to drag and snap to; a dense design with
  bookmarks saved a tab it could not open again. DXF units no longer shift a
  lens, MINSERT arrays import, densely sampled SVG outlines import, noisy OMA
  traces import smooth, and a locked lens refuses a size of 0. Details in
  BUILDPLAN, *The offset's cousins*.
- **OMA traces, tried on a practice's 412 tracer files.** A lens imports in
  about 35 nodes, not 72 to 256, within 0.02 mm of every traced point; the
  import's bevel question names what the file declares (frame, pattern or
  demo lens trace; frame type) and leaves the choice to you.
- **Files.** Each reference photo keeps its own calibration on reopen. Save
  As keeps every stored photo. A temple's exported SVG opens back into its
  tab. Photos beside a design at a drive's root are found. Catalog PDFs for a
  Folder starts with saving into the files off. An Inkscape file with a
  "curves" layer imports. The apical radius is saved as the file had it.
  Mirror Close returns to the toolbar for upgraders from 1.3. A Frame Fill or
  Inlay Fill image this computer lacks shows the color and is saved as an
  image still; reference photos keep their stacking order through such a
  save.
- **Printing.** Print at 1:1 and Export PDF (Current View, 1:1) follow View
  Obverse, as PNG export does, and the status bar names the face.
- **The readiness dot.** A rim drawn without its lens, on either side, and
  two lenses on one eye, no longer read green; GuildModel builds neither as
  drawn. A rim
  drawn open with touching ends gets the Ghost check; the dot never asks to
  bake a twin the canvas does not show.
- **Geometry.** Polygon lenses measure to their corners (A and B read up to
  0.2 mm short). Split at a node leaves no hidden node; a polyline offset
  moves the corner beside a repeated node.

## New in 2.0

GuildDraw 2.0 ships beside GuildModel 2.0, and the two belong together:
GuildModel 1.8.1 skips COMPONENT curves without a word, and GuildDraw 1.3.x
cannot load a tab holding a COMPONENT or INLAY curve. Designs from 1.3 open in
2.0 as they did.

**What reads differently**
- **The Ghost is never exported.** GuildModel reads the curves drawn, never
  the mirror ghost, so the DXF carries exactly the curves drawn, as the
  `.gdraw` always has. Bake a half-drawn front's twins with Mirror; the
  readiness dot names each curve without a drawn twin.
- **A new reference image is not stored in the design** until you click its
  paperclip. Designs from before 2.0 stored every image, and open so.
- **y counts upward** in the pointer readout and Point Move, as in the DXF;
  the Line tool's angle is counter-clockwise and takes a minus sign; the
  construction guide's crest height is positive above the datum line.

**Inlays**
- **The INLAY layer** (front and temples): a closed curve is a seat for a
  plaque, a laminate or a plate, and a curve inside it a step. GuildModel 2.0
  keeps each seat's depth, face and floor. A seat must meet the part; one
  that runs off an edge is a step open there. A seat crossing a lens, a drill
  hole or a component pocket is refused, as are two that overlap without
  nesting.
- **Inlay Fill** (Guides panel): a color or an image in each seat, cropped to
  cover each body; *Tumble bodies* turns each copy so one photo reads as
  several stones. Saved with the design, printed on the catalog page when
  asked, never machined.

**Combination frames**
- **Separated rims**: two real outlines, each holding its lens, built by
  GuildModel 2.0 as one front with a body per rim. A rim drawn in pieces that
  meet end to end is one error, with the fix (Join). The bridge's mount is one
  shape across the gap: COMPONENT when it mounts from behind, INLAY when it
  mounts from the front.

**Components**
- **HINGE becomes COMPONENT** for everything that mounts on the posterior;
  HINGE is read forever. The Component tab replaces the Hinge Pocket tab.
- **A library in folders.** Create, rename, reorder (drag) and delete
  folders; Hinges and Bridges start you off. A component placed from a folder
  carries the folder's name.

**Views and images**
- **View Obverse** (`V`): the whole tab mirrored left to right, a front's
  posterior or a temple's anterior. A view only; the corner label names the
  face, and PNG export follows the view.
- **Reference images as rows**: an eye (hidden images are out of PNG export
  and printing), a padlock (place, turn and scale) and a paperclip (stored in
  the design). Not stored, the design keeps the image's place and a random
  id, and `~/.guilddraw/image_links.json` on your computer says which file
  that is; elsewhere the image is listed as *not on this computer* until
  **Locate…** finds it. Each image keeps its own calibration.
  *Preferences ▸ General ▸ Clear Image Cache…* deletes the copies unpacked
  from designs that store their images.

**The handoff**
- **The origin, shown and checked**: the core line on both temple blanks, and
  warnings for a temple off it and an outline past the blank.
- **The blank travels**: each tab's stock guide and the front's pad block are
  saved in the `.gdraw`, so GuildModel 2.0 seeds a new project's blank from
  the drawing. The temple blank is its own preference, 170 × 30 mm by
  default. The construction guide and the free boxing values are saved too.
- **Layer tooltips** say what GuildModel makes of each layer, ENGRAVING
  spelled out (filled shape, island, stroke, text centerlines).
- **The readiness dot checks GuildModel's intake**: two lenses or one, each
  held whole by its outline; no curve that crosses itself, encloses nothing,
  or lies on another of its layer.
- **File ▸ Export ▸ Catalog PDFs for a Folder…**: every design in a folder to
  a catalog page in one run, setting the Frame Fill and, when asked, the Inlay
  Fill, with a backup of each design it saves.

**The interface**
- The Properties panel folds section by section, as GuildModel's.
- Help ▸ About GuildDraw; Edit ▸ Delete, Move Gizmo and Modify (every
  operation); a View toggle for every switch, each with its key.
- Pan with the right mouse button or Space; Fit frames the drawing and its
  blank; an empty tab says what to draw first; the zoom reads in px/mm; a
  comma works as a decimal point; sliders show their values.
- Preferences ▸ General ▸ Prompts turns a silenced question back on;
  Preferences ask before changing a drawn design's guide sizes.
- Icons on a selected row keep their ink; spin and combo arrows, list rows
  and disabled icons are drawn by the theme.

**Fixes in 2.0**
- Saves go through links, keep the file's permissions, leave a read-only file
  alone, and ask when the file changed on disk; an unchanged design saves to
  the same bytes. A part of a file that does not read is left out and named,
  and Save asks for a new name. A partly read recovery file is kept whole.
- The photo calibration, the Ghost and the guide sizes no longer carry from
  one design into the next.
- Join leaves closed curves and circles alone and wants one layer; Trim,
  Split, Fillet and Rebuild leave a group alone, and a group survives Join,
  Close and Offset; node and handle drags wait for 4 px; Mirror (bake) skips
  a twin that would lie on a drawn curve.
- DXF import: exact splines to degree 3, the rest fitted within 0.01 mm, a
  NURBS circle as a circle, plausible units, off and frozen layers left out.
  SVG import: nested viewBoxes, CSS-hidden classes, Illustrator's 72 per
  inch. OMA: traces within 0.02 mm, and an import into a front with lenses
  asks first.
- Exports start beside the design with its name and refuse an empty tab;
  Export Every Tab asks before replacing; PNGs record their resolution.
- Speed: a 1500-node outline's frame fill went from 1.9 s to 7 ms, a half
  outline with the Ghost from 5.3 s to 24 ms.

## New in 1.3.1

- **Import SVG** — File ▸ Import ▸ *SVG…* reads any SVG into the active
  workspace. Paths come in as the cubic splines the file holds, one spline per
  subpath, with straight segments left straight; `rect`, `circle`, `ellipse`,
  `line`, `polyline` and `polygon` are read too, and a circle that is still a
  circle after its transforms stays a GuildDraw circle. Groups labeled with a
  GuildDraw layer name that the workspace uses keep the layer; everything
  else lands on the active layer, selected. The import asks for a width and
  the height follows; a file that declares a physical size imports at that
  size and where the file places it, so a drawing exported at true scale
  comes back where it was, while a file with no physical size (most logos) is
  read at 96 px/in and centered on the view, ready to be sized. Text, clones
  and images are counted in the status bar rather than dropped silently.
- **A closed shape from another program no longer carries a hidden seam.** A
  closed polyline that repeats its first vertex, which is how most DXF
  converters write one, imported with a zero-length segment, and Rebuild then
  fitted the hairline as a node sitting on its neighbor: a spline that crossed
  itself at the seam, which GuildModel's engraving could not fill. DXF import
  folds the repeated vertex; Rebuild and SVG import merge a hairline into its
  neighbor.

## New in 1.3

- **Print Front + Temples** — File ▸ *Print Front + Temples (1:1 Templates)…*
  and File ▸ Export ▸ *PDF Front + Temples…* lay the frame front and both
  temples out at exactly 1 mm = 1 mm, stacked and named on the paper you
  choose, as crisp vectors in each layer's print ink. A piece that will not fit
  under the previous one starts a new page, and every page carries a
  tick-marked 100 mm ruler (50 mm on small sheets) and a page counter, so a
  scaled print is caught before anything is cut. Each workspace prints what it
  shows — its visible layers, the mirror ghost (a half-drawn front prints
  whole) and its engraving text. Paper size (US Letter, Legal, Tabloid, A3, A4,
  A5, Half Letter), orientation (automatic picks the fewest pages), line weight
  and the piece labels live in *Preferences ▸ Print & PDF*. Requested by a maker who
  glues the drawing to the blank and cuts the frame by hand.
- **Engraving text is a first-class object.** Copy, Paste and Duplicate carry
  text objects (with the +5 mm offset and across workspaces, landing on REF
  where ENGRAVING does not exist); Transform scales a text's size and turns its
  rotation along with the anchor; a drag or a gizmo move on a mixed selection
  takes the text along; "select all on layer" and Alt+click cycling see text
  too. Previously a text object could only be moved on its own and re-typed.
- **Mirror Copy carries the engraving, readable.** Copying Temple R to L (or
  back) now brings the text with it, on the reflected footprint but *not*
  mirror-written: the rotation is transformed so the side of the lettering
  that faces the brow edge follows the temple, which is what puts an upright,
  outward-facing engraving on both arms. Change the words on the copy and the
  placement and style stay identical.
- **Delete works from the Layers panel.** Select one or several object rows in
  the tree (Ctrl/Shift-click) and press Delete or Backspace. Focus used to sit
  in the tree after a click, where the canvas's Delete never saw the key.
- **1:1 print and PDF draw the engraving.** The current-view print rendered
  the curves but skipped text objects; a temple with only text reported
  "nothing to print".
- **Tooltips wrap, and the ? switches them off.** Carried over from
  GuildModel so the two apps read alike: a tooltip is laid out in balanced
  lines of about fifty-six characters instead of one ribbon across the
  screen, and the **?** at the foot of the toolbar turns tooltips off
  everywhere and back on. The choice is remembered, and the button's own tip
  always shows. Each tool's tooltip now names its current hotkey, so a
  rebound tool no longer advertises its old key.
- **Preferences, tidied.** Every tab scrolls; the window opens at the size of
  its content within the screen and remembers the size you leave it at; the
  guidance under each group is one short line in a readable muted style,
  with the detail in tooltips. General groups the startup toggles in two
  columns and the Frame Front guide sizes as width × height rows; Toolbar
  groups its buttons as the toolbar does (and gains the missing Text
  button); Hotkeys lists every fixed shortcut; the PDF tab is now *Print &
  PDF*, with one group per export saying which menu item it drives.

### Interface review in 1.3

Three read-only reviews of the interface (the window chrome, the Properties
panel, the canvas tools), with a regression test for each confirmed item in
`tests/test_ui_review.py` and `tests/test_ui_review_canvas.py`.

**Changes in behavior**

- **Transform turns counter-clockwise for a positive angle**, as the Text
  dialog always has; it used to turn clockwise. Selected dimensions now move
  with the drawing instead of staying where they were.
- **Library ▸ Holes reads Y upward and X toward the nose**, on either lens,
  as the OMA datum it refers to does; a typed +3 mm used to land 3 mm below
  the lens center. A pattern now lands the same way on a frame drawn on
  either side of the mirror; one saved on the right-hand lens used to land
  nasal-for-temporal on a frame drawn on the left. Patterns saved before 1.3
  are placed as they were drawn.
- **OK in Preferences applies only what you changed.** It re-applied every
  startup value, so switching dark mode turned Snap back on and reset the
  stock and boxing sizes on the Frame Front. The Ghost setting now applies to
  the next document only; it no longer flips the open design's mirror.
- **Standard shortcuts**: Ctrl+N, Ctrl+O, Ctrl+Q, Ctrl++ / Ctrl+-, and
  Ctrl+0 for Fit. A hotkey can no longer take one of these, or a key the
  tools read while you type a value (digits, the decimal point, Enter, Tab).
- **The window remembers its size and place**; the first launch fits it to
  the screen instead of opening at 1440 × 860 on a smaller laptop panel.

**Data safety**

- **Double-clicking a file after a crash** asks about the recovered work
  first. The file used to open before the recovery offer, and opening it
  deleted the recovery file. The offer's answers are Restore, Later (keep it
  for the next launch) and Discard; No used to delete the work.
- **Each running copy keeps its own recovery file.** A second copy used to
  offer the first copy's live work, and answering No deleted it.
- **Saving a .svg while a temple or the hinge has work asks first**: save a
  .gdraw project instead, save the front alone (the design stays marked
  unsaved), or cancel. Ctrl+S on a .svg used to drop that work silently.
- **A failed Save As keeps the old file name**; every later Ctrl+S used to
  target the file that failed.
- **PDF and print exports report a failure** (an unwritable folder, a PDF
  open in another program) instead of announcing a file that was never
  written.

**Fixes**

- The trim, split, fillet, offset and rebuild tools act on the curve nearest
  the click; they took the topmost curve within a few pixels, so drawing
  order decided which curve was cut. Split's crossing-curve cut leaves locked
  layers and parallel neighbors alone.
- Undo during Fillet, Rebuild, Offset or Point Move ends the tool first;
  finishing the operation afterwards duplicated curves or reported a move
  that never happened. Ctrl+Z with the Line tool idle undoes the document.
- A right-click no longer acts like a left-click in the tools. Double-click
  no longer adds a node to a curve on a locked layer or a locked lens. Text
  can no longer be dragged by Qt on its own after a tool switch (it moved
  with no undo step). Calibration ends when you pick another tool.
- The pointer coordinates have their own place in the status bar; they used
  to replace each tool's instructions on the first mouse move. Refusals and
  "canceled" messages stay on show, and the autosave note hands the bar back.
- The mouse wheel scrolls the Properties panel and Preferences; it changed a
  field under the pointer, which with a locked lens resized it one undo step
  per notch. DBL, like A and B, applies when you finish typing.
- The Measurements update after every change, so their Refresh button is
  gone; moving a lens to another layer now updates them (and the fills),
  which it did not. Clicking away from the image scale field no longer
  applies its 1.0 placeholder (a large photo became meters wide). Frame
  height reads an outline joined across the mirror axis. The readiness dot follows node
  drags. Snapping the boxing guide no longer marks the design unsaved.
- Explode, Split and Snap Node follow the selection of the tab you switch
  to; New and Open end a half-drawn line and keep the panel's settings;
  hiding the Ghost button keeps its View menu entry.
- The pinned ⋯ pop-out no longer collapses to an empty box, and its ⋯
  button and the dock's tab arrows draw their glyphs. The dock is wide enough
  for its five tabs. Disabled controls look disabled, and checkboxes are
  drawn in the app's own colors, so an unchecked box is clear in dark mode
  (GuildModel 1.8 carries the same rules).
- The fill sliders repaint the fill instead of recomputing it (about 35 ms a
  tick on a real frame), and switching tabs no longer re-reads a material
  swatch from disk. Snapping near dense imported traces is fast again.
- Edit Text with no changes keeps every value exactly and adds no undo step.
- Dragging a reference photo marks the design unsaved (its place is saved
  with it). Temple Endpiece width reads a one-piece outline. The 1:1 print
  and the templates mirror only the layers the canvas ghosts (a REF line
  printed twice). Dragging a red node keeps it red, so Delete still removes
  the node. The overflow pop-out stays below the menus, and the window can be
  made as short as a small laptop panel needs. Restoring a bookmark mid-tool
  no longer duplicates curves, and the wheel scrolls every list and panel.
- Undoing Mirror (bake) switches Ghost back on, and Redo switches it off
  again; Undo used to restore the single lens and leave half a frame showing.
- American spelling throughout: the interface, the documentation and the
  code (color, center, canceled).

### Bug-hunt fixes in 1.3

A source-wide review before this release, with a regression test for each
of the confirmed items. The ones a maker could have met:

- **Trim and Split cut where you click.** The cut parameter was the nearest
  of 32 samples per segment and never refined, so a trim on a 100 mm line
  could end up to 0.7 mm short of the cutting edge, and the pieces of an
  intersection split did not always meet at one point. The parameter is now
  solved to well below machining tolerance. Splitting a closed curve opens
  it at the click as one curve instead of two pieces with a hidden second cut
  at the seam, and a split-off piece no longer carries a stray handle at its
  ends.
- **DXF import no longer aborts on a periodic spline** (how Rhino and
  AutoCAD write a closed spline); it is sampled instead. Entities written in
  a mirrored coordinate system (AutoCAD's MIRROR command) land where the CAD
  file shows them rather than x-mirrored, block references (INSERT) are
  expanded with their transform, and 3D polylines are reported as skipped
  instead of vanishing.
- **Deleting one of two identical curves** (a double paste, a duplicate DXF
  entity) removed the *other* one from the document while the scene kept it:
  the survivor on screen was no longer saved or exported. Removal is by
  identity now.
- **DRILL holes ghost on canvas** the way they mirror in the DXF; the three
  places that listed the mirrored layers were unified.
- **Select-all and box-select are instant** on large drawings. Every
  selection change (and every wheel tick) re-ran the export validator, so
  selecting a few hundred curves took seconds.
- **Escape from Line, Spline, Circle, Arc or Dimension** returns the canvas to
  Select mode; it used to leave the view routed to the dead tool with nothing
  selectable until the Select button was clicked. Escape before a circle's
  center is placed now cancels, a double-click that ends a line keeps the
  point under it, and a double-click while dimensioning no longer inserts a
  node in the curve underneath.
- **Opening a plain .svg** clears the temple and hinge workspaces (the previous
  project's were riding along into the next save), a `.svg` document always
  saves the Frame Front whatever tab is showing, Save As adds the `.gdraw`
  suffix when the dialog hands back a bare name, and every export adds its
  own suffix.
- **Crash recovery** no longer restores the original file's path when part of
  the recovery file failed to load (Ctrl+S could overwrite the original with
  an empty tab), an unreadable recovery file is kept under another name
  instead of being offered and failing on every launch, and opening a file
  clears the previous document's recovery slot.
- **Opening a file resets session state**: the boxing snap, the lens and
  outline locks and a custom bevel from the previous document no longer leak
  into the next one.
- **Clicking a node or handle** no longer adds an undo step and marks the
  document unsaved; the snapshot is taken on the first real movement.
- **Hiding the OUTLINE (or LENS) layer** pauses the Frame Fill (Lens Fill)
  instead of switching it off for good.
- **Mirror-axis snapping** no longer steals an endpoint that sits on the axis
  (the projection is a zero-distance hit), which left a gap the perimeter
  could not close. Snap distances are measured to the sub-pixel, and the
  on-curve/intersection snaps no longer miss the bulge of a wide lens.
- **Curves are as easy to click at 25 % zoom as at 400 %**: hit-testing uses
  a screen-pixel tolerance instead of a fixed 2 mm stroke.
- **A move with the gizmo** keeps the node dots on the moved curve;
  Preferences no longer rewrites the selected curve's line weight or resizes
  a locked lens to the startup A/B; the Undo/Redo menu follows the tab; a
  reference photo added after calibration takes that scale straight away.
- **Temple Copy** refuses an empty source instead of offering to wipe the
  other temple, keeps grouped hinges grouped, and puts dimensions on the
  correct side. Mirror bake keeps groups too. Explode leaves circles and arcs
  whole (it deleted an arc and left a radius-less ghost of a circle).
- **Layers panel**: rows on a locked layer can no longer be dragged to another
  layer, text rows can be, a layer you expanded or collapsed stays that way
  across rebuilds, and clicking a row while a drawing tool is active switches
  to Select instead of silently selecting nothing.
- **A hotkey bound to a fixed shortcut** (Ctrl+Z, Ctrl+S…) is flagged in
  Preferences; Qt treated the pair as ambiguous and fired neither, so Undo
  simply died.
- **Rebuild on a dense imported polyline** fits the vertices themselves
  instead of 24 samples per segment (a 500-vertex outline took over a second
  per keystroke); the confirmed fit is reused instead of recomputed.
- **Offsetting an arc inward by more than its radius** is refused instead of
  producing an invisible zero-radius curve; a retracted spline handle no
  longer sends the offset endpoint along the wrong normal.
- **The catalog sheet and the Measurements panel** use the drawn extent, not
  the Bézier control polygon (a hand-tuned lens measured a third taller than
  it draws and centered several millimeters off).
- **A shared `.gdraw` that inflates to hundreds of megabytes** is refused
  from the archive directory, before anything is decompressed; an unwritable
  image cache falls back to a temp folder and never strips the photos from
  the next save.
- Also: OMA lab request files with an empty trace record open; the PNG crop
  includes engraving text; icons render sharp on HiDPI screens; a prefs file
  with a malformed theme block no longer stops the app starting; and a fresh
  install no longer mutates the shipped defaults in memory.

## New in 1.2

- **Lens Fill** — tint the lenses, not just the frame. Guides ▸ Lens Fill paints
  each LENS aperture with a vertical two-color gradient the way a dyed lens
  runs, so a design reads as finished eyewear over the face photo. The chain
  button links the two stops for a flat tint. Two sliders separate the two
  things people mean by "stronger": **Intensity** is how deeply the dye reads,
  **Opacity** is how much shows through from behind. Both defaults are yours to
  set in Preferences ▸ General. Display-only — never exported to DXF/SVG
  geometry, and saved with the design.
- **Frame Fill from a material swatch** — Guides ▸ Frame Fill gains a **Style**
  choice: the flat color it has always had, or an image. Point it at a
  supplier's acetate sample sheet and the frame shows the pattern it would
  really be cut from — the thing a flat color can't do for a laminate or a
  tortoise. The swatch is scaled to span your Stock Blank width and centered on
  the origin, so it lands on the drawing exactly as the sheet would sit under
  it; change the stock width and the material rescales with it. Saved `.gdraw`
  files embed the swatch the way they embed a face photo, so a shared project
  shows the material on the recipient's machine.
- **BPI tint reference** — the **BPI** button beside each color opens a
  searchable grid of approximate screen colors for BPI's published tint
  catalog; click one to drop its hex into that gradient stop. The table ships
  as plain name/hex data (`framedraft/resources/bpi_tints.json`, regenerated by
  `scripts/scrape_bpi_tints.py`) — no artwork is bundled. Approximate and
  unofficial: not a dye-lot match, and GuildDraw is not affiliated with BPI.
  Those swatches are published as a light tint over white, so expect to raise
  Intensity after picking one.
- **Frame and lens color on the catalog sheet** — File ▸ Export ▸ PDF for
  Catalog can now print the Frame Fill and Lens Fill overlays under the line
  work, per workspace, exactly as the canvas shows them: the material swatch
  or tint in the frame profile and the gradient in each aperture. Off by
  default in Preferences ▸ PDF — off is the cutting-room sheet, on is the
  showroom page.
- **Font boxes filter instead of guessing** — the Text tool's font picker and
  the caption font in Preferences ▸ PDF stay quiet until you type, then narrow
  to the families that match and drop them down, still completing the best
  match inline. Nothing is loaded from a large font library up front, and a
  weight or an italic is one glance away instead of a scroll past two dozen
  near-identical siblings.
- **PNG export writes the file** — a name typed without a `.png` suffix
  produced no file at all, and the export said it had succeeded.
- **A clear message on too old a Python** — the dependencies install fine on
  Python 3.11 and older, so the mismatch used to surface as an unreadable
  `TypeError` at startup. GuildDraw now says which interpreter it found and how
  to build a virtualenv on a newer one before it imports anything.
- **Join closes a curve onto itself** — select a single open curve whose two
  ends meet and press Join to fuse them into a closed loop. This is the shape
  an imported DXF lens trace comes back as after a Rebuild: one spline that
  reads as closed but is still an open path, which no amount of chaining could
  fix because there is no second curve to chain to.
- **Snapping the boxing guide no longer strands a box** — turning on "Snap to
  lens shape" force-shows the boxing guide (the bevel outline rides on it).
  Turning it back off now restores the guide to however you had it, instead of
  leaving a default-sized box parked over the drawing.
- **Opening a file refreshes the sidebar** — loading a design while already on
  its saved workspace tab left the guide and fill controls showing the previous
  document's values.

## New in 1.1

- **Aviator & cut-out frames** — the OUTLINE layer can now carry more than one
  closed contour: the largest is the frame profile and any closed curve drawn
  inside it is a decorative opening (an aviator's bridge keyhole, a cut-out
  temple), matching GuildModel's intake. The readiness dot stays green for these
  frames instead of flagging "more than one outline" (community-reported).
- **Frame Fill understands openings and Ghost mode** — the fill preview punches
  those openings through the frame body, and it finally works while you mirror:
  draw one half of a frame against the mirror line and the fill closes it with
  the live ghost. It recognizes endpoints snapped together (so an unjoined half
  still reads as closed), warns if the perimeter has a leak when you switch it
  on, and quietly turns itself off if you break the perimeter while it's showing
  — rather than painting something wrong.
- **Preferences shortcut** — `Ctrl+,` opens Preferences, matching GuildSend and
  GuildModel.

## New in 1.0

- **Trustworthy Offset** — the offset engine was rewritten to follow the true
  drawn curve (adaptive per-segment offsetting), then refit through a new
  least-squares curve-fitting core so results stay compact and hand-editable:
  a two-node lens outline offsets to ~8 clean nodes instead of collapsing or
  ballooning. Fixes the community-reported offset failures (#5, #6).
- **Rebuild tool** (`R`) — refit any spline or polyline to a target node
  count or a millimeter tolerance, with a live achieved-deviation readout.
  Turns a 400-point imported DXF outline into a clean editable spline in one
  step.
- **Rock-solid node drags** — node and handle drags no longer "fly away" when
  the wheel grazes mid-drag; zooming *while* dragging is now safe (and
  useful). Also fixed a crash when deleting a dimension.
- **Print-quality PNG export** (#7) — true print resolution (150–1200 dpi
  picker), cropped to the drawing, instead of a screen-resolution snapshot.
- **PDF for Catalog** — front + both temples on one landscape sheet with the
  design's name, true size when it fits; paper size, line weight, caption
  font, and a binding-margin offset in *Preferences ▸ PDF*. Print/PDF at 1:1
  now renders exactly what your viewport frames, in print inks.
- **Bevel-aware OMA, both directions** — import asks whether to shrink a
  trace from the finished (beveled) lens back to the drawn lens opening;
  export asks whether to grow it. Round-trips exactly at the same depth.
- **Face photos travel with the file** — `.gdraw` projects now embed the
  reference photo: share a fit-check file and the recipient sees it, and the
  file no longer records the photo's location on your machine.
- **Settings scoping fix** (#4) — saving Preferences while in a temple
  workspace no longer rewrites that workspace's stock/pad guides.
- **[IT notes](docs/IT-NOTES.md)** — a one-page answer for IT departments:
  no network, no persistence, exactly what the app writes to disk.

## Download

Prebuilt builds are on the [Releases](../../releases) page and our website —
no Python needed:

- **Windows** — `-setup.exe` installer (recommended; per-user, no admin,
  upgrades in place), or the portable `-win64.zip` / single-file `.exe`.
- **macOS** — `.dmg` (drag to Applications) or `.zip`, in **arm64**
  (Apple Silicon) and **x86_64** (Intel) flavors.

First launch: the builds are unsigned (see [IT notes](docs/IT-NOTES.md)) — on
Windows, SmartScreen wants *More info ▸ Run anyway* once; on macOS,
**right-click the app ▸ Open** once.

Or **build it yourself** on Windows, macOS, or Linux with the steps below.

## Install & run (from source)

Requires **Python 3.12+** (developed on 3.14) and Qt 6 support (Windows, Linux,
or macOS). Four runtime dependencies: PySide6, ezdxf, shapely, pypdf.

**Check your interpreter first** — the dependencies install happily on older
Pythons, and the app only fails later, at startup:

```bash
python3 --version
```

macOS in particular ships a `python3` older than GuildDraw needs. If yours is
below 3.12, install a current one (the [python.org](https://www.python.org/downloads/)
installer, or `brew install python@3.12`) and name it explicitly when you create
the virtualenv — `python3.12 -m venv .venv` — or skip the build entirely and use
the [`.dmg`](../../releases), which needs no Python at all.

**Windows** (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python main.py
```

**Linux / macOS** (bash):

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py
```

On a bare Linux box Qt may also need the usual X/XCB system libraries (e.g. on
Debian/Ubuntu: `sudo apt install libxcb-cursor0 libegl1`).

## Packaging (building executables)

### Windows

PyInstaller does not cross-compile, so the Windows build is made **on Windows**
— either your own machine or GitHub's free runners:

- **Without a Windows machine**: the repository ships a GitHub Actions workflow
  (*Actions ▸ Windows build ▸ Run workflow*) that builds on GitHub's
  `windows-latest` runners and uploads all three artifacts for download. It
  installs Inno Setup itself and fails the run if any artifact is missing,
  rather than quietly shipping a release without its installer.
- **On Windows**, one command builds every distribution artifact (gates on the
  test suite first):

```
.venv\Scripts\pip install -r requirements-dev.txt
powershell -ExecutionPolicy Bypass -File scripts\build_release.ps1
```

It writes three files to `dist\` (version stamped from `framedraft/__version__`):

| Artifact | What it is |
|---|---|
| `GuildDraw-<ver>-setup.exe` | **Installer** — per-user (no admin), Start Menu + optional Desktop shortcuts, `.gdraw` file association, Add/Remove Programs uninstaller. Built with [Inno Setup](https://jrsoftware.org/isinfo.php). |
| `GuildDraw-<ver>.exe` | **Portable** single-file build — double-click to run, nothing to install. |
| `GuildDraw-<ver>-win64.zip` | **Portable folder** — unzip and run `GuildDraw.exe` (fastest launch). |

The installer step needs Inno Setup (`winget install JRSoftware.InnoSetup`); the
script warns and skips it if `ISCC.exe` isn't found, still producing the zip and
portable exe. Set `GUILDDRAW_SKIP_TESTS=1` to skip the script's own test gate
when the caller has already run the suite — which is what the workflow does, so
that a hung test is caught by a per-test timeout instead of the job's.

Build a single artifact by hand:

```
.venv\Scripts\python -m PyInstaller framedraft.spec --clean           # one-folder -> dist\GuildDraw\
.venv\Scripts\python -m PyInstaller framedraft-onefile.spec --clean   # portable  -> dist\GuildDraw.exe
"%LocalAppData%\Programs\Inno Setup 6\ISCC.exe" installer\GuildDraw.iss
```

Both specs share their hidden-imports / Qt-excludes / bundled data via
`build_common.py`. The app icon is rendered from `assets/icon.svg` by
`scripts/make_icon.py` (run automatically by the release script; the build
works without it — PyInstaller just falls back to its default icon).

### macOS

PyInstaller does not cross-compile, so the macOS build is made **on a Mac** —
either your own or GitHub's free runners:

- **On a Mac**: create the venv (see *Install & run*), then

  ```bash
  .venv/bin/pip install -r requirements-dev.txt
  bash scripts/build_release_macos.sh
  ```

  It gates on the test suite, then writes `GuildDraw-<ver>-macos-<arch>.zip`
  and a drag-to-Applications `.dmg` to `dist/` for the architecture you build
  on (arm64 on Apple Silicon, x86_64 on Intel).
- **Without a Mac**: the repository ships a GitHub Actions workflow
  (*Actions ▸ macOS build ▸ Run workflow*) that builds on GitHub's macOS
  runners and uploads the same artifacts for download.

Like the Windows builds, the app is **unsigned and not notarized** (no
certificate budget); it is ad-hoc signed, which Apple Silicon requires. On
first launch macOS will refuse a normal double-click on a downloaded copy —
**right-click the app ▸ Open ▸ Open** once (or
`xattr -cr /Applications/GuildDraw.app`), and it opens normally after that.

### Linux

PyInstaller is cross-platform; the same one-folder spec produces a native Linux
binary. There's no `.ico` and no Inno installer — ship the folder (or a tarball):

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m PyInstaller framedraft.spec --clean      # -> dist/GuildDraw/GuildDraw
```

Build on the oldest Linux/glibc you intend to support, since PyInstaller bundles
against the host's system libraries.

## Tests

```
.venv\Scripts\python -m pytest tests -q
```

## Documentation

- **[User guide](docs/USER-GUIDE.md)** — tool reference, hotkeys, workflows,
  GuildModel handoff.
- **How-to videos** — a tutorial series is in the works on YouTube; links
  will land here when they're up.
- **[IT notes](docs/IT-NOTES.md)** — what GuildDraw does and does not do, for
  IT departments and security reviewers.
- **[BUILDPLAN.md](BUILDPLAN.md)** — roadmap and engineering history.

## DXF export contract (GuildModel)

- DXF R2000 (AC1015), SPLINE entities — exact cubic Bézier → B-spline.
- Units: true mm at 1:1 (`$INSUNITS = 4` by convention).
- Closed contours: endpoints within 0.1 mm auto-close.
- Strict layers: `OUTLINE` ≥1 (the largest contour is the profile; closed
  contours inside it are decorative openings, and one beside it holding a
  lens is a combination frame's separated rim), `LENS` ≥1 (at least one lens
  is required: two for a pair, one for a monocle; GuildModel refuses a
  third), `COMPONENT` optional (`HINGE` before 2.0, still read), `DRILL`
  (drill-mount holes), `REF` ignored, `SCULPT` (back-surface), `ENGRAVING`
  (temples), `INLAY` (2.0: a closed seat on the part, nested for steps, open
  where it runs off an edge).
- The DXF carries the curves drawn, and only those: the Ghost is a drawing
  aid, and since 2.0 nothing exports it. Bake a twin with Mirror to make it
  real.
- Scene is Y-down; DXF is Y-up — Y is negated on export.

## License

GuildDraw is free software, released under the **GNU General Public License,
version 3.0** — see [LICENSE](LICENSE) for the full text. A production of the
Guild of American Spectacle Makers.

The interface is set in two typefaces that ship with the program,
unmodified: **Noto Sans** (Copyright 2022 The Noto Project Authors, SIL Open
Font License 1.1) and, for symbols, **DejaVu Sans** (Copyright 2003
Bitstream, Inc.; DejaVu changes in the public domain). Their license texts
are beside them in `framedraft/resources/fonts/`.

The packaged builds carry **pypdf** (Copyright 2006-2008 Mathieu Fenniak and
contributors, BSD 3-Clause License), which combines the catalog's PDFs; its
license text is in `framedraft/resources/licenses/`.
