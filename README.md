# Move it, Cat! — v1.3

A **Schwung** sound-generator module for Ableton Move by **AnomalyCat**: a synthwave / retrowave / darkwave / vaporwave drum machine with 16 synthesized kits.

**All kits, patterns, and fills tuned personally by AnomalyCat.**

Companion module: **Play it, Cat!** (MIDI FX pattern player) - a separate repository. Move it, Cat! also plays from Move's pads, clips or any MIDI source.

## Install
1. Download **`move-it-cat-v1.3.tar.gz`** from this repository's **Releases** page (right side of the GitHub page).
2. Open Schwung Manager in a browser (`http://move.local:7700`) → **Modules → Install from File** and pick the file.
3. On a track, set **Synth = Move it, Cat!** and play pads 1-16 (notes 36-51).

## Features
**Pages:** KIT (Kit, Volume, Tune, Decay, Machine, Tom Pitch, Drive, Tone) → Sound → Pads → Pad Tape / Lo-Fi → FX → Bus → the four graphics pages.

- **16 kits tuned by AnomalyCat**, each its own instrument (converter character + kick / snare variant + its own voicing).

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

- **Machine:** Kit Default, or force a converter character on any kit: **Warm 8-Bit** (companded 8-bit, warm and grainy),
  **Crisp 8-Bit** (linear 8-bit with 6-bit cymbals, harder click), **Clean 11-Bit** (wave designer + resonant analog-style low-pass).
- **Tom Pitch** (all four toms) and Play it, Cat!'s **Fill Tom Pitch** (sent on CC 102 while fills play).
- **Sound page:** Stereo Width, Velocity Sens, **Vel Humanize**, Drive, Tone.
  **Vel Humanize** (0-100 %, default 0) gives every hit a small random velocity change, like a drummer who never hits exactly the
  same way twice: kick and crash stay steady, snare a little looser, hats, shaker and ride move the most (at 100 %: about ±4 % level on
  kick / snare, about ±9-13 % on hats and shaker). The average level does not change and the drum sounds themselves are untouched -
  at 0 the output is identical to the kits as designed.
- **Per pad:** tune, decay, tone, level, pan, verb send, pitch sweep, noise, tape filter, lo-fi filter, Reset Pad.
- **FX / Bus:** gated reverb (gate time, room size, predelay), chorus, lo-fi, tape wobble, vinyl dust, bus glue, kick-keyed pump on the
  reverb / hats, reverse swell (note 52) with swell tone.
- Notes 36-51 = the 16 Move pads; the ride is on note 53.

## Graphics
Settings use Schwung's own knob pages - one page per settings level, no duplicates. The space-cat art lives on the four graphics pages at the end.

The module ends with four full-screen space-cat / synthwave pages. They have no controls, do not follow the music (only slow ambient
motion), draw at most 15 frames a second and only while on screen.

| | Page |
|---|---|
| 1 | **Zero-G**: the helmet cat floating between a banded gas giant and a ringed planet |
| 2 | **Sunset Grid**: the big close-up cat, striped sun behind a wireframe ridge, endless grid |
| 3 | **Mixtape**: a synthwave cassette whose two reels are spinning space-cat heads in round helmets |
| 4 | **Warp Speed**: the cat flying head-on through hyperspace streaks |

## Saved sets
Sets saved with 1.0 and the earlier test builds load into 1.3 (kits, grooves and fills are stored by slot, so a set that used a
replaced slot now plays its replacement): kits, grooves, fills (including Random) and your edits are kept, and settings that
no longer exist (the old graphics controls) are ignored.


## Build from source
- `./build.sh` builds the install file into `dist/` (needs python3 + numpy + Pillow, and zig - `pip install ziglang` works - or an aarch64 cross gcc). The version comes from `VERSION`.
- `tools/run_tests.sh` builds a desktop copy of the engine and runs its tests (cc + node).
- Sound and screens are tested in desktop harnesses; behaviour on the Move itself is checked by hand on a device.

## Credits
Created by **AnomalyCat**. Developed with the help of an AI coding assistant (Microsoft Copilot).

MIT license - see `LICENSE`.
