# Move it, Cat! — v1.4.3

A **Schwung** sound-generator module for Ableton Move by **AnomalyCat**: a synthwave / retrowave / darkwave / vaporwave drum machine with 21 synthesized kits (16 vintage-style + 5 modern "MN" kits).

**All kits, patterns, and fills tuned personally by AnomalyCat.**

Companion module: **Play it, Cat!** (MIDI FX pattern player) - a separate repository. Move it, Cat! also plays from Move's pads, clips or any MIDI source.

## Install
1. Download **`move-it-cat-v1.4.3.tar.gz`** from this repository's **Releases** page (right side of the GitHub page).
2. Open Schwung Manager in a browser (`http://move.local:7700`) → **Modules → Install from File** and pick the file.
3. On a track, set **Synth = Move it, Cat!** and play pads 1-16 (notes 36-51).

## Features
**Pages (5 settings pages):** KIT (Kit, Volume, Tune, Decay, Machine, Tom Pitch, Drive, Tone) → Sound → FX → Bus → **Drum** → the four graphics pages.

**The Drum page** (one page for every drum): **knob 1 chooses the drum** (Edit Pad), and knobs 2-8 shape it - **2 Level, 3 Pan, 4 Tune, 5 Decay, 6 Tone, 7 Verb Send, 8 Noise**. The page title shows the drum; the jog **click auditions** it; **Shift + hitting a pad** jumps to this page with that drum selected. (Before 1.4 b6 there were 22 separate pad pages.) Not on the device page, to fit seven knobs: **Pitch Sweep, Tape Filter, Lo-Fi Filter and Reset Pad** - the least used per-drum settings. They keep working (a kit's own values still apply and saved sets keep them); the Remote UI's **DRUMS** tab sets all ten per-drum settings (not Reset Pad: changing the kit resets them), and external controllers still see Reset Pad.

- **21 kits tuned by AnomalyCat** (16 vintage-style, then 5 modern kits whose names start with **MN**), each its own instrument (converter character + kick / snare variant + its own voicing). The module starts on **Velvet Vice**.

| Kit | Converter | Character |
|---|---|---|
| Neon Skyline | Warm 8-Bit | warm, lush modern synthwave: punchy kick, tight gated snare, tight bright hats |
| Hexagon Sunset | Clean 11-Bit | hex-pad electronic kit at sunset: deep diving toms, pew snare, punchy and glued |
| Outrun Chrome | Crisp 8-Bit | night-drive outrun at 120 BPM: hard saturated kick, crisp 8-bit snare with body (wires kept low - no fuzz), tight 16th hats, round toms, long gritty crash, heavily glued + gently pumping bus |
| Palm Vice | Warm 8-Bit | bright radio-pop synthwave: snappy kick, crisp gated snare, sparkling hats |
| Darkwave Drive | Crisp 8-Bit | dark night-drive: distorted kick, long dark snare tail, metallic toms |
| Mallsoft Plaza | Clean 11-Bit | slowed, soft and chorused, like drums echoing through an empty mall |
| Tape Odyssey | Warm 8-Bit | dreamy lo-fi synthwave: soft round kick, mellow short-gated snare, warm tape, wide chorus, airy shaker |
| Laser Cat | Crisp 8-Bit | space-age synthwave: laser toms, pew snare, wide shimmering plate |
| Velvet Vice | Crisp 8-Bit | dark French-touch pressure: saturated pounding kick, tight snare + clap stack, short dark gate, metallic toms, heavy glue + pump |
| Speedboat Dusk | Warm 8-Bit | breezy retro synth-pop: bright snappy kick, crisp gated snare + clap, sparkling 16th hats, tambourine shaker, chorused congas |
| Moon Caller | Warm 8-Bit | night call: round low kick, dark snare in a big gated plate, soft hats |
| Autodrive | Crisp 8-Bit | night chase: clicky kick, bright snare + clap stack, tight 16th hats, pumping bus |
| Sunset Kids | Clean 11-Bit | sunset synthwave: warm kick, fat gated snare, wide chorus, airy tambourine-hats |
| Endless Summer | Warm 8-Bit | laid-back sunset drive: soft round kick, side-stick, warm congas, gentle tape |
| After Hours | Warm 8-Bit | 80s pop: punchy bright kick, huge snare + clap with long plate, crisp hats |
| Mountain Gate | Warm 8-Bit | epic mountain-top synthwave: deep round kick with a soft click, huge gated snare + clap in a big short room, big electronic toms that dive, crisp 16th hats, long dark crash |
| MN Dark Pulse | Clean 11-Bit | modern darkwave: deep long kick, bright cracking snare, crisp 8th hats |
| MN Midnight Run | Clean 11-Bit | modern outrun: tight punchy kick, round mid snare, fast short 16th hats |
| MN Chrome Cruise | Clean 11-Bit | modern outrun cruise: low short kick, dark noisy snare, quarter hats |
| MN Turbo Ghost | Clean 11-Bit | modern fast outrun: punchy kick, bright snare with ghost notes, airy hats |
| MN Neon Syncopate | Clean 11-Bit | modern syncopated synthwave: higher round kick, fat snare, short hats |

- **Machine:** Kit Default, or force a converter character on any kit: **Warm 8-Bit** (companded 8-bit, warm and grainy),
  **Crisp 8-Bit** (linear 8-bit with 6-bit cymbals, harder click), **Clean 11-Bit** (wave designer + resonant analog-style low-pass).
- **Tom Pitch** (all four toms) and Play it, Cat!'s **Fill Tom Pitch** (sent on CC 102 while fills play).
- **Sound page:** Stereo Width, Velocity Sens, **Vel Humanize**, Drive, Tone.
  **Vel Humanize** (0-100 %, default 0) gives every hit a small random velocity change, like a drummer who never hits exactly the
  same way twice: kick and crash stay steady, snare a little looser, hats, shaker and ride move the most (at 100 %: about ±4 % level on
  kick / snare, about ±9-13 % on hats and shaker). The average level does not change and the drum sounds themselves are untouched -
  at 0 the output is identical to the kits as designed.
- **Per pad:** level, pan, tune, decay, tone, verb send, noise (Drum page); pitch sweep, tape filter and lo-fi filter (Remote UI, external controllers); Reset Pad (external controllers).
- **FX / Bus:** gated reverb (gate time, room size, predelay), chorus, lo-fi, tape wobble, vinyl dust, bus glue, kick-keyed pump on the
  reverb / hats, reverse swell (note 52) with swell tone.
- Notes 36-51 = the 16 Move pads; the ride is on note 53.

### 1.4: modern "MN" kits, flush levels, a quieter closed hat
- **MN kits** (Dark Pulse, Midnight Run, Chrome Cruise, Turbo Ghost, Neon Syncopate) were tuned against kick, snare and hat hits
  extracted from AnomalyCat's modern synthwave / outrun / darkwave / vaporwave drum examples (`tools/mnlab` has the analysis scripts).
  Their voices are level-matched to the vintage kit each was built from (measured, K-weighted, one dry hit per drum: every drum except the
  kick within 0.6 dB; the kick 2.0-3.1 dB lower, trimmed so the bass of a whole groove matches - kick bass below 120 Hz 1.2-2.6 dB lower than the
  twin's). Played with their MN groove through the kit's own FX they land about 0-1.4 dB below the vintage kits' average loudness and about
  0.4-2.1 dB above their average bass, inside the spread of the vintage kits themselves (`tools/mnlab/levelmatch.py`, `pairmatch.py`).
  Kits that ended up sounding like a vintage kit (within 4 dB on a mel-spectrum comparison, `tools/mnlab/dupes_kits.py`) were removed:
  the closest two kits are now 6.1 dB apart (two of the vintage kits).
- **Closed hat 30 % quieter** in every kit by default (the hat's level is 0.7 x what it was); the per-pad Level still goes up to 100.
- Kit slots: sets saved with the beta builds that had ten MN kits open the vintage kit a removed MN kit was built from.

### Kits re-tuned against classic 80s drum machines
Every kit was measured against recordings of classic 1980s drum machines - a different set of references for each kit - and its voices
re-tuned toward them: pitch, pitch drop, decay, brightness and noisiness of each drum. **The sound is still 100% synthesized**: no samples
are stored or played; the recordings were only used as a measuring stick (`tools/kitlab`). Each kit keeps its own converter character,
gate, room and bus. Pads now show the tuning in their per-pad **Tune** values; **Reset Pad** returns to them.

## Graphics
Every settings page is a **Spotlight** page: the parameter you touch or turn is one big **cat knob** with its name and a large value
(10-px capitals) across the whole width; the page's eight parameters are a strip of small cat knobs underneath, each with a **3-letter tag**
(the selected tag is inverted; tags are unique on a page, at least 2 px apart, and use Schwung's own 4x5 font). **The whole knob turns** -
scalloped body, cat face and all - and a short **forehead line** (half as long as in the b7 test builds) on the cat's forehead points at the value (7:30 = minimum, straight up = the
middle, 4:30 = maximum; 48 positions over the sweep). On/off settings are a **cat-head slider**: hollow track + light cat head on the left = off,
lit track + dark cat head on the right = on. Long names and values wrap onto two lines.

To make room for the tags the space cat no longer takes a column on the settings pages: a small cat head sits in the title bar. The full space cat
is on the four full-screen pages and in the web UI. Screens, knobs and sliders are drawn by the module itself (`ui_chain.js`), so Schwung adds no
second stock knob page: one page per settings level. Both modules share this code (`common/`, kept identical by `tools/check_common.py`).

The module ends with four full-screen space-cat / synthwave pages. They have no controls, do not follow the music (only slow ambient
motion), draw at most 15 frames a second and only while on screen. The cat and his stars are drawn by the module itself (`ui_chain.js`),
so Schwung adds no second stock knob page: one page per settings level.

| | Page |
|---|---|
| 1 | **Zero-G**: the helmet cat floating between a banded gas giant and a ringed planet |
| 2 | **Sunset Grid**: the big close-up cat, striped sun behind a wireframe ridge, endless grid |
| 3 | **Mixtape**: a compact cassette (real 1.59 : 1 proportions, corner screws, paper label with sunset stripes, window, head section with capstan holes) whose two hubs are spinning space-cat heads in round helmets; the wound tape moves from one reel to the other and the tape runs along the bottom |
| 4 | **Warp Speed**: the cat flying head-on through hyperspace streaks |

### Remote UI (in the browser)
Open Schwung Manager (`http://move.local:7700`) -> **Remote UI**: with Move it, Cat! loaded on a track, its own page replaces the auto-generated
controls (KIT, SOUND, FX, BUS, plus DRUMS and MIXER tabs). It uses the same parameters, names, ranges and value text as the device.
- **Look:** themed after the **Galaxy Meow** scene of the Space Cat Visualizer - a **still picture** of its spiral galaxy in cosmic neon (cyan / violet /
  pink) as the background, glass-dome panels with a white-cyan rim - and the **white helmet cat** from the visualizer (glass dome, collar with the
  violet stripe, bolts, status lamps, nameplate, glowing antenna). The background is darkened so every control stays readable: `tools/webui_test/contrast.py` measures the contrast of all text against the pixels behind it on every tab at desktop and phone width (lowest ratio now above 4.7:1; 4.5:1 is the WCAG limit for small text). The picture is embedded in the page (about 90 KB), nothing animates in it, and the only motion is the cat blinking, hovering and his lamps (CSS, off when the tab is hidden or reduced motion is on): the page uses about 2.5 % of one core while idle (it used 24 % before).
- **Dropdowns:** the kit is a **dropdown** (grouped: vintage-style / MN modern) with previous / next arrows and keyboard support, instead of a wall of buttons.
- **Cat knobs** that turn as a whole (forehead line = the position, no eyes - like the device), cat-head on/off sliders, drag up/down (Shift = fine, mouse wheel, arrow keys,
  Home / End; works with touch).
- It **follows the Move**: change something on the device and the page changes within about a fifth of a second, and the other way round.
- **DRUMS**: pick a drum, then its 10 settings (tune, decay, tone, level, pan, verb send, pitch sweep, noise, tape, lo-fi). **MIXER**: a cat-head fader (level) and a pan knob for every one of the 17 pads.
- Needs a Schwung with Remote UI custom pages (`web_ui.html`, in 1.12). The page loads nothing from the internet. The module hands the page a
  full snapshot of its settings (`rsnap`) because the saved state of Move it, Cat! is deliberately compact.
- If the page ever looks wrong, the manager's **Interface: Default** switch shows the plain auto-generated controls for every parameter.

### 1.4.3: toms back down, a real cassette
- **Toms 4 semitones lower, in all 21 kits.** The four toms (low, mid, high, floor) are tuned exactly as in 1.4.0 again: the +4 of 1.4.1 is undone. Only the 84 default tom Tunes changed (each is the 1.4.2 value minus 4); every other setting, including the hat / tom **Level 15** of 1.4.2, is as it was. tools/test_v143.c checks this for all 21 kits against the 1.4.2 engine: the defaults, that nothing else moved, that putting a tom's old Tune back renders it bit for bit as 1.4.2, and that each tom measures about 4 semitones lower (x0.79 in frequency). **Tom Pitch** (the global knob) still shifts all toms from the new default, and a saved set that set a tom's Tune itself keeps it.
- **Mixtape redrawn as a real cassette.** The old page was a plain box twice as wide as tall. It now has the proportions of a compact cassette, corner screws, a white paper label with two sunset stripes and writing lines, a window with two reels of wound tape, and the trapezoid head section at the bottom with its two capstan holes, the head opening and the tape across the front. The hubs are still the spinning space-cat heads in round helmets; the wound tape moves from one reel to the other over about 90 seconds (the emptier reel turns faster), and the tape running along the bottom of the window crawls. Nothing follows the music, as on the other pages.

### 1.4.2: hats and toms at Level 15
**The default Level of the closed hat, the open hat and the four toms (low, mid, high, floor) is 15 (%) in all 21 kits** (it was 17-76 for the closed hat, 42-72 for the open hat and 59-88 for the toms, kit by kit). Only those 126 numbers changed: every other setting of every voice and every global default is as in 1.4.1, and with a hat's or tom's Level put back to its 1.4.1 value it sounds exactly like 1.4.1 (tools/test_v142.c checks both for all 21 kits).
Measured on a single hit at velocity 100, the hits are quieter by about 7 dB (closed hat) to 10 dB (open hat) and 7-9 dB (toms) in the middle of the 21 kits - less on the toms than the Level drop alone suggests, because the loud toms of the old defaults were already being held back by the engine's output stage (their peak barely moved).
**Saved sets:** a set stores only what you changed from the kit's defaults, so a set whose hats and toms you never touched plays the new, quieter defaults after the update; a Level you set yourself keeps its saved value. Per drum, **Level** (Drum page, knob 2) still goes from 0 to 100.

### 1.4.1: higher toms
**The four toms (low, mid, high, floor) of every kit are tuned +4 semitones** from their 1.4.0 values - all 21 kits. Only the toms changed: every other drum of every kit renders bit for bit as in 1.4.0, and with a tom's own Tune put back to its old value it is the 1.4.0 tom exactly (tools/test_tomtune.c checks both for all 84 toms; the measured pitch is x1.23 to x1.32, +4 semitones being x1.26). Like every tune-up on these converters, a higher tom is also a little shorter (about 20% at +4).
The new values are the toms' own **Tune** (Drum page, per pad), so **Tom Pitch** still starts at 0 and moves all four toms up or down from the new default, and **Kit Tune** still moves the whole kit. **Saved sets:** a set stores only what you changed from the kit's defaults, so a set that uses a kit with untouched toms plays the new, higher toms after the update; a tom you tuned yourself (or a Tom Pitch you set) keeps the value it was saved with.

### 1.4 final: sound changes in the last round
- **New default kit: Velvet Vice** (before: Neon Skyline). A fresh module loads Velvet Vice together with that kit's own settings; saved sets still open the kit they were saved with.
- **Hard-hitting synthwave kicks** in **Neon Skyline, Hexagon Sunset, Darkwave Drive, Laser Cat, Sunset Kids and Mountain Gate.** The old kick in these six was a heavily saturated sine
  (Tone near 100 squared it off) at about 55 Hz whose pitch dive was over in ~10 ms and that rang on for half a second or more: a deep, hard "donk". The new kick (kick character 2 in `tools/kits_data.py`)
  drops from about 2.4x its body pitch over ~35 ms so you hear the thump, saturates gently, is loudest in its first 60 ms and then eases into a tighter tail, with a stronger knock and a harder beater click.
  Measured on the dry renders: body decay (time to half level in the 30-150 Hz band) 73-130 ms -> 53-68 ms (the other kits' kicks: 43-51 ms), pitch over the first 14 ms about 130-150 Hz settling to
  about 60 Hz, beater click up by 5-8.5 dB, and the loudness is now about 1 dB above the other kits' kicks (the old six were about 3.5 dB above them). The kicks of all other kits are bit-identical to before.
- **Crash and ride rebuilt, all 21 kits.** The old cymbals were six fixed-pitch square waves (the classic drum-machine recipe), which shows up as dozens of razor-thin lines in a spectrogram and as a static, machine-like ring.
  The new crash is noise through six resonant bands (the same partial ratios, a little different on every strike), a high-pass, and a low-pass that closes as it rings out (the highs die first, like a real cymbal), with a soft
  4 ms strike and a short louder burst on top. The ride is the same idea with four bands, a stick ping and a bell whose second partial is detuned. Measured: crash pitched peaks 21 dB -> 10 dB above the noise floor, spectral flatness
  0.09 -> 0.22, and the crash's brightness now falls about 17 % between 0.1 s and 0.7 s (before: not at all); the ride used to get brighter as it died away (+16 %), now it fades slightly (-4 %).
  Loudness is matched to the old cymbals per kit (crash within -1.4 / +2.1 dB, ride within -0.6 / +0.4 dB), so the kit balance is unchanged.
  The Crisp kits' cymbal converter is less crunchy (96 instead of 32 quantisation levels). The hats are unchanged.
- **Proof that nothing else moved:** against the b7 build, 309 of the 309 other kit / drum renders (all 21 kits x all 17 drums, minus the 48 changed ones) are bit-identical (`tools/test_humanize.c`).

### 1.4 final: screen polish
- **Forehead line half as long** on every cat knob, on the device (all three knob sizes) and in the web UI.
- **Knob tags:** the selected tag's inverted box has rounded corners, and the tags are spaced 3 px apart wherever the row has room (2 px minimum), so the box no longer touches its neighbours.
- **Web page:** dark native scrollbars and form controls, a pink text-selection colour, no flash when tapping on a phone, a thin neon scrollbar in the dropdown list and a subtle brighten when you hover a card.

### 1.4 final: fixes found in the last full test pass
- **Click on loud peaks (fixed).** The master safety limiter jumped from 0.95 straight down to 0.75 at its threshold, a hard step (a click) on any peak above
  0.95 (about -0.4 dBFS). It is now a smooth knee: untouched up to 0.9, then a curve that tops out at 1.0. Normal playback (peaks around -3 dBFS) is bit-identical.
- **Reverb / filter tails cost 7x more CPU for the first seconds (fixed).** Decaying tails pass through denormal numbers, which CPUs process very slowly; the
  engine now switches flush-to-zero on while it renders and restores the host's setting afterwards (measured on a desktop CPU: 140 ms -> 20 ms of work for one
  second of audio at the start of a tail). The 16-bit output does not change.
- **Memory / undefined-behaviour check:** every C test now also runs under AddressSanitizer + UndefinedBehaviorSanitizer (`sh tools/sanitize.sh`): clean.
- **Stress test:** all 21 kits x (defaults, every knob at its maximum) x 12 s of all 17 drums at full velocity: no hard-clipped sample, no DC offset.
- **The AArch64 (Move) build** compiles without warnings; the flush-to-zero code path for it was compiled but not run (no ARM device here).

## Saved sets
Sets saved with 1.0 and the earlier test builds load into 1.4 (kits, grooves and fills are stored by slot, so a set that used a
replaced slot now plays its replacement): kits, grooves, fills (including Random) and your edits are kept, and settings that
no longer exist (the old graphics controls) are ignored.


## Build from source
- `tools/kitlab/kitlab.py` - the kit lab used for 1.4: compares the kits against your own WAV one-shots and tunes them toward them
  (`compare` / `tune` / `selftest`; see the top of the file).
- `./build.sh` builds the install file into `dist/` (needs python3 + numpy + Pillow, and zig - `pip install ziglang` works - or an aarch64 cross gcc). The version comes from `VERSION`.
- `tools/run_tests.sh` builds a desktop copy of the engine and runs its tests (cc + node).
- Sound and screens are tested in desktop harnesses; behaviour on the Move itself is checked by hand on a device.

## Credits
Created by **AnomalyCat**. Developed with the help of an AI coding assistant (Microsoft Copilot).

MIT license - see `LICENSE`.


### Clap Stack (1.4)
On the Sound page. Every snare hit also fires the kit's clap at this level (0 = off, the default), for the big layered 80s snare.
