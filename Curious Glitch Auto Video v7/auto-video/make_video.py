"""Explainer video generator (v2).

  python make_video.py                 -> today's vertical Short  (topics.json)
  python make_video.py --mode long     -> this week's 16:9 long video (long_topics.json)
  python make_video.py --topic ID      -> force a topic
  python make_video.py --no-tts        -> silent test render (no internet needed)
  python make_video.py --preview       -> only write a few PNG frames

Output: out/video.mp4, out/meta.json (+ out/thumbnail.jpg for long videos)
"""
import argparse, asyncio, datetime, functools, json, math, os, random, re, shutil, subprocess, sys, tempfile, wave
import numpy as np
from PIL import ImageFilter, Image, ImageDraw, ImageFont
import scenes

FPS, SS, SR = 30, 2, 44100
HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIRS = ["/usr/share/fonts/truetype/freefont", "/usr/share/fonts/truetype/dejavu"]
INK = (40, 28, 24)
VOICE = os.environ.get("TTS_VOICE", "hi-IN-MadhurNeural")  # Hindi narration; try hi-IN-SwaraNeural for a female voice
RATE = os.environ.get("TTS_RATE", "+18%")
PITCH = os.environ.get("TTS_PITCH", "+6Hz")        # higher = more excited
VOLUME = os.environ.get("TTS_VOLUME", "+12%")
REQUIRE_TTS = os.environ.get("REQUIRE_TTS") == "1"
END_PAD = 0.03      # silence kept after each spoken line (small = punchy)
SENT_GAP = 0.06     # pause between sentences inside one line
SHOT_LEN = 2.2      # a new camera shot every ~2 seconds

PALETTES = [  # top, bottom, (unused), ground, accent
    ((255, 238, 196), (200, 238, 224), None, (194, 142, 96), (255, 120, 60)),
    ((214, 236, 255), (255, 232, 214), None, (150, 190, 120), (70, 140, 240)),
    ((236, 222, 255), (255, 236, 244), None, (176, 150, 210), (255, 110, 160)),
    ((220, 255, 232), (255, 250, 214), None, (126, 190, 140), (60, 170, 110)),
    ((200, 232, 255), (230, 246, 255), None, (110, 170, 215), (40, 120, 210)),
    ((255, 224, 224), (255, 244, 214), None, (216, 160, 140), (230, 80, 90)),
]
ICONS = ["spark", "bulb", "sun", "drop", "magnifier", "cloud", "star", "arrow_up", "heart", "thermo", "wave", "question"]
POSES = ["point", "idle", "think", "point", "shrug", "point", "cheer", "point"]
EMOS = ["happy", "excited", "think", "smirk", "happy", "shock"]
AUTO_STING = ["WAIT, WHAT?!", "MIND = BLOWN", "REMEMBER THIS!", "SO COOL!", "BOOM!"]
POWER = {"never", "always", "only", "every", "million", "billion", "millions", "billions", "not", "free",
         "secret", "wrong", "zero", "almost", "huge"}
OUTRO = {"short": {"en": "Follow for a new fact every day!", "hi": "रोज़ एक नया फैक्ट पाने के लिए फॉलो करो!"},
         "long": {"en": "If you learned something, subscribe, and share this with a friend.",
                  "hi": "अगर कुछ नया सीखा हो, तो सब्सक्राइब करो और अपने दोस्त को शेयर करो।"}}


def pair(x):
    """A script line is either 'text' or {'en': caption text, 'hi': narration text}."""
    if isinstance(x, dict):
        return x["en"], x.get("hi", x["en"])
    return x, x


class Ctx:
    pass


C = Ctx()


def find_font(names):
    for d in FONT_DIRS:
        for n in names:
            p = os.path.join(d, n)
            if os.path.exists(p):
                return p
    raise SystemExit("No usable font found. Install fonts-freefont-ttf.")


BOLD = find_font(["FreeSansBold.ttf", "DejaVuSans-Bold.ttf"])
HAND = find_font(["FreeSerifBoldItalic.ttf", "DejaVuSerif-Bold.ttf"])


@functools.lru_cache(maxsize=None)
def font(path, size):
    return ImageFont.truetype(path, max(6, int(size)))


def mix(a, b, k):
    return tuple(int(a[i] * (1 - k) + b[i] * k) for i in range(3))


def back(t):
    t = max(0.0, min(1.0, t))
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def make_layout(mode):
    if mode == "long":
        W, H = 1920, 1080
        return dict(W=W, H=H, gy=int(H * 0.74), char=520, dx=576, icon_y=int(H * 0.42), icon_s=380,
                    cap_y=int(H * 0.91), cap_size=92, title_y=36, title_size=84, banner_y=40, card_y=125)
    W, H = 1080, 1920
    return dict(W=W, H=H, gy=1380, char=640, dx=250, icon_y=860, icon_s=370,
                cap_y=1650, cap_size=120, title_y=170, title_size=112, banner_y=150, card_y=330)


# ------------------------------------------------------------------ narration
def _shift(base, delta, unit):
    """'+12%' + 4 -> '+16%'"""
    try:
        v = int(base.replace(unit, "").replace("+", "")) + delta
    except ValueError:
        v = delta
    return f"{v:+d}{unit}"


STYLES = {  # kind -> (rate change in %, pitch change in Hz): hooks and questions are livelier, reveals are slower
    "hook": (8, 10), "question": (2, 9), "reveal": (-4, 6), "body": (2, 4), "outro": (4, 7),
}


async def _tts_one(text, path, style="body"):
    import edge_tts
    dr, dp = STYLES.get(style, STYLES["body"])
    if text.rstrip().endswith(("!", "?")):      # exclamations and questions get an extra lift
        dr, dp = dr + 2, dp + 4
    await edge_tts.Communicate(text, VOICE, rate=_shift(RATE, dr, "%"), pitch=_shift(PITCH, dp, "Hz"),
                               volume=VOLUME).save(path)


SPLIT_RE = re.compile(r"(?<=[\u0964?!.])\s+")


def split_sentences(text):
    parts = [x.strip() for x in SPLIT_RE.split(text.strip()) if x.strip()]
    return parts or [text]


def trim_and_join(part_paths, out_path):
    """Cut the silence edge-tts leaves at the start/end of every clip and join the sentences with a short, fixed gap.
    (The long pause people heard came from that silence plus the long pause the voice adds at a full stop.)"""
    import numpy as np
    chunks = []
    for i, pp in enumerate(part_paths):
        wav = pp + ".wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", pp, "-ac", "1", "-ar", "24000", "-af",
                        "silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.02,"
                        "areverse,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.03,areverse",
                        wav], check=True)
        with wave.open(wav) as w:
            x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
        if len(x) < 2400:  # trimmed to nothing: keep the untrimmed clip
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", pp, "-ac", "1", "-ar", "24000", wav], check=True)
            with wave.open(wav) as w:
                x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
        chunks.append(x)
        if i < len(part_paths) - 1:
            chunks.append(np.zeros(int(24000 * SENT_GAP), dtype=np.int16))
    joined = out_path + ".join.wav"
    with wave.open(joined, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(np.concatenate(chunks).tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", joined, "-codec:a", "libmp3lame", "-q:a", "3", out_path], check=True)


async def _tts_all(lines, paths, styles):
    for text, path, style in zip(lines, paths, styles):
        parts = split_sentences(text)
        part_paths = [f"{path}.p{j}.mp3" for j in range(len(parts))]
        for part, pp in zip(parts, part_paths):
            last = None
            for _ in range(3):
                try:
                    await asyncio.wait_for(_tts_one(part, pp, style), 45)
                    last = None
                    break
                except Exception as e:  # noqa
                    last = e
                    await asyncio.sleep(2)
            if last is not None:
                raise last
        trim_and_join(part_paths, path)


def media_duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True)
    try:
        return float(out.stdout.strip())
    except ValueError:
        return 0.0


def shot_count(dur):
    return max(1, int(round(dur / getattr(C, 'style', {}).get('shot_len', SHOT_LEN))))


def make_narration(lines, workdir, use_tts=True, styles=None):
    styles = styles or ["body"] * len(lines)
    paths = [os.path.join(workdir, f"n{i}.mp3") for i in range(len(lines))]
    ok = False
    if use_tts:
        try:
            asyncio.run(_tts_all(lines, paths, styles))
            ok = all(os.path.exists(p) and media_duration(p) > 0.2 for p in paths)
        except Exception as e:  # noqa
            print(f"TTS unavailable ({type(e).__name__}: {e}).", file=sys.stderr)
        if not ok and REQUIRE_TTS:
            sys.exit("REQUIRE_TTS is set and narration failed; not making a silent video.")
    out = []
    for text, path in zip(lines, paths):
        if ok:
            out.append((text, max(0.9, media_duration(path) + END_PAD), path))
        else:
            out.append((text, max(1.5, 0.34 * len(text.split()) + 0.4), None))
    return out


# ------------------------------------------------------------------ audio synthesis
def env_tone(f0, f1, dur, decay):
    n = int(SR * dur)
    t = np.arange(n) / SR
    f = np.linspace(f0, f1, n)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * decay)).astype(np.float32)


def noise_burst(dur, decay, hp=True, seed=1):
    n = int(SR * dur)
    x = np.random.RandomState(seed).randn(n)
    if hp:
        x = np.diff(x, prepend=0)
    return (x * np.exp(-np.arange(n) / SR * decay) * 0.5).astype(np.float32)


def sfx_bank():
    whoosh_n = int(SR * 0.32)
    tt = np.arange(whoosh_n) / SR
    env = np.sin(np.pi * tt / 0.32) ** 2
    sweep = np.sin(2 * np.pi * np.cumsum(np.linspace(250, 1800, whoosh_n)) / SR)
    noise = np.convolve(np.random.RandomState(2).randn(whoosh_n), np.ones(6) / 6, mode="same")
    return {
        "whoosh": ((0.35 * sweep + 0.55 * noise) * env).astype(np.float32),
        "pop": env_tone(750, 220, 0.12, 35) * 0.8,
        "ding": (env_tone(1320, 1320, 0.5, 7) + 0.5 * env_tone(1980, 1980, 0.5, 9)) * 0.5,
        "boom": env_tone(120, 38, 0.6, 5) + np.pad(noise_burst(0.3, 14, seed=3) * 0.5, (0, int(SR * 0.3))),
    }


def put(track, snd, at_sec, gain=1.0):
    i = int(at_sec * SR)
    if i >= len(track):
        return
    j = min(len(track), i + len(snd))
    track[i:j] += snd[: j - i] * gain


# Each mood = its own tempo, key family, drum pattern, melody and editing feel.
def _steps(*idx):
    return [1 if i in idx else 0 for i in range(16)]


MOODS = {
    "epic": dict(bpm=96, root=55.0, scale=[0, 2, 3, 5, 7, 8, 10], prog=[0, 5, 3, 6], kick=_steps(0, 8, 11), snare=_steps(8),
                 hat=_steps(4, 12), bass=_steps(0, 8), bass_len=0.9, lead=_steps(0, 6, 10), lead_oct=2, lead_kind="pluck",
                 pad=0.5, gain=1.0, shot_len=2.6, zoom=1.35, shake=0.8, flash=0.5, wipe="slide", hot=(255, 200, 60)),
    "mystery": dict(bpm=80, root=49.0, scale=[0, 2, 3, 5, 7, 8, 11], prog=[0, 3, 5, 4], kick=_steps(0), snare=_steps(),
                    hat=_steps(10), bass=_steps(0), bass_len=1.8, lead=_steps(2, 7, 12), lead_oct=3, lead_kind="bell",
                    pad=0.9, gain=1.15, shot_len=2.9, zoom=0.8, shake=0.3, flash=0.2, wipe="ring", hot=(120, 230, 255)),
    "playful": dict(bpm=118, root=65.41, scale=[0, 2, 4, 7, 9], prog=[0, 2, 3, 1], kick=_steps(0, 6, 8, 13), snare=_steps(4, 12),
                    hat=_steps(0, 2, 4, 6, 8, 10, 12, 14), bass=_steps(0, 3, 6, 8, 11, 14), bass_len=0.18, lead=_steps(0, 2, 4, 6, 8, 10, 12, 14),
                    lead_oct=2, lead_kind="pluck", pad=0.0, gain=1.0, shot_len=1.8, zoom=1.25, shake=1.2, flash=0.7, wipe="diag", hot=(255, 120, 190)),
    "tense": dict(bpm=124, root=49.0, scale=[0, 1, 3, 5, 7, 8, 10], prog=[0, 1, 0, 3], kick=_steps(0, 3, 6, 8, 11, 14), snare=_steps(4, 12, 15),
                  hat=_steps(*range(0, 16)), bass=_steps(0, 2, 4, 6, 8, 10, 12, 14), bass_len=0.2, lead=_steps(3, 10), lead_oct=1,
                  lead_kind="pluck", pad=0.25, gain=1.0, shot_len=1.9, zoom=1.2, shake=1.4, flash=0.8, wipe="diag", hot=(255, 90, 80)),
    "chill": dict(bpm=86, root=55.0, scale=[0, 2, 4, 5, 7, 9, 11], prog=[0, 3, 5, 4], kick=_steps(0, 8, 14), snare=_steps(8),
                  hat=_steps(2, 6, 10, 14), bass=_steps(0, 10), bass_len=1.0, lead=_steps(0, 8), lead_oct=2, lead_kind="bell",
                  pad=0.7, gain=0.95, shot_len=2.5, zoom=0.9, shake=0.4, flash=0.3, wipe="slide", hot=(140, 255, 170)),
    "hype": dict(bpm=138, root=61.74, scale=[0, 3, 5, 7, 10], prog=[0, 3, 4, 2], kick=_steps(0, 4, 8, 12), snare=_steps(4, 12),
                 hat=_steps(*range(0, 16)), bass=_steps(0, 2, 4, 6, 8, 10, 12, 14), bass_len=0.2, lead=_steps(*range(0, 16)),
                 lead_oct=2, lead_kind="pluck", pad=0.0, gain=1.05, shot_len=1.6, zoom=1.5, shake=1.5, flash=1.0, wipe="diag", hot=(255, 235, 60)),
}
MOOD_NAMES = list(MOODS)


def style_for(topic, mode="short"):
    name = topic.get("mood")
    seed = sum(map(ord, topic["id"]))
    if name not in MOODS:
        name = MOOD_NAMES[seed % len(MOOD_NAMES)]
    st = dict(MOODS[name])
    st.update(topic.get("style", {}))
    st["mood"] = name
    if mode == "long":
        st["shot_len"] *= 1.2
    return st


def _tone(f, dur, kind, decay):
    n = max(1, int(SR * dur))
    t = np.arange(n) / SR
    if kind == "sub":
        w = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)
    elif kind == "bell":
        w = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 4)
    else:  # pluck
        w = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(4 * np.pi * f * t) * np.exp(-t * 9) + 0.25 * np.sin(6 * np.pi * f * t) * np.exp(-t * 16)
    env = np.minimum(1.0, t / 0.006) * np.exp(-t * decay)
    return (w * env).astype(np.float32)


def make_music(n, st, seed):
    rng = np.random.RandomState(seed)
    bpm = st["bpm"] + int(rng.randint(-4, 5))
    sl = SR * 60 / bpm / 4                      # one 16th note, in samples
    barlen = sl * 16
    root = st["root"] * 2 ** (int(rng.randint(0, 12)) / 12.0)
    scale, prog = st["scale"], st["prog"]
    rot = int(rng.randint(0, 4))
    prog = prog[rot:] + prog[:rot]
    arp = list(rng.permutation([0, 2, 4, 2, 5, 4, 1, 3]))
    freq = lambda deg, octv=0: root * 2 ** ((scale[deg % len(scale)] + 12 * (deg // len(scale)) + 12 * octv) / 12.0)
    kick = env_tone(130, 45, 0.22, 14) * 0.9
    kick_soft = env_tone(105, 48, 0.3, 9) * 0.8
    hat = noise_burst(0.05, 90, seed=4) * 0.6
    clap = noise_burst(0.12, 28, seed=5)
    out = np.zeros(n, dtype=np.float32)
    cache = {}

    def note(f, dur, kind, decay):
        key = (round(f, 1), dur, kind, decay)
        if key not in cache:
            cache[key] = _tone(f, dur, kind, decay)
        return cache[key]

    for bar in range(int(n / barlen) + 1):
        start = bar * barlen / SR
        deg = prog[bar % len(prog)]
        if st["pad"] > 0:
            dur = barlen / SR * 1.15
            t = np.arange(int(SR * dur)) / SR
            pe = np.sin(np.pi * np.minimum(1, t / dur)) ** 2
            pad = sum(np.sin(2 * np.pi * freq(deg + o, 1) * t) + np.sin(2 * np.pi * freq(deg + o, 1) * 1.004 * t) for o in (0, 2, 4))
            put(out, (pad * pe / 6).astype(np.float32), start, 0.55 * st["pad"])
        for step in range(16):
            pos = start + step * sl / SR
            if st["kick"][step]:
                put(out, kick if bpm > 100 else kick_soft, pos, 1.0)
            if st["snare"][step]:
                put(out, clap, pos, 0.7)
            if st["hat"][step]:
                put(out, hat, pos, 0.8 if step % 4 == 0 else 0.5)
            if st["bass"][step]:
                put(out, note(freq(deg, -1), st["bass_len"] * sl * 4 / SR, "sub", 2.2 if st["bass_len"] > 0.5 else 9), pos, 0.75)
            if st["lead"][step] and (bar % 4 != 3 or step % 4 == 0):
                d = deg + int(arp[(step + bar) % len(arp)])
                put(out, note(freq(d, st["lead_oct"]), 0.5, st["lead_kind"], 6.0 if st["lead_kind"] == "pluck" else 3.0), pos, 0.28)
    peak = float(np.max(np.abs(out))) or 1.0
    return (out / peak).astype(np.float32) * st["gain"]


def read_wav_stereo(path):
    with wave.open(path, "rb") as w:
        ch = w.getnchannels()
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    return data.reshape(-1, ch)


def build_audio(segs, starts, workdir, out_path):
    parts = []
    for i, s in enumerate(segs):
        wav = os.path.join(workdir, f"s{i}.wav")
        if s["audio"]:
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", s["audio"], "-af", "apad", "-t", f"{s['dur']:.3f}",
                   "-ar", str(SR), "-ac", "2", wav]
        else:
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"anullsrc=r={SR}:cl=stereo",
                   "-t", f"{s['dur']:.3f}", wav]
        subprocess.run(cmd, check=True)
        parts.append(wav)
    lst = os.path.join(workdir, "list.txt")
    with open(lst, "w") as f:
        for p in parts:
            f.write(f"file '{p}'\n")
    voice_wav = os.path.join(workdir, "voice.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    voice_wav], check=True)
    voice = read_wav_stereo(voice_wav)
    n = len(voice)

    bank = sfx_bank()
    sfx = np.zeros(n, dtype=np.float32)
    for i, s in enumerate(segs):
        st = starts[i]
        put(sfx, bank["boom"] if i == 0 else bank["whoosh"], st, 0.9 if i == 0 else 0.5)
        if s["kind"] == "body":
            n_sh = shot_count(s["dur"])
            for k in range(1, n_sh):
                put(sfx, bank["pop"] if k % 2 else bank["whoosh"], st + k * s["dur"] / n_sh, 0.3)
        if s.get("stinger") and s["dur"] >= 2.0:
            put(sfx, bank["pop"], st + 0.4, 0.8)
        if s.get("card"):
            put(sfx, bank["ding"], st + 0.3, 0.5)
        if s.get("banner"):
            put(sfx, bank["ding"], st + 0.05, 0.4)
        if s["kind"] == "outro":
            put(sfx, bank["pop"], st + 0.3, 0.8)

    music_path = os.path.join(HERE, "music.mp3")
    if os.path.exists(music_path):
        mw = os.path.join(workdir, "music.wav")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", music_path,
                        "-t", f"{n / SR:.2f}", "-ar", str(SR), "-ac", "2", mw], check=True)
        m = read_wav_stereo(mw)[:n]
        bed = np.zeros_like(voice)
        bed[: len(m)] = m
        bed *= 0.12
    else:
        b = make_music(n, getattr(C, 'style', MOODS['hype']), getattr(C, 'seed', 1)) * 0.085
        bed = np.stack([b, b], axis=1)

    mixed = voice + np.stack([sfx, sfx], axis=1) * 0.45 + bed
    peak = float(np.max(np.abs(mixed))) or 1.0
    if peak > 0.97:
        mixed *= 0.97 / peak
    mix_wav = os.path.join(workdir, "mix.wav")
    with wave.open(mix_wav, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(mixed, -1, 1) * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mix_wav, "-c:a", "aac", "-b:a", "192k", out_path],
                   check=True)


# ------------------------------------------------------------------ drawing primitives
class Cv:
    def __init__(self, bg):
        self.img = bg.copy()
        self.d = ImageDraw.Draw(self.img)

    def ell(self, cx, cy, rx, ry, fill, ow=6, out=INK):
        self.d.ellipse([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS],
                       fill=fill, outline=out if ow else None, width=int(ow * SS))

    def poly(self, pts, fill, ow=0, out=INK):
        p = [(x * SS, y * SS) for x, y in pts]
        self.d.polygon(p, fill=fill)
        if ow:
            self.d.line(p + [p[0]], fill=out, width=int(ow * SS), joint="curve")

    def rrect(self, x0, y0, x1, y1, r, fill, ow=6, out=INK):
        self.d.rounded_rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], radius=r * SS, fill=fill,
                                 outline=out if ow else None, width=int(ow * SS))

    def line(self, pts, w, col=INK):
        self.d.line([(x * SS, y * SS) for x, y in pts], fill=col, width=max(1, int(w * SS)), joint="curve")

    def arc(self, cx, cy, rx, ry, a0, a1, w, col=INK):
        self.d.arc([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS], a0, a1, fill=col,
                   width=max(1, int(w * SS)))

    def text(self, s, cx, cy, size, fill, sw=0, sf=INK, fnt=None):
        self.d.text((cx * SS, cy * SS), s, font=font(fnt or BOLD, size * SS), fill=fill, anchor="mm",
                    stroke_width=int(sw * SS), stroke_fill=sf)

    def final(self):
        return self.img.resize((C.L["W"], C.L["H"]), Image.LANCZOS)


def _depth(im, pal, L):
    """soft glow behind the host + dark vignette at the edges, so every background has depth"""
    W, H = L["W"], L["H"]
    w, h = W // 6, H // 6
    yy, xx = np.mgrid[0:h, 0:w]
    nx, ny = (xx / w - 0.5) * 2, (yy / h - 0.55) * 2
    r = np.sqrt(nx ** 2 * 0.9 + ny ** 2 * 0.6)
    vig = np.clip((r - 0.55) / 0.9, 0, 1) ** 1.6 * 0.38
    glow = np.clip(1 - r / 0.75, 0, 1) ** 2 * 0.30
    vm = Image.fromarray((vig * 255).astype("uint8")).resize(im.size, Image.BILINEAR)
    gm = Image.fromarray((glow * 255).astype("uint8")).resize(im.size, Image.BILINEAR)
    im = Image.composite(Image.new("RGB", im.size, mix(pal[1], INK, 0.55)), im, vm)
    return Image.composite(Image.new("RGB", im.size, (255, 255, 255)), im, gm)


def make_bgs(pal, L):
    W, H = L["W"], L["H"]
    Ws, Hs = W * SS, H * SS
    g = Image.new("RGB", (1, H))
    gp = g.load()
    for y in range(H):
        gp[0, y] = mix(pal[0], pal[1], y / H)
    base = g.resize((Ws, Hs))
    bgs = [base.copy()]
    # 1: sunburst rays
    im = base.copy()
    d = ImageDraw.Draw(im)
    cx, cy, n, R = Ws // 2, int(L["gy"] * SS * 0.55), 18, (W + H) * SS
    col = mix(pal[0], pal[4], 0.20)
    for i in range(0, n, 2):
        a0, a1 = i * 2 * math.pi / n, (i + 1) * 2 * math.pi / n
        d.polygon([(cx, cy), (cx + R * math.cos(a0), cy + R * math.sin(a0)),
                   (cx + R * math.cos(a1), cy + R * math.sin(a1))], fill=col)
    bgs.append(im)
    # 2: diagonal stripes
    im = base.copy()
    d = ImageDraw.Draw(im)
    col = mix(pal[0], pal[4], 0.16)
    step, k = 150 * SS, int(Hs * 0.4)
    for x in range(-k, Ws + k, step * 2):
        d.polygon([(x, 0), (x + step, 0), (x + step + k, Hs), (x + k, Hs)], fill=col)
    bgs.append(im)
    # 3: polka dots
    im = base.copy()
    d = ImageDraw.Draw(im)
    col = mix(pal[0], pal[4], 0.22)
    gap = 130 * SS
    for yy in range(gap // 2, Hs, gap):
        for xx in range(gap // 2 + (gap // 2 if (yy // gap) % 2 else 0), Ws, gap):
            d.ellipse([xx - 18 * SS, yy - 18 * SS, xx + 18 * SS, yy + 18 * SS], fill=col)
    bgs.append(im)
    # 4: blueprint grid with a few big circles (great for engineering topics)
    im = base.copy()
    d = ImageDraw.Draw(im)
    fine, bold = mix(pal[0], pal[4], 0.16), mix(pal[0], pal[4], 0.30)
    gs = 90 * SS
    for i, x in enumerate(range(0, Ws, gs)):
        d.line([(x, 0), (x, Hs)], fill=bold if i % 4 == 0 else fine, width=(5 if i % 4 == 0 else 3) * SS // 2)
    for i, y in enumerate(range(0, Hs, gs)):
        d.line([(0, y), (Ws, y)], fill=bold if i % 4 == 0 else fine, width=(5 if i % 4 == 0 else 3) * SS // 2)
    for (fx, fy, fr) in ((0.15, 0.25, 0.20), (0.85, 0.5, 0.26), (0.3, 0.8, 0.17)):
        d.ellipse([(fx - fr) * Ws, fy * Hs - fr * Ws, (fx + fr) * Ws, fy * Hs + fr * Ws], outline=bold, width=6 * SS)
    bgs.append(im)
    # 5: concentric rings (pulse / radar look)
    im = base.copy()
    d = ImageDraw.Draw(im)
    cx, cy = Ws // 2, int(L["gy"] * SS * 0.5)
    for i in range(14, 0, -1):
        rr = i * 140 * SS
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=mix(pal[0], pal[4], 0.05 + 0.13 * (i % 2)))
    bgs.append(im)
    # 6: chevron zig-zag bands
    im = base.copy()
    d = ImageDraw.Draw(im)
    col = mix(pal[0], pal[4], 0.18)
    bandh, amp = 120 * SS, 90 * SS
    for y0 in range(-amp, Hs, bandh * 2):
        pts = [(x, y0 + (amp if (x // (Ws // 4)) % 2 else 0)) for x in range(0, Ws + Ws // 4, Ws // 4)]
        d.polygon(pts + [(p[0], p[1] + bandh) for p in reversed(pts)], fill=col)
    bgs.append(im)
    # 7: big soft colour blobs
    im = base.copy()
    ov = Image.new("RGB", im.size, (0, 0, 0))
    od = ImageDraw.Draw(ov)
    rnd = random.Random(sum(pal[4]))
    for i in range(7):
        bx, by, br = rnd.uniform(0, Ws), rnd.uniform(0, Hs), rnd.uniform(0.18, 0.34) * Ws
        od.ellipse([bx - br, by - br, bx + br, by + br], fill=mix(pal[1], pal[4], rnd.uniform(0.25, 0.6)))
    ov = ov.filter(ImageFilter.GaussianBlur(70 * SS))
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rectangle([0, 0, Ws, Hs], fill=120)
    bgs.append(Image.composite(ov, im, mask))
    return [_depth(b, pal, L) for b in bgs]


def fx_layer(cv, t):
    """moving effects on top of the background; look depends on the video's mood"""
    L, st, pal = C.L, C.style, C.pal
    W, H = L["W"], L["H"]
    rnd = random.Random(C.seed * 7 + 3)
    m = st["mood"]
    if m in ("hype", "tense"):                       # speed streaks
        col = mix(pal[0], pal[4], 0.45 if m == "hype" else 0.35)
        for i in range(18):
            x = rnd.uniform(0, W)
            y = (rnd.uniform(0, H + 400) + t * rnd.uniform(500, 900)) % (H + 400) - 200
            ln = rnd.uniform(120, 340)
            lean = 0.25 if m == "tense" else 0.0
            cv.line([(x, y), (x + ln * lean, y + ln)], rnd.uniform(5, 10), col)
    elif m == "playful":                              # confetti
        cols = [(255, 99, 132), (255, 205, 86), (75, 192, 192), (54, 162, 235), (153, 102, 255)]
        for i in range(26):
            x = rnd.uniform(0, W) + 36 * math.sin(t * 1.6 + i)
            y = (rnd.uniform(0, H) + t * rnd.uniform(90, 200)) % H
            r = rnd.uniform(9, 17)
            cv.rrect(x - r, y - r * 0.55, x + r, y + r * 0.55, 3, cols[i % 5], ow=0)
    elif m == "epic":                                 # rising embers
        for i in range(28):
            x = rnd.uniform(0, W) + 26 * math.sin(t * 1.1 + i)
            y = (rnd.uniform(0, H) - t * rnd.uniform(110, 260)) % H
            r = rnd.uniform(5, 13)
            cv.ell(x, y, r, r, mix((255, 210, 90), pal[4], rnd.random() * 0.5), ow=0)
    elif m == "mystery":                              # twinkling stars
        for i in range(30):
            x, y = rnd.uniform(0, W), rnd.uniform(0, H * 0.78)
            r = rnd.uniform(5, 14) * (0.5 + 0.5 * math.sin(t * 2.4 + i * 1.7)) ** 2 + 2
            cv.ell(x, y, r, r, (255, 255, 255), ow=0)
            cv.line([(x - r * 2.2, y), (x + r * 2.2, y)], 3, (255, 255, 255))
            cv.line([(x, y - r * 2.2), (x, y + r * 2.2)], 3, (255, 255, 255))
    else:                                             # chill: drifting soft clouds
        for i in range(6):
            x = (rnd.uniform(0, W + 600) + t * rnd.uniform(20, 55)) % (W + 600) - 300
            y = rnd.uniform(80, H * 0.6)
            r = rnd.uniform(70, 130)
            c = mix(pal[0], (255, 255, 255), 0.6)
            for dx, dy, rr in ((-0.8, 0.1, 0.7), (0, -0.2, 1.0), (0.9, 0.1, 0.75)):
                cv.ell(x + dx * r, y + dy * r, rr * r, rr * r * 0.6, c, ow=0)


def floaters(cv, t):
    rnd = random.Random(C.seed)
    L = C.L
    for i in range(7):
        x = rnd.uniform(60, L["W"] - 60) + 30 * math.sin(t * 0.7 + i)
        y = (rnd.uniform(0, L["H"]) - t * rnd.uniform(16, 44)) % L["H"]
        r = rnd.uniform(16, 40)
        cv.ell(x, y, r, r, mix(C.pal[0], C.pal[4], 0.25), ow=0)


# ------------------------------------------------------------------ the host character
def host(cv, cx, gy, s, t, pose, emo, talk, d, look=(0.0, 0.0)):
    skin, hair, pants, shirt = (255, 213, 170), (52, 36, 30), (66, 78, 120), (70, 130, 245)
    bob = abs(math.sin(t * 3.6)) * s * 0.018
    leg_h, torso_h, R = 0.20 * s, 0.38 * s, 0.25 * s
    y_hip = gy - leg_h
    y_t = y_hip - torso_h - bob
    hy = y_t - R * 0.78
    cv.ell(cx, gy + 4, 0.30 * s, 0.035 * s, mix(C.pal[3], INK, 0.3), ow=0)
    for sgn in (-1, 1):
        x = cx + sgn * 0.10 * s
        cv.rrect(x - 0.05 * s, y_hip - 0.03 * s, x + 0.05 * s, gy - 0.03 * s, 0.03 * s, pants, ow=5)
        cv.ell(x + sgn * 0.02 * s, gy - 0.02 * s, 0.08 * s, 0.042 * s, (250, 250, 250), ow=5)
    cv.rrect(cx - 0.21 * s, y_t, cx + 0.21 * s, y_hip + 0.03 * s, 0.08 * s, shirt, ow=6)
    cv.poly([(cx - 0.07 * s, y_t + 0.01 * s), (cx + 0.07 * s, y_t + 0.01 * s), (cx, y_t + 0.09 * s)], (255, 255, 255), ow=4)
    cv.ell(cx, y_t + 0.22 * s, 0.045 * s, 0.045 * s, mix(shirt, (255, 255, 255), 0.7), ow=0)
    # head
    cv.ell(cx - 0.97 * R, hy + 0.06 * R, 0.17 * R, 0.23 * R, skin, ow=4)
    cv.ell(cx + 0.97 * R, hy + 0.06 * R, 0.17 * R, 0.23 * R, skin, ow=4)
    cv.ell(cx, hy - 0.08 * R, 1.08 * R, 1.06 * R, hair, ow=6)
    cv.ell(cx, hy + 0.05 * R, 1.0 * R, 0.97 * R, skin, ow=6)
    pts = [(cx - 0.97 * R, hy - 0.12 * R), (cx - 0.62 * R, hy - 0.50 * R), (cx - 0.30 * R, hy - 0.26 * R),
           (cx + 0.02 * R, hy - 0.58 * R), (cx + 0.34 * R, hy - 0.24 * R), (cx + 0.68 * R, hy - 0.50 * R),
           (cx + 0.97 * R, hy - 0.12 * R)]
    for a in range(-10, -171, -20):
        rad = math.radians(a)
        pts.append((cx + 1.07 * R * math.cos(rad), hy - 0.08 * R + 1.05 * R * math.sin(rad)))
    cv.poly(pts, hair)
    blink = 0.12 if (t % 3.3) < 0.12 else 1.0
    lifts = {"happy": (0.02, 0.02), "excited": (0.10, 0.10), "shock": (0.24, 0.24), "think": (0.20, 0.0),
             "smirk": (0.0, 0.18)}[emo]
    for k, sgn in enumerate((-1, 1)):
        ex, ey = cx + sgn * 0.40 * R, hy + 0.12 * R
        cv.ell(ex, ey, 0.25 * R, 0.30 * R * blink, (255, 255, 255), ow=4)
        if blink > 0.5:
            px, py = ex + look[0] * 0.07 * R, ey + look[1] * 0.08 * R
            cv.ell(px, py, 0.12 * R, 0.15 * R, INK, ow=0)
            cv.ell(px - 0.04 * R, py - 0.06 * R, 0.04 * R, 0.045 * R, (255, 255, 255), ow=0)
        by = ey - 0.42 * R - lifts[k] * R
        cv.line([(ex - 0.24 * R, by), (ex + 0.24 * R, by - 0.03 * R)], max(4, 0.07 * R))
    my = hy + 0.58 * R
    m = talk * (0.25 + 0.75 * abs(math.sin(t * 13.0)))
    if talk > 0 or emo == "shock":
        m = max(m, 0.7 if emo == "shock" else 0)
        ry, rx = 0.06 * R + 0.24 * R * m, 0.20 * R * (0.9 + 0.25 * m)
        cv.ell(cx, my, rx, ry, (150, 40, 50), ow=4)
        if ry > 0.12 * R:
            cv.ell(cx, my + ry * 0.45, rx * 0.6, ry * 0.4, (255, 128, 140), ow=0)
    else:
        cv.arc(cx, my - 0.10 * R, 0.26 * R, 0.18 * R, 15, 165, 5)
    cv.ell(cx - 0.62 * R, hy + 0.40 * R, 0.13 * R, 0.08 * R, (255, 160, 140), ow=0)
    cv.ell(cx + 0.62 * R, hy + 0.40 * R, 0.13 * R, 0.08 * R, (255, 160, 140), ow=0)
    cv.arc(cx, hy + 0.28 * R, 0.07 * R, 0.06 * R, 20, 160, 4)
    # arms (drawn after the head so raised hands stay visible)
    sw = 0.012 * math.sin(t * 2.6)
    hands = {-1: (-0.27, 0.31 + sw), 1: (0.27, 0.31 - sw)}
    if pose == "point":
        hands[d] = (d * 0.74, -0.03)
    elif pose == "wave":
        hands[d] = (d * 0.40, -0.50 + 0.06 * math.sin(t * 11))
    elif pose == "shock":
        hands = {-1: (-0.31, -0.24), 1: (0.31, -0.24)}
    elif pose == "think":
        hands[d] = (d * 0.11, -0.10)
    elif pose == "shrug":
        hands = {-1: (-0.44, 0.10 + 0.02 * math.sin(t * 4)), 1: (0.44, 0.10 + 0.02 * math.sin(t * 4 + 1))}
    elif pose == "cheer":
        hands = {-1: (-0.36, -0.55 + 0.05 * math.sin(t * 9)), 1: (0.36, -0.55 + 0.05 * math.sin(t * 9 + 1.5))}
    for sgn in (-1, 1):
        S = (cx + sgn * 0.20 * s, y_t + 0.07 * s)
        Hd = (cx + hands[sgn][0] * s, y_t + hands[sgn][1] * s)
        E = ((S[0] + Hd[0]) / 2 + sgn * 0.05 * s, (S[1] + Hd[1]) / 2 + 0.05 * s)
        cv.line([S, E, Hd], 0.088 * s, INK)
        cv.line([S, E, Hd], 0.060 * s, shirt)
        cv.ell(Hd[0], Hd[1], 0.052 * s, 0.052 * s, skin, ow=4)


# ------------------------------------------------------------------ icons and stickers
def draw_icon(cv, name, cx, cy, s, t):
    acc = C.pal[4]
    if name == "sun":
        for i in range(12):
            a = t * 0.8 + i * math.pi / 6
            cv.line([(cx + s * 0.62 * math.cos(a), cy + s * 0.62 * math.sin(a)),
                     (cx + s * 0.9 * math.cos(a), cy + s * 0.9 * math.sin(a))], 12, (255, 170, 40))
        cv.ell(cx, cy, s * 0.48, s * 0.48, (255, 214, 70), ow=7)
    elif name == "drop":
        cv.poly([(cx, cy - s * 0.75), (cx - s * 0.46, cy + s * 0.1), (cx + s * 0.46, cy + s * 0.1)], (90, 170, 250))
        cv.ell(cx, cy + s * 0.12, s * 0.46, s * 0.46, (90, 170, 250), ow=0)
        cv.ell(cx - s * 0.15, cy + s * 0.05, s * 0.1, s * 0.15, (210, 235, 255), ow=0)
    elif name == "cloud":
        parts = ((-0.35, 0.1, 0.32), (0.0, -0.12, 0.42), (0.38, 0.1, 0.32))
        for dx, dy, r in parts:
            cv.ell(cx + dx * s, cy + dy * s, r * s + 7, r * s + 7, INK, ow=0)
        cv.rrect(cx - 0.62 * s, cy, cx + 0.7 * s, cy + 0.42 * s + 7, 24, INK, ow=0)
        for dx, dy, r in parts:
            cv.ell(cx + dx * s, cy + dy * s, r * s, r * s, (190, 220, 255), ow=0)
        cv.rrect(cx - 0.55 * s, cy, cx + 0.63 * s, cy + 0.38 * s, 20, (190, 220, 255), ow=0)
    elif name == "star":
        pts = []
        for i in range(10):
            r = s * (0.55 if i % 2 == 0 else 0.24)
            a = -math.pi / 2 + i * math.pi / 5 + math.sin(t * 2) * 0.1
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        cv.poly(pts, (255, 214, 70), ow=7)
    elif name == "arrow_up":
        o = math.sin(t * 5) * s * 0.06
        cv.poly([(cx, cy - s * 0.6 + o), (cx + s * 0.5, cy + o), (cx + s * 0.2, cy + o), (cx + s * 0.2, cy + s * 0.55 + o),
                 (cx - s * 0.2, cy + s * 0.55 + o), (cx - s * 0.2, cy + o), (cx - s * 0.5, cy + o)], acc, ow=7)
    elif name == "heart":
        r = s * 0.3 * (1 + 0.08 * math.sin(t * 7))
        for sg in (-1, 1):
            cv.ell(cx + sg * r * 0.95, cy - r * 0.35, r + 4, r + 4, INK, ow=0)
        cv.poly([(cx - r * 2.0, cy), (cx + r * 2.0, cy), (cx, cy + r * 2.2)], INK)
        for sg in (-1, 1):
            cv.ell(cx + sg * r * 0.95, cy - r * 0.35, r, r, (240, 80, 110), ow=0)
        cv.poly([(cx - r * 1.9, cy - r * 0.1), (cx + r * 1.9, cy - r * 0.1), (cx, cy + r * 2.0)], (240, 80, 110))
    elif name == "bulb":
        gl = 0.5 + 0.5 * math.sin(t * 5)
        for i in range(8):
            a = i * math.pi / 4 + t * 0.4
            r1, r2 = s * 0.6, s * (0.75 + 0.1 * gl)
            cv.line([(cx + r1 * math.cos(a), cy - s * 0.15 + r1 * math.sin(a)),
                     (cx + r2 * math.cos(a), cy - s * 0.15 + r2 * math.sin(a))], 10, (255, 190, 40))
        cv.ell(cx, cy - s * 0.15, s * 0.42, s * 0.42, (255, 232, 110), ow=7)
        cv.rrect(cx - s * 0.2, cy + s * 0.2, cx + s * 0.2, cy + s * 0.42, 8, (150, 150, 165), ow=6)
    elif name == "magnifier":
        a = math.sin(t * 2.5) * 0.12
        cv.line([(cx + s * 0.28, cy + s * 0.28), (cx + s * 0.62, cy + s * 0.62 + a * s)], 22)
        cv.ell(cx, cy, s * 0.42, s * 0.42, (214, 240, 255), ow=11)
    elif name == "thermo":
        lvl = 0.5 + 0.45 * math.sin(t * 1.8)
        cv.rrect(cx - s * 0.12, cy - s * 0.6, cx + s * 0.12, cy + s * 0.25, 14, (255, 255, 255), ow=7)
        cv.ell(cx, cy + s * 0.38, s * 0.24, s * 0.24, (255, 255, 255), ow=7)
        cv.ell(cx, cy + s * 0.38, s * 0.15, s * 0.15, (230, 60, 60), ow=0)
        cv.rrect(cx - s * 0.05, cy + s * 0.25 - lvl * s * 0.8, cx + s * 0.05, cy + s * 0.4, 5, (230, 60, 60), ow=0)
    elif name == "wave":
        pts = [(cx - s * 0.7 + i * s * 0.07, cy + math.sin(i * 0.7 + t * 5) * s * 0.18) for i in range(21)]
        cv.line(pts, 18, (70, 150, 240))
        cv.line([(x, y + s * 0.3) for x, y in pts], 18, (120, 190, 250))
    elif name == "question":
        cv.text("?", cx, cy, s * 1.1, acc, sw=10)
    else:  # spark
        for k, (dx, dy, r) in enumerate(((0, 0, 0.55), (0.55, -0.4, 0.25), (-0.5, 0.45, 0.22))):
            rr = s * r * (1 + 0.15 * math.sin(t * 6 + k))
            x, y = cx + dx * s, cy + dy * s
            cv.poly([(x, y - rr), (x + rr * 0.28, y - rr * 0.28), (x + rr, y), (x + rr * 0.28, y + rr * 0.28),
                     (x, y + rr), (x - rr * 0.28, y + rr * 0.28), (x - rr, y), (x - rr * 0.28, y - rr * 0.28)],
                    (255, 214, 70), ow=6)


def stinger(cv, text, cx, cy, R, t, ts):
    p = back(ts / 0.28)
    if p <= 0.01:
        return
    r = R * p
    pts = []
    for i in range(28):
        a = t * 0.6 + i * math.pi / 14
        pts.append((cx + (r if i % 2 == 0 else r * 0.80) * math.cos(a), cy + (r if i % 2 == 0 else r * 0.80) * math.sin(a)))
    cv.poly(pts, (255, 226, 60), ow=7)
    words = text.split()
    if len(text) > 9 and len(words) > 1:
        half = len(words) // 2 + (len(words) % 2)
        lines = [" ".join(words[:half]), " ".join(words[half:])]
    else:
        lines = [text]
    size = r * (0.34 if len(lines) == 1 else 0.30)
    longest = max(len(l) for l in lines)
    size = min(size, r * 1.1 / max(3, longest) * 1.7)
    for i, l in enumerate(lines):
        cv.text(l, cx, cy + (i - (len(lines) - 1) / 2) * size * 1.05, size, INK)


def info_card(cv, text, cx, cy, ts):
    p = back((ts - 0.3) / 0.3)
    if p <= 0.01:
        return
    tw = ImageDraw.Draw(Image.new("RGB", (4, 4))).textlength(text, font=font(HAND, 84))
    w, h = (tw + 90) * p, 140 * p
    cv.rrect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, 26, (255, 255, 255), ow=5, out=(150, 150, 160))
    cv.text(text, cx, cy - 4, 84 * p, (40, 40, 50), fnt=HAND)


def sub_button(cv, label, cx, cy, ts):
    p = back((ts - 0.3) / 0.35)
    if p <= 0.01:
        return
    w, h = 560 * p, 170 * p
    cx = min(max(cx, 300), C.L["W"] - 300 - 100)  # keep the button and its pointer on screen
    cv.rrect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, 40 * p, (230, 40, 40), ow=7)
    cv.text(label, cx, cy - 4, 80 * p, (255, 255, 255), sw=0)
    cv.poly([(cx + w * 0.50, cy + h * 0.15), (cx + w * 0.50 + 70, cy + h * 0.15 + 30), (cx + w * 0.50 + 18, cy + h * 0.15 + 52)],
            (255, 255, 255), ow=5)


# ------------------------------------------------------------------ overlays drawn after the camera move
def chunks_of(text):
    out, cur = [], []
    for w in text.split():
        cur.append(w)
        if len(cur) >= 3 or w[-1] in ",.?!;:" or len(" ".join(cur)) >= 15:
            out.append(" ".join(cur))
            cur = []
    if cur:
        out.append(" ".join(cur))
    if len(out) > 1 and len(out[-1].split()) == 1 and len(out[-1]) <= 4:
        out[-2] += " " + out.pop()
    return out


def draw_caption(img, text, ts, dur):
    L = C.L
    ch = chunks_of(text)
    weights = [len(c) + 2 for c in ch]
    tot = sum(weights)
    w0 = 0.05
    win = max(0.6, dur - END_PAD - w0)
    starts, acc = [], 0
    for w in weights:
        starts.append(w0 + win * acc / tot)
        acc += w
    k = None
    for i, s in enumerate(starts):
        if ts >= s:
            k = i
    if k is None:
        return
    txt = ch[k].upper()
    sc = 0.80 + 0.20 * back((ts - starts[k]) / 0.16)
    base = L["cap_size"]
    d = ImageDraw.Draw(img)
    f = font(BOLD, base * sc)
    tw = d.textlength(txt, font=f)
    wmax = L["W"] - 100
    if tw > wmax:
        f = font(BOLD, base * sc * wmax / tw)
    hot = any(c.isdigit() for c in txt) or any(w.strip(",.?!;:").lower() in POWER for w in txt.split())
    d.text((L["W"] / 2, L["cap_y"]), txt, font=f, fill=C.style['hot'] if hot else (255, 255, 255), anchor="mm",
           stroke_width=max(6, int(base * 0.09)), stroke_fill=INK)


def draw_title(img, title, ts):
    L = C.L
    d = ImageDraw.Draw(img)
    sc = max(0.3, back(ts / 0.4))
    widest = max(d.textlength(ln, font=font(BOLD, L["title_size"])) for ln in title.split("\n"))
    fit = min(1.0, (L["W"] - 120) / widest)
    f = font(BOLD, L["title_size"] * sc * fit)
    lh = L["title_size"] * 1.18 * sc
    lines = title.split("\n")
    for i, ln in enumerate(lines):
        d.text((L["W"] / 2, L["title_y"] + lh * i + lh / 2), ln, font=f, fill=(255, 255, 255), anchor="mm",
               stroke_width=10, stroke_fill=INK)


def draw_banner(img, text, ts, dur):
    L = C.L
    show = 2.6
    if ts > show:
        return
    slide = min(1.0, ts / 0.3) if ts < show - 0.3 else max(0.0, (show - ts) / 0.3)
    d = ImageDraw.Draw(img)
    f = font(BOLD, 64)
    tw = d.textlength(text, font=f)
    w, h = tw + 120, 110
    cx = L["W"] / 2
    y = L["banner_y"] - (1 - back(slide)) * 200
    d.rounded_rectangle([cx - w / 2, y, cx + w / 2, y + h], radius=34, fill=C.pal[4], outline=INK, width=6)
    d.text((cx, y + h / 2), text, font=f, fill=(255, 255, 255), anchor="mm", stroke_width=3, stroke_fill=INK)


def zoom_img(img, z, cx, cy, shake):
    if z <= 1.001 and shake == (0, 0):
        return img
    w, h = img.size
    cw, ch = w / z, h / z
    x0 = min(max(cx - cw / 2 + shake[0], 0), w - cw)
    y0 = min(max(cy - ch / 2 + shake[1], 0), h - ch)
    return img.resize((w, h), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))


# ------------------------------------------------------------------ one video frame
LAYOUTS = ["split", "big", "close", "split_flip"]
SHOT_POSES = ["point", "cheer", "think", "shrug", "idle", "point"]


def shot_state(S, ts):
    n = shot_count(S["dur"])
    sl = S["dur"] / n
    k = min(n - 1, int(ts / sl))
    return k, ts - k * sl, n, sl


def draw_main_scene(cv, S, k, cx, cy, r, tg, lt):
    r = max(14, r * back(lt / 0.3))
    name = S.get("scene")
    if name and k != 2:  # third shot of a long line shows a plain icon for variety
        scenes.draw_scene(cv, name, cx, cy, r, tg, C.pal)
    else:
        cv.ell(cx, cy, r, r, (255, 255, 255), ow=8)
        draw_icon(cv, S["icon"], cx, cy, r * 1.36, tg)


def render_segment(S, ts, tg):
    L, pal = C.L, C.pal
    W, H, gy = L["W"], L["H"], L["gy"]
    portrait = W < H
    body = S["kind"] == "body"
    k, lt, n, sl = shot_state(S, ts) if body else (0, ts, 1, S["dur"])
    cv = Cv(C.bgs[(S["bgv"] + k) % len(C.bgs) if body else S["bgv"]])
    fx_layer(cv, tg)
    floaters(cv, tg)
    cv.rrect(0, gy, W, H, 0, pal[3], ow=0)
    cv.line([(0, gy), (W, gy)], 7)
    side, dx = S["side"], L["dx"]
    talk = 1.0 if ts < S["dur"] - END_PAD else 0.0
    look = (-side * 0.8, -0.3)
    hx, ix = W / 2 + side * dx, W / 2 - side * dx
    iy, isz = L["icon_y"], L["icon_s"]
    cam, z, sh = (W / 2, H * 0.55), 1.0, (0, 0)

    if S["kind"] == "hook":
        host(cv, W / 2, gy + 8, L["char"] * 1.12, tg, "wave", "excited", talk, 1, look=(0, -0.4))
        stinger(cv, S.get("stinger") or "WAIT FOR IT!", W * 0.80, iy - 40, W * 0.115 if W < H else 135, tg, ts - 0.5)
    elif S["kind"] == "outro":
        host(cv, hx, gy + 8, L["char"], tg, "cheer", "excited", talk, -side, look=look)
        sub_button(cv, S["button"], ix, iy, ts)
    else:
        lay = LAYOUTS[(S["idx"] + k + C.seed) % 4]
        sd = -side if lay == "split_flip" else side
        pose = S["pose"] if k == 0 else SHOT_POSES[(S["idx"] + k * 2) % len(SHOT_POSES)]
        emo = S["emo"] if k == 0 else EMOS[(S["idx"] + k) % len(EMOS)]
        lk = (-sd * 0.8, -0.3)
        if lay in ("split", "split_flip"):
            hxx, hsc, hgy = W / 2 + sd * dx, L["char"], gy + 8
            host(cv, hxx, hgy, hsc, tg, pose, emo, talk, -sd, look=lk)
            sc_cx = W / 2 - sd * dx
            draw_main_scene(cv, S, k, sc_cx, iy, 0.66 * isz, tg, lt)
        elif lay == "big":
            sc_cx = W / 2 - sd * (W * 0.12 if portrait else W * 0.17)
            draw_main_scene(cv, S, k, sc_cx, iy - (60 if portrait else 0), isz * (0.98 if portrait else 0.95), tg, lt)
            hxx, hsc, hgy = W / 2 + sd * (W * 0.30 if portrait else W * 0.31), L["char"] * (0.62 if portrait else 0.78), gy + 8
            host(cv, hxx, hgy, hsc, tg, pose, emo, talk, -sd, look=lk)
        else:
            hxx, hsc, hgy = W / 2 + sd * W * 0.10, L["char"] * (1.42 if portrait else 1.28), gy + (150 if portrait else 120)
            host(cv, hxx, hgy, hsc, tg, pose, emo, talk, -sd, look=(-sd * 0.5, -0.2))
            sc_cx = W / 2 - sd * (W * 0.27 if portrait else W * 0.30)
            draw_main_scene(cv, S, k, sc_cx, iy - (140 if portrait else 40), isz * (0.46 if portrait else 0.5), tg, lt)
        if S.get("card") and k % 2 == 0:
            info_card(cv, S["card"], W / 2 if portrait else sc_cx, L["card_y"], lt)
        if S.get("stinger") and S["dur"] >= 2.0 and k == 0:
            R = W * 0.14 if portrait else 125
            stinger(cv, S["stinger"], hxx, max(R + 20, hgy - 1.06 * hsc - R * 0.8), R, tg, lt - 0.4)
        # camera: every shot moves differently
        ZM, p, mode = C.style["zoom"], lt / sl, (S["idx"] + k + C.seed) % 4
        if mode == 0:
            z = 1.0 + 0.10 * ZM * p
        elif mode == 1:
            z = 1.0 + 0.12 * ZM - 0.10 * ZM * p
        elif mode == 2:
            z, cam = 1.0 + 0.08 * ZM, (W / 2 + (p - 0.5) * 0.10 * ZM * W, H * 0.55)
        else:
            z, cam = 1.0 + (0.03 + 0.09 * p) * ZM, (sc_cx, H * 0.5)
        z += 0.10 * ZM * max(0.0, 1 - lt / 0.2) ** 2
        if k > 0 and lt < 0.16:
            sh = (14 * C.style['shake'] * math.sin(tg * 95), 10 * C.style['shake'] * math.cos(tg * 80))

    img = cv.final()
    if not body:
        z = 1 + 0.09 * max(0.0, 1 - ts / 0.30) ** 2 + 0.04 * ts / max(1.0, S["dur"]) + (0.05 if S["kind"] == "hook" else 0)
        if S.get("stinger") and 0.4 <= ts < 0.62:
            sh = (14 * C.style['shake'] * math.sin(tg * 95), 10 * C.style['shake'] * math.cos(tg * 80))
    img = zoom_img(img, z, cam[0], cam[1], sh)
    if (ts < 0.09 and (S["kind"] == "hook" or S.get("stinger"))) or (body and k > 0 and lt < 0.07):
        img = Image.blend(img, Image.new("RGB", (W, H), (255, 255, 255)), min(0.9, 0.5 * C.style['flash']) * (1 - (lt if body and k > 0 else ts) / (0.07 if body and k > 0 else 0.09)))

    if S["kind"] == "hook":
        draw_title(img, C.topic["title"], ts)
    if S.get("banner"):
        draw_banner(img, S["banner"], ts, S["dur"])
    draw_caption(img, S["text"], ts, S["dur"])

    if S["idx"] > 0 and ts < 0.20:  # transition between lines; style depends on the video's mood
        p, kind = ts / 0.20, C.style["wipe"]
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        if kind == "diag":
            bw = W * 0.55
            x = -bw + (W + bw * 1.6) * p
            od.polygon([(x, 0), (x + bw, 0), (x + bw - W * 0.15, H), (x - W * 0.15, H)], fill=pal[4] + (235,))
        elif kind == "slide":
            x = -W + 2 * W * p
            od.rectangle([x, 0, x + W, H], fill=mix(pal[0], INK, 0.35) + (int(230 * (1 - abs(p - 0.5) * 1.6)),))
        else:  # ring
            r = (W * 0.9) * p
            od.ellipse([W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r], outline=pal[4] + (235,), width=int(60 * (1 - p) + 6))
        img.paste(ov, (0, 0), ov)
    d = ImageDraw.Draw(img)
    d.rectangle([0, H - 12, W, H], fill=mix(pal[0], INK, 0.25))
    d.rectangle([0, H - 12, int(W * tg / C.total), H], fill=pal[4])
    return img


# ------------------------------------------------------------------ thumbnail (long videos)
def make_thumbnail(path):
    L, pal = C.L, C.pal
    W, H = L["W"], L["H"]
    cv = Cv(C.bgs[1])
    cv.rrect(0, 960, W, H, 0, pal[3], ow=0)
    cv.line([(0, 960), (W, 960)], 8)
    host(cv, W * 0.22, 985, 900, 1.3, "shock", "shock", 0.0, 1, look=(0.8, -0.2))
    img = cv.final()
    d = ImageDraw.Draw(img)
    lines = C.topic.get("thumb", C.topic["title"]).split("\n")
    size = 210
    while size > 80 and max(d.textlength(l, font=font(BOLD, size)) for l in lines) > 1050:
        size -= 6
    y = 470 - (len(lines) - 1) * size * 0.6
    for i, l in enumerate(lines):
        d.text((W * 0.66, y + i * size * 1.2), l, font=font(BOLD, size), anchor="mm",
               fill=(255, 226, 60) if i % 2 == 0 else (255, 255, 255), stroke_width=14, stroke_fill=INK)
    img.resize((1280, 720), Image.LANCZOS).save(path, "JPEG", quality=90)



# ------------------------------------------------------------------ cover for Shorts (first frames + YouTube thumbnail)
COVER_STICKERS = ["WAIT, WHAT?!", "MIND = BLOWN", "NO WAY!", "WHY?!", "SO COOL!", "WATCH THIS"]


def make_cover(path):
    L, pal, st = C.L, C.pal, C.style
    W, H = L["W"], L["H"]
    v = C.seed % 3
    bg = (1, 4, 5, 6)[(C.seed // 3) % 4]
    cv = Cv(C.bgs[bg])
    fx_layer(cv, 1.3)
    t = C.topic
    title = t.get("thumb", t["title"]).replace("\n", " ")
    words = title.split()
    lines = []
    if len(words) <= 2:
        lines = [" ".join(words)]
    elif len(words) <= 4:
        lines = [" ".join(words[:len(words) // 2]), " ".join(words[len(words) // 2:])]
    else:
        third = (len(words) + 2) // 3
        lines = [" ".join(words[i:i + third]) for i in range(0, len(words), third)]
    hook_en = pair(t["hook"])[0]
    name = scenes.auto_scene(title + " " + hook_en, t["id"]) or (t.get("fallback") or ["spark"])[0]
    if v == 0:
        gyc, hx, hs, sx, sy, sr, stx, sty = 1590, 330, 900, 770, 1010, 300, 880, 760
    elif v == 1:
        gyc, hx, hs, sx, sy, sr, stx, sty = 1590, 750, 900, 310, 1010, 300, 200, 760
    else:
        gyc, hx, hs, sx, sy, sr, stx, sty = 1760, 540, 620, 540, 1000, 400, 905, 1400
    cv.rrect(0, gyc, W, H, 0, pal[3], ow=0)
    cv.line([(0, gyc), (W, gyc)], 9)
    if v == 2:
        cv.ell(sx, sy, sr + 60, sr + 60, mix(pal[0], (255, 255, 255), 0.55), ow=0)
    cv.ell(sx, sy, sr, sr, (255, 255, 255), ow=10)
    scenes.draw_scene(cv, name, sx, sy, sr * 0.92, 1.4, pal)
    pose = ("cheer", "point", "cheer")[v]
    host(cv, hx, gyc + 8, hs, 0.8, pose, "shock", 1.0, 1 if v != 1 else -1, look=(0.0, -0.3))
    stinger(cv, COVER_STICKERS[C.seed % len(COVER_STICKERS)], stx, sty, 150, 0.6, 1.0)
    img = cv.final()
    d = ImageDraw.Draw(img)
    size = 190
    while size > 70 and max(d.textlength(l, font=font(BOLD, size)) for l in lines) > 940:
        size -= 6
    y = 330 - (len(lines) - 1) * size * 0.55
    for i, l in enumerate(lines):
        d.text((W / 2, y + i * size * 1.18), l, font=font(BOLD, size), anchor="mm",
               fill=st["hot"] if i % 2 == 0 else (255, 255, 255), stroke_width=16, stroke_fill=INK)
    img.save(path, "JPEG", quality=90)
    return img


# ------------------------------------------------------------------ assembling a video
def pick_topic(topics, topic_id, mode):
    if topic_id:
        for t in topics:
            if t["id"] == topic_id:
                return t
        raise SystemExit(f"Unknown topic id: {topic_id}")
    now = datetime.datetime.utcnow()
    n = now.date().toordinal()
    if mode == "long":
        return topics[(n // 7) % len(topics)]
    # two Shorts a day: 9:00 IST run (03:30 UTC) = slot 0, 19:00 IST run (13:30 UTC) = slot 1
    slot = 1 if now.hour >= 8 else 0
    return topics[(n * 2 + slot) % len(topics)]


TEASES = [
    {"en": "But it gets weirder.", "hi": "पर बात इससे भी अजीब है।"},
    {"en": "Here's the crazy part.", "hi": "असली पागलपन अब आता है।"},
    {"en": "Wait, it gets better.", "hi": "रुको, आगे और मज़ेदार है।"},
    {"en": "And that's not even the strange part.", "hi": "और ये सबसे अजीब हिस्सा भी नहीं है।"},
    {"en": "Stay with me, this is wild.", "hi": "ज़रा रुको, ये कमाल की बात है।"},
    {"en": "Let me explain.", "hi": "चलो, समझाता हूँ।"},
]
CLOSER = {"en": "Did you know this? Tell me in the comments!", "hi": "क्या आपको ये पता था? कमेंट में बताओ!"}
NUM_RE = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(%|percent|billion kilometres|billion|million|thousand|km/h|kilometres per hour|kilometres|"
                    r"centimetres|tonnes|years|days|minutes|seconds|microseconds|light-day)?", re.I)


def auto_number(text):
    m = NUM_RE.search(text)
    if not m:
        return None
    n, unit = m.group(1), (m.group(2) or "")
    if not unit:
        return n if (len(n.replace(",", "")) == 4 and n.startswith(("18", "19", "20"))) else None  # a year only
    if unit.lower() == "percent":
        unit = "%"
    label = f"{n}{unit}" if unit == "%" else f"{n} {unit}".strip()
    return label if len(label) <= 20 else None


def build_segments(topic, mode):
    seed = sum(map(ord, topic["id"]))
    segs = [dict(kind="hook", text=pair(topic["hook"])[0], narr=pair(topic["hook"])[1], sec=0, heading="Intro", style="hook")]
    if mode == "short":
        en, hi = pair(topic.get("tease") or TEASES[seed % len(TEASES)])
        segs.append(dict(kind="body", text=en, narr=hi, sec=0, extra="tease", style="hook"))
        for p in topic["phrases"]:
            segs.append(dict(kind="body", text=pair(p)[0], narr=pair(p)[1], sec=0))
        en, hi = pair(topic.get("closer") or CLOSER)
        segs.append(dict(kind="body", text=en, narr=hi, sec=0, extra="closer", style="question"))
    else:
        for si, sec in enumerate(topic["sections"]):
            for j, line in enumerate(sec["lines"]):
                segs.append(dict(kind="body", text=pair(line)[0], narr=pair(line)[1], sec=si, first=(j == 0),
                                 heading=sec["heading"],
                                 banner=(f"{si + 1} · {sec['heading'].upper()}" if j == 0 and si > 0 else None)))
    segs.append(dict(kind="outro", text=OUTRO[mode]["en"], narr=OUTRO[mode]["hi"], sec=segs[-1]["sec"],
                     button="FOLLOW" if mode == "short" else "SUBSCRIBE", style="outro"))
    icons = topic.get("icons") or ICONS
    hint = topic.get("title", "") + " " + topic.get("yt_title", "")
    bi, prev_scene = 0, None
    for i, s in enumerate(segs):
        s["idx"] = i
        s["side"] = -1 if i % 2 == 0 else 1
        s["bgv"] = 1 if s["kind"] == "hook" else (i + C.seed) % 8
        if s["kind"] != "body":
            continue
        if s.get("extra"):
            s["pose"], s["emo"] = ("shrug", "smirk") if s["extra"] == "tease" else ("point", "excited")
            s["icon"] = "spark" if s["extra"] == "tease" else "question"
            s["scene"], s["stinger"], s["card"] = None, None, None
            continue
        s["pose"], s["emo"] = POSES[bi % len(POSES)], EMOS[bi % len(EMOS)]
        s["icon"] = icons[(bi + seed) % len(icons)]
        sc = (topic.get("scenes", {}).get(str(bi)) or scenes.auto_scene(s["text"], hint if bi == 0 else ""))
        if sc == prev_scene:
            sc = None
        if not sc and topic.get("fallback"):  # topic-specific scenes instead of generic icons
            fb = [f for f in topic["fallback"] if f != prev_scene]
            sc = fb[bi % len(fb)] if fb else None
        s["scene"] = prev_scene = sc
        st = topic.get("stingers", {}).get(str(bi))
        if st is None:
            if mode == "short" and bi % 3 == 1:
                st = AUTO_STING[(bi // 3) % len(AUTO_STING)]
            elif mode == "long" and bi % 9 == 5:
                st = AUTO_STING[(bi // 9) % len(AUTO_STING)]
        s["stinger"] = st
        s["card"] = (topic.get("cards", {}).get(str(bi)) or auto_number(s["text"])) if mode == "short" else None
        if s["text"].rstrip().endswith("?"):
            s["pose"], s["emo"], s["style"] = "think", "think", "question"
        elif st:
            s["pose"], s["emo"], s["style"] = "shock", "shock", "reveal"
        bi += 1
    return segs


def fmt_time(sec):
    sec = int(sec)
    return f"{sec // 60}:{sec % 60:02d}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["short", "long"], default="short")
    ap.add_argument("--topic")
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    ap.add_argument("--no-tts", action="store_true")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--file", help="topics JSON to use instead of the default for this mode")
    args = ap.parse_args()
    mode = args.mode

    C.L = make_layout(mode)
    fname = args.file or ("long_topics.json" if mode == "long" else "topics.json")
    with open(os.path.join(HERE, fname), encoding="utf-8") as f:
        topics = json.load(f)
    C.topic = pick_topic(topics, args.topic, mode)
    C.pal = PALETTES[C.topic.get("palette", 0) % len(PALETTES)]
    C.seed = sum(map(ord, C.topic["id"]))
    C.style = style_for(C.topic, mode)
    print(f"mood: {C.style['mood']}  shot_len: {C.style['shot_len']:.1f}s")
    C.bgs = make_bgs(C.pal, C.L)
    os.makedirs(args.out, exist_ok=True)
    work = tempfile.mkdtemp(prefix="av_")

    segs = build_segments(C.topic, mode)
    narr = make_narration([s["narr"] for s in segs], work, use_tts=not (args.no_tts or args.preview),
                          styles=[s.get("style", "body") for s in segs])
    for s, (_, dur, path) in zip(segs, narr):
        s["dur"], s["audio"] = dur, path
    C.total = sum(s["dur"] for s in segs)
    starts, acc = [], 0.0
    for s in segs:
        starts.append(acc)
        acc += s["dur"]

    if args.preview:
        picks = [0, 1] + [i for i, s in enumerate(segs) if s.get("stinger") and s["kind"] == "body"][:1] + [len(segs) - 1]
        for n, si in enumerate(picks):
            render_segment(segs[si], 1.0, starts[si] + 1.0).save(os.path.join(args.out, f"preview_{n}.png"))
        if mode == "long":
            make_thumbnail(os.path.join(args.out, "thumbnail.jpg"))
        else:
            make_cover(os.path.join(args.out, "cover.jpg"))
        print("preview frames written")
        return

    silent = os.path.join(work, "silent.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{C.L['W']}x{C.L['H']}",
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", silent]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    cover_bytes = None
    if mode == "short":
        cover_bytes = make_cover(os.path.join(args.out, "thumbnail.jpg")).convert("RGB").tobytes()
    for si, s in enumerate(segs):
        for f in range(int(round(s["dur"] * FPS))):
            if cover_bytes and si == 0 and f < 5:      # first 5 frames = designed cover (shows in the channel grid)
                p.stdin.write(cover_bytes)
                continue
            p.stdin.write(render_segment(s, f / FPS, starts[si] + f / FPS).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("ffmpeg failed")

    audio = os.path.join(work, "audio.m4a")
    build_audio(segs, starts, work, audio)
    tmp_out = os.path.join(args.out, "video.tmp.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", audio, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "copy", "-shortest", "-movflags", "+faststart", tmp_out], check=True)
    os.replace(tmp_out, os.path.join(args.out, "video.mp4"))

    t = C.topic
    hook_en, hook_hi = pair(t["hook"])
    hook_txt = hook_en if hook_en == hook_hi else f"{hook_en}\n{hook_hi}"
    if mode == "short":
        title = f"{t['yt_title']} #shorts"[:100]
        desc = (f"{hook_txt}\n\nA quick, simple explanation in under a minute.\n"
                f"Follow for a new fact every day!\n\n#shorts #science #facts #education")
    else:
        chapters, seen = [], set()
        for s, st in zip(segs, starts):
            if s["sec"] not in seen and s["kind"] != "outro":
                seen.add(s["sec"])
                chapters.append(f"{fmt_time(st)} {s.get('heading') or 'Intro'}")
        title = t["yt_title"][:100]
        desc = (f"{hook_txt}\n\nIn this video:\n" + "\n".join(chapters) +
                "\n\nSubscribe for new explainers every week.\n"
                "General information only, not professional advice.\n\n#explained #education #science")
        make_thumbnail(os.path.join(args.out, "thumbnail.jpg"))
    meta = {"kind": mode, "title": title, "description": desc, "tags": t.get("tags", []) + (["shorts"] if mode == "short" else []),
            "topic": t["id"], "duration": round(C.total, 1), "has_voice": any(s["audio"] for s in segs),
            "audio_lang": "hi"}
    with open(os.path.join(args.out, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    shutil.rmtree(work, ignore_errors=True)
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
