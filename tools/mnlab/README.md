# MN lab - how the modern "MN" kits, grooves and fills were made (1.4)

Everything here is the analysis workflow used for the 1.4 "MN" (modern) material. It is a workshop, not part of the module: nothing in here
is built into the install file, and no audio from the examples is stored in this repository.

Input: drums-only stems (mp3 / wav) of modern synthwave, outrun, darkwave and vaporwave examples.

1. `transcribe.py` - finds the tempo and a steady 16th-note grid, and measures the energy rise in a kick band, a snare-noise band and a hat band.
2. `steps.py` - spectrum of every 16th step (12 bands) just after and just before the step.
3. `grid2.py` - classifies each step as kick / snare / hat from that spectrum, finds the bars, and returns the most common bar (A), its closest
   variation (B) and the turnaround / fill bars. `hits.py` also pulls one median kick / snare / hat hit per example (used only as a measuring
   stick for tuning the synth: `../kitlab/kitlab.py`).
4. `levelmatch.py` and `pairmatch.py` - keep every MN kit as loud as the vintage kit it was built from, and each MN kit with its own groove
   as loud (K-weighted) and as bassy (<120 Hz) as the vintage kits with theirs. Only MN kits are ever touched.
5. `dupes_kits.py`, `dupes_patterns.py`, `dupes_fills.py` - near-duplicate finders (mel-spectrum distance for kits, velocity-weighted hit overlap
   for grooves and fills). Anything closer than the threshold in the README was merged away.
6. `notehash.c`, `fillcap.c`, `uistate.c`, `render_mix.c`, `roundtrip.py` - regression helpers: hash of the notes a Play it, Cat! build plays,
   fill capture, the step timing the DSP reports to the screen, a full Play it, Cat! -> Move it, Cat! render, and a transcribe-the-render check.

The scripts expect the two modules checked out side by side (Move it, Cat! and Play it, Cat!) and `cc`, `ffmpeg`, python3 with numpy, scipy,
librosa and scikit-learn.
