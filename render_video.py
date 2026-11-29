import os
import subprocess
import wave
import math
from PIL import Image, ImageDraw, ImageFont

PREFIX = os.environ.get('PREFIX', '/data/data/com.termux/files/usr')
FONT_BOLD = os.path.join(PREFIX, 'share/fonts/TTF/DejaVuSans-Bold.ttf')
FONT_MONO = os.path.join(PREFIX, 'share/fonts/TTF/DejaVuSansMono.ttf')

# 1. Synthesize Audio
sr = 44100
dur = 12.0
n_samples = int(sr * dur)
audio_data = bytearray()
for i in range(n_samples):
    t = i / sr
    sample = 0.0
    if t < 9.0 and (t % 1.0 < 0.05):
        sample += 0.5 * math.sin(2 * math.pi * 880 * (t % 1.0))
    if t < 9.0:
        freq = 110 + t * 20
        sample += 0.2 * math.sin(2 * math.pi * freq * t) * (t / 9.0)
    else:
        dt = t - 9.0
        sample += 0.6 * math.sin(2 * math.pi * 440 * dt) * math.exp(-dt * 5)
    
    val = int(max(-1.0, min(1.0, sample)) * 32767)
    audio_data.extend(val.to_bytes(2, byteorder='little', signed=True))

with wave.open('audio.wav', 'w') as wf:
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(sr)
    wf.writeframes(audio_data)

# 2. Generate video frames & pipe to ffmpeg clip.mp4
cmd_clip = [
    'ffmpeg', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080', '-r', '30',
    '-i', '-', '-i', 'audio.wav', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20',
    '-c:a', 'aac', '-shortest', 'clip.mp4'
]
p = subprocess.Popen(cmd_clip, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

font_large = ImageFont.truetype(FONT_BOLD, 72)
font_med = ImageFont.truetype(FONT_BOLD, 36)
font_sm = ImageFont.truetype(FONT_MONO, 28)

for frame_idx in range(360):
    t = frame_idx / 30.0
    img = Image.new('RGB', (1920, 1080), color=(13, 17, 23))
    draw = ImageDraw.Draw(img)
    
    draw.text((80, 60), "make.fun Bounty: post-x-nine-seconds-before-the-20261129-0600", fill=(200, 210, 225), font=font_med)
    draw.text((80, 110), "Nine seconds before the deadline | $1,000 USDC | Top 50 Paid", fill=(0, 255, 204), font=font_med)
    
    rem = max(0.0, 9.0 - t)
    secs = int(rem) % 60
    msecs = int((rem - int(rem)) * 100)
    cd_str = f"00:{secs:02d}.{msecs:02d}"
    
    if t >= 9.0:
        draw.text((800, 320), "LEADERBOARD LOCKED!", fill=(255, 51, 102), font=font_large)
        cd_str = "00:00.00"
        
    draw.text((80, 220), f"COUNTDOWN: {cd_str}", fill=(255, 255, 255), font=font_large)
    
    draw.text((80, 350), "TOP 50 LIVE LEADERBOARD", fill=(150, 160, 180), font=font_med)
    entries = [
        ("1", "@alice", "$250.00", "00:08.20"),
        ("2", "@bob", "$150.00", "00:06.50"),
        ("3", "@charlie", "$100.00", "00:04.10"),
        ("42", "@crypto_ninja", "$250.00", "00:01.40" if t >= 7.6 else "--:--.--"),
    ]
    for idx, (rank, name, prize, stamp) in enumerate(entries):
        y = 420 + idx * 70
        bg_col = (30, 40, 55) if rank != "42" or t < 7.6 else (0, 100, 80)
        draw.rectangle([80, y, 1000, y+60], fill=bg_col)
        draw.text((100, y+12), f"#{rank:<3} {name:<16} {prize:<10} Landed: {stamp}", fill=(255, 255, 255), font=font_sm)
        
    p.stdin.write(img.tobytes())

p.stdin.close()
p.wait()

# 3. Download card & composite with ffmpeg into nine_seconds_final.mp4
if not os.path.exists('makefun-card-16x9-transparent.webm'):
    subprocess.run(['curl', '-s', '-L', '-o', 'makefun-card-16x9-transparent.webm', 'https://make.fun/press/referral-card/16x9/makefun-card-16x9-transparent.webm'])

font_path_mono = FONT_MONO
fc = (
    "[0:v]split=2[orig][to_blur];"
    "[to_blur]gblur=sigma=28,eq=saturation=0.35[blurred];"
    "[orig][blurred]overlay=enable='gte(t,9.5)'[bg];"
    "[1:v]drawbox=x=430:y=692:w=9:h=81:color=white:t=fill,"
    f"drawtext=text='kb4d96z1':fontfile={font_path_mono}:fontsize=62:x=432:y='733-(text_h/2)':fontcolor=0x191419:enable='gte(t,10.933)'[card];"
    "[bg][card]overlay=0:0:enable='between(t,9.5,12.0)'[outv]"
)

cmd_final = [
    'ffmpeg', '-y', '-i', 'clip.mp4', '-itsoffset', '9.5', '-i', 'makefun-card-16x9-transparent.webm',
    '-filter_complex', fc, '-map', '[outv]', '-map', '0:a',
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-c:a', 'aac', '-movflags', '+faststart',
    'nine_seconds_final.mp4'
]
subprocess.run(cmd_final, check=True)

# 4. Verify with ffprobe & extract last_frame.png
subprocess.run(['ffprobe', '-v', 'error', 'nine_seconds_final.mp4'], check=True)
subprocess.run(['ffmpeg', '-y', '-sseof', '-0.1', '-i', 'nine_seconds_final.mp4', '-update', '1', 'last_frame.png'], check=True)

# 5. Copy to ~/storage/downloads if exists
dl_dir = os.path.expanduser('~/storage/downloads')
if os.path.exists(dl_dir):
    import shutil
    shutil.copy('nine_seconds_final.mp4', os.path.join(dl_dir, 'nine_seconds_final.mp4'))
    print("Successfully copied nine_seconds_final.mp4 to storage/downloads")
