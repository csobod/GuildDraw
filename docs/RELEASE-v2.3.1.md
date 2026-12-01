**GuildDraw 2.3.1** is about the mouse wheel, about looking the same everywhere, and about knowing when your copy is old. The Properties panel has grown long, and the wheel is how you read it; the wheel now scrolls the panel and changes no value it passes over, not even a field you left a moment ago. GuildDraw draws the same controls in the same colors and the same typeface on Windows, macOS and Linux now. And it can tell you a newer version may be out, without ever connecting to the internet. It ships beside [GuildModel 2.3.2](https://github.com/csobod/GuildModel/releases/tag/v2.3.2), which follows the same rules and draws the arrows of its number fields as GuildDraw does, so the two programs read and behave alike on all three.

Thank you to everyone filing issues and keeping the conversation going. For continued support and conversation, please visit our [RootApp Server](https://guild.vision/community) and follow me on [my YouTube channel](https://www.youtube.com/@spectacle-maker), where I will continue to post video tutorials.

## New in 2.3.1

**The mouse wheel**

- **The wheel scrolls; it does not change a value it passes over.** Over the Properties panel and in Preferences, a number field, a slider or a drop-down list under the pointer leaves the wheel to the panel.
- **A value you type is safe from the wheel.** Since 2.0 a field took the wheel only once it had focus. That left one case: type a value, press Enter, and roll the wheel to move on. The pointer was still on the field, the field still had focus, and the value ran away, with an undo step for every notch. Typing now gives the wheel back to the panel.
- **To turn a value with the wheel,** click its number field or its slider. A number field takes a blue outline, a slider a blue line under it, and the wheel turns that one value for as long as the pointer stays on it. A slider at the end of its travel keeps the wheel; it does not hand it to the panel.
- **Clicking anywhere else, moving the pointer off the field or scrolling the panel** gives the wheel back to the panel.
- **A delay, if you want one.** *Preferences ▸ General ▸ Mouse Wheel ▸ Field select delay* puts a wait of up to three seconds between the click and the wheel, so that a click made by mistake, followed at once by a scroll, changes nothing; the blue line grows along the field while it waits. It ships off.
- **A drop-down list is never changed by the wheel.** Open it and pick; its open list scrolls as before.
- The wheel over the drawing zooms, as always.

**The same on Windows, macOS and Linux**

- **Number fields have their margins back.** In 2.3.0 on Windows and on a Mac, a number ran from the very edge of its field into the arrow buttons. 2.3.0 was built with a newer version of Qt (6.11.3), which lays out such fields wrongly; **2.3.1 is built with Qt 6.11.2 again, as every release before 2.3.0 was,** and a test now holds the layout.
- **One look on all three.** GuildDraw used to borrow part of its look from each platform: scroll bars, disabled icons, the check marks in a menu and the color of selected text came from Windows on Windows and from the Mac on a Mac, and with them the size of some fields and the spacing of some dialogs. It now draws its own controls in its own light or dark theme everywhere, your own colors from Preferences ▸ Appearance included. **On Windows and on a Mac you will see small differences from 2.3.0;** on Linux, selected text in a field is now blue. The title bar, the Mac's menu bar, the file dialogs and the order of OK and Cancel stay your platform's own.

- **One typeface on all three.** The interface was drawn in whatever each computer had: Segoe UI on Windows, Helvetica Neue on a Mac. GuildDraw now carries its own, **Noto Sans**, with DejaVu Sans for symbols such as ▸ and ⚠, so every label and number is the same shape and width everywhere, and a number does not shift as its digits change. **On Windows and on a Mac the lettering will look different from 2.3.0.** If it does not read well on your screen, *Preferences ▸ Appearance ▸ Typeface ▸ This computer's own* puts your system's fonts back, and please tell us: we would like to know how it looks on your display.

**A newer version, told without connecting**

- **GuildDraw still never connects to the internet,** and it does not check for updates. It knows the date of its own release.
- ***Help ▸ Check for a Newer Version…*** opens guild.vision/software in your own browser.
- **A copy more than 45 days old says so,** in one line at the foot of the window: *Open guild.vision/software*, *Later* or *Don't remind me*. It tells you the copy's age, not that a newer one exists. *Preferences ▸ General ▸ Prompts* turns it off or on.
- For IT departments: the address is fixed in the program, nothing is downloaded or sent, and the [IT notes](docs/IT-NOTES.md) describe it exactly.

Everything in [GuildDraw 2.3](https://github.com/csobod/GuildDraw/releases/tag/v2.3.0) is here unchanged: View Formed, the Forming groups, Flatten Lens Shape, the formed measurements and the OMA trace of a formed front. A 2.3 design opens in 2.3.1 as it was saved.

## Downloads: which file do I want?

| File | For |
|---|---|
| `GuildDraw-2.3.1-setup.exe` | **Windows, recommended.** Per-user installer (no admin), Start Menu shortcut, `.gdraw` association; upgrades in place. |
| `GuildDraw-2.3.1-win64.zip` | Windows portable folder. Unzip and run. |
| `GuildDraw-2.3.1.exe` | Windows single-file portable. Slower to start, and the most likely to bother your antivirus. |
| `GuildDraw-2.3.1-macos-arm64.dmg` / `.zip` | **Mac (Apple Silicon, M1 and later).** Drag to Applications. |
| `GuildDraw-2.3.1-macos-x86_64.dmg` / `.zip` | Mac (Intel). |

The Mac builds need **macOS 13 Ventura or later** (the Qt they are built on sets that floor); Windows builds need Windows 10 or later, 64-bit.

**First launch** (the builds are not signed): on Windows, SmartScreen asks once; click *More info ▸ Run anyway*. On macOS, **right-click the app ▸ Open ▸ Open** once. Details for your IT department: [IT-NOTES](docs/IT-NOTES.md).

Pair it with [GuildModel 2.3.2](https://github.com/csobod/GuildModel/releases/tag/v2.3.2) to cut what you draw and to draw the frame after forming.

## Learning GuildDraw

The [user guide](docs/USER-GUIDE.md) covers the tools, hotkeys, printing and the GuildModel handoff. Video tutorials are on [my YouTube channel](https://www.youtube.com/@spectacle-maker).

Made by the Guild of American Spectacle Makers. GPL-3.0.
