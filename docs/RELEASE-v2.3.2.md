**GuildDraw 2.3.2** makes a catalog of your designs. *File ▸ Catalog…* keeps a folder of catalog pages, draws a cover and a back or takes your own, and exports the whole as one PDF; the catalog page itself is filled or hatched now, and no longer a page of bare outlines. The two temples' stock blanks are linked, so a size set on one is the other's. The release also changes what the mouse wheel does: it scrolls the Properties panel and changes no value it passes over, not even a field you left a moment ago. GuildDraw draws the same controls in the same colors and the same typeface on Windows, macOS and Linux now, and it can tell you a newer version may be out without ever connecting to the internet. It ships beside [GuildModel 2.3.2](https://github.com/csobod/GuildModel/releases/tag/v2.3.2), which follows the same rules, so the two programs read and behave alike on all three.

This release follows 2.3.0 directly. 2.3.1 was prepared and not published; everything it held is here.

Thank you to everyone filing issues and keeping the conversation going. For continued support and conversation, please visit our [RootApp Server](https://guild.vision/community) and follow me on [my YouTube channel](https://www.youtube.com/@spectacle-maker), where I will continue to post video tutorials.

## New in 2.3.2

**A catalog of your designs**

- ***File ▸ Catalog…*** keeps a catalog as a folder of PDFs. Point it at a folder; every PDF there is a page. The pages are listed in the order they will be bound, by name at first, with numbers read as numbers. Untick a page to leave it out; drag a page to move it.
- **Add your designs in one step.** *Add Current Design* writes the open design's catalog page into the folder, and so does *File ▸ Add This Design to the Catalog*. *Export ▸ PDF for Catalog…* starts in the folder, and *Catalog PDFs for a Folder* writes there.
- **A cover and a back.** Leave your own `cover.pdf` and `back.pdf` in the folder, made in any program, or have GuildDraw draw them: the Guild seal over a title and a subtitle on the cover; the seal and one line on the back. They come in the interface's two schemes: a gray ground with yellow lettering, or the reverse. *Generate* asks before it replaces one that is there, a cover you put in the folder a moment ago included; the window reads the folder again whenever you come back to it.
- ***Export Catalog…*** writes one PDF: the cover, the pages in order, the back. A page on other paper, a letter-size cover for one, is fitted onto the catalog's paper, centered and whole; its gradients and material swatches are scaled with it, and a web address on it still answers a click. A PDF that cannot be read is named and left out; the rest are written. A catalog saved into its own folder is recognized, and never becomes a page of the next one.
- **The export cannot replace what it is made of.** *Export Catalog…* refuses a name that is one of the catalog's own pages, ticked or not, or its cover or back, by whatever path the name reaches the file; in the catalog folder it also refuses the names `cover.pdf` and `back.pdf`. A page or a cover is written beside its place and moved there whole, so a write that fails leaves the file that was there.
- **Your folder holds nothing but PDFs.** The order, the pages left out and the cover's wording are kept in your preferences. **Each folder keeps its own** order, pages left out and export name: choose another folder and come back, and the first is as you left it.
- **A page you left out stays out** while its file is away or cannot be read, and is still unticked when it comes back.
- **A PDF that cannot be read says why.** One locked with a password, or protected by encryption GuildDraw cannot open, is named as such, with the advice to save a copy without the protection. A page whose document information is damaged is bound like any other; its title is not needed.
- **A second cover is named.** On a disk that tells case apart, `Cover.PDF` beside `cover.pdf` is named under the list and not bound; `cover.pdf` is the one bound, on every system.
- **The window fits a small screen.** Its body scrolls, and its buttons stay in view. A long export summary names the first five files of each kind and how many more; *Show Details…* lists them all.
- ***Export Catalog…* reads the folder again first,** and a folder moved or deleted meanwhile is reported, not exported. The name it offers is made from the title less any character a file name cannot hold.
- **Large PDFs are read lightly.** Each PDF is read through the open file, not loaded whole, and a page with a large scanned image is bound, past pypdf's own limit of 75 MB for one stream.
- ***Catalog PDFs for a Folder* writes no page named `cover.pdf` or `back.pdf`.** A design named `cover` or `back` would have replaced the catalog's cover or back; its page is not written, and the report names it. A folder you pick for the PDFs is remembered; one that was the catalog folder follows the catalog folder when you choose another. With *Save the fills into the files* off, its summary says how many designs changed for their page only, and that none was saved.

**The catalog page**

- **Filled or hatched, not bare outlines.** *Preferences ▸ Print & PDF ▸ Frame* sets how the front and temples are drawn. **Filled** is the default: each workspace's own Frame Fill where it is on, color or material swatch, and a fill color of the catalog's where it is off, so every page is filled. **Hatched** draws fine diagonal lines in the frame's shape; it uses little ink and sits well beside a drawing. **Line only** is the page as it was, for the cutting room.
- **If you exported catalog pages before,** your pages change: the page used to be outlines unless *Print frame, inlay and lens fills* was ticked. That box is gone, and a preferences file from before takes *Filled*, whichever way the box stood. Choose *Line only* once to have the old page back.
- **The caption is the same on every computer.** It is drawn in Noto Sans, which ships with the program; the default was Courier New, which a Linux computer does not have. A font you chose is kept, and a character it lacks, the boxing square of `52□18` for one, is taken from the shipped faces. **A caption font of Courier New in a preferences file from before is taken as the old default,** not as a choice, and becomes Noto Sans; choose Courier New again in *Preferences ▸ Print & PDF* if you want it.
- **The fill follows the page's own layers,** as the line work does. A page set to print no OUTLINE (*Front layers*, *Temple layers*) is not filled or hatched. An OUTLINE hidden on the canvas is filled all the same, since the page prints it.
- **Line work inside a filled frame reads.** Under *Filled*, the components, sculpts, inlays, drill holes and engraving inside the frame are drawn in the paper's color over a dark fill and in ink over a light one, whichever reads. The outline and the lenses stay in ink. *Hatched* and *Line only* are as they were.
- ***Catalog PDFs for a Folder*** draws its pages in the same frame style, and no longer writes a Frame Fill into every design to get filled pages. Setting one is a box to tick, off until you do.
- ***Print the scale* prints again.** The note at the lower left of the page was missing from every PDF: its box was sized in the printer's dots, 0.4 mm high at a PDF's resolution, and the lettering was cut away. The box is sized in millimeters now.

**The temples' blanks, linked**

- On a temple tab the **Stock Blank** section carries a chain switch, *Both temples: Linked*. While it is on, a width or height set on Temple R is Temple L's too, and the reverse.
- **Unlinked, each temple keeps its own.** Linking again gives the other temple the size of the tab you are on, and the status bar says so.
- A new design starts linked, and the link is saved with the design. A design whose two temple blanks differ opens unlinked, so opening a file changes nothing in it; a temple opened from an SVG beside an empty one starts linked only if the two blanks agree.
- **Linking from an empty temple's tab** gives the empty temple the drawn one's size.

**The mouse wheel**

- **The wheel scrolls; it does not change a value it passes over.** Over the Properties panel and in Preferences, a number field, a slider or a drop-down list under the pointer leaves the wheel to the panel.
- **A value you type is safe from the wheel.** Since 2.0 a field took the wheel only once it had focus. That left one case: type a value, press Enter, and roll the wheel to move on. The pointer was still on the field, the field still had focus, and the value ran away, with an undo step for every notch. Typing now gives the wheel back to the panel.
- **To turn a value with the wheel,** click its number field or its slider. A number field takes a blue outline, a slider a blue line under it, and the wheel turns that one value for as long as the pointer stays on it. A slider at the end of its travel keeps the wheel; it does not hand it to the panel.
- **Clicking anywhere else, moving the pointer off the field or scrolling the panel** gives the wheel back to the panel.
- **A delay, if you want one.** *Preferences ▸ General ▸ Mouse Wheel ▸ Field select delay* puts a wait of up to three seconds between the click and the wheel, so that a click made by mistake, followed at once by a scroll, changes nothing; the blue line grows along the field while it waits. It ships off.
- **A drop-down list is never changed by the wheel.** Open it and pick; its open list scrolls as before.
- The wheel over the drawing zooms, as always.

**The same on Windows, macOS and Linux**

- **Number fields have their margins back.** In 2.3.0 on Windows and on a Mac, a number ran from the very edge of its field into the arrow buttons. 2.3.0 was built with a newer version of Qt (6.11.3), which lays out such fields wrongly; **2.3.2 is built with Qt 6.11.2 again, as every release before 2.3.0 was,** and a test now holds the layout.
- **One look on all three.** GuildDraw used to borrow part of its look from each platform: scroll bars, disabled icons, the check marks in a menu and the color of selected text came from Windows on Windows and from the Mac on a Mac, and with them the size of some fields and the spacing of some dialogs. It now draws its own controls in its own light or dark theme everywhere, your own colors from Preferences ▸ Appearance included. **On Windows and on a Mac you will see small differences from 2.3.0;** on Linux, selected text in a field is now blue. The title bar, the Mac's menu bar, the file dialogs and the order of OK and Cancel stay your platform's own.

- **One typeface on all three.** The interface was drawn in whatever each computer had: Segoe UI on Windows, Helvetica Neue on a Mac. GuildDraw now carries its own, **Noto Sans**, with DejaVu Sans for symbols such as ▸ and ⚠, so every label and number is the same shape and width everywhere, and a number does not shift as its digits change. **On Windows and on a Mac the lettering will look different from 2.3.0.** If it does not read well on your screen, *Preferences ▸ Appearance ▸ Typeface ▸ This computer's own* puts your system's fonts back, and please tell us: we would like to know how it looks on your display.

**Quicker, and it says when it is working**

- ***Preferences ▸ OK* no longer holds the window still.** Every OK applied the whole look again, changed or not, and Qt restyled every control: most of a second. The look is applied only when it differs; an OK that changes nothing about it now takes about a tenth of a second.
- **A design opens with each fill built once.** Opening a design over one that had its Frame Fill on computed the fill 25 times while the scene was half loaded. It is computed once for each tab, from the design as loaded; *Catalog PDFs for a Folder* does a third of the fill work it did.
- **The Layers panel is rebuilt in a quarter of the time.** It wrapped the same tooltips again at every change, undo and tab switch; they are wrapped once.
- **The Offset and Rebuild fit a dense curve several times faster.** The fitting engine did its arithmetic one point at a time: an Offset cost about 1.2 ms a node, most of a second at 400 nodes and three seconds at 1,600, with the window still. Its inner loops now work on whole arrays. The same offsets take 0.12 s at 400 nodes and 0.45 s at 1,600, and a fit of 8,000 points takes a tenth of the time it did. The curves are the ones they were: on 1,466 fits from the test designs and lens traces, every one came out with the same nodes in the same places.
- **View Formed bends only the curve that moves.** Each step of a drag flattened and bent every curve again and made the whole overlay anew: on a temple with an engraving study of 380 curves, 66 ms a step (15 frames a second). Now 22 ms (46 frames). A drag that changes the bend itself, the temple's tip or a lens of the front, still bends them all.
- **Undo keeps each step in a fifth of the memory.** A step was a full copy of the tab: with that engraving study, 42 ms and 1.6 MB a step, 157 MB at the limit of 100 steps. Now 5 ms and 0.33 MB, 33 MB at the limit; an undo takes 46 ms instead of 80.
- **An outline in many loose pieces is checked at once, a stray piece included.** When a stray piece left a ring of loose pieces partway round, the readiness check walked the ring from every piece in turn: 1.3 s after every edit at 2,000 pieces, 21 s at 8,000. It now takes 0.05 s and 0.2 s; the findings are the same.
- **A wait cursor** shows while a real change of look is applied, while *Export Catalog…* binds its pages and while the Offset of a dense curve (over 300 nodes) is worked out. Until now nothing told you the program was busy.

**Import**

- **A dense polyline in a DXF is offered as a spline.** A polyline of 200 vertices or more is usually a curve that another program sampled point by point. It came in vertex for vertex, and every drag and fill on it paid for each vertex: a 2,000-vertex lens dragged at 37 frames a second, an 8,000-vertex one at 11. The import now asks once for the file whether to fit such polylines. A fitted curve has the fewest nodes that keep every vertex within 0.01 mm of it and every point of it within 0.01 mm of the polyline: 66 nodes for either lens, which then drags at about 175 frames a second. *Keep Every Vertex* imports the file as before. A polyline that no fit holds within 0.01 mm with fewer nodes is kept as drawn, and the status bar says so.
- **A logo whose filled shapes overlap is named at import.** GuildModel carves the closed curves of a temple's ENGRAVING layer even-odd; where two filled shapes overlap, or one lies inside another drawn the same way round, it cuts nothing. An SVG paints both as ink. *File ▸ Import ▸ SVG…* now says how much of the logo's ink GuildModel would leave uncut when such shapes land on ENGRAVING; unite them in your editor first to keep it. The curves come in as drawn.

**A newer version, told without connecting**

- **GuildDraw still never connects to the internet,** and it does not check for updates. It knows the date of its own release.
- ***Help ▸ Check for a Newer Version…*** opens guild.vision/software in your own browser.
- **A copy more than 45 days old says so,** in one line at the foot of the window: *Open guild.vision/software*, *Later* or *Don't remind me*. It tells you the copy's age, not that a newer one exists. *Preferences ▸ General ▸ Prompts* turns it off or on.
- For IT departments: the address is fixed in the program, nothing is downloaded or sent, and the [IT notes](docs/IT-NOTES.md) describe it exactly.

**For IT departments**

- The catalog's pages are combined by **pypdf**, a pure-Python library with no dependencies of its own, new in the packages. It reads the PDFs in the folder you chose and writes one PDF; it runs nothing found in a PDF. No module of it imports anything that could open a connection, and GuildDraw runs it with its one call to an outside program (a JBIG2 decoder, where a computer has one) switched off, so GuildDraw still starts no other program. Tests in the suite fail if either changes. The [IT notes](docs/IT-NOTES.md) list it, with the one new thing GuildDraw asks the system to open on a click: the catalog folder.

Everything in [GuildDraw 2.3](https://github.com/csobod/GuildDraw/releases/tag/v2.3.0) is here unchanged: View Formed, the Forming groups, Flatten Lens Shape, the formed measurements and the OMA trace of a formed front. A 2.3 design opens in 2.3.2 as it was saved; a design saved by 2.3.2 opens in 2.3.0, which does not read the temples' link and does not keep it.

## Known issues

- **An OMA round trip wanders.** An OMA trace exported and imported again is fitted afresh each time, within 0.02 mm of the trace, and its bevel is taken off within 0.02 mm of the true parallel curve. Repeated round trips add up: ten of them moved the test lenses by −0.02 to +0.25 mm in A and −0.09 to +0.09 mm in B at a 0.5 mm bevel, and by −0.07 to +0.12 and −0.06 to +0.04 mm without one. When it matters, import a lens from its drawing, not from its own export.
- **A catalog re-saved by another program is listed as a page.** GuildDraw marks the catalogs it writes, so one saved into its own folder is never bound into the next. A program that saves the PDF again (an editor, a print to PDF) can drop that mark; untick the file in the list, or keep catalogs outside the folder, as the export suggests.
- **A PDF encrypted with AES cannot be bound,** even one that opens without a password: the library it takes is not shipped. The window names such a file as protected; save a copy without the protection.

## Downloads: which file do I want?

| File | For |
|---|---|
| `GuildDraw-2.3.2-setup.exe` | **Windows, recommended.** Per-user installer (no admin), Start Menu shortcut, `.gdraw` association; upgrades in place. |
| `GuildDraw-2.3.2-win64.zip` | Windows portable folder. Unzip and run. |
| `GuildDraw-2.3.2.exe` | Windows single-file portable. Slower to start, and the most likely to bother your antivirus. |
| `GuildDraw-2.3.2-macos-arm64.dmg` / `.zip` | **Mac (Apple Silicon, M1 and later).** Drag to Applications. |
| `GuildDraw-2.3.2-macos-x86_64.dmg` / `.zip` | Mac (Intel). |

The Mac builds need **macOS 13 Ventura or later** (the Qt they are built on sets that floor); Windows builds need Windows 10 or later, 64-bit.

**First launch** (the builds are not signed): on Windows, SmartScreen asks once; click *More info ▸ Run anyway*. On macOS, **right-click the app ▸ Open ▸ Open** once. Details for your IT department: [IT-NOTES](docs/IT-NOTES.md).

Pair it with [GuildModel 2.3.2](https://github.com/csobod/GuildModel/releases/tag/v2.3.2) to cut what you draw and to draw the frame after forming.

## Learning GuildDraw

The [user guide](docs/USER-GUIDE.md) covers the tools, hotkeys, printing and the GuildModel handoff. Video tutorials are on [my YouTube channel](https://www.youtube.com/@spectacle-maker).

Made by the Guild of American Spectacle Makers. GPL-3.0.
