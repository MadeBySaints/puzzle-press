#!/usr/bin/env python3
"""
Puzzle Press - printable large-print puzzles on 8.5" x 11" (US Letter) paper.

    python puzzlepress.py 5                       # 5 word finds
    python puzzlepress.py 4 -t word -c animals     # animal word finds
    python puzzlepress.py 4 -t number -l hard      # number searches
    python puzzlepress.py 4 -t crossword -l easy   # crosswords with clues
    python puzzlepress.py 4 -t sudoku -l medium    # sudoku
    python puzzlepress.py 12 -t all                # a mixed puzzle book
    python puzzlepress.py 8 -a                     # ... with answer keys
    python puzzlepress.py                          # clickable window
    python puzzlepress.py --ui                     # the same window
    python puzzlepress.py --menu                   # choose everything step by step

On Windows, double-click "Run Puzzle Press.bat" to open the clickable window.

Every puzzle gets its own page, in big print, ready to send to a printer.

Puzzle types (--type / -t):
  word       letter grid with a list of words to find
  number     digit grid with a list of numbers to find
  crossword  interlocking answers with numbered clues
  sudoku     9 x 9 number placement grid

Skill levels (--level / -l): easy, medium, hard, expert.  Each type has its
own settings for grid size, word count, directions and clue count.  Expert
pages are the biggest and busiest, and use longer, less common words.

Word finds can use a category (--category / -c): animals, food, sports,
nature, weather, space, school, travel, home, body, music, colors, clothes,
jobs, ocean.  Use "mix" for a different category on every page, or
--list-categories to print the list.

Without a category, word finds use a dictionary file, 4 to 15 letters long:
  1. --dict PATH
  2. words.txt next to this script
  3. /usr/share/dict/words (Linux / macOS)
  4. a common-words dictionary downloaded once and saved as words.txt
  5. a small built-in list, so the script still works offline

Any plain text file with one word per line can be used as the dictionary, e.g.
a full dictionary for harder puzzles:  python puzzlepress.py 5 --dict big-dict.txt

Word filter: a built-in blocklist keeps the printed sheets family friendly.
Word finds and crosswords hide those words by default.  --allow-profanity
includes them again, and --swear-words is the inverse: word finds built from
swear words only.  The window offers all three as "Word filter".

Answer keys: -a / --answers adds quarter-size keys after the last puzzle,
four to a page, so a whole book's keys fit on a few sheets.  Off by default.
"""

from __future__ import annotations

import argparse
import io
import math
import os
import random
import subprocess
import sys
import threading
import urllib.request
from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

MIN_LEN = 4           # shortest word used
MAX_LEN = 15          # longest word used, per the request
PAGE_W, PAGE_H = letter
MARGIN = 44.0

DICT_URL = "https://raw.githubusercontent.com/dolph/dictionary/master/popular.txt"

# Kept out of the puzzles so a printed sheet stays family friendly.
BLOCKED = set("""
arse arsehole ass asses arse asshole bastard bitch bitches bollocks boner boob boobs
bugger cock cocks crap cum cunt damn dick dicks dildo fag fags fuck fucked fucking
hell homosexual homo hooker jerk jizz knob masturbate nigger niggers penis piss
porn porno prick pussy queer rape raped rapist retard retarded scrotum semen sex
sexy shit shits slut sluts spic spunk tit tits titties turd twat vagina wank whore
whores wog negro negroes anal anus brothel condom condoms erection libido orgasm
orgasms pimp pimping pimps prostitute prostitutes pubic sperm vibrator vibrators
""".split())

# Word filter: "filter" hides the blocklist above, "all" includes it, and
# "only" is the inverse - word finds built from swear words and nothing else.
# Slurs are left out on purpose so they never reach a printed page.
SWEAR_WORDS = set("""
arse arsehole ass asses asshole bastard bitch bitches bollocks boner boob boobs
bugger cock cocks crap cum cunt damn dick dicks dildo fart fuck fucked fucking
hell jerk jizz knob piss prick pussy screw shit shits shitty slut sluts spunk
tit tits titties turd twat wank whore whores balls bloody
""".split())

FILTER_MODES = ("filter", "all", "only")

# Diagonal-and-straight directions as (row step, column step).
ALL_DIRS = ((0, 1), (1, 0), (1, 1), (1, -1), (0, -1), (-1, 0), (-1, -1), (-1, 1))
EASY_DIRS = ((0, 1), (1, 0))   # left->right and top->bottom only
HV_DIRS = ((0, 1), (1, 0), (0, -1), (-1, 0))   # across and down, either way
SNAKE_CHANCE = 0.55           # share of words allowed to turn corners

# Letters used to fill the gaps, roughly in English frequency order.
FILLER = "EEEEEEEAAAAAIIIIIOOOOONNNNSSSSTTTRRRRLLLLDDDDGGGGBBCCMMPPFFHHVVWWYYKJXQZ"

FALLBACK_WORDS = """
about above across action actor admit adult afraid after again against age agree
airport alive allow almost alone along already also always amazing among amount
ancient angry animal answer anyone apart appear apple april area argue arrive
arrow aside asleep attack autumn avenue avoid awake award away baby bacon badge
balance ball balloon bamboo banana bandage bank basket battery beach beard beat
beauty become bedroom before begin behind believe belong below bench berry better
between beyond bicycle bigger billion binary bird birthday biscuit bitter black
blanket blender blister block blossom blueberry board boat body bottle bottom
boulder bounce bowl branch brave bread break breeze brick bridge bright bring
broad broken brother brown brush bubble bucket budget buffalo building bunch
bundle burger burst butter button cabbage cabin cable cactus cake calendar camera
camp candle candy canoe canvas canyon capable capital captain carbon careful
carpet carrot carry castle catalog catcher cattle cause ceiling center century
certain chain chair chalk challenge chamber chance change channel chapter charge
charming chase cheap check cheese cherry chest chicken chief child chimney choice
choose church circle circus citizen city claim class clean clear clever cliff
climb clock cloud clover club coach coast coat coffee coin collect college color
column combine comfort comic common company compare concert conduct connect cook
copper corner correct cottage cotton couch could counter country couple courage
course cousin cover cowboy crack craft crane crash crayon cream create credit
cricket cross crowd crown cruise crystal cube culture cup curious current curtain
custom cycle daily dairy dancer dark dash date daughter dawn deal debate decade
december decide deep deer defend degree delay deliver demand dentist depend
describe desert design desk detail develop device diamond diary didn't differ
dinner direct dirt discuss dish display distance divide doctor dolphin domain
donate donkey double dough dozen dragon drama drawer dream dress drift drill
drink drive drop drum duck during dust duty eager eagle early earn earth easily
east easy echo edge edit effort eight either elastic elbow elder elect element
elephant eleven else email empty energy engine enjoy enough enter entire envelope
equal escape event every exact examine example excite excuse exercise exhibit
exist exit expand expect expert explain extra eye fabric face fact factor factory
family famous fancy fantasy farm fashion father fault favor feather february
feeble feeling fellow fence ferry festival fiber field figure file fill film
final find finger finish fire firm first fish fitting five flag flame flash flat
flavor fleet flight float floor flour flower fluid flute focus follow food foot
forest forget fork form fortune forward found fountain four frame free freeze
fresh friend frog front frost fruit fuel funny future gadget galaxy gallery game
garden garlic gather gauge gear general gentle genuine giant gift ginger giraffe
girl give glad glass glide globe glow glue gold golden good goose govern grace
grade grain grand grape graph grass grave great green greet grey group grow guard
guess guest guide guitar habit hair half hammer hamster hand handle happen happy
harbor hard harmony harvest hat hate have hawk head health heart heavy height
helicopter hello helmet help herb hero hidden hide high hill history hobby hold
hole holiday hollow home honest honey honor hope horizon horse hospital hotel
hour house human humble hundred hungry hunt hurdle hurry husband ice idea ignore
image imagine impact inch include indeed indoor infant inform initial injury
inner input insect inside instant instead interest invent invite iron island
issue item jacket jaguar January jar jeans jelly jewel job join joke journal
journey joy judge juice july jump june jungle junior just keep kettle key kick
kidney kind kingdom kitchen kite kitten knee knife knock know label labor ladder
lady lake lamb lamp land language large laser late laugh launch lawn layer lazy
lead leaf learn leave lecture left lemon length lesson letter level library lift
light like lily limit line lion liquid list listen little live lizard load loaf
lobby local lock lodge logic lonely long look loose lorry lost loud lounge love
lower loyal lucky lumber lunch machine magic magnet maid mail major make mammal
manage mango manner mansion manual many map marble march margin marine market
marriage mask mass master match material math matter maybe meadow meal mean
measure meat medal media melon melt member memory mention menu mercy merge merry
metal method middle might mild mile milk million mind mineral minute mirror miss
mistake mix model modern moment monday money monkey month mood moon moral more
morning most mother motion motor mountain mouse mouth move movie much music
mustard napkin narrow nation nature near neck need needle neighbor nephew nerve
nest never new news next nice night noble noise north nose note nothing notice
novel number nurse nut ocean october offer office often oil olive onion online
open opera option orange orbit order organ other ought outer output outside oven
over owner oxygen pack page paint pair palace palm panda panel paper parade
parent park parrot part party pass past path patient pattern pause paw pay peace
peach peanut pear pencil people pepper perfect perhaps period person pet photo
piano pickle picnic picture piece pig pigeon pillow pilot pine pink pipe pirate
pizza place plain plane planet plant plastic plate play please plenty plug pocket
poem point polar pole police pond pool poor pop popular porch portrait post
potato pound powder power practice praise prefer prepare present press pretty
price pride primary prince print prison prize problem process produce profit
program promise proof proper protect proud prove provide public pudding pull
pulse pumpkin punch pupil puppy purple purse push puzzle quality quarter queen
question quick quiet quilt quite rabbit race racket radar radio rail rain rainbow
raise range rapid rare rather reach read ready real reason receive record red
reduce reflect region regular reject relax release remain remember remind remote
remove repair repeat report rescue rest result return review reward rhythm rice
rich ride ridge right ring rise river road roast robot rock rocket roll roof
room root rope rose rough round route royal rubber rude rug rule run rush saddle
safe sail salad salmon salt same sample sand sandwich saturday sauce sausage save
scale scarf scene school science scissors score scratch scream screen script sea
search season seat second secret section seed seek seem select self sell send
sense sentence separate september series serious serve session settle seven shade
shadow shake shall shape share shark sharp sheep sheet shelf shell shelter shine
ship shirt shock shoe shop shore short should shoulder shout show shower shrimp
shut sick side sight sign silent silk silver similar simple since sing single
sink sister sit site six size skate sketch ski skill skin skirt sky sleep slice
slide slight slip slope slow small smart smell smile smoke smooth snack snake
snow soap soccer social sock soft soil solar soldier solid solve some song soon
sorry sort soul sound soup source south space spare spark speak special speed
spell spend sphere spice spider spike spin spirit split spoon sport spot spray
spring square squid stable stack staff stage stair stamp stand star start state
station stay steak steam steel step stick still stitch stock stone stop store
storm story stove straight strange straw stream street stretch strike string
strong student study stuff style subject sudden sugar suit summer sun sunday
sunset super supply support suppose sure surface surprise swallow sweater sweep
sweet swim swing switch sword table tablet tackle tactic tag tail talent talk
tall tank tape target task taste taxi teach teacher team tear technology teeth
telephone tell temple ten tender tennis tent term terrible test text thank
theater then theory there thick thin thing think third thirsty thirteen thirty
this thorn those though thought thousand thread three throat throw thumb thunder
thursday ticket tidy tiger tight tile timber time tiny tip tired title toast
today toe together toilet tomato tomorrow tongue tonight tool tooth top topic
torch total touch tough tour toward towel tower town toy track trade traffic
trail train tram trap travel tray treasure treat tree trend trial triangle trick
trip trophy trouble truck true trumpet trunk trust truth try tube tuesday tune
tunnel turkey turn turtle twelve twenty twice twin twist two type typical ugly
umbrella uncle under uniform union unique unit unite universe unless until upon
upper upset urban urge useful usual valley value vanilla variety various vase
vegetable vehicle velvet vendor venture verse very vessel veteran video view
village vinegar violet violin virtue visit visual voice volume vote voyage wage
wagon waist wait wake walk wall wallet walnut want war warm wash waste watch
water wave wax way weak wealth weapon wear weather weaver wedding wednesday week
weight welcome well west wet whale wheat wheel when where which while whisper
white who whole wide wife wild will win wind window wine wing winter wire wisdom
wise wish witch with wolf woman wonder wood wool word work world worry worth
wound wrap wrist write wrong yard yarn year yellow yesterday yield young youth
zebra zero zone zoo
absolute academic accepted accurate achieve acquire address advance advantage
adventure advertise afternoon airplane ambition analysis ancient animal announce
annual answer anxious apparent appeal applied appointment appreciate approach
approve argument arrange article artistic assembly assess assist assume assure
athlete attempt attend attention attitude attract auction audience author autumn
available average aviation balance bargain barrier baseball basement basketball
bathroom battery beautiful bedroom believe benefit beverage bicycle birthday
blanket blossom bracelet breakfast brilliant broadcast brother budget building
butterfly calculate calendar campaign candidate capacity captain cardinal career
careful carriage cartoon cascade cassette catalog celebrate ceremony chairman
challenge championship character charcoal charming chemical chestnut children
chocolate chorus church cigarette cinnamon circular citizen classroom cleaning
clever climate clothing coastal coconut collection college color comfort command
comment commercial committee community company compare compete complain complete
computer concern concert condition conference confidence conflict congress connect
consider constant contact contain content contest context continue contract
contrast control convenient conversation convert convince cookie cooking copper
cornflower corporate correct cottage council country courage cousin coverage
creative creature cricket criminal critical crossing crystal culture curious
current curtain customer damage dancer danger daughter daylight deadline debate
december decision declare decline decorate decrease dedicate defect defense
define degree delicate deliver demand democracy dentist department departure
describe desert deserve design despite dessert destination detail develop device
diagram dialogue diamond dictionary different difficult digital dinner dinosaur
direction directly director disagree disappear disaster discipline discount
discover discuss disease display distance distinct district divide division
doctor document dolphin domestic doorway double download downtown dragon dramatic
drawing dream dress drink drive driver during eagle early earthquake eastern
economy edition educate effect effort either election electronic element elephant
elevator eleven emergency emotion emperor employee enable energy engage engine
engineer english enjoy enormous enough enterprise entrance envelope equipment
escape especial essential establish estimate evening event evidence exactly
examine example excellent except exchange excited execute exercise exhibit exist
expand expect expense expensive experience experiment expert explain explore
express extend external extreme fabric factory failure faithful familiar family
famous fantasy fashion favorite feature february federal festival fiction
fifteen figure filter finance finger finish firefighter fireplace fireworks
fishing fitness flavor flexible flight floating flower follow football foreign
forest forever forget forgive formal fortune forward foundation fountain
fraction freedom friday friendly friendship frozen fruit garden general generous
gentle genuine geography gesture giant giraffe glacier glorious golden government
gradual graduate grammar grateful gravity great grocery ground group growing
guarantee guardian guitar habit habitat hammer handle happen happiness harbor
harvest health heart heavy height helicopter helpful history hobby holiday
holiday hollow honest horizon hospital hotel however hundred hungry husband
identify imagine immediate impact import improve include increase indeed
independent indicate individual industry infant inflation influence inform
initial innocent inquiry insect insert inside insight inspire install instance
instead institute instruct insurance integer intelligent interest interior
internal internet interpret interview introduce invent invest investigate island
jacket january jewelry journey judgment jungle junior justice kitchen knowledge
language lantern laptop later laugh laundry lawyer leader league learning leather
leave lecture legal legend leisure lemon length lesson letter lettuce level
library license lifetime lighting limited liquid listen literal literature
lobster local located lonely losing machine magazine magnet maintain major
manage manager manner mansion manual marble march margin marine market marriage
master material mathematics matter maximum meadow measure medical medicine
meeting melody member memory mention merchant message metal method middle
midnight million mineral minimum minute miracle mirror mission mistake mixture
mobile modern moment monday money monitor monkey morning mortgage mother motion
motorcycle mountain mouse mouth movie museum music mystery napkin narrow nation
national natural nature nearby necessary negative neighbor nervous network
neutral newspaper nickname night nineteen ninety nitrogen nobody nonsense
normally northern nothing notice notion november nuclear number object observe
obtain obvious occasion occupy october offense office official olive operate
opinion opponent option orange orchard orchestra ordinary organic organize
original outdoor outside overcome overlook oxygen package painting palace
pancake panda paper parade parent parking parliament partner passage passenger
passion passport patient pattern pause peaceful peanut pencil people pepper
perfect perform perhaps period permanent permit person personal picture pigeon
pillow pilot pioneer planet plastic please pleasure plenty pocket poetry police
policy polite popular portion portrait position positive possible potato
pottery powder powerful practice praise precious predict prefer prepare present
president pressure pretty prevent previous primary prince princess principal
printer priority prison private prize problem process produce product professor
profile program project promise promote proof property propose protect protest
proud provide province psychology public publish pudding pumpkin purchase
purpose puzzle quality quantity quarter question quickly quiet quilt rabbit
racket radio railroad rainbow random rather reach reaction reading reality
realize reason receive recent recipe recognize recommend record recover reduce
reflect reform refuse regard region register regular reject relate relax release
relief remain remember remind removal repeat replace report represent require
rescue research reserve resident resist resource respect respond response
restaurant result retire return reveal revenue reverse review reward rhythm
ribbon riches riding river rocket romantic rooster routine rubber running
safety salad salmon sandwich satisfy saturday sausage saving saying scenery
schedule school science scissors screen sculpture search season second secret
section secure segment select senior sense sentence separate september sequence
series serious service session setting seven several severe shadow shallow
shelter sheriff shining shipment shopping shoulder shower signal silence silver
similar simple single sister situation sixteen skating skill society software
soldier solution somebody something somewhat southern special species specific
spelling sponsor spring square stadium station statue stomach storage storm
story straight strange strategy strawberry stream street strength stretch strike
string strong struggle student studio studying subject submit succeed success
sudden suffer suggest suitable summer sunset supply support suppose surface
surgeon surgery surprise surround survey survive suspect sweater swimming switch
symbol system table tablet tackle talent target teacher technology telephone
television temperature temporary tension terminal terrible territory theater
theory therefore thirteen thirty thousand through thunder thursday ticket
timber together tomato tomorrow tonight toothbrush totally tourist toward
tracking tradition traffic tragedy trainer translate transport travel treasure
treatment triangle tribute trouble trumpet tuesday tunnel turkey turtle twelve
twenty typical umbrella unable uncle understand uniform unique united universe
university unless unusual update upgrade upper upset urban useful usual vacation
valley valuable vanilla vegetable vehicle velocity venture version vertical
veteran victory village vinegar vintage violent visible visitor vitamin volume
volunteer voyage waiting walking wallet walnut warehouse warning washing
watching waterfall weather website wedding wednesday weekend welcome western
wherever whether whisper willing window winter wisdom without wonder wonderful
wooden worker workshop worried writing yesterday yourself youthful
accomplishment acknowledge advertisement afternoon airport alphabet ambulance
amusement announcement apartment appointment arrangement atmosphere attention
attraction automatic basketball bathroom beautiful beginning believe benefit
beverage breakfast briefcase brilliant broadcast building butterfly calculate
calendar campaign celebrate ceremony challenge championship character charitable
cheerful chemistry chocolate church cigarette cinnamon classroom clockwise
colleague collection comfortable commercial commission commitment communicate
community comparison competition complaint completely concentration condition
confidence conference connection consequence conservation construction
conversation cooperation corporation correction courage creation creative
creature criminal criticism crossing cucumber curiosity customer daughter
daylight december decision decorate dedication definition deliverable democracy
demonstrate department departure description destination determination
development dictionary difference direction discovery discussion dishwasher
distinguish earthquake education electrician electronic elementary elevator
emergency employment encouragement encyclopedia engagement enjoyment enterprise
entertainment enthusiasm environment equality equipment especially essential
establish evening everybody evolution examination example exchange excitement
exclusive exercise exhibition existence expensive experience experiment
explanation exploration expression extraordinary extremely facility familiar
fantastic favorite february festival fireplace firefighters fisherman
foundation friendship generation gentleman geography government grandfather
grandmother grapefruit greenhouse guarantee happiness hardware headquarters
helicopter highlight historian history holiday hospital housework however
huckleberry hurricane hydrogen imagination immediately importance impossible
impression improvement incredible independence independent individual
information ingredient inspection instruction instrument intelligence
interesting international interview introduction invitation irrigation
jacket january judgment knowledge laboratory landscape language laundry
leadership learning leather lecture lemonade lettuce library lighthouse
lightning literature lollipop magazine magnetic magnificent management
manufacture marketing marmalade mathematics meaningful measurement mechanical
mechanism medicine meditation membership memorable microphone microscope
microwave millionaire miniature minister ministry molecule monday monitor
monument motivation motorcycle mountain mushroom mystery narrative national
navigation necessary neighborhood newspaper nightmare nineteen nitrogen
noon october opportunity orchestra organization original ornament outdoors
overcome overlook oxygen package parachute paragraph parliament participant
particular partnership passenger patience peaceful percentage performance
permanent permission personality perspective pineapple planet planning
plastic playground pleasure political pollution population portable portrait
position positive possible practical precious prediction preference preparation
prescription presentation president pressure prevention primarily principal
priority prisoner probably problem procedure production profession professor
program progress projector promise property proposal protection province
psychology publication pumpkin purchase quality quantity quarter question
quickly quietly rainbow reaction reading reality receiver recognition
recommend recording rectangle recycle reflection refrigerator regional
register relationship relative release remain remember reminder removal
repeated represent requirement rescue research reserve resident resistance
resource respect restaurant retirement reunion reveal revenue reverse
revision ribbon routine sandwich satisfaction saturday scholarship science
scissors sculpture secretary security selection sentence september serious
service seventeen several shelter shipment shopping shoulder signature
situation sixteen skeleton snowflake software soldier solution something
southern special speech spelling sponsor sportsman stadium staircase
stomach storage strawberry strength student studio subject submarine
substance succeed success suddenly suffering suggest suitable summary
summer sunlight sunshine supper surface surgeon surgery surprise surround
survival sweater swimming symbol system table talent teacher technology
telephone telescope television temperature temporary tension terminal
terrible territory theater thirteen thought thousand thunder ticket
together tomorrow tonight tornado tourist tournament tradition traffic
transfer transport treasure treatment triangle tribute trouble trumpet
tuesday tunnel turkey turtle twenty typical umbrella understand uniform
universe university unusual upgrade useful vacation vegetable vehicle
velocity version vertical veteran victory village vinegar vintage violent
visitor vitamin volume volunteer waiting walking walnut warehouse warning
washing watching waterfall weather website wedding wednesday weekend
welcome western wherever whisper willing window winter wisdom wonderful
wooden worker workshop worried writing yesterday yourself youthful
zucchini
""".split()


# --------------------------------------------------------------------------
# dictionary
# --------------------------------------------------------------------------

def app_dir():
    """The folder holding words.txt and saved puzzles.

    Inside a packaged .exe __file__ points at a temporary unpack folder, so
    use the folder the .exe itself lives in.
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def is_allowed(word, profanity):
    """True when the word survives the word filter."""
    if profanity == "only":
        return word in SWEAR_WORDS
    if profanity == "all":
        return True
    return word not in BLOCKED


def swear_words(limit):
    """The swear-word vocabulary, MIN_LEN..limit letters."""
    return sorted({word for word in SWEAR_WORDS
                   if word.isalpha() and MIN_LEN <= len(word) <= limit})


def clean_words(lines, limit, profanity="filter"):
    """Lowercase, keep only plain 4..limit letter words, remove duplicates."""
    seen = set()
    for raw in lines:
        word = raw.strip().lower()
        if (word.isalpha() and MIN_LEN <= len(word) <= limit
                and is_allowed(word, profanity)):
            seen.add(word)
    return sorted(seen)


def read_word_file(path: Path, limit: int, profanity="filter"):
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    return clean_words(text.splitlines(), limit, profanity)


def load_dictionary(explicit_path, limit: int, script_dir: Path,
                    profanity="filter"):
    if explicit_path:
        words = read_word_file(Path(explicit_path), limit, profanity)
        if not words:
            sys.exit(f"No usable words of {MIN_LEN}-{limit} letters found in {explicit_path}")
        return words, Path(explicit_path)

    local = script_dir / "words.txt"
    for path in (local, Path("/usr/share/dict/words")):
        if path.is_file():
            words = read_word_file(path, limit, profanity)
            if words:
                return words, path

    cache = script_dir / "words.txt"
    print("No dictionary found locally - downloading a word list ...")
    try:
        with urllib.request.urlopen(DICT_URL, timeout=30) as response:
            text = response.read().decode("utf-8", "replace")
        words = clean_words(text.splitlines(), limit, profanity)
        if words:
            try:
                cache.write_text("\n".join(words) + "\n", encoding="utf-8")
                print(f"Saved dictionary to {cache}")
            except OSError:
                pass
            return words, cache
    except Exception as exc:  # offline, blocked, typo in the URL ...
        print(f"  download failed ({exc})")

    print("Using the built-in word list instead.")
    return clean_words(FALLBACK_WORDS, limit, profanity), None


# --------------------------------------------------------------------------
# puzzle building
# --------------------------------------------------------------------------

class WordSource:
    """Hands out words without repeating them until the whole list is used up.

    A book keeps one of these per word list (the dictionary, or each category),
    so a run of pages never prints the same word twice while the list lasts.
    """

    def __init__(self, words, rng):
        self.rng = rng
        self.all = list(words)
        self.bag = list(words)
        self.rng.shuffle(self.bag)
        self.seen = set()      # words this book has already printed
        self.repeats = 0       # words printed again because the list ran out

    def _refill(self):
        """Start over, but only once every word in the list has been used.

        The bag is ordered so untouched words are taken first, which keeps
        repeats to the minimum when a small list has to be reused.
        """
        self.bag = list(self.all)
        self.rng.shuffle(self.bag)
        self.bag.sort(key=lambda word: word in self.seen, reverse=True)

    def _pop(self, low, high, first_letters, chosen):
        """Take one unused word of that length, avoiding easy mix-ups."""
        for index in range(len(self.bag) - 1, -1, -1):
            word = self.bag[index]
            if not (low <= len(word) <= high):
                continue
            if first_letters is not None and word[0] in first_letters:
                continue
            # "star" next to "stars" in one puzzle is just confusing.
            if any(word in other or other in word for other in chosen):
                continue
            self.bag.pop(index)
            return word
        return None


    def _draw(self, count, limit, top_heavy):
        """Choose a page of words from whatever is left in the bag."""
        if top_heavy:
            quotas = [
                (round(count * 0.55), 10, limit),
                (round(count * 0.30), 8, 9),
                (count, MIN_LEN, limit),   # fill up if a quota ran short
            ]
        else:
            quotas = [
                (round(count * 0.35), 9, limit),
                (round(count * 0.35), 7, 8),
                (count, 4, 6),
                (count, MIN_LEN, limit),   # fill up if a quota ran short
            ]
        chosen = []
        first_letters = set()
        for quota, low, high in quotas:
            taken = 0
            while taken < quota and len(chosen) < count:
                word = self._pop(low, high, first_letters, chosen)
                if word is None:
                    break
                chosen.append(word)
                first_letters.add(word[0])
                taken += 1

        # Small categories run out of different starting letters, so top up.
        while len(chosen) < count:
            word = self._pop(MIN_LEN, limit, None, chosen)
            if word is None:
                break
            chosen.append(word)
        return chosen

    def take(self, count, limit, top_heavy=False):
        """Choose one page of words, never one this book has already used."""
        chosen = self._draw(count, limit, top_heavy)
        if len(chosen) < max(3, count // 2) and len(self.all) >= 3:
            # Not enough left for a decent page: start the list over rather
            # than print a puzzle with a handful of words in it.
            self._refill()
            chosen = self._draw(count, limit, top_heavy)
        for word in chosen:
            if word in self.seen:
                self.repeats += 1
            else:
                self.seen.add(word)
        return chosen


def find_spot(grid, word, dirs, rng):
    """Return (score, row, col, drow, dcol) for the best placement, or None."""
    size = len(grid)
    best_score = -1
    candidates = []
    for drow, dcol in dirs:
        for row in range(size):
            for col in range(size):
                end_row = row + drow * (len(word) - 1)
                end_col = col + dcol * (len(word) - 1)
                if not (0 <= end_row < size and 0 <= end_col < size):
                    continue
                score = 0
                fits = True
                for i, letter in enumerate(word):
                    cell = grid[row + drow * i][col + dcol * i]
                    if cell:
                        if cell != letter:
                            fits = False
                            break
                        score += 1
                if not fits:
                    continue
                if score > best_score:
                    best_score = score
                    candidates = [(score, row, col, drow, dcol)]
                elif score == best_score:
                    candidates.append((score, row, col, drow, dcol))
    if not candidates:
        return None
    return rng.choice(candidates)


def find_snake(grid, word, dirs, rng, budget=1200):
    """Walk a path that turns corners while spelling word; cells or None."""
    size = len(grid)
    nodes = [budget]
    starts = [(row, col) for row in range(size) for col in range(size)]
    rng.shuffle(starts)

    def walk(row, col, index, cells, used):
        if index == len(word):
            return cells
        options = []
        for drow, dcol in dirs:
            nxt = (row + drow, col + dcol)
            if not (0 <= nxt[0] < size and 0 <= nxt[1] < size):
                continue
            if nxt in used:
                continue
            letter = grid[nxt[0]][nxt[1]]
            if letter and letter != word[index]:
                continue
            options.append(nxt)
        rng.shuffle(options)
        for nxt in options:
            nodes[0] -= 1
            if nodes[0] <= 0:
                return None
            used.add(nxt)
            cells.append(nxt)
            found = walk(nxt[0], nxt[1], index + 1, cells, used)
            if found is not None:
                return found
            cells.pop()
            used.discard(nxt)
        return None

    for row, col in starts:
        letter = grid[row][col]
        if letter and letter != word[0]:
            continue
        nodes[0] -= 1
        if nodes[0] <= 0:
            return None
        found = walk(row, col, 1, [(row, col)], {(row, col)})
        if found is not None:
            return found
    return None


def build_grid(size, items, dirs, rng, filler=FILLER, snakes=False):
    """Lay every item into a filled grid. Returns None if one won't fit.

    With snakes on, words may wander and turn corners; those placements carry
    the cell path as a sixth element so the answer key can outline the shape.
    """
    grid = [[""] * size for _ in range(size)]
    placements = []
    for item in sorted(items, key=len, reverse=True):
        cells = None
        snaked = False
        if snakes and len(item) > 3 and rng.random() < SNAKE_CHANCE:
            cells = find_snake(grid, item, dirs, rng)
            snaked = cells is not None
        if cells is None:
            spot = find_spot(grid, item, dirs, rng)
            if spot is not None:
                _, row, col, drow, dcol = spot
                cells = [(row + drow * step, col + dcol * step)
                         for step in range(len(item))]
            elif snakes:
                cells = find_snake(grid, item, dirs, rng)
                snaked = cells is not None
        if cells is None:
            return None
        for step, (row, col) in enumerate(cells):
            grid[row][col] = item[step]
        row, col = cells[0]
        nrow, ncol = cells[1] if len(cells) > 1 else cells[0]
        placement = (item, row, col, nrow - row, ncol - col)
        placements.append(placement + (cells,) if snaked else placement)

    for row in grid:
        for col, letter in enumerate(row):
            if not letter:
                row[col] = rng.choice(filler)
    return grid, placements


def make_puzzle(size, source, count, dirs, rng, top_heavy=False, snakes=False):
    """Try a few times to build a puzzle; shrink it if the grid is crowded."""
    attempts = 0
    while count >= 3 and attempts < 400:
        words = source.take(count, min(MAX_LEN, size), top_heavy)
        if len(words) < 3:
            break
        for _ in range(12):
            attempts += 1
            puzzle = build_grid(size, words, dirs, rng, FILLER, snakes=snakes)
            if puzzle is not None:
                return puzzle
        count -= 1
    raise RuntimeError("could not fit the words into the grid - "
                       "try a larger --size or a smaller --words")


# --------------------------------------------------------------------------
# colour
# --------------------------------------------------------------------------

# Strong, dark inks: letters stay readable on paper and in grayscale.
INK_COLORS = [
    (0.70, 0.07, 0.11),   # crimson
    (0.06, 0.21, 0.56),   # navy
    (0.07, 0.38, 0.15),   # forest
    (0.42, 0.11, 0.54),   # violet
    (0.55, 0.28, 0.02),   # brown
    (0.00, 0.35, 0.39),   # teal
    (0.62, 0.16, 0.32),   # wine
    (0.22, 0.28, 0.05),   # olive
]
BLACK = (0.0, 0.0, 0.0)

# Printed at the bottom of every page.
CREDIT = ("MadeBySaints \u00a9 2026  \u2022  Boardhydra.com  "
          "\u2022  play.crownsworn.games")


def ink(index):
    """A dark colour that stays readable for letters and headings."""
    return INK_COLORS[index % len(INK_COLORS)]


def soften(color, amount=0.6):
    """Lighten a colour for rules and frames - never for letters."""
    return tuple(channel + (1.0 - channel) * amount for channel in color)


def letter_ink(row, col, seed=0):
    """A scrambled ink for one cell, so colours never fall into stripes."""
    value = (row + 1) * 374761393 + (col + 1) * 668265263 + seed * 2654435761
    value = (value ^ (value >> 13)) * 1274126177
    value ^= value >> 16
    return ink(value % len(INK_COLORS))


# --------------------------------------------------------------------------
# drawing
# --------------------------------------------------------------------------

def draw_header(c, number, total, instruction, title="WORD FIND",
                right="Large Print", category=None, colorize=False,
                enabled=True):
    """Title, page number, level and the one-line instruction on the sheet."""
    top = PAGE_H - MARGIN
    if not enabled:      # plain page: no title band, the grid starts at the top
        return top
    main = ink(number) if colorize else BLACK
    c.setFillColorRGB(*main)
    c.setFont("Helvetica-Bold", 27 if len(title) <= 18 else 22)
    c.drawCentredString(PAGE_W / 2, top - 24, title)

    c.setFillColorRGB(*(ink(number + 2) if colorize else BLACK))
    c.setFont("Helvetica", 10.5)
    label = f"Puzzle {number} of {total}"
    if category:
        label += f" - {category.title()}"
    c.drawString(MARGIN, top - 44, label)
    c.drawRightString(PAGE_W - MARGIN, top - 44, right)
    c.setStrokeColorRGB(*(soften(main, 0.4) if colorize else BLACK))
    c.setLineWidth(1.2)
    c.line(MARGIN, top - 50, PAGE_W - MARGIN, top - 50)

    c.setFillColorRGB(*main)
    c.setFont("Helvetica", 11)
    c.drawCentredString(PAGE_W / 2, top - 68, instruction)
    return top - 84


def draw_footer(c, text, colorize=False, credit=True, enabled=True):
    if not enabled:
        return
    c.setFillColorRGB(*(ink(2) if colorize else BLACK))
    c.setFont("Helvetica", 9)
    c.drawCentredString(PAGE_W / 2, MARGIN * 0.75, text)
    if credit:
        c.setFillColorRGB(*(ink(1) if colorize else BLACK))
        c.setFont("Helvetica", 8)
        c.drawCentredString(PAGE_W / 2, MARGIN * 0.40, CREDIT)


def page_layout(size, word_count, header_height=84.0):
    """Work out cell size and word-list rows so everything fits on the page."""
    content_w = PAGE_W - 2 * MARGIN
    columns = 4 if word_count > 18 else 3 if word_count > 8 else 2
    rows = -(-word_count // columns)
    line_height = 23.0
    list_height = 26.0 + rows * line_height
    gap = 24.0
    grid_top = PAGE_H - MARGIN - header_height
    grid_room = grid_top - (MARGIN + list_height + gap)
    cell = min(content_w / size, grid_room / size, 34.0)
    return {
        "cell": cell,
        "columns": columns,
        "rows": rows,
        "line_height": line_height,
        "list_height": list_height,
        "grid_top": grid_top,
        "grid_left": (PAGE_W - cell * size) / 2,
        "grid_size": cell * size,
        "gap": gap,
        "word_font": 15.0,
    }


def draw_grid(c, grid, layout, placements=None, colorize=False, color_seed=0):
    size = len(grid)
    cell = layout["cell"]
    left = layout["grid_left"]
    top = layout["grid_top"]
    bottom = top - cell * size

    if placements:      # answer key: snake trails sit under the letters
        _draw_snake_trails(c, placements, layout)

    font = cell * 0.66
    c.setFont("Helvetica-Bold", font)
    for row in range(size):
        for col in range(size):
            c.setFillColorRGB(*(letter_ink(row, col, color_seed) if colorize
                                else BLACK))
            cx = left + (col + 0.5) * cell
            cy = top - (row + 0.5) * cell
            c.drawCentredString(cx, cy - font * 0.34, grid[row][col].upper())

    c.setLineWidth(0.6)
    for i in range(1, size):
        c.setStrokeColorRGB(*(soften(ink(i), 0.55) if colorize else BLACK))
        x = left + i * cell
        c.line(x, top, x, bottom)
        y = top - i * cell
        c.line(left, y, left + cell * size, y)
    c.setLineWidth(2.2 if colorize else 1.8)
    c.setStrokeColorRGB(*(ink(1) if colorize else BLACK))
    c.rect(left, bottom, cell * size, cell * size, stroke=1, fill=0)
    if placements:       # answer key: ring each answer over the finished grid
        _draw_word_rings(c, placements, layout)
    return bottom


def draw_item_list(c, items, layout, grid_bottom, label,
                   sort_key=None, colorize=False):
    """Print the words (or numbers) under the grid in columns."""
    left = MARGIN
    content_w = PAGE_W - 2 * MARGIN
    columns = layout["columns"]
    column_w = content_w / columns
    line_height = layout["line_height"]

    y = grid_bottom - layout["gap"] - 14
    c.setFillColorRGB(*(ink(1) if colorize else BLACK))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(left, y, label)
    c.setStrokeColorRGB(*(soften(ink(1), 0.45) if colorize else BLACK))
    c.setLineWidth(0.8)
    c.line(left, y - 7, left + content_w, y - 7)

    items = sorted(items, key=sort_key or str.upper)
    # Shrink a little only when a long item is wider than its column.
    font = layout["word_font"]
    widest = max(stringWidth(text, "Helvetica-Bold", font) for text in items)
    room = column_w - 12
    if widest > room:
        font = max(9.0, font * room / widest)

    c.setFont("Helvetica-Bold", font)
    for index, text in enumerate(items):
        col = index // layout["rows"]
        row = index % layout["rows"]
        x = left + col * column_w
        y_pos = y - 24 - row * line_height
        c.setFillColorRGB(*(ink(index) if colorize else BLACK))
        c.drawString(x, y_pos, text)


# --------------------------------------------------------------------------
# skill levels
# --------------------------------------------------------------------------

FORWARD_DIRS = ((0, 1), (1, 0), (1, 1), (1, -1))   # no backwards words
LEVELS = ("easy", "medium", "hard", "expert")
DIRS_BY_LEVEL = {
    "easy": EASY_DIRS,
    "medium": FORWARD_DIRS,
    "hard": ALL_DIRS,
    "expert": ALL_DIRS,
}

TYPE_NAMES = {
    "word": "Word Find",
    "number": "Number Search",
    "crossword": "Crossword",
    "sudoku": "Sudoku",
}

WORD_LEVELS = {
    "easy":   {"size": 10, "words": 8},
    "medium": {"size": 14, "words": 12},
    "hard":   {"size": 16, "words": 18},
    "expert": {"size": 18, "words": 24},
}

NUMBER_LEVELS = {
    "easy":   {"size": 10, "count": 10, "digits": (2, 3)},
    "medium": {"size": 14, "count": 12, "digits": (3, 4)},
    "hard":   {"size": 16, "count": 14, "digits": (3, 5)},
    "expert": {"size": 18, "count": 20, "digits": (4, 6)},
}

CROSSWORD_LEVELS = {
    "easy":   {"words": 7,  "length": (3, 6),  "side": 11},
    "medium": {"words": 9,  "length": (4, 8),  "side": 13},
    "hard":   {"words": 11, "length": (5, 11), "side": 15},
    "expert": {"words": 15, "length": (6, 13), "side": 17},
}

SUDOKU_CLUES = {"easy": 40, "medium": 32, "hard": 26, "expert": 23}

DIRECTION_MODES = {
    "level": None,              # follow the skill level
    "all": ALL_DIRS,
    "forward": FORWARD_DIRS,
    "no-diagonals": HV_DIRS,
    "across-down": EASY_DIRS,
}

DIRECTION_CHOICES = (
    ("level", "Use the skill level"),
    ("all", "Every direction"),
    ("forward", "No backward words"),
    ("no-diagonals", "No diagonals (across, down, either way)"),
    ("across-down", "Across and down only, no reverse"),
)


def dirs_for(level, direction="level"):
    """Directions to use: an explicit choice wins over the skill level."""
    chosen = DIRECTION_MODES.get(direction)
    return chosen if chosen else DIRS_BY_LEVEL[level]


def instruction_for(kind, level, direction="level", snakes=False):
    """The one-line rule printed on the sheet, matching what was generated."""
    dirs = set(dirs_for(level, direction))
    noun = "Words" if kind == "word" else "Numbers"
    if dirs <= set(EASY_DIRS):
        rule = f"{noun} run across and down only."
    elif dirs <= set(HV_DIRS):
        rule = f"{noun} run across and down, in either direction."
    elif dirs <= set(FORWARD_DIRS):
        rule = f"{noun} run across, down and diagonally, never backwards."
    else:
        rule = f"{noun} can run any way, even backwards."
    if snakes:
        rule += " Some turn corners."
    return f"Find each {kind}. {rule}"


# --------------------------------------------------------------------------
# number search
# --------------------------------------------------------------------------

DIGITS = "0123456789"


def random_numbers(count, low, high, rng, used=None):
    """Unique digit strings, none of them contained in another."""
    chosen = []

    for _ in range(5000):
        if len(chosen) == count:
            break
        length = rng.randint(low, high)
        text = str(rng.randint(1, 9))
        text += "".join(str(rng.randint(0, 9)) for _ in range(length - 1))
        if text in chosen or (used and text in used):
            continue
        if any(text in other or other in text for other in chosen):
            continue
        chosen.append(text)
    return chosen


def make_number_search(size, count, span, dirs, rng, snakes=False, used=None):
    """Lay a set of numbers into a digit grid, word-find style."""
    while count >= 3:
        numbers = random_numbers(count, span[0], span[1], rng, used)
        if len(numbers) < 3:
            raise RuntimeError("ran out of new numbers for another page - "
                               "make fewer pages")
        for _ in range(12):
            built = build_grid(size, numbers, dirs, rng, DIGITS,
                               snakes=snakes)
            if built is not None:
                if used is not None:
                    used.update(text for text, *_ in built[1])
                return built
        count -= 1
    raise RuntimeError("could not fit the numbers into the grid")


# --------------------------------------------------------------------------
# sudoku
# --------------------------------------------------------------------------

SUDOKU_FULL = sum(1 << value for value in range(1, 10))


def _sudoku_fill(rng):
    """Build one complete, valid 9 x 9 solution."""
    grid = [[0] * 9 for _ in range(9)]
    rows = [0] * 9
    cols = [0] * 9
    boxes = [0] * 9

    def place(index):
        if index == 81:
            return True
        row, col = divmod(index, 9)
        box = (row // 3) * 3 + col // 3
        free = SUDOKU_FULL & ~(rows[row] | cols[col] | boxes[box])
        digits = [value for value in range(1, 10) if free & (1 << value)]
        rng.shuffle(digits)
        for value in digits:
            bit = 1 << value
            rows[row] |= bit
            cols[col] |= bit
            boxes[box] |= bit
            grid[row][col] = value
            if place(index + 1):
                return True
            rows[row] ^= bit
            cols[col] ^= bit
            boxes[box] ^= bit
            grid[row][col] = 0
        return False

    if not place(0):
        raise RuntimeError("could not build a sudoku solution")
    return grid


def _sudoku_count(grid, limit=2):
    """Count solutions, stopping at limit (used to keep puzzles unique)."""
    rows = [0] * 9
    cols = [0] * 9
    boxes = [0] * 9
    empties = []
    for row in range(9):
        for col in range(9):
            value = grid[row][col]
            bit = 1 << value if value else 0
            rows[row] |= bit
            cols[col] |= bit
            boxes[(row // 3) * 3 + col // 3] |= bit
            if not value:
                empties.append((row, col))
    found = 0

    def search():
        nonlocal found
        if not empties:
            found += 1
            return found >= limit
        best_index = -1
        best_mask = 0
        best_count = 10
        for index, (row, col) in enumerate(empties):
            box = (row // 3) * 3 + col // 3
            mask = SUDOKU_FULL & ~(rows[row] | cols[col] | boxes[box])
            options = mask.bit_count()
            if options < best_count:
                best_count = options
                best_index = index
                best_mask = mask
                if options <= 1:
                    break
        if best_count == 0:
            return False
        row, col = empties.pop(best_index)
        box = (row // 3) * 3 + col // 3
        mask = best_mask
        while mask:
            bit = mask & -mask
            mask ^= bit
            value = bit.bit_length() - 1
            rows[row] |= bit
            cols[col] |= bit
            boxes[box] |= bit
            grid[row][col] = value
            done = search()
            grid[row][col] = 0
            rows[row] ^= bit
            cols[col] ^= bit
            boxes[box] ^= bit
            if done:
                empties.insert(best_index, (row, col))
                return True
        empties.insert(best_index, (row, col))
        return False

    search()
    return found


def make_sudoku(level, rng):
    """Make a 9 x 9 puzzle with one solution and the level's clue count."""
    target = SUDOKU_CLUES[level]
    best = None
    for _ in range(8):
        puzzle = _sudoku_fill(rng)
        solved = [row[:] for row in puzzle]
        spots = [(row, col) for row in range(9) for col in range(9)]
        rng.shuffle(spots)
        given = 81
        for row, col in spots:
            if given <= target:
                break
            saved = puzzle[row][col]
            puzzle[row][col] = 0
            if _sudoku_count([line[:] for line in puzzle], 2) != 1:
                puzzle[row][col] = saved
            else:
                given -= 1
        if best is None or given < best[0]:
            best = (given, puzzle, solved)
        if given <= target + 1:
            break
    return best[1], best[2]


def draw_sudoku(c, number, total, level, puzzle, colorize=False, chrome=True):
    top = draw_header(
        c, number, total,
        "Fill every row, column and 3 x 3 box with the digits 1 to 9.",
        title="SUDOKU", right=level.title(), colorize=colorize,
        enabled=chrome)

    room = top - 14 - (MARGIN + 24)
    cell = min((PAGE_W - 2 * MARGIN) / 9, room / 9, 54.0)
    side = cell * 9
    left = (PAGE_W - side) / 2
    grid_top = top - 14 - max(0.0, (room - side) / 2)
    bottom = grid_top - side

    c.setFont("Helvetica-Bold", cell * 0.56)
    for row in range(9):
        for col in range(9):
            value = puzzle[row][col]
            if not value:
                continue
            c.setFillColorRGB(*(ink(value) if colorize else BLACK))
            cx = left + (col + 0.5) * cell
            cy = grid_top - (row + 0.5) * cell
            c.drawCentredString(cx, cy - cell * 0.19, str(value))

    c.setLineWidth(0.7)
    c.setStrokeColorRGB(*(soften(ink(1), 0.6) if colorize else BLACK))
    for i in range(1, 9):
        x = left + i * cell
        c.line(x, bottom, x, grid_top)
        y = grid_top - i * cell
        c.line(left, y, left + side, y)

    c.setLineWidth(2.0)
    c.setStrokeColorRGB(*(ink(1) if colorize else BLACK))
    for i in (3, 6):
        x = left + i * cell
        c.line(x, bottom, x, grid_top)
        y = grid_top - i * cell
        c.line(left, y, left + side, y)

    c.setLineWidth(2.8)
    c.setStrokeColorRGB(*(ink(1) if colorize else BLACK))
    c.rect(left, bottom, side, side, stroke=1, fill=0)


# --------------------------------------------------------------------------
# crossword
# --------------------------------------------------------------------------

def wrap_text(text, font, size, width):
    """Break a line of text to fit in width, on word boundaries."""
    words = text.split()
    if not words:
        return [""]
    lines = []
    line = words[0]
    for word in words[1:]:
        trial = f"{line} {word}"
        if stringWidth(trial, font, size) <= width:
            line = trial
        else:
            lines.append(line)
            line = word
    lines.append(line)
    return lines


def _crossword_fits(cells, word, row, col, drow, dcol):
    """How many letters a placement shares, or 0 if it is not allowed."""
    length = len(word)
    if (row - drow, col - dcol) in cells:
        return 0
    if (row + drow * length, col + dcol * length) in cells:
        return 0
    sideways = (dcol, drow)   # across -> up/down, down -> left/right
    shared = 0
    for index, letter in enumerate(word):
        r = row + drow * index
        c = col + dcol * index
        have = cells.get((r, c))
        if have is not None:
            if have != letter:
                return 0
            shared += 1
        elif ((r + sideways[0], c + sideways[1]) in cells
              or (r - sideways[0], c - sideways[1]) in cells):
            return 0   # would make a stray two-letter word
    return shared


def _crossword_box(box, row, col, drow, dcol, length):
    last_r = row + drow * (length - 1)
    last_c = col + dcol * (length - 1)
    return (min(box[0], row, last_r), max(box[1], row, last_r),
            min(box[2], col, last_c), max(box[3], col, last_c))


def _crossword_options(cells, word, box, side):
    """Every legal crossing for a word, as (score, row, col, drow, dcol)."""
    seen = set()
    options = []
    length = len(word)
    for (row, col), letter in cells.items():
        for index, want in enumerate(word):
            if want != letter:
                continue
            for drow, dcol in ((0, 1), (1, 0)):
                start_r = row - drow * index
                start_c = col - dcol * index
                key = (start_r, start_c, drow, dcol)
                if key in seen:
                    continue
                seen.add(key)
                shared = _crossword_fits(cells, word, start_r, start_c,
                                         drow, dcol)
                if not shared:
                    continue
                new_box = _crossword_box(box, start_r, start_c, drow, dcol,
                                         length)
                width = new_box[3] - new_box[2] + 1
                height = new_box[1] - new_box[0] + 1
                if width > side or height > side:
                    continue
                options.append((shared * 100 - width * height,
                                start_r, start_c, drow, dcol))
    return options


def build_crossword(entries, side, target, rng):
    """Interlock answers into a crossword. Returns (cells, placed)."""
    best = None
    for _ in range(14):
        pool = list(entries)
        rng.shuffle(pool)
        pool = pool[:max(24, target * 4)]
        pool.sort(key=lambda item: len(item[0]), reverse=True)
        word, clue = pool.pop(rng.randrange(min(5, len(pool))))
        cells = {(0, index): letter for index, letter in enumerate(word)}
        placed = [(word, clue, 0, 0, 0, 1)]
        box = (0, 0, 0, len(word) - 1)

        for _ in range(3):
            progress = False
            for candidate in list(pool):
                if len(placed) >= target:
                    break
                word, clue = candidate
                if any(word == other for other, *_ in placed):
                    continue
                options = _crossword_options(cells, word, box, side)
                if not options:
                    continue
                _, row, col, drow, dcol = max(options)
                for index, letter in enumerate(word):
                    cells[(row + drow * index,
                           col + dcol * index)] = letter
                placed.append((word, clue, row, col, drow, dcol))
                box = _crossword_box(box, row, col, drow, dcol, len(word))
                pool.remove(candidate)
                progress = True
            if not progress or len(placed) >= target:
                break

        if best is None or len(placed) > len(best[1]):
            best = (cells, placed, box)
        if len(placed) >= target:
            break
    return best[0], best[1]


def make_crossword(level, rng, profanity="filter", used=None):
    """Build one crossword, avoiding answers this book already printed."""
    settings = CROSSWORD_LEVELS[level]
    low, high = settings["length"]
    pool = [(word, clue) for word, clue in CLUES
            if low <= len(word) <= high
            and is_allowed(word.lower(), profanity)]
    if used is not None:
        fresh = [entry for entry in pool if entry[0] not in used]
        # Only fall back on already-used answers when the clue bank is nearly
        # empty, so a mixed book still gets a full crossword on every page.
        if len(fresh) >= settings["words"] * 2:
            pool = fresh
    rng.shuffle(pool)
    cells, placed = build_crossword(pool, settings["side"], settings["words"],
                                    rng)
    if used is not None:
        used.update(word for word, *_ in placed)
    return cells, placed


def _crossword_numbers(cells):
    """Number the squares, the way a crossword does."""
    rows = [row for row, _ in cells]
    cols = [col for _, col in cells]
    min_r, max_r = min(rows), max(rows)
    min_c, max_c = min(cols), max(cols)
    numbers = {}
    starts = {}
    number = 0
    for row in range(min_r, max_r + 1):
        for col in range(min_c, max_c + 1):
            if (row, col) not in cells:
                continue
            across = ((row, col - 1) not in cells
                      and (row, col + 1) in cells)
            down = ((row - 1, col) not in cells
                    and (row + 1, col) in cells)
            if not (across or down):
                continue
            number += 1
            numbers[(row, col)] = number
            if across:
                starts[(row, col, "A")] = number
            if down:
                starts[(row, col, "D")] = number
    return (min_r, min_c, max_c - min_c + 1, max_r - min_r + 1,
            numbers, starts)


def _crossword_clues(placed, starts):
    across = []
    down = []
    for word, clue, row, col, drow, dcol in placed:
        if dcol:            # across
            across.append((starts[(row, col, "A")], clue))
        else:
            down.append((starts[(row, col, "D")], clue))
    across.sort()
    down.sort()
    return across, down


def _clue_rows(entries, size, width):
    """Clue text, wrapped, as (number, line) pairs."""
    rows = []
    for number, clue in entries:
        lines = wrap_text(clue, "Helvetica", size, width - 22)
        rows.append((str(number), lines[0]))
        for line in lines[1:]:
            rows.append(("", line))
    return rows


def _draw_clue_block(c, heading, rows, x, top, width, font, leading,
                     color=BLACK):
    c.setFillColorRGB(*color)
    c.setFont("Helvetica-Bold", 10.5)
    c.drawString(x, top, heading)
    c.setLineWidth(0.7)
    c.line(x, top - 5, x + width, top - 5)
    y = top - 18
    c.setFillColorRGB(*BLACK)
    for number, text in rows:
        if number:
            c.setFont("Helvetica-Bold", font)
            c.drawRightString(x + 16, y, number)
        c.setFont("Helvetica", font)
        c.drawString(x + 22, y, text)
        y -= leading


def draw_crossword(c, number, total, level, cells, placed, solution=None,
                   colorize=False, chrome=True):
    top = draw_header(
        c, number, total,
        "Fit one letter in each square so every answer matches its clue.",
        title="CROSSWORD", right=level.title(), colorize=colorize,
        enabled=chrome)

    main = ink(number) if colorize else BLACK

    min_r, min_c, width, height, numbers, starts = _crossword_numbers(cells)
    across, down = _crossword_clues(placed, starts)
    content_w = PAGE_W - 2 * MARGIN
    half = content_w / 2 - 14

    choice = None
    for font in (11.5, 11, 10.5, 10, 9.5, 9, 8.5, 8):
        a_rows = _clue_rows(across, font, half)
        d_rows = _clue_rows(down, font, half)
        leading = font * 1.35
        clue_h = 26 + max(len(a_rows), len(d_rows)) * leading
        room = top - 10 - (MARGIN + clue_h + 18)
        cell = min(content_w / width, room / height, 32.0)
        choice = (font, a_rows, d_rows, leading, cell)
        if cell >= 18:
            break
    font, a_rows, d_rows, leading, cell = choice
    cell = max(8.0, cell)

    grid_w = cell * width
    grid_h = cell * height
    left = (PAGE_W - grid_w) / 2
    grid_top = top - 10
    bottom = grid_top - grid_h

    for row in range(height):
        for col in range(width):
            x = left + col * cell
            y = grid_top - (row + 1) * cell
            r = row + min_r
            c_col = col + min_c
            letter = cells.get((r, c_col))
            if letter is None:
                c.setFillColorRGB(*main)
                c.rect(x, y, cell, cell, stroke=0, fill=1)
                continue
            c.setFillColorRGB(1, 1, 1)
            c.rect(x, y, cell, cell, stroke=0, fill=1)
            c.setStrokeColorRGB(*(soften(main, 0.45) if colorize else BLACK))
            c.setLineWidth(0.7)
            c.rect(x, y, cell, cell, stroke=1, fill=0)
            num = numbers.get((r, c_col))
            if num:
                c.setFillColorRGB(*main)
                c.setFont("Helvetica", max(5.5, cell * 0.24))
                c.drawString(x + 2, y + cell - max(6.0, cell * 0.32), str(num))
            if solution:            # answer key: print the answer letter
                ch = solution.get((r, c_col))
                if ch:
                    c.setFillColorRGB(*BLACK)
                    c.setFont("Helvetica-Bold", cell * 0.5)
                    c.drawCentredString(x + cell / 2, y + cell * 0.16,
                                        ch.upper())

    c.setLineWidth(2.0)
    c.setStrokeColorRGB(*main)
    c.rect(left, bottom, grid_w, grid_h, stroke=1, fill=0)

    clue_top = bottom - 24
    c.setFillColorRGB(0, 0, 0)
    _draw_clue_block(c, "ACROSS", a_rows, MARGIN, clue_top, half, font,
                     leading, color=main)
    _draw_clue_block(c, "DOWN", d_rows, MARGIN + half + 28, clue_top, half,
                     font, leading, color=main)


# --------------------------------------------------------------------------
# answer keys
# --------------------------------------------------------------------------

KEY_COLORS = [
    (0.72, 0.10, 0.10),   # red
    (0.09, 0.26, 0.64),   # blue
    (0.04, 0.44, 0.20),   # green
    (0.48, 0.16, 0.60),   # purple
    (0.72, 0.44, 0.02),   # amber
    (0.00, 0.40, 0.44),   # teal
]


def _snake_steps(cells):
    """The one-cell steps a placement takes; more than one means it turns."""
    return {(b[0] - a[0], b[1] - a[1]) for a, b in zip(cells, cells[1:])}


def _draw_snake_trails(c, placements, layout):
    """A thin line in the word's colour through the middle of each cell.

    Following the cell centres keeps turns and diagonal steps obvious, unlike
    an outline of the cells, which only shows where corners meet.
    """
    cell = layout["cell"]
    left = layout["grid_left"]
    top = layout["grid_top"]
    c.saveState()
    c.setLineWidth(max(1.2, cell * 0.13))
    c.setLineCap(1)          # rounded ends
    c.setLineJoin(1)         # rounded corners
    for index, placement in enumerate(placements):
        cells = placement[5] if len(placement) > 5 else None
        if not cells or len(_snake_steps(cells)) < 2:
            continue
        c.setStrokeColorRGB(*KEY_COLORS[index % len(KEY_COLORS)])
        path = c.beginPath()
        for step, (row, col) in enumerate(cells):
            x = left + (col + 0.5) * cell
            y = top - (row + 0.5) * cell
            if step == 0:
                path.moveTo(x, y)
            else:
                path.lineTo(x, y)
        c.drawPath(path, stroke=1, fill=0)
    c.restoreState()


def _draw_word_rings(c, placements, layout):
    """Outline every answer so overlaps stay readable.

    Straight words get a capsule hugging their run of cells (rotated for
    diagonals); turning words are marked by a trail drawn under the letters.
    A dot marks the first letter, so a dense grid can be read without a
    shaded fill.
    """
    cell = layout["cell"]
    left = layout["grid_left"]
    top = layout["grid_top"]

    def centre(row, col):
        return (left + (col + 0.5) * cell, top - (row + 0.5) * cell)

    c.saveState()
    c.setLineWidth(max(1.1, cell * 0.09))
    for index, placement in enumerate(placements):
        text, row, col, drow, dcol = placement[:5]
        cells = placement[5] if len(placement) > 5 else None
        if not text:
            continue
        color = KEY_COLORS[index % len(KEY_COLORS)]
        if cells and len(_snake_steps(cells)) > 1:
            # The trail already marks this one; just show where it starts.
            x0, y0 = centre(*cells[0])
            c.setFillColorRGB(*color)
            c.circle(x0, y0, max(1.5, cell * 0.12), stroke=0, fill=1)
            continue
        if cells:              # a snake that happened to run straight
            row, col = cells[0]
            drow, dcol = next(iter(_snake_steps(cells)), (drow, dcol))
        x0, y0 = centre(row, col)
        x1, y1 = centre(row + (len(text) - 1) * drow,
                        col + (len(text) - 1) * dcol)
        length = math.hypot(x1 - x0, y1 - y0) + cell * 0.90
        thick = cell * 0.90
        c.setStrokeColorRGB(*color)
        c.setFillColorRGB(*color)
        c.saveState()
        c.translate((x0 + x1) / 2, (y0 + y1) / 2)
        c.rotate(math.degrees(math.atan2(y1 - y0, x1 - x0)))
        c.roundRect(-length / 2, -thick / 2, length, thick, thick / 2,
                    stroke=1, fill=0)
        c.restoreState()
        c.circle(x0, y0, max(1.5, cell * 0.12), stroke=0, fill=1)
    c.restoreState()


def draw_word_key(c, key):
    layout = key["layout"]
    grid = key["grid"]
    colorize = key.get("colorize", False)
    chrome = key.get("chrome", True)
    title = (f"WORD FIND: {key['category'].upper()}"
             if key["category"] else "WORD FIND")
    draw_header(c, key["number"], key["total"], key["instruction"],
                title=title, right=key["level"].title(), colorize=colorize,
                enabled=chrome)
    bottom = draw_grid(c, grid, layout, placements=key["placements"],
                       colorize=colorize, color_seed=key["number"])
    draw_item_list(c, [word for word, *_ in key["placements"]], layout,
                   bottom, "W O R D S   T O   F I N D", colorize=colorize)
    draw_footer(c, f"{len(key['placements'])} words - answer key",
                colorize=colorize, credit=False, enabled=chrome)


def draw_number_key(c, key):
    layout = key["layout"]
    colorize = key.get("colorize", False)
    chrome = key.get("chrome", True)
    numbers = [text for text, *_ in key["placements"]]
    draw_header(c, key["number"], key["total"], key["instruction"],
                title="NUMBER SEARCH", right=key["level"].title(),
                colorize=colorize, enabled=chrome)
    bottom = draw_grid(c, key["grid"], layout,
                       placements=key["placements"], colorize=colorize,
                       color_seed=key["number"])
    draw_item_list(c, numbers, layout, bottom,
                   "N U M B E R S   T O   F I N D",
                   sort_key=lambda text: (len(text), int(text)),
                   colorize=colorize)
    draw_footer(c, f"{len(numbers)} numbers - answer key", colorize=colorize,
                credit=False, enabled=chrome)


def draw_crossword_key(c, key):
    letters = {}
    for word, _clue, row, col, drow, dcol in key["placed"]:
        for step, ch in enumerate(word):
            letters[(row + step * drow, col + step * dcol)] = ch
    colorize = key.get("colorize", False)
    chrome = key.get("chrome", True)
    draw_crossword(c, key["number"], key["total"], key["level"],
                   key["cells"], key["placed"], solution=letters,
                   colorize=colorize, chrome=chrome)
    draw_footer(c, f"{len(key['placed'])} answers - answer key",
                colorize=colorize, credit=False, enabled=chrome)


def draw_sudoku_key(c, key):
    colorize = key.get("colorize", False)
    chrome = key.get("chrome", True)
    draw_sudoku(c, key["number"], key["total"], key["level"],
                key["solution"], colorize=colorize, chrome=chrome)
    draw_footer(c, f"Sudoku solution - {key['level'].title()}",
                colorize=colorize, credit=False, enabled=chrome)


KEY_DRAWERS = {
    "word": draw_word_key,
    "number": draw_number_key,
    "crossword": draw_crossword_key,
    "sudoku": draw_sudoku_key,
}


def draw_answer_keys(c, keys):
    """Tile the keys four to a page, each one a quarter-page reduction."""
    half_w, half_h = PAGE_W / 2, PAGE_H / 2
    for start in range(0, len(keys), 4):
        for slot, key in enumerate(keys[start:start + 4]):
            x = (slot % 2) * half_w
            y = PAGE_H - (slot // 2 + 1) * half_h
            c.saveState()
            c.translate(x, y)
            c.setLineWidth(0.7)
            c.setStrokeColorRGB(0.78, 0.81, 0.85)
            c.rect(4, 4, half_w - 8, half_h - 8, stroke=1, fill=0)
            c.setFillColorRGB(0.42, 0.46, 0.5)
            c.setFont("Helvetica", 7.5)
            c.drawString(9, 8, f"Answer key - puzzle {key['number']}")
            c.setFont("Helvetica", 5.5)
            c.drawRightString(half_w - 10, 8, CREDIT)
            c.scale(0.5, 0.5)
            KEY_DRAWERS[key["kind"]](c, key)
            c.restoreState()
        c.showPage()


# --------------------------------------------------------------------------
# word find categories
# --------------------------------------------------------------------------

CATEGORIES = {
    "animals": """
        badger beaver buffalo camel cheetah chicken chimpanzee crocodile
        dolphin donkey dragonfly elephant falcon ferret flamingo gazelle
        giraffe gorilla hamster hedgehog kangaroo leopard lizard llama
        lobster mammoth monkey octopus ostrich otter panda panther parrot
        peacock pelican penguin porcupine python rabbit raccoon reindeer
        rhinoceros salamander seahorse squirrel starfish tiger tortoise
        toucan walrus woodpecker zebra alligator antelope armadillo
        butterfly caterpillar
        """.split(),
    "food": """
        apple apricot avocado bagel banana biscuit blueberry bread broccoli
        brownie butter cabbage carrot cauliflower celery cheese cherry
        chocolate cinnamon coconut cookie cornbread cucumber cupcake donut
        dumpling eggplant garlic ginger grape grapefruit honey lemon lettuce
        mango meatball muffin mushroom noodle oatmeal olive onion orange
        pancake papaya pasta peach peanut pear pepper pickle pineapple pizza
        popcorn potato pretzel pumpkin radish raspberry sandwich spaghetti
        spinach strawberry tomato vanilla waffle walnut watermelon zucchini
        """.split(),
    "sports": """
        archery badminton baseball basketball bowling boxing climbing cricket
        curling cycling darts diving equestrian fencing football golf
        gymnastics handball hockey hurdles javelin karate lacrosse marathon
        netball polo racing rowing rugby sailing skating skiing soccer
        softball squash surfing swimming tennis volleyball wrestling
        """.split(),
    "nature": """
        acorn bamboo blossom branch cactus canyon cliff cloud coral creek
        desert fern forest glacier grove island jungle lagoon lake leaf
        meadow moss mountain ocean orchid pebble pine prairie reef river rock
        savanna seed shrub soil spring stream summit thicket thunder tree
        tundra valley vine volcano waterfall wilderness willow
        """.split(),
    "weather": """
        blizzard breeze chilly climate cloudburst cloudy cyclone drizzle
        drought flood forecast freezing frost gale hail haze humid humidity
        hurricane lightning mist monsoon overcast rain rainbow rainfall
        sleet slush snow snowfall snowflake storm sunshine temperature
        thunder tornado typhoon weather windy
        """.split(),
    "space": """
        asteroid astronaut astronomy atmosphere aurora comet constellation
        cosmos crater eclipse galaxy gravity horizon jupiter launch lunar
        mars mercury meteor meteorite moon nebula neptune observatory orbit
        planet probe rocket satellite saturn solar spacecraft telescope
        universe uranus venus voyage weightless
        """.split(),
    "school": """
        algebra backpack binder biology calculator campus chalkboard classroom
        compass crayon desk dictionary diploma eraser exam geography geometry
        glue grammar history homework journal kindergarten library locker
        lunchbox marker math notebook paperclip pencil principal project quiz
        reading recess ruler science scissors spelling student teacher
        textbook whiteboard worksheet writing
        """.split(),
    "travel": """
        airline airport atlas backpack baggage beach bicycle boarding cabin
        camera camping canoe carriage compass cruise customs departure
        destination explorer ferry flight guidebook harbor helicopter highway
        hotel itinerary journey lantern luggage map motel passport pilgrimage
        platform postcard resort safari souvenir station suitcase taxi ticket
        tourist train traveler vacation vehicle voyage wander yacht
        """.split(),
    "home": """
        attic balcony basement bathtub blanket broom bucket cabinet candle
        carpet ceiling cellar chair chimney closet couch counter cupboard
        curtain cushion doorbell driveway faucet fireplace freezer furniture
        garage hallway hanger kettle kitchen ladder lamp laundry mattress
        mirror napkin oven pantry pillow porch quilt radiator refrigerator
        roof shelf sink sofa staircase stool table teapot toaster towel
        vacuum window
        """.split(),
    "body": """
        ankle artery backbone biceps bladder brain cheek chest chin collarbone
        elbow eyebrow eyelash eyelid finger forearm forehead gallbladder hair
        hand heart heel jaw joint kidney knee knuckle larynx liver lung muscle
        nail neck nerve nostril palm pancreas rib shoulder skeleton skull spine
        stomach thigh throat thumb toe tongue tooth wrist
        """.split(),
    "music": """
        album alto ballad banjo bass bassoon beat cello choir chord clarinet
        composer concert conductor drum duet fiddle flute guitar harmonica
        harmony harp horn hymn instrument jazz keyboard lyric melody musician
        note oboe octave opera orchestra organ percussion piano piccolo rhythm
        saxophone singer sonata song soprano symphony tambourine tempo
        trombone trumpet tuba ukulele violin vocalist waltz xylophone
        """.split(),
    "colors": """
        amber aqua aquamarine beige black blue bronze brown burgundy charcoal
        chartreuse crimson cyan emerald fuchsia gold goldenrod gray green
        indigo ivory khaki lavender lilac lime magenta maroon mauve navy ochre
        olive orange peach periwinkle pink plum purple red rose ruby russet
        sapphire scarlet sepia silver tan teal turquoise violet white yellow
        """.split(),
    "clothes": """
        apron belt blazer blouse boot bracelet button cardigan coat collar
        costume cuff denim dress earring fabric glove gown hat hoodie jacket
        jeans jersey necklace overalls pajamas pants pocket poncho raincoat
        sandal scarf shirt shorts skirt sleeve slipper sneaker sock sweater
        tuxedo uniform vest wallet watch windbreaker zipper
        """.split(),
    "jobs": """
        accountant actor architect artist astronaut baker banker barber
        biologist builder butcher carpenter cashier chef chemist clerk coach
        dentist designer detective doctor editor electrician engineer farmer
        firefighter florist gardener geologist grocer guard janitor journalist
        judge lawyer librarian lifeguard machinist mechanic miner musician
        nurse painter pharmacist photographer pilot plumber police professor
        reporter scientist sculptor secretary soldier surgeon tailor teacher
        technician translator veterinarian waiter writer
        """.split(),
    "ocean": """
        anemone barnacle beach breaker clam coastline coral crab current
        dolphin driftwood estuary fish flounder gulf harbor jellyfish kelp
        lagoon lobster mussel octopus oyster plankton reef sail sand seagull
        seaweed shark shellfish shore shrimp squid starfish stingray surf
        tide trench turtle urchin wave whale wharf
        """.split(),
}


def category_words(name, limit, profanity="filter"):
    """The usable words in one category, short enough for the grid."""
    words = set()
    for word in CATEGORIES[name]:
        word = word.strip().lower()
        if (word.isalpha() and MIN_LEN <= len(word) <= limit
                and is_allowed(word, profanity)):
            words.add(word)
    return sorted(words)


# --------------------------------------------------------------------------
# crossword answers and clues
# --------------------------------------------------------------------------

CLUES = [
    # animals
    ("CAT", "Small pet that meows"),
    ("DOG", "Loyal pet that barks"),
    ("BAT", "Flying animal of the night"),
    ("OWL", "Night bird with big eyes"),
    ("BEE", "Buzzing insect that makes honey"),
    ("ANT", "Tiny insect that marches in line"),
    ("FISH", "Animal that swims and has gills"),
    ("BIRD", "Animal with feathers"),
    ("FROG", "Green jumper that lives near ponds"),
    ("LION", "Big cat called king of the jungle"),
    ("BEAR", "Large furry forest animal"),
    ("WOLF", "Wild animal that howls at the moon"),
    ("DEER", "Forest animal with antlers"),
    ("DUCK", "Water bird that quacks"),
    ("GOAT", "Horned farm animal"),
    ("MOUSE", "Small rodent that likes cheese"),
    ("HORSE", "Animal you can ride"),
    ("SHEEP", "Woolly farm animal"),
    ("SNAKE", "Long reptile with no legs"),
    ("TIGER", "Big cat with stripes"),
    ("WHALE", "Largest animal in the ocean"),
    ("ZEBRA", "Striped African animal"),
    ("CAMEL", "Desert animal with humps"),
    ("EAGLE", "Large bird with sharp eyes"),
    ("KOALA", "Australian animal that climbs trees"),
    ("OTTER", "Playful swimmer with whiskers"),
    ("PANDA", "Black and white bear"),
    ("SHARK", "Ocean fish with a big fin"),
    ("RABBIT", "Long-eared animal that hops"),
    ("TURTLE", "Slow animal with a shell"),
    ("MONKEY", "Animal that swings through trees"),
    ("DONKEY", "Small farm animal like a horse"),
    ("GIRAFFE", "Tallest animal, with a long neck"),
    ("DOLPHIN", "Smart sea animal that clicks"),
    ("PENGUIN", "Black and white bird that swims"),
    ("SQUIRREL", "Bushy-tailed animal in trees"),
    ("ELEPHANT", "Huge animal with a trunk"),

    # food
    ("BREAD", "Baked food made from flour"),
    ("CHEESE", "Dairy food often on pizza"),
    ("BUTTER", "Yellow spread for toast"),
    ("APPLE", "Red or green fruit"),
    ("BANANA", "Long yellow fruit"),
    ("ORANGE", "Fruit and a color"),
    ("TOMATO", "Red fruit used in ketchup"),
    ("CARROT", "Orange vegetable"),
    ("POTATO", "Vegetable used to make fries"),
    ("ONION", "Vegetable that can make you cry"),
    ("GARLIC", "Strong-smelling bulb"),
    ("LEMON", "Sour yellow fruit"),
    ("GRAPE", "Small fruit in a bunch"),
    ("PEACH", "Fuzzy fruit with a pit"),
    ("CHERRY", "Small red fruit with a pit"),
    ("PEPPER", "Spice, or a bell vegetable"),
    ("PICKLE", "Cucumber kept in brine"),
    ("COOKIE", "Sweet baked treat"),
    ("DONUT", "Ring-shaped pastry"),
    ("MUFFIN", "Small cake baked in a cup"),
    ("PIZZA", "Cheese and tomato pie"),
    ("PASTA", "Italian food like spaghetti"),
    ("NOODLE", "Long strip of dough"),
    ("PANCAKE", "Flat breakfast food"),
    ("POPCORN", "Puffed snack for movies"),
    ("PUMPKIN", "Orange gourd used for pies"),
    ("CHICKEN", "Farm bird, or its meat"),
    ("BURGER", "Patty in a bun"),
    ("WAFFLE", "Breakfast food with squares"),
    ("HONEY", "Sweet food made by bees"),
    ("SUGAR", "Sweet white granules"),
    ("SALT", "White seasoning for food"),
    ("SANDWICH", "Food between two slices of bread"),
    ("STRAWBERRY", "Red fruit with seeds on the outside"),
    ("SPAGHETTI", "Long thin pasta"),

    # sports
    ("GOLF", "Sport played with clubs"),
    ("TENNIS", "Sport played with rackets"),
    ("SOCCER", "Sport with a round ball and goals"),
    ("HOCKEY", "Sport played with sticks on ice"),
    ("BOXING", "Sport with gloves in a ring"),
    ("RUGBY", "Sport with an oval ball"),
    ("SURFING", "Sport on the waves"),
    ("SKIING", "Snow sport with poles"),
    ("BOWLING", "Sport with a heavy ball and pins"),
    ("BASEBALL", "Sport with bats and bases"),
    ("FOOTBALL", "Sport with touchdowns"),
    ("SWIMMING", "Sport done in a pool"),
    ("RUNNING", "Sport of foot races"),
    ("CYCLING", "Sport on a bicycle"),
    ("ROWING", "Sport in a boat with oars"),
    ("ARCHERY", "Sport with a bow and arrow"),
    ("KARATE", "Martial art with kicks and punches"),
    ("JUDO", "Japanese martial art"),
    ("SAILING", "Sport that uses the wind"),
    ("RACING", "Sport about speed"),
    ("MARATHON", "Race of about 26 miles"),
    ("JAVELIN", "Spear thrown in track events"),
    ("TROPHY", "Prize for winning"),
    ("MEDAL", "Award worn on a ribbon"),
    ("SCORE", "Points in a game"),
    ("TEAM", "Group of players"),
    ("COACH", "Person who trains a team"),
    ("REFEREE", "Official who calls fouls"),
    ("CLIMBING", "Sport of going up rock walls"),
    ("DIVING", "Jumping into water headfirst"),

    # nature
    ("TREE", "Tall plant with a trunk"),
    ("RIVER", "Flowing water"),
    ("OCEAN", "Huge body of salt water"),
    ("MOUNTAIN", "Very tall landform"),
    ("VALLEY", "Low land between hills"),
    ("DESERT", "Very dry sandy place"),
    ("FOREST", "Large area of trees"),
    ("ISLAND", "Land surrounded by water"),
    ("JUNGLE", "Dense tropical forest"),
    ("MEADOW", "Field of grass"),
    ("CANYON", "Deep rocky gorge"),
    ("GLACIER", "Slow-moving river of ice"),
    ("VOLCANO", "Mountain that can erupt"),
    ("BEACH", "Sandy shore"),
    ("CACTUS", "Spiny desert plant"),
    ("FLOWER", "Colorful plant blossom"),
    ("BRANCH", "Limb of a tree"),
    ("LEAF", "Flat green part of a plant"),
    ("ROOT", "Plant part under the ground"),
    ("SEED", "Tiny start of a plant"),
    ("MOSS", "Green growth on rocks"),
    ("FERN", "Plant with feathery leaves"),
    ("STONE", "Small rock"),
    ("CLIFF", "Steep rock face"),
    ("STREAM", "Small river"),
    ("WATERFALL", "Water dropping over a cliff"),
    ("SUNRISE", "When the day begins"),
    ("SUNSET", "When the sky turns orange"),
    ("RAINBOW", "Arc of colors in the sky"),

    # space
    ("MOON", "Earth's neighbor in the sky"),
    ("STAR", "Faraway burning ball of gas"),
    ("ORBIT", "Path around a planet"),
    ("COMET", "Icy visitor from space"),
    ("PLANET", "World that orbits a star"),
    ("GALAXY", "Huge group of stars"),
    ("ROCKET", "Vehicle that blasts off"),
    ("SATURN", "Planet with bright rings"),
    ("MARS", "The red planet"),
    ("VENUS", "Second planet from the sun"),
    ("EARTH", "Our home planet"),
    ("LAUNCH", "Blastoff moment"),
    ("METEOR", "Space rock falling to Earth"),
    ("ECLIPSE", "When the moon hides the sun"),
    ("GRAVITY", "Force that pulls things down"),
    ("NEBULA", "Cloud of gas in space"),
    ("ASTEROID", "Rocky object orbiting the sun"),
    ("ASTRONAUT", "Person who travels in space"),
    ("TELESCOPE", "Tool for looking at stars"),
    ("UNIVERSE", "Everything that exists"),
    ("SPACESHIP", "Craft for traveling in space"),
    ("SATELLITE", "Object that orbits a planet"),
    ("JUPITER", "Largest planet"),
    ("PLUTO", "Dwarf planet"),
    ("CONSTELLATION", "Pattern of stars"),

    # school
    ("BOOK", "Pages you read"),
    ("PENCIL", "Writing tool that can be erased"),
    ("ERASER", "Removes pencil marks"),
    ("RULER", "Tool for measuring length"),
    ("DESK", "Table where students sit"),
    ("CLASS", "Group of students"),
    ("TEACHER", "Person who leads a class"),
    ("STUDENT", "Person who learns"),
    ("LESSON", "What is taught in class"),
    ("HOMEWORK", "Schoolwork taken home"),
    ("LIBRARY", "Place full of books"),
    ("SCIENCE", "Study of the natural world"),
    ("HISTORY", "Study of the past"),
    ("MATH", "Subject about numbers"),
    ("RECESS", "School break"),
    ("CHALK", "Stick for writing on a board"),
    ("MARKER", "Felt pen"),
    ("PAPER", "Sheet for writing"),
    ("NOTEBOOK", "Pages for class notes"),
    ("BACKPACK", "Bag for carrying books"),
    ("COMPASS", "Tool that points north"),
    ("CRAYON", "Colored wax drawing stick"),
    ("EXAM", "Big test"),
    ("QUIZ", "Short test"),

    # travel
    ("TRAIN", "Vehicle that runs on rails"),
    ("PLANE", "Vehicle that flies"),
    ("HOTEL", "Place to stay on a trip"),
    ("TICKET", "Pass for travel"),
    ("PASSPORT", "Travel document"),
    ("LUGGAGE", "Travel bags"),
    ("AIRPORT", "Where planes take off"),
    ("CRUISE", "Vacation at sea"),
    ("SAFARI", "Wildlife trip"),
    ("CAMERA", "Takes pictures"),
    ("TOURIST", "Visitor"),
    ("JOURNEY", "Long trip"),
    ("VACATION", "Time off"),
    ("SUITCASE", "Travel bag with a handle"),
    ("ATLAS", "Book of maps"),
    ("GUIDE", "Person who shows the way"),
    ("TAXI", "Car you pay to ride in"),
    ("FERRY", "Boat that carries people across"),
    ("CABIN", "Room on a ship"),
    ("POSTCARD", "Picture card sent from a trip"),
    ("CUSTOMS", "Airport bag check"),
    ("DEPARTURE", "Leaving time"),
    ("RESORT", "Holiday hotel"),
    ("SOUVENIR", "Keepsake from a trip"),

    # home
    ("CHAIR", "Seat with a back"),
    ("TABLE", "Flat furniture with legs"),
    ("SOFA", "Long padded seat"),
    ("LAMP", "Light source"),
    ("RUG", "Floor covering"),
    ("SHELF", "Holds books on a wall"),
    ("MIRROR", "Reflects you"),
    ("KITCHEN", "Room for cooking"),
    ("GARDEN", "Place for growing plants"),
    ("GARAGE", "Place to park a car"),
    ("FENCE", "Barrier around a yard"),
    ("PORCH", "Covered area by a door"),
    ("STAIRS", "Steps from floor to floor"),
    ("CANDLE", "Wax light"),
    ("PILLOW", "Rest for your head"),
    ("BLANKET", "Bed cover"),
    ("CURTAIN", "Hangs over a window"),
    ("DRAWER", "Sliding box in a dresser"),
    ("TOASTER", "Browns bread"),
    ("KETTLE", "Boils water"),
    ("BROOM", "Tool for sweeping"),
    ("BUCKET", "Container with a handle"),
    ("WINDOW", "Glass opening in a wall"),
    ("CLOSET", "Small room for clothes"),

    # weather
    ("RAIN", "Falling water"),
    ("SNOW", "Winter flakes"),
    ("WIND", "Moving air"),
    ("STORM", "Bad weather"),
    ("CLOUD", "Fluffy sky shape"),
    ("FROST", "Icy morning coating"),
    ("FOG", "Thick low cloud"),
    ("HAIL", "Falling ice balls"),
    ("BREEZE", "Gentle wind"),
    ("THUNDER", "Loud sky rumble"),
    ("LIGHTNING", "Electric flash in a storm"),
    ("TORNADO", "Spinning wind funnel"),
    ("HURRICANE", "Huge tropical storm"),
    ("BLIZZARD", "Heavy snowstorm"),
    ("DRIZZLE", "Light rain"),
    ("SUNSHINE", "Bright weather"),
    ("SHOWER", "Brief rain"),
    ("HUMID", "Muggy and damp"),
    ("CHILLY", "A bit cold"),
    ("CLOUDY", "Overcast"),

    # music
    ("SONG", "Tune with words"),
    ("DRUM", "Beat maker you hit"),
    ("PIANO", "Instrument with keys"),
    ("GUITAR", "Six-string instrument"),
    ("VIOLIN", "Bowed instrument"),
    ("FLUTE", "Woodwind instrument"),
    ("TRUMPET", "Brass instrument"),
    ("SINGER", "Person who performs with a voice"),
    ("BAND", "Group of musicians"),
    ("TUNE", "Melody"),
    ("NOTE", "Musical sound"),
    ("RHYTHM", "Beat pattern"),
    ("MELODY", "Tune"),
    ("CHOIR", "Singing group"),
    ("JAZZ", "Improvised music"),
    ("OPERA", "Sung drama"),
    ("ALBUM", "Collection of songs"),
    ("ORCHESTRA", "Large group of musicians"),
    ("CONCERT", "Live music event"),
    ("LYRICS", "Words of a song"),

    # colors
    ("RED", "Color of a rose"),
    ("BLUE", "Sky color"),
    ("GREEN", "Grass color"),
    ("YELLOW", "Sun color"),
    ("PINK", "Light red"),
    ("BROWN", "Chocolate color"),
    ("BLACK", "Darkest color"),
    ("WHITE", "Snow color"),
    ("GRAY", "Between black and white"),
    ("GOLD", "Medal color"),
    ("SILVER", "Second-place color"),
    ("VIOLET", "Purple flower color"),
    ("INDIGO", "Deep blue color"),
    ("MAROON", "Dark red-brown"),
    ("LAVENDER", "Light purple"),
    ("TURQUOISE", "Blue-green gem color"),
    ("CRIMSON", "Deep red"),
    ("SCARLET", "Bright red"),

    # body
    ("HAND", "It has five fingers"),
    ("FOOT", "You step on it"),
    ("HEAD", "Where your brain is"),
    ("KNEE", "Leg joint"),
    ("ELBOW", "Arm joint"),
    ("HEART", "Pumps blood"),
    ("LUNG", "Breathing organ"),
    ("BRAIN", "Thinking organ"),
    ("NOSE", "Smelling organ"),
    ("TOOTH", "It is in your mouth"),
    ("FINGER", "Hand digit"),
    ("SHOULDER", "Where the arm meets the body"),
    ("STOMACH", "Digests food"),
    ("SKELETON", "Framework of bones"),
    ("THROAT", "Passage at the back of the mouth"),
    ("ANKLE", "Joint above the foot"),
    ("WRIST", "Joint below the hand"),
    ("SPINE", "Backbone"),
    ("MUSCLE", "Tissue that moves the body"),
    ("LIVER", "Large organ that filters blood"),

    # clothes
    ("SHIRT", "Top with sleeves"),
    ("PANTS", "Trousers"),
    ("DRESS", "One-piece garment"),
    ("SOCKS", "Foot coverings"),
    ("SHOES", "Footwear"),
    ("COAT", "Winter outerwear"),
    ("GLOVE", "Hand covering"),
    ("BELT", "Waist strap"),
    ("JEANS", "Denim trousers"),
    ("JACKET", "Light coat"),
    ("SWEATER", "Knit top"),
    ("BOOTS", "Tall footwear"),
    ("SKIRT", "Lower garment"),
    ("BUTTON", "Fastener on a shirt"),
    ("POCKET", "Small pouch in clothes"),
    ("SANDAL", "Open shoe"),
    ("SCARF", "Neck warmer"),
    ("TIE", "Neckwear with a knot"),

    # jobs
    ("DOCTOR", "Treats the sick"),
    ("NURSE", "Cares for patients"),
    ("BAKER", "Makes bread"),
    ("FARMER", "Grows crops"),
    ("CHEF", "Cooks in a restaurant"),
    ("PILOT", "Flies a plane"),
    ("LAWYER", "Argues in court"),
    ("ARTIST", "Makes art"),
    ("DENTIST", "Fixes teeth"),
    ("ENGINEER", "Designs machines"),
    ("PLUMBER", "Fixes pipes"),
    ("PAINTER", "Paints walls or pictures"),
    ("JUDGE", "Runs a court"),
    ("GUARD", "Keeps watch"),
    ("ACTOR", "Performs on stage"),
    ("WRITER", "Writes books"),
    ("BANKER", "Works with money"),
    ("MINER", "Digs for coal"),
    ("VET", "Animal doctor"),

    # ocean
    ("SHELL", "Hard cover of a sea creature"),
    ("CRAB", "Sideways-walking sea animal"),
    ("SEAL", "Sea animal with flippers"),
    ("SHIP", "Large boat"),
    ("BOAT", "Small vessel on water"),
    ("SAIL", "Cloth that catches the wind"),
    ("ANCHOR", "Heavy object that holds a boat"),
    ("WAVE", "Rolling water in the sea"),
    ("TIDE", "Rise and fall of the sea"),
    ("SAND", "Tiny grains on a beach"),
    ("SHORE", "Land along the water"),
    ("CORAL", "Colorful sea growth"),
    ("KELP", "Large brown seaweed"),
    ("LAGOON", "Shallow water by a reef"),
    ("OCTOPUS", "Eight-armed sea animal"),
    ("JELLYFISH", "Soft sea animal that stings"),
    ("STINGRAY", "Flat sea fish with a tail"),
    ("SEAWEED", "Plant that grows in the sea"),

    # everyday
    ("MAP", "Drawing of an area"),
    ("BED", "Place to sleep"),
    ("CUP", "Drinking vessel with a handle"),
    ("JAR", "Glass container with a lid"),
    ("KEY", "Opens a lock"),
    ("BAG", "Container for carrying things"),
    ("BOX", "Cardboard container"),
    ("BUS", "Large road vehicle for many riders"),
    ("CAR", "Vehicle with four wheels"),
    ("VAN", "Boxy vehicle for hauling"),
    ("PEN", "Writing tool with ink"),
    ("EGG", "Food from a hen"),
    ("MILK", "White drink from cows"),
    ("CAKE", "Sweet food for birthdays"),
    ("RICE", "Small white grains"),
    ("SOUP", "Liquid food in a bowl"),
    ("FORK", "Eating tool with prongs"),
    ("SPOON", "Eating tool for soup"),
    ("PLATE", "Dish for food"),
    ("KNIFE", "Tool for cutting food"),
    ("GLASS", "Clear drinking cup"),
    ("CLOCK", "Tells the time"),
    ("DOOR", "Way in or out"),
    ("WALL", "Side of a room"),
    ("ROOF", "Top of a house"),
    ("FLOOR", "Surface you walk on"),
    ("LIGHT", "Lamp or brightness"),
    ("PHONE", "Device for calling"),
    ("RADIO", "Device for listening to broadcasts"),
    ("MOVIE", "Film shown on a screen"),
    ("GAME", "Activity with rules to win"),
    ("BALL", "Round toy for play"),
    ("KITE", "Toy that flies on a string"),
    ("ART", "Painting or drawing"),
    ("MUSIC", "Organized sound"),
    ("DANCE", "Moving to music"),
    ("PARTY", "Gathering to celebrate"),
    ("GIFT", "Present"),
    ("FRIEND", "Person you like to be with"),
    ("FAMILY", "Parents and children"),
    ("MONEY", "Coins and bills"),
    ("SHOP", "Place to buy things"),
    ("MARKET", "Place with many stalls"),
    ("FARM", "Place where crops grow"),
    ("FIELD", "Open grassy land"),
    ("HILL", "Small mountain"),
    ("LAKE", "Body of water"),
    ("POND", "Small body of water"),
]


# --------------------------------------------------------------------------
# interactive menu
# --------------------------------------------------------------------------

MENU_TYPES = (
    ("1", "Word find", "word"),
    ("2", "Number search", "number"),
    ("3", "Crossword", "crossword"),
    ("4", "Sudoku", "sudoku"),
    ("5", "Mixed book (all four)", "all"),
)

MENU_LEVELS = (
    ("1", "Easy", "easy"),
    ("2", "Medium", "medium"),
    ("3", "Hard", "hard"),
    ("4", "Expert", "expert"),
)

MENU_FILTERS = (
    ("1", "Filter profanity (family friendly)", "filter"),
    ("2", "Allow the filtered words", "all"),
    ("3", "Inverse - swear words only", "only"),
)

MENU_KEYS = (
    ("1", "No answer keys", "no"),
    ("2", "Answer keys at the end, four to a page", "yes"),
)

MENU_DIRECTIONS = (
    ("1", "Follow the skill level", "level"),
    ("2", "Every direction, including backwards", "all"),
    ("3", "No backward words", "forward"),
    ("4", "No diagonals (across, down, either way)", "no-diagonals"),
    ("5", "Across and down only, no reverse", "across-down"),
)

MENU_SNAKES = (
    ("1", "Straight words only", "no"),
    ("2", "Word snakes - words can turn corners", "yes"),
)

MENU_COLOR = (
    ("1", "Black and white", "no"),
    ("2", "Colorize everything", "yes"),
)

MENU_CHROME = (
    ("1", "Headers and footers on", "yes"),
    ("2", "No headers or footers - just the puzzle", "no"),
)


def _menu_choice(prompt, options, default_key):
    answers = {key: value for key, _, value in options}
    while True:
        raw = input(prompt).strip() or default_key
        if raw in answers:
            return answers[raw]
        print("  Please type one of: " + ", ".join(answers))


def run_menu():
    print()
    print("  PRINTABLE PUZZLE BOOK")
    print("  " + "-" * 42)
    for key, label, _ in MENU_TYPES:
        print(f"   {key}. {label}")
    kind = _menu_choice("Puzzle type [1]: ", MENU_TYPES, "1")

    print()
    for key, label, _ in MENU_LEVELS:
        print(f"   {key}. {label}")
    level = _menu_choice("Level [2]: ", MENU_LEVELS, "2")

    print()
    print("  Word filter (word finds and crosswords):")
    for key, label, _ in MENU_FILTERS:
        print(f"   {key}. {label}")
    profanity = _menu_choice("Word filter [1]: ", MENU_FILTERS, "1")

    direction = "level"
    snakes = False
    if kind in ("word", "number", "all"):
        print()
        print("  Word directions:")
        for key, label, _ in MENU_DIRECTIONS:
            print(f"   {key}. {label}")
        direction = _menu_choice("Directions [1]: ", MENU_DIRECTIONS, "1")
        print()
        print("  Word snakes (words that turn corners):")
        for key, label, _ in MENU_SNAKES:
            print(f"   {key}. {label}")
        snakes = _menu_choice("Snakes [1]: ", MENU_SNAKES, "1") == "yes"

    print()
    print("  Color:")
    for key, label, _ in MENU_COLOR:
        print(f"   {key}. {label}")
    color = _menu_choice("Color [1]: ", MENU_COLOR, "1") == "yes"

    category = None
    if kind in ("word", "all"):
        names = sorted(CATEGORIES)
        print()
        print("  Word list:")
        print("    0. Dictionary words")
        for index, name in enumerate(names, 1):
            print(f"   {index:2d}. {name}")
        print(f"   {len(names) + 1:2d}. mix (a different one each page)")
        while True:
            raw = (input("Word list [0]: ").strip() or "0").lower()
            if raw.isdigit():
                picked = int(raw)
                if picked == 0:
                    category = None
                    break
                if 1 <= picked <= len(names):
                    category = names[picked - 1]
                    break
                if picked == len(names) + 1:
                    category = "mix"
                    break
            elif raw in names or raw == "mix":
                category = raw
                break
            elif raw in ("dictionary", "words", "none"):
                category = None
                break
            print("  Pick a number from the list, or type a category name.")

    while True:
        raw = input("How many pages? [8]: ").strip() or "8"
        if raw.isdigit() and int(raw) >= 1:
            count = min(int(raw), 500)
            break
        print("  Please type a whole number, 1 or more.")

    print()
    print("  Answer keys (quarter size, four to a page):")
    for key, label, _ in MENU_KEYS:
        print(f"   {key}. {label}")
    keys = _menu_choice("Answer keys [1]: ", MENU_KEYS, "1")

    print()
    print("  Headers and footers (title, instruction, footer, credit):")
    for key, label, _ in MENU_CHROME:
        print(f"   {key}. {label}")
    chrome = _menu_choice("Headers and footers [1]: ", MENU_CHROME,
                          "1") == "yes"

    output = (input("Save as [puzzles.pdf]: ").strip() or "puzzles.pdf")
    output = output.strip('"')

    print()
    print(f"  Making {count} page(s): {kind}, {level} level"
          + (f", {category or 'dictionary words'}"
             if kind in ("word", "all") else "") + ".")
    print()
    if profanity == "only":
        print("  Word filter: inverse (swear words only).")
    elif profanity == "all":
        print("  Word filter: allow (the filtered words are included).")
    if keys == "yes":
        print("  Answer keys: four to a page at the end.")
    if kind in ("word", "number", "all"):
        if direction != "level":
            names = {value: label for _, label, value in MENU_DIRECTIONS}
            print(f"  Directions: {names[direction]}.")
        if snakes:
            print("  Word snakes: words can turn corners.")
    if color:
        print("  Color: everything in color.")
    if not chrome:
        print("  Headers and footers: off - just the puzzle on each page.")

    return {"type": kind, "level": level, "category": category,
            "count": count, "output": output, "profanity": profanity,
            "answers": keys == "yes", "direction": direction,
            "snakes": snakes, "color": color, "chrome": chrome}

def generate_book(kinds, level, category, count, output, seed=None,
                  size=None, words_per_page=None, dict_path=None,
                  profanity="filter", answers=False, direction="level",
                  snakes=False, colorize=False, chrome=True, log=print):
    """Draw one puzzle per page and save the PDF.

    Shared by the command line and the window, so both make the same books.
    profanity is "filter" (hide the blocklist), "all" (include it) or "only"
    (swear words only).  answers adds quarter-size keys after the last puzzle.
    direction picks the word or number directions ("level" follows the skill
    level), snakes lets them turn corners, colorize prints the sheets in colour.
    chrome=False leaves the title band, instruction, footer and credit off,
    so the page is just the puzzle.
    """
    rng = random.Random(seed)
    if profanity == "all":
        log("Word filter: allow - the filtered words are included.")
    elif profanity == "only":
        log("Word filter: inverse - swear words only.")
        category = None
        if "crossword" in kinds:
            if len(kinds) == 1:
                raise RuntimeError(
                    "Swear words only has no crossword clues - pick Word "
                    "find, Number search, Sudoku or a mixed book.")
            kinds = [kind for kind in kinds if kind != "crossword"]
            log("Swear words only: crossword pages left out "
                "(there is no swear-word clue bank).")

    pool = []
    if profanity == "only":
        pool = swear_words(MAX_LEN)
        log(f"Swear words only: {len(pool)} usable words.")
        if len(pool) < 4:
            raise RuntimeError("Not enough swear words to build a puzzle.")
    elif "word" in kinds and not category:
        pool, source_path = load_dictionary(dict_path, MAX_LEN, app_dir(),
                                            profanity)
        log(f"Dictionary: {len(pool)} usable words of "
            f"{MIN_LEN}-{MAX_LEN} letters"
            + (f" from {source_path}" if source_path else ""))
        if len(pool) < 4:
            raise RuntimeError("The dictionary has too few usable words - "
                               "add more words to it.")

    dictionary_source = WordSource(pool, rng) if pool else None
    category_sources = {}
    sources = [dictionary_source] if dictionary_source else []
    mix_bag = []
    crossword_used = set()
    crossword_repeats = 0
    number_used = set()

    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    c.setTitle("Puzzle Press")
    c.setAuthor("Puzzle Press")
    keys = []

    for index in range(count):
        number = index + 1
        kind = kinds[index % len(kinds)]
        dirs = dirs_for(level, direction)

        try:
            if kind == "word":
                settings = WORD_LEVELS[level]
                grid_size = settings["size"]
                if size:
                    grid_size = max(MIN_LEN + 1, min(size, 20))
                want = settings["words"]
                if words_per_page:
                    want = max(4, min(words_per_page,
                                      grid_size * grid_size // 4))

                chosen = None
                if category:
                    if category == "mix":
                        if not mix_bag:
                            mix_bag.extend(sorted(CATEGORIES))
                            rng.shuffle(mix_bag)
                        chosen = mix_bag.pop()
                    else:
                        chosen = category
                    key = (chosen, grid_size)
                    if key not in category_sources:
                        words = category_words(chosen, min(MAX_LEN, grid_size),
                                               profanity)
                        if len(words) < 4:
                            raise RuntimeError(
                                f"The {chosen} category has too few words "
                                "for that grid size.")
                        category_sources[key] = WordSource(words, rng)
                        sources.append(category_sources[key])
                    src = category_sources[key]
                else:
                    src = dictionary_source

                grid, placements = make_puzzle(grid_size, src, want, dirs, rng,
                                               top_heavy=(level == "expert"),
                                               snakes=snakes)
                layout = page_layout(grid_size, len(placements),
                                     84.0 if chrome else 0.0)
                instruction = instruction_for("word", level, direction, snakes)
                draw_header(c, number, count, instruction,
                            title=(f"WORD FIND: {chosen.upper()}" if chosen
                                   else "WORD FIND"),
                            right=level.title(), colorize=colorize,
                            enabled=chrome)
                bottom = draw_grid(c, grid, layout, colorize=colorize,
                                   color_seed=number)
                draw_item_list(c, [word for word, *_ in placements], layout,
                               bottom, "W O R D S   T O   F I N D",
                               colorize=colorize)
                draw_footer(c, f"{len(placements)} words - "
                               f"{grid_size} x {grid_size} grid - "
                               f"{level.title()}", colorize=colorize,
                            enabled=chrome)
                keys.append({"kind": "word", "number": number,
                             "total": count, "level": level,
                             "category": chosen, "grid": grid,
                             "placements": placements, "layout": layout,
                             "instruction": instruction,
                             "colorize": colorize, "chrome": chrome})

            elif kind == "number":
                settings = NUMBER_LEVELS[level]
                grid_size = settings["size"]
                if size:
                    grid_size = max(6, min(size, 20))
                want = settings["count"]
                if words_per_page:
                    want = max(4, min(words_per_page,
                                      grid_size * grid_size // 4))
                grid, placements = make_number_search(
                    grid_size, want, settings["digits"], dirs, rng,
                    snakes=snakes, used=number_used)
                numbers = [text for text, *_ in placements]
                layout = page_layout(grid_size, len(numbers),
                                     84.0 if chrome else 0.0)
                instruction = instruction_for("number", level, direction,
                                              snakes)
                draw_header(c, number, count, instruction,
                            title="NUMBER SEARCH", right=level.title(),
                            colorize=colorize, enabled=chrome)
                bottom = draw_grid(c, grid, layout, colorize=colorize,
                                   color_seed=number)
                draw_item_list(c, numbers, layout, bottom,
                               "N U M B E R S   T O   F I N D",
                               sort_key=lambda text: (len(text), int(text)),
                               colorize=colorize)
                draw_footer(c, f"{len(numbers)} numbers - "
                               f"{grid_size} x {grid_size} grid - "
                               f"{level.title()}", colorize=colorize,
                            enabled=chrome)
                keys.append({"kind": "number", "number": number,
                             "total": count, "level": level,
                             "grid": grid, "placements": placements,
                             "layout": layout, "instruction": instruction,
                             "colorize": colorize, "chrome": chrome})

            elif kind == "crossword":
                known = len(crossword_used)
                cells, placed = make_crossword(level, rng, profanity,
                                               used=crossword_used)
                crossword_repeats += len(placed) - (len(crossword_used) - known)
                draw_crossword(c, number, count, level, cells, placed,
                               colorize=colorize, chrome=chrome)
                draw_footer(c, f"{len(placed)} answers - {level.title()}",
                            colorize=colorize, enabled=chrome)
                keys.append({"kind": "crossword", "number": number,
                             "total": count, "level": level,
                             "cells": cells, "placed": placed,
                             "colorize": colorize, "chrome": chrome})

            else:
                puzzle, solution = make_sudoku(level, rng)
                given = sum(1 for row in puzzle for value in row if value)
                draw_sudoku(c, number, count, level, puzzle,
                            colorize=colorize, chrome=chrome)
                draw_footer(c, f"Sudoku - {level.title()} - {given} clues",
                            colorize=colorize, enabled=chrome)
                keys.append({"kind": "sudoku", "number": number,
                             "total": count, "level": level,
                             "solution": solution, "colorize": colorize,
                             "chrome": chrome})
        except RuntimeError as exc:
            raise RuntimeError(f"Puzzle {number} ({kind}): {exc}") from exc

        c.showPage()

    if answers and keys:
        draw_answer_keys(c, keys)

    c.save()
    data = buffer.getvalue()

    target = Path(output)
    try:
        if not target.parent.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    except OSError as exc:
        raise RuntimeError(f"Could not save {output}: {exc}") from exc

    word_repeats = sum(source.repeats for source in sources)
    if "word" in kinds and word_repeats:
        log(f"Word reuse: {word_repeats} word(s) had to repeat - the word "
            "list ran out.")
    elif "word" in kinds:
        log("Word reuse: none - every word printed in this book is different.")
    if crossword_repeats:
        log(f"Crossword reuse: {crossword_repeats} answer(s) repeated - the "
            "clue bank ran out.")

    label = ", ".join(TYPE_NAMES[kind] for kind in kinds)
    extra = (f" + {-(-len(keys) // 4)} answer-key page(s)"
             if answers and keys else "")
    log(f"Wrote {count} puzzle page{'s' if count != 1 else ''} "
        f"({label}){extra} to {output}")
    return output


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    # Started with no arguments at all (double-clicked): open the window.
    if not argv:
        if run_ui():
            return
        print("This Python has no tkinter, so there is no window to open.")

    parser = argparse.ArgumentParser(
        description="Make printable large-print puzzle sheets (8.5 x 11 in).")
    parser.add_argument("count", nargs="?", type=int,
                        help="how many puzzle pages to make (asks if left out)")
    parser.add_argument("-o", "--output", default="puzzles.pdf",
                        help="PDF file to write (default: puzzles.pdf)")
    parser.add_argument("-t", "--type", default="word",
                        help="word, number, crossword, sudoku, a comma list, "
                             "or all (default: word)")
    parser.add_argument("-l", "--level", default="medium", choices=LEVELS,
                        help="skill level (default: medium)")
    parser.add_argument("-c", "--category", default=None,
                        help="word find category, or mix for a different one "
                             "per puzzle (see --list-categories)")
    parser.add_argument("--easy", action="store_true",
                        help="same as --level easy")
    parser.add_argument("--list-categories", action="store_true",
                        help="print the word find categories and exit")
    parser.add_argument("--ui", action="store_true",
                        help="open the point-and-click window")
    parser.add_argument("-m", "--menu", action="store_true",
                        help="ask for the puzzle type, level and options")
    parser.add_argument("-s", "--size", type=int, default=None,
                        help="grid size for word and number puzzles")
    parser.add_argument("-w", "--words", type=int, default=None,
                        help="words (or numbers) per puzzle")
    parser.add_argument("--dict", dest="dict_path", default=None,
                        help="path to a word list, one word per line")
    parser.add_argument("-a", "--answers", action="store_true",
                        help="add quarter-size answer keys after the last "
                             "puzzle, four to a page")
    parser.add_argument("--allow-profanity", action="store_true",
                        help="include the words the filter normally hides")
    parser.add_argument("--swear-words", action="store_true",
                        help="inverse of the word filter: build word finds "
                             "from swear words only")
    parser.add_argument("--seed", type=int, default=None,
                        help="random seed, for repeatable puzzles")
    directions = parser.add_mutually_exclusive_group()
    directions.add_argument("--no-diagonals", action="store_true",
                            help="across and down only, either direction")
    directions.add_argument("--no-reverse", action="store_true",
                            help="no backwards words, diagonals allowed")
    directions.add_argument("--across-down", action="store_true",
                            help="across and down only, never backwards")
    directions.add_argument("--all-directions", action="store_true",
                            help="every direction, including backwards")
    parser.add_argument("--snakes", action="store_true",
                        help="word snakes - let words turn corners")
    parser.add_argument("--color", action="store_true",
                        help="print the sheets in color")
    parser.add_argument("--no-headers-footers", action="store_true",
                        help="leave the title, rule, instruction, footer and "
                             "credit off, so the page is just the puzzle")
    args = parser.parse_args(argv)

    if args.list_categories:
        print("Word find categories:")
        for name in sorted(CATEGORIES):
            print(f"  {name}")
        return

    if args.ui:
        if run_ui():
            return
        print("This Python was built without tkinter, so the window cannot "
              "open.  Using the text menu instead.")
        args.menu = True

    if args.menu:
        try:
            answers = run_menu()
        except (EOFError, KeyboardInterrupt):
            sys.exit("\nCancelled.")
        args.type = answers["type"]
        args.level = answers["level"]
        args.category = answers["category"]
        args.count = answers["count"]
        args.output = answers["output"]
        args.allow_profanity = answers["profanity"] == "all"
        args.swear_words = answers["profanity"] == "only"
        args.answers = answers["answers"]
        args.no_diagonals = answers["direction"] == "no-diagonals"
        args.no_reverse = answers["direction"] == "forward"
        args.across_down = answers["direction"] == "across-down"
        args.all_directions = answers["direction"] == "all"
        args.snakes = answers["snakes"]
        args.color = answers["color"]
        args.no_headers_footers = not answers["chrome"]
        args.easy = False

    level = "easy" if args.easy else args.level

    count = args.count
    if count is None:
        try:
            count = int(input("How many puzzle pages? ").strip())
        except ValueError:
            sys.exit("Please give a whole number, e.g.  python puzzlepress.py 5")
    if count < 1:
        sys.exit("Please ask for at least one puzzle.")
    count = min(count, 500)

    raw = args.type.strip().lower()
    if raw == "all":
        kinds = ["word", "number", "crossword", "sudoku"]
    else:
        kinds = []
        for part in raw.split(","):
            part = part.strip()
            if not part:
                continue
            if part not in TYPE_NAMES:
                sys.exit(f"Unknown puzzle type {part!r}. Choose from: "
                         + ", ".join(TYPE_NAMES) + ", or all.")
            if part not in kinds:
                kinds.append(part)

    category = args.category.strip().lower() if args.category else None
    if category and category != "mix" and category not in CATEGORIES:
        sys.exit(f"Unknown category {category!r}. "
                 "Use --list-categories to see them all.")
    if category and "word" not in kinds:
        print("Note: --category only applies to word finds, so it is ignored.")
        category = None

    if args.allow_profanity and args.swear_words:
        sys.exit("Use either --allow-profanity or --swear-words, not both.")
    profanity = ("only" if args.swear_words
                 else "all" if args.allow_profanity else "filter")

    direction = "level"
    if args.no_diagonals:
        direction = "no-diagonals"
    elif args.no_reverse:
        direction = "forward"
    elif args.across_down:
        direction = "across-down"
    elif args.all_directions:
        direction = "all"

    try:
        generate_book(kinds, level, category, count, args.output,
                      seed=args.seed, size=args.size,
                      words_per_page=args.words, dict_path=args.dict_path,
                      profanity=profanity, answers=args.answers,
                      direction=direction, snakes=args.snakes,
                      colorize=args.color,
                      chrome=not args.no_headers_footers)
    except RuntimeError as exc:
        sys.exit(str(exc))


# --------------------------------------------------------------------------
# point-and-click window
# --------------------------------------------------------------------------

UI_KINDS = (
    ("word", "Word find"),
    ("number", "Number search"),
    ("crossword", "Crossword"),
    ("sudoku", "Sudoku"),
    ("all", "Mixed book (all four)"),
)

UI_LEVELS = (
    ("easy", "Easy"),
    ("medium", "Medium"),
    ("hard", "Hard"),
    ("expert", "Expert"),
)


def open_file(path):
    """Hand a file to whatever this computer uses to show PDFs."""
    try:
        if sys.platform.startswith("win"):
            os.startfile(str(path))          # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])
    except OSError:
        pass


def run_ui():
    """Open the window. Returns False when this Python has no tkinter."""
    try:
        import tkinter as tk
        from queue import Empty, Queue
        from tkinter import filedialog, messagebox, ttk
    except ImportError:
        return False

    # Crisp text on high-DPI Windows screens.
    if sys.platform.startswith("win"):
        try:
            from ctypes import windll
            windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass

    names = sorted(CATEGORIES)
    list_labels = (["Dictionary words"]
                   + [name.title() for name in names]
                   + ["Mix - a different one each page"])
    list_values = [None] + names + ["mix"]
    filter_labels = ["Filter profanity", "Allow profanity",
                     "Inverse: swear words only"]
    filter_values = ["filter", "all", "only"]
    filter_by_label = dict(zip(filter_labels, filter_values))
    direction_labels = [label for _, label in DIRECTION_CHOICES]
    direction_by_label = {label: key for key, label in DIRECTION_CHOICES}
    kind_by_label = {label: key for key, label in UI_KINDS}
    level_by_label = {label: key for key, label in UI_LEVELS}
    default_path = app_dir() / "puzzles.pdf"

    reports = Queue()
    busy = {"on": False}
    family = "Segoe UI" if sys.platform.startswith("win") else "Helvetica"

    def ui_font(size, weight="normal"):
        return (family, size, weight)

    root = tk.Tk()
    root.title("Puzzle Press")
    root.configure(bg="#f2f4f7")
    root.resizable(False, False)

    banner = tk.Frame(root, bg="#22303c")
    banner.pack(fill="x")
    tk.Label(banner, text="Puzzle Press", bg="#22303c", fg="#ffffff",
             font=ui_font(19, "bold"), anchor="w").pack(
                 fill="x", padx=20, pady=(16, 2))
    tk.Label(banner,
             text="Large print puzzles on 8.5 x 11 paper, ready to print",
             bg="#22303c", fg="#b9c4ce", font=ui_font(10), anchor="w").pack(
                 fill="x", padx=20, pady=(0, 16))

    body = tk.Frame(root, bg="#f2f4f7")
    body.pack(fill="both", expand=True, padx=20, pady=(16, 14))

    form = tk.Frame(body, bg="#f2f4f7")
    form.pack(fill="x")
    form.columnconfigure(1, weight=1)

    def form_label(row, text):
        tk.Label(form, text=text, bg="#f2f4f7", fg="#3b4854",
                 font=ui_font(10), anchor="w").grid(
                     row=row, column=0, sticky="w", pady=5, padx=(0, 14))

    style = ttk.Style(root)
    style.configure("Pick.TCombobox", padding=4)

    kind_var = tk.StringVar(value=UI_KINDS[0][1])
    level_var = tk.StringVar(value="Medium")
    list_var = tk.StringVar(value=list_labels[0])
    filter_var = tk.StringVar(value=filter_labels[0])
    direction_var = tk.StringVar(value=direction_labels[0])
    snakes_var = tk.BooleanVar(value=False)
    color_var = tk.BooleanVar(value=False)
    bare_var = tk.BooleanVar(value=False)
    answers_var = tk.BooleanVar(value=False)
    pages_var = tk.StringVar(value="8")
    output_var = tk.StringVar(value=str(default_path))

    form_label(0, "Puzzle type")
    kind_box = ttk.Combobox(form, textvariable=kind_var, state="readonly",
                            values=[label for _, label in UI_KINDS],
                            style="Pick.TCombobox", font=ui_font(10))
    kind_box.grid(row=0, column=1, columnspan=2, sticky="ew", pady=5)

    form_label(1, "Level")
    level_box = ttk.Combobox(form, textvariable=level_var, state="readonly",
                             values=[label for _, label in UI_LEVELS],
                             style="Pick.TCombobox", font=ui_font(10))
    level_box.grid(row=1, column=1, columnspan=2, sticky="ew", pady=5)

    form_label(2, "Word list")
    list_box = ttk.Combobox(form, textvariable=list_var, state="readonly",
                            values=list_labels, style="Pick.TCombobox",
                            font=ui_font(10))
    list_box.grid(row=2, column=1, columnspan=2, sticky="ew", pady=5)

    form_label(3, "Word filter")
    filter_box = ttk.Combobox(form, textvariable=filter_var, state="readonly",
                              values=filter_labels, style="Pick.TCombobox",
                              font=ui_font(10))
    filter_box.grid(row=3, column=1, columnspan=2, sticky="ew", pady=5)

    form_label(4, "Directions")
    direction_box = ttk.Combobox(form, textvariable=direction_var,
                                 state="readonly", values=direction_labels,
                                 style="Pick.TCombobox", font=ui_font(10))
    direction_box.grid(row=4, column=1, columnspan=2, sticky="ew", pady=5)

    form_label(5, "Extras")
    extras_row = tk.Frame(form, bg="#f2f4f7")
    extras_row.grid(row=5, column=1, columnspan=2, sticky="w", pady=5)
    snakes_check = tk.Checkbutton(
        extras_row, text="Word snakes - let words turn corners",
        variable=snakes_var, bg="#f2f4f7", fg="#3b4854",
        activebackground="#f2f4f7", activeforeground="#3b4854",
        selectcolor="#ffffff", highlightthickness=0, anchor="w",
        font=ui_font(10))
    snakes_check.pack(side="left")

    form_label(6, "Color")
    color_check = tk.Checkbutton(
        form, text="Colorize everything - dark inks, easy to read",
        variable=color_var, bg="#f2f4f7", fg="#3b4854",
        activebackground="#f2f4f7", activeforeground="#3b4854",
        selectcolor="#ffffff", highlightthickness=0, anchor="w",
        font=ui_font(10))
    color_check.grid(row=6, column=1, columnspan=2, sticky="w", pady=5)

    form_label(7, "Layout")
    bare_check = tk.Checkbutton(
        form, text="Clean pages - no headers or footers",
        variable=bare_var, bg="#f2f4f7", fg="#3b4854",
        activebackground="#f2f4f7", activeforeground="#3b4854",
        selectcolor="#ffffff", highlightthickness=0, anchor="w",
        font=ui_font(10))
    bare_check.grid(row=7, column=1, columnspan=2, sticky="w", pady=5)

    form_label(8, "Pages")
    pages_row = tk.Frame(form, bg="#f2f4f7")
    pages_row.grid(row=8, column=1, columnspan=2, sticky="w", pady=5)
    pages = ttk.Spinbox(pages_row, textvariable=pages_var, from_=1, to=200,
                        width=5, font=ui_font(10))
    pages.pack(side="left")
    tk.Label(pages_row, text="one puzzle per page", bg="#f2f4f7",
             fg="#7a8894", font=ui_font(9)).pack(side="left", padx=(10, 0))

    form_label(9, "Answer keys")
    answers_check = tk.Checkbutton(
        form, text="Add keys at the end - four to a page",
        variable=answers_var, bg="#f2f4f7", fg="#3b4854",
        activebackground="#f2f4f7", activeforeground="#3b4854",
        selectcolor="#ffffff", highlightthickness=0, anchor="w",
        font=ui_font(10))
    answers_check.grid(row=9, column=1, columnspan=2, sticky="w", pady=5)

    form_label(10, "Save as")
    path_row = tk.Frame(form, bg="#f2f4f7")
    path_row.grid(row=10, column=1, columnspan=2, sticky="ew", pady=5)
    path_row.columnconfigure(0, weight=1)
    path_entry = tk.Entry(path_row, textvariable=output_var,
                          font=ui_font(10), relief="flat", bg="#ffffff",
                          highlightthickness=1,
                          highlightbackground="#c6ccd4",
                          highlightcolor="#2f6f9f")
    path_entry.grid(row=0, column=0, sticky="ew", ipady=4)

    actions = tk.Frame(body, bg="#f2f4f7")
    actions.pack(fill="x", pady=(14, 10))

    def choose_output():
        current = Path(output_var.get().strip() or "puzzles.pdf")
        start = current.parent if current.parent.is_dir() else Path.cwd()
        picked = filedialog.asksaveasfilename(
            parent=root, title="Save the puzzle book as",
            defaultextension=".pdf", initialfile=current.name,
            initialdir=str(start),
            filetypes=[("PDF file", "*.pdf"), ("All files", "*.*")])
        if picked:
            output_var.set(picked)

    browse = ttk.Button(path_row, text="Browse...", command=choose_output)
    browse.grid(row=0, column=1, padx=(8, 0))

    status_var = tk.StringVar(
        value="Pick a puzzle type, then press Make puzzle book.")
    bar = ttk.Progressbar(body, mode="indeterminate")

    def set_status(text):
        status_var.set(text)

    def refresh():
        word_list = kind_var.get() in ("Word find",
                                       "Mixed book (all four)")
        list_box.configure(state="readonly" if word_list else "disabled")
        uses_words = kind_var.get() not in ("Number search", "Sudoku")
        filter_box.configure(state="readonly" if uses_words else "disabled")
        opens = kind_var.get() not in ("Crossword", "Sudoku")
        direction_box.configure(state="readonly" if opens else "disabled")
        snakes_check.configure(state="normal" if opens else "disabled")
        bar.configure(mode="indeterminate")

    kind_box.bind("<<ComboboxSelected>>", lambda event: refresh())

    def finish():
        busy["on"] = False
        bar.stop()
        bar["value"] = 0
        go.configure(state="normal")
        saved = Path(output_var.get().strip())
        show.configure(state="normal" if saved.is_file() else "disabled")

    def watch():
        while True:
            try:
                tag, text = reports.get_nowait()
            except Empty:
                break
            if tag == "log":
                set_status(text)
            elif tag == "done":
                finish()
                set_status(f"Saved {text}")
            else:
                finish()
                set_status("Could not make the puzzles.")
                messagebox.showerror("Could not make the puzzles", text,
                                     parent=root)
        if busy["on"]:
            root.after(100, watch)

    def make():
        if busy["on"]:
            return
        path = output_var.get().strip().strip('"')
        if not path:
            messagebox.showwarning("Save as",
                                   "Type a file name for the PDF.",
                                   parent=root)
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
            output_var.set(path)
        try:
            count = int(pages_var.get())
        except (TypeError, ValueError):
            count = 0
        if count < 1:
            messagebox.showwarning(
                "Pages", "Type how many pages to make (1 or more).",
                parent=root)
            return
        count = min(count, 500)
        pages_var.set(str(count))

        kind = kind_by_label[kind_var.get()]
        level = level_by_label[level_var.get()]
        category = list_values[list_labels.index(list_var.get())]
        profanity = filter_by_label[filter_var.get()]
        direction = direction_by_label[direction_var.get()]
        snakes = snakes_var.get()
        colorize = color_var.get()
        chrome = not bare_var.get()
        answers = answers_var.get()
        kinds = (["word", "number", "crossword", "sudoku"]
                 if kind == "all" else [kind])

        busy["on"] = True
        go.configure(state="disabled")
        show.configure(state="disabled")
        bar.start(12)
        set_status(f"Making {count} page(s) at {level_var.get().lower()} "
                   "level...")

        def work():
            try:
                generate_book(kinds, level, category, count, path,
                              profanity=profanity, answers=answers,
                              direction=direction, snakes=snakes,
                              colorize=colorize, chrome=chrome,
                              log=lambda text: reports.put(("log", text)))
                reports.put(("done", path))
            except Exception as exc:      # noqa: BLE001 - shown in the window
                reports.put(("failed", str(exc)))

        threading.Thread(target=work, daemon=True).start()
        root.after(100, watch)

    def open_output():
        path = output_var.get().strip()
        if not Path(path).is_file():
            messagebox.showinfo("Open PDF",
                                "Make the puzzle book first.",
                                parent=root)
            return
        open_file(path)

    go = tk.Button(actions, text="Make puzzle book", command=make,
                   bg="#1f7a4d", fg="#ffffff", activebackground="#196340",
                   activeforeground="#ffffff", font=ui_font(11, "bold"),
                   relief="flat", padx=20, pady=9, cursor="hand2",
                   disabledforeground="#dfe6e2")
    go.pack(side="left")

    show = tk.Button(actions, text="Open PDF", command=open_output,
                     bg="#e3e7ec", fg="#22303c", activebackground="#d3d9e0",
                     font=ui_font(11), relief="flat", padx=18, pady=9,
                     cursor="hand2", state="disabled")
    show.pack(side="left", padx=10)

    bar.pack(fill="x", pady=(2, 8))
    tk.Label(body, textvariable=status_var, bg="#f2f4f7", fg="#4a5866",
             font=ui_font(9), anchor="w", justify="left",
             wraplength=470).pack(fill="x")

    refresh()
    root.update_idletasks()
    width, height = root.winfo_width(), root.winfo_height()
    left = max(0, (root.winfo_screenwidth() - width) // 2)
    top = max(0, (root.winfo_screenheight() - height) // 3)
    root.geometry(f"+{left}+{top}")
    root.mainloop()
    return True


if __name__ == "__main__":
    main()
