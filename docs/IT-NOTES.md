# GuildDraw — Notes for IT Departments and Security Reviewers

GuildDraw is an open-source 2D drafting application for handmade-eyewear
design (Python + Qt 6, packaged with PyInstaller and Inno Setup). This page
answers the questions IT and endpoint-security teams usually ask before
approving it. It summarizes a full source audit of the application code,
both build specs, the installer script, and the build pipeline — the source
is public, so every claim below can be verified directly.

## What GuildDraw does NOT do

- **No network access of any kind.** GuildDraw's own code has no
  networking in it: no sockets, no HTTP, no update checks, no telemetry,
  no crash reporting. A test in the suite (`tests/test_update_notice.py`)
  fails if any module of the program imports one that could connect. The
  Python bindings to Qt's networking (`QtNetwork`, `QtWebEngine*`,
  `QtWebSockets`) are explicitly *excluded* from the application bundle,
  so the program has no way to call it. A scan of the installed folder
  still finds network libraries that came along as dependencies of Qt and
  of Python; they are listed under "What ships beside the code", and
  nothing uses them to connect.
- **It does not check for updates; it knows its own age.** Since 2.3.2
  GuildDraw can tell the user that a newer version may be out, and it does
  so without connecting. Each release carries the date it was released. A
  copy more than 45 days old shows one line at the foot of the window
  saying so (Preferences ▸ General ▸ Prompts turns it off), and *Help ▸
  Check for a Newer Version…* hands the fixed address
  `https://guild.vision/software` to the operating system, which opens it
  in the user's own browser, under whatever web filtering is in place. The
  address is a constant in the program; nothing read from a file or a
  server can change it. The user's version follows the address after a `#`,
  a part browsers keep to themselves and do not send to the server.
- **No background processes or persistence.** GuildDraw installs no
  services, scheduled tasks, drivers, or startup (Run-key) entries. Nothing
  runs unless the user launches the app, and nothing survives closing it.
- **No shell or subprocess execution.** The app starts no process and runs
  no command — not even its companions GuildModel and GuildSend, which are
  opened by the user, never by GuildDraw. In three places, each on a click,
  it asks the operating system to open something in the user's default
  program: the download page above, the output folder after *Catalog PDFs
  for a Folder* (the *Open Folder* button), and the catalog folder from
  *File ▸ Catalog…* (its *Open Folder* button). Each of the two folders is
  one the user chose; no file in it is opened or run.
- **No dynamic code execution.** No `eval`/`exec`, no `pickle`/`marshal`
  deserialization of user files. Documents are plain ZIP/XML/JSON/DXF data
  parsed with size caps (checked against the ZIP directory before any member
  is decompressed, so a small archive that inflates to hundreds of megabytes
  is refused) and a DOCTYPE/ENTITY guard against XML entity-expansion
  attacks. Since 2.3.2 the undo history keeps each step as the drawing
  pickled in memory, and reads back only what it pickled itself; nothing
  pickled is written to or read from disk.
- **No system-wide changes.** The installer is per-user (no admin rights,
  no HKLM). Its only registry writes are the per-user (HKCU) entries for
  the optional `.gdraw` file association, removed on uninstall.

## What ships beside the code

- Two typefaces, unmodified, so the interface is drawn alike on Windows,
  macOS and Linux: Noto Sans (SIL Open Font License 1.1) and DejaVu Sans
  (its own permissive license), with their license texts, in
  `framedraft/resources/fonts/`. They are registered for this program only
  while it runs; nothing is installed into the system's fonts.
- **pypdf** (BSD 3-Clause License), since 2.3.2: a pure-Python library with
  no dependencies of its own, which combines the PDFs of a catalog folder
  into one (*File ▸ Catalog… ▸ Export Catalog…*) and reads their page counts
  and sizes. It reads PDFs the user placed in a folder the user chose, and
  writes one PDF where the user says. It runs nothing found in a PDF: no
  script, no attachment, no link is followed, and a file it cannot parse is
  reported and left out. No module of it imports anything that could open a
  connection. One thing in it could start another program: for a
  JBIG2-compressed stream it calls a `jbig2dec` decoder if the computer has
  one installed. GuildDraw runs pypdf with that switched off, so the "no
  subprocess" statement above holds with it. GuildDraw never needs the
  decoder: a page's images are copied into the catalog as they are, a
  scanned JBIG2 page's included, and only the page's drawing instructions
  are decoded, which JBIG2 never compresses. A stream that did need it
  would be reported as unreadable and its file left out. Each PDF is read
  through an open file rather than loaded whole, and pypdf's limit on the
  size of one stream is raised to the size of the file it is in, so a page
  with a large scanned image is bound. `tests/test_catalog_book.py` fails if
  pypdf gains a network import, starts a process through the catalog, or
  gains a second place that could start one. Its license text is in
  `framedraft/resources/licenses/`.
- Network libraries that GuildDraw does not use to connect. The packaging
  tool copies a library whenever another file in the bundle is linked
  against it, so these are present in the installed folder, and their
  presence is not use:
  - **Qt's network library** (`Qt6Network.dll` on Windows, `QtNetwork` on
    a Mac). Qt's own PDF and QML libraries are linked against it. The
    Python binding that would let GuildDraw call it is the one excluded
    above, and it is absent.
  - **OpenSSL** (`libssl`, `libcrypto`) with Python's `_ssl` and `_socket`
    modules. They are parts of Python's standard library; Python's hashing
    (`_hashlib`) is linked against `libcrypto`.

  The runtime check under "Verifying for yourself" is the proof: the
  running program listens on no port and makes no outbound connection.

## What GuildDraw writes to disk

- `~/.guilddraw/` (in the user's profile): preferences, autosave/crash
  recovery, the hinge/drill pattern libraries, recent-files list,
  `image_links.json` (where on this computer the reference photos a design
  does not store are), and an `imagecache/` folder holding the stored face
  photos and Frame Fill material swatches extracted from opened `.gdraw`
  files (a temp folder stands in when that cache is unwritable; Preferences
  ▸ General ▸ Clear Image Cache… empties it).
- The documents and exports the user explicitly saves; among them, into
  the catalog folder the user chose, the catalog pages, `cover.pdf` and
  `back.pdf` (each on a click, asking before one is replaced).
- Short-lived temporary files during save/export. A saved or exported
  file is written under a temporary name beside its place
  (`.guilddraw-….tmp`, or the file's own name with `.tmp` added) and
  moved there whole, so a write that fails leaves the file that was
  there; the parts of a `.gdraw` pass through the standard user temp
  folder while it is written or read. All are removed when the save or
  the open ends.

That is the complete list.

## Privacy

- Nothing ever leaves the machine (see "no network" above).
- Since 2.0 a reference face photo stays out of the design file unless the
  user stores it (the paperclip on the Canvas tab). The file then records
  only the photo's place on the canvas and a random id, which the user's
  own `image_links.json` matches to the photo; a design sent elsewhere holds
  no part of the photo, its name or its location. A stored photo is
  **embedded** in the `.gdraw` rather than recorded by where it came from,
  so a shared design file does not reveal the author's user name or folder
  structure. (Files before 2.0 embedded every photo; files saved by pre-1.0
  release candidates recorded the photo's original path, and resaving with a
  current version removes it.)

## Why antivirus / EDR tools sometimes flag it

Behavioral flags on GuildDraw are packaging artifacts, not malware:

1. **The portable one-file `.exe`** self-extracts its Python runtime to a
   temp folder on every launch and cleans up on exit — a pattern
   behavioral engines treat as suspicious. If your environment dislikes
   this, use the **installer** (or the portable *zip*), which runs in
   place and does not extract to temp.
2. **The binaries are unsigned.** GuildDraw is a no-budget open-source
   project without an Authenticode certificate, so SmartScreen shows
   "unknown publisher" on first run and reputation-based scoring starts
   low. This is a reputation statement, not a behavioral finding. (The
   macOS build is likewise ad-hoc signed but not notarized: Gatekeeper
   requires right-click ▸ Open on first launch.)
3. Releases are **not** UPX-compressed (a common heuristic trigger) —
   that was removed early in the release-candidate series.

For a second opinion, upload the installer or exe to
[VirusTotal](https://www.virustotal.com/) and review the per-engine
results; heuristic "ML/AI" verdicts on unsigned PyInstaller apps are the
expected noise pattern.

## Verifying for yourself

- Source: <https://github.com/csobod/GuildDraw> — the app code is in
  `framedraft/`, the bundle definition (including the excluded Qt network
  bindings) in `build_common.py`, the installer in
  `installer/GuildDraw.iss`.
- Build reproducibility: `scripts/build_release.ps1` runs the test suite,
  then PyInstaller, then Inno Setup — the same path every release uses.
- Runtime check: the app holds no listening ports and makes no outbound
  connections (verify with `netstat`/Process Monitor while drawing,
  saving, and exporting). *Help ▸ Check for a Newer Version…* is the one
  action after which a connection appears, and it is the browser's.
