# Puzzle Press

Printable large-print puzzle books on 8.5" × 11" paper: word finds, number searches, crosswords and sudoku, four skill levels each, with optional answer keys.

One Python file, one window, no page setup. Every puzzle gets a full page in big print, ready to send to a printer.

![The Puzzle Press window](screenshots/app.png)

## What it makes

| | |
|---|---|
| ![Colour word find](screenshots/word-find.png) | ![Crossword](screenshots/crossword.png) |
| **Word find** — categories or a 24,453-word dictionary, up to 18 × 18, every direction, words that turn corners | **Crossword** — interlocking answers with numbered clues, leaves the squares empty |
| ![Sudoku](screenshots/sudoku.png) | ![Answer keys](screenshots/answer-keys.png) |
| **Sudoku** — 9 × 9 at four clue counts, always a single solution | **Answer keys** — quarter size, four to a sheet, optional: rings around straight answers, thin trails for snakes |

## Features

- **Four puzzle types**: word find, number search, crossword, sudoku — or a mixed book that cycles through all four.
- **Four skill levels** each: easy, medium, hard, expert. Level sets grid size, word count, directions, clue count, and picks longer words at expert.
- **15 word find categories** (animals, food, sports, nature, weather, space, school, travel, home, body, music, colors, clothes, jobs, ocean), a `mix` that changes category per page, or the bundled dictionary.
- **Directions**: follow the level, every direction, no backwards words, no diagonals, or across-and-down only. The rule printed on the sheet always matches what was generated.
- **Word snakes**: let words turn corners instead of running in a straight line.
- **Answer keys**: `-a` adds quarter-size keys at the end, four to a page. Straight words get a coloured capsule ring, turning words a thin trail through their cells, and a dot on the first letter. Crossword and sudoku keys are filled in.
- **Colour mode**: dark inks for letters and headings, lighter tones only on rules and grid lines, so nothing washes out on paper.
- **Clean pages**: `--no-headers-footers` prints just the puzzle — no title band, rule, instruction, footer or credit — and gives the grid the reclaimed space.
- **No repeats**: a book never prints the same word or number twice while its list lasts — each category, the dictionary, crossword answers and number searches are all tracked across the whole export.
- **Word filter**: family-friendly by default, `--allow-profanity` to include the filtered words, `--swear-words` for the inverse.

## Run it

```bash
pip install reportlab
python puzzlepress.py                          # the clickable window
python puzzlepress.py 8                        # 8 word finds
python puzzlepress.py 8 -a                     # ... with answer keys
python puzzlepress.py 12 -t all -l hard        # mixed book, hard
python puzzlepress.py 4 -t word -c animals     # animal word finds
python puzzlepress.py 6 -t word --snakes --color
python puzzlepress.py --menu                   # step-by-step prompts
```

On Windows, double-click **Run Puzzle Press.bat** to open the window. Python 3.9+ is enough; tkinter ships with it.

### Using the window

The window is a single form; every control maps to a flag above.

1. **Puzzle type** — Word find, Number search, Crossword, Sudoku, or Mixed book (all four).
2. **Level** — Easy, Medium, Hard or Expert.
3. **Word list** — the dictionary or one of the 15 categories. *Mix* uses a different category on every page.
4. **Word filter** — Filter profanity, Allow profanity, or Inverse: swear words only.
5. **Directions** — Use the skill level, Every direction, No backward words, No diagonals, or Across and down only.
6. **Extras** — tick *Word snakes — let words turn corners*.
7. **Color** — tick *Colorize everything — dark inks, easy to read*.
8. **Layout** — tick *Clean pages - no headers or footers* to drop the title band, instruction, footer and credit, leaving only the puzzle.
9. **Pages** — how many puzzle pages to make; each puzzle gets its own page.
10. **Answer keys** — tick to add quarter-size keys, four to a page, after the last puzzle.
11. **Save as** — where the PDF goes; *Browse...* picks the file.

Press **Make puzzle book** and the progress bar runs while the PDF is written; **Open PDF** then opens it in your PDF viewer. Word list and word filter grey out for number and sudoku pages, direction and snakes for crossword and sudoku, since those settings don't apply to them.

Every puzzle page carries a header with the puzzle number, level and category, the one-line rule that matches the settings actually used, the grid, and the word or number list underneath. The footer repeats the item count, grid size and level.

Useful flags:

| Flag | What it does |
|---|---|
| `-t, --type` | `word`, `number`, `crossword`, `sudoku`, a comma list, or `all` |
| `-l, --level` | `easy`, `medium`, `hard`, `expert` |
| `-c, --category` | a category name, or `mix` |
| `-a, --answers` | quarter-size answer keys after the last puzzle |
| `--snakes` | words may turn corners |
| `--color` | print the sheets in colour |
| `--no-headers-footers` | print just the puzzle: no title, instruction, footer or credit |
| `--no-diagonals` / `--no-reverse` / `--across-down` / `--all-directions` | direction presets |
| `-s, --size`, `-w, --words` | override grid size and words per page |
| `--allow-profanity` / `--swear-words` | word filter options |
| `--dict PATH` | use your own word list, one word per line |
| `--seed N` | repeatable puzzles |
| `--list-categories` | print the category names |

## Build the Windows app

The packaged exe is not in this repository (32 MB); build it with:

```bash
pip install pyinstaller
python -m PyInstaller --noconfirm --clean --onefile --windowed --name "PuzzlePress" puzzlepress.py
```

Copy `dist/PuzzlePress.exe` anywhere and run it. Keep `words.txt` beside it to use the bundled dictionary; without one the app falls back to a system word list or a small built-in list.
