"""MN lab round trip: render an MN groove (Play it, Cat! -> Move it, Cat!, no autofill, no humanize), run the SAME analysis chain used on
the examples (transcribe -> steps -> grid2) and compare the recovered kick / snare lanes with what the pattern says."""
import subprocess, sys, os, re, json, numpy as np, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grid2, grid
LAB = os.path.dirname(os.path.abspath(__file__))
def render(kit, style, bpm, bars, out):
    f32 = out + '.f32'; subprocess.run([os.path.join(LAB, 'render_mix'), os.path.join(LAB, 'mc.so'), os.path.join(LAB, 'pc.so'), str(kit), style, str(bpm), str(bars), f32, '70', '-1'], check=True)
    x = np.fromfile(f32, np.float32).reshape(-1, 2).mean(1); os.remove(f32)
    w = wave.open(out, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes()); w.close()
def pattern(style):
    s = open(os.environ.get('PATTERNS_H', os.path.join(LAB, '..', '..', '..', 'play-it-cat', 'play-it-cat', 'patterns.h'))).read()
    m = re.search(r'\{ "%s", \d+, \{(.*?)\} \} \}' % re.escape(style), s, re.S); lanes = {}
    for l in re.finditer(r'\{(\w+),(E|"[^"]*"),(E|"[^"]*")\}', m.group(1)):
        lanes[l.group(1)] = tuple('.' * 16 if x == 'E' else x.strip('"') for x in (l.group(2), l.group(3)))
    return lanes
if __name__ == '__main__':
    kit, style, bpm = int(sys.argv[1]), sys.argv[2], float(sys.argv[3]); wav = '/tmp/rt.wav'; render(kit, style, bpm, 24, wav)
    subprocess.run([sys.executable, os.path.join(LAB, 'transcribe.py'), wav, '/tmp/rt.json'], check=True, capture_output=True)
    open('/tmp/rtstub.sh', 'w').write('')
    import steps; steps.run('/tmp/rt.json', wav, '/tmp/rt.npz')
    e = grid2.extract2('/tmp/rt.npz'); A = e['A']; P = pattern(style)
    for lane, key in (('K', 'kick'), ('SN', 'snare')):
        want = ''.join('.' if c == '.' else '#' for c in P.get(lane, ('.' * 16,))[0]); got = ''.join('.' if c == '.' else '#' for c in A[key])
        print('  %-3s pattern %s  recovered %s  %s' % (lane, want, got, 'OK' if want == got else 'differs (B bar / bleed)'))
