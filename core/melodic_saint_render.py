"""Original phone effects and black intro, followed by the fixed centered still."""
import math
import subprocess
import wave
from pathlib import Path

from core.ffmpeg_util import resolve_tool, get_media_duration

INTRO_SECONDS = 9
WIDTH, HEIGHT, SIDE = 1920, 1080, 420
SAMPLE_RATE = 48000
FONT = Path(__file__).resolve().parents[1] / 'assets/fonts/DancingScript-Variable.ttf'


def phone_effect(index, path):
    """Ten deterministic original synthesized telephone scenes, 9 seconds each."""
    import numpy as np
    if type(index) is not int or not 0 <= index < 10:
        raise ValueError('invalid effect')
    sr = SAMPLE_RATE
    y = np.zeros(sr * INTRO_SECONDS)
    rng = np.random.default_rng(187 + index * 98)

    def mix(at, length, fn):
        start = round(at * sr)
        t = np.arange(min(round(length * sr), len(y) - start)) / sr
        envelope = np.clip(np.minimum(t / .009, (length - t) / .018), 0, 1)
        y[start:start+len(t)] += envelope * fn(t)

    def click(at):
        mix(at, .07, lambda t: .19*np.exp(-t*80)*(.6*rng.uniform(-1, 1, len(t)) + .4*np.sin(2*np.pi*1250*t)))

    def dual(at, length, f1, f2, amp):
        mix(at, length, lambda t: amp*(np.sin(2*np.pi*f1*t)+.65*np.sin(2*np.pi*f2*t))/1.65)

    # The first three preserve the auditioned concepts; the other seven vary cadence and texture.
    dial = ([(697,1209),(770,1336),(852,1209),(697,1477),(941,1336)],
            [(770,1209),(697,1336),(852,1477),(770,1336)],
            [(697,1336),(852,1209),(770,1477),(941,1336),(770,1209)])
    digits = dial[index] if index < 3 else [(int(rng.choice([697,770,852,941])), int(rng.choice([1209,1336,1477]))) for _ in range(4+index%3)]
    times = ([.24,.59,.99,1.38,1.79] if index in (0,2) else [.3,.8,1.22,1.67]) if index < 3 else np.linspace(.22,2.05,len(digits))
    for t, (f1, f2) in zip(times, digits):
        click(t); dual(t+.02,.125,f1,f2,.18)
    patterns = [([2.65,3.02,5,5.37,7.35,7.72],.24,420,455),
                ([2.55,4.72,6.89],.78,380,470),
                ([2.62,2.94,4.95,5.27,7.28,7.60],.20,465,510),
                ([2.55,3.25,3.95,4.65,5.35,6.05,6.75,7.45],.32,480,620),
                ([2.55,4.05,5.9,7.25],.43,390,470),
                ([2.6,4.8,6.6],.6,420,475),
                ([3,3.4,5.8,6.2],.31,360,425),
                ([2.6,3,5.1],.26,430,480),
                ([2.6,4.3,6.1,7.4],.72,360,440),
                ([3.0,3.48,5.7,6.18],.21,660,495)]
    ats, length, f1, f2 = patterns[index]
    for at in ats:
        dual(at,length,f1,f2,.15)
    if index == 4:
        for at in (3.6,5.4,7.9): mix(at,.12,lambda t: .045*rng.uniform(-1,1,len(t)))
    if index in (1,5,9): dual(8.07,.26,710,710,.11)
    if index == 2: mix(8.1,.3,lambda t:.1*np.sin(2*np.pi*(650*t-350*t*t)))
    click(5.65 if index == 7 else 8.44)
    mix(2.28,6.2,lambda t:rng.uniform(-1,1,len(t))*.005)
    delay = round(sr*.13)
    y[delay:] += y[:-delay]*.075
    with wave.open(str(path), 'wb') as stream:
        stream.setnchannels(1); stream.setsampwidth(2); stream.setframerate(sr)
        stream.writeframes((np.clip(y,-1,1)*32767).astype('<i2').tobytes())


def make_frames(image, phrase, intro_path, still_path):
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    with Image.open(image) as original:
        if original.width*original.height > 25_000_000:
            raise ValueError('background too large')
        picture = ImageOps.fit(ImageOps.exif_transpose(original).convert('RGB'), (HEIGHT, HEIGHT), method=Image.Resampling.LANCZOS)
    frame = Image.new('RGB', (WIDTH, HEIGHT), 'black')
    frame.paste(picture, (SIDE, 0)); frame.save(still_path)
    intro = Image.new('RGB', (WIDTH, HEIGHT), 'black')
    draw = ImageDraw.Draw(intro)
    size = 82
    while True:
        font = ImageFont.truetype(str(FONT), size)
        if draw.textlength(phrase,font=font) <= 1500 or size <= 28: break
        size -= 4
    draw.text((WIDTH//2, HEIGHT//2), phrase, font=font, anchor='mm', fill=(224,216,229))
    brand = ImageFont.truetype(str(FONT), 32)
    draw.text((WIDTH//2, HEIGHT//2+91), 'MELODIC SAINT', font=brand, anchor='mm', fill=(142,133,150))
    intro.save(intro_path)


def command(ffmpeg, intro, still, effect, beat, seconds, output):
    """Encode two stills and concatenate the original beat after the nine-second intro."""
    if not math.isfinite(seconds) or not 1 <= seconds <= 900:
        raise ValueError('invalid audio duration')
    # 30 fps yields an exact cut at 9 s; no accidental gap between the two audio segments.
    graph = ('[0:v]trim=duration=9,setpts=PTS-STARTPTS,setsar=1[v0];'
             f'[1:v]trim=duration={seconds:.6f},setpts=PTS-STARTPTS,setsar=1,fade=t=in:st=0:d=3[v1];'
             '[v0][v1]concat=n=2:v=1:a=0[v];'
             '[2:a]aresample=48000,aformat=channel_layouts=stereo,atrim=duration=9,asetpts=PTS-STARTPTS[a0];'
             f'[3:a]aresample=48000,aformat=channel_layouts=stereo,atrim=duration={seconds:.6f},asetpts=PTS-STARTPTS[a1];'
             '[a0][a1]concat=n=2:v=0:a=1[a]')
    return [ffmpeg,'-nostdin','-v','error','-y','-loop','1','-framerate','30','-i',str(intro),
            '-loop','1','-framerate','30','-i',str(still),'-i',str(effect),'-i',str(beat),
            '-filter_complex',graph,'-map','[v]','-map','[a]','-c:v','libx264','-preset','ultrafast',
            '-tune','stillimage','-crf','23','-pix_fmt','yuv420p','-c:a','aac','-b:a','320k',
            '-movflags','+faststart','-shortest',str(output)]


def render(beat, image, phrase, sound, output, *, probe=get_media_duration, ffmpeg=None):
    output = Path(output)
    ffmpeg = ffmpeg or resolve_tool('ffmpeg')
    if not ffmpeg:
        raise RuntimeError('FFmpeg unavailable')
    seconds = probe(str(beat))
    if seconds is None: raise ValueError('unreadable beat')
    intro, still, effect = (output.with_name(n) for n in ('intro.png','still.png','intro.wav'))
    make_frames(image, phrase, intro, still)
    phone_effect(int(sound), effect)
    subprocess.run(command(ffmpeg,intro,still,effect,beat,seconds,output),check=True,timeout=1800,
                   stdin=subprocess.DEVNULL, capture_output=True)
    if not output.is_file() or not output.stat().st_size: raise RuntimeError('empty render')
    return output
