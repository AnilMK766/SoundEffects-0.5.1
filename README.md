# Sound Effects for NVDA

Sound Effects plays short sounds while you use your computer. NVDA speaks and works as before.

- Author: Anil Patel
- Version: 0.5.1
- Works with: NVDA 2023.1 to 2026.2
- License: GPL v2

## Install

1. Start NVDA.
2. Press Enter on the add-on file.
3. Choose to install it.
4. Restart NVDA.

## Where to find the settings

Open the NVDA menu. Choose Preferences, then Settings, then Sound Effects. After you make changes, choose OK.

## What each option does

- **Enable sound effects:** turns all sounds on or off.
- **Play custom start and exit sounds for NVDA:** turns the start and exit sounds on or off.
- **Select sound theme:** chooses a set of sounds.
- **Sounds to play:** a list of all sounds. Press Space to check or uncheck a sound. Checked sounds play. Unchecked sounds are silent. Choose OK to save.
- **Volume:** makes the sounds louder or softer.
- **Create new theme:** makes your own set of sounds.
- **Edit theme:** changes your own theme.
- **Export theme:** saves a theme as a zip file.
- **Import theme from zip:** adds a theme from a zip file.
- **Share add-on with all themes:** saves the add-on and your themes in one file.
- **Help:** opens this guide.

## Built-in themes

- **Default 1:** bright, glass-like sounds.
- **Default 2:** warm, wood-like sounds.
- **Default 3:** old computer beeps.
- **Default 4:** water drop sounds.
- **Default 5:** computer keyboard typing sounds, with simple beeps for other actions.

You cannot edit built-in themes.

## When do you hear a sound?

- **Typing:** letters, numbers, symbols, symbols typed with Shift, Space, Enter, Backspace, Delete and Escape.
- **Moving:** Tab, arrow keys, Home, End, Page up and Page down.
- **Other keys:** Function keys, Windows key and Applications key.
- **Shortcuts:** copy, cut, paste, undo, redo, save, select all, find and other shortcuts.
- **Controls:** button, list, edit box, check box, link, menu, combo box, heading, radio button, tab control, tree view, table and slider.
- **Windows:** new window, small dialog, large dialog, progress bar and alert.
- **Mouse:** left button click.
- **NVDA:** start and exit.
- **No focused control:** Tab, Enter or an arrow key in an empty window.

A shortcut sound means you pressed the keys. It does not mean the action worked.

## Make your own theme

First, prepare your WAV files. Then choose **Create new theme**.

### Method 1: One by one

1. Check **One by one**, then choose OK.
2. Choose a place, such as **Space**.
3. Select a WAV file.
4. Do the same for other places.
5. Choose **Import now**.
6. Type a name for your theme, then choose OK.

### Method 2: From a zip file

1. Check **From a zip file**, then choose OK.
2. Select your zip file.
3. Use the arrow keys to hear each sound.
4. Press Tab to go to the list of places.
5. Press Space to check the places for that sound.
6. Choose OK, then type a name.

You do not need to set every place. Empty places use a symbol sound from your theme, or a sound from Default 1.

## Edit your theme

Choose your theme, then choose **Edit theme**.

- **Edit current sound theme:** move the sounds you already have to other places.
- **Import some more sounds:** add new WAV files. Choose Done when you finish.

You can then change the theme name.

## Share your theme

- To share one theme, use **Export theme**. Your friend uses **Import theme from zip**.
- To share everything, use **Share add-on with all themes**. Your friend installs that file.

Only share sounds that you are allowed to share.

## Sound file size

Use WAV files, 16-bit, 44.1 kHz, mono. To use an MP3, convert it to WAV first.

- **Typing sounds:** up to 0.1 seconds, under 20 KB.
- **Other sounds:** up to 0.5 seconds, under 100 KB.
- **Start and exit sounds:** up to 3 seconds, under 300 KB.

These are suggestions, not fixed limits.

Large or long files can cause problems:

- A sound may play late.
- The next sound may cut it off.
- A long exit sound makes NVDA close slowly.
- NVDA may stop responding for a short time while you import or share a theme.
- A slow computer may feel slower.

## Problems and solutions

- **No sound:** check that sound effects are enabled and the volume is above zero.
- **Two start sounds:** in NVDA General settings, uncheck "Play sounds when starting or exiting NVDA".
- **Sounds mix together:** turn off other sound add-ons.
- **Your sound does not play:** check that it is a real WAV file.

## Known limits

- Windows may stop the exit sound when the computer shuts down.
- The start sound plays only after NVDA loads add-ons.
- Some sounds may not play while reading web pages in browse mode.

## Feedback

To report a problem, open an issue on GitHub. Write your NVDA version, what you did and what happened.
