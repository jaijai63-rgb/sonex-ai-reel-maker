import os, re, subprocess, asyncio, requests
from pathlib import Path
from PIL import Image
import edge_tts
out=Path("output"); out.mkdir(exist_ok=True)
topic=os.getenv("TOPIC","आज की कहानी"); story=os.getenv("STORY","").strip()
kind=os.getenv("KIND","Story"); lang=os.getenv("LANGUAGE","Hindi"); aspect=os.getenv("ASPECT","9:16")
templates={"Story":"एक साधारण दिन ने उसकी जिंदगी बदल दी। उसने मुश्किलों का सामना किया और सफलता पाई।","Motivational":"हर बड़ी जीत एक छोटे कदम से शुरू होती है। लगातार मेहनत करते रहिए।","Kids":"एक प्यारे से गाँव में एक बच्चा रहता था। उसने एक नई सीख पाई।","News":"आज की खबर को समझने के लिए पहले तथ्यों की पुष्टि करें। अफवाह नहीं, सत्यापित जानकारी साझा करें।","Business":"हर बिजनेस ग्राहक की समस्या हल करता है। कम लागत से शुरुआत करें और भरोसा बनाएं।"}
if not story: story=topic+"। "+templates.get(kind,templates["Story"])
sentences=[s.strip() for s in re.split(r'(?<=[.!?।])\s+',story) if s.strip()]
sentences=(sentences or [topic])*3
voices={"Hindi":"hi-IN-SwaraNeural","English":"en-US-AriaNeural","Hinglish":"hi-IN-MadhurNeural","Gujarati":"gu-IN-DhwaniNeural"}
def run(cmd): subprocess.run(cmd,check=True)
def duration(p): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(p)]).decode().strip())
images=[]; audios=[]; durations=[]
for i,line in enumerate(sentences[:12],1):
    prompt=f"Indian 3D animated cartoon cinematic scene illustrating {line}, colorful, expressive characters, no text, no watermark"
    img=out/f"scene-{i:02}.jpg"
    url="https://image.pollinations.ai/prompt/"+requests.utils.quote(prompt,safe="")+f"?width=768&height=1365&seed={700+i}&nologo=true"
    response=requests.get(url,timeout=150); response.raise_for_status(); img.write_bytes(response.content); Image.open(img).verify(); images.append(img)
    audio=out/f"voice-{i:02}.mp3"
    async def save(): await edge_tts.Communicate(line,voices.get(lang,voices["Hindi"])).save(str(audio))
    asyncio.run(save()); audios.append(audio); durations.append(duration(audio))
with (out/"frames.txt").open("w") as f:
    for im,d in zip(images,durations): f.write(f"file '{im.resolve()}'\nduration {d:.3f}\n")
    f.write(f"file '{images[-1].resolve()}'\n")
with (out/"audio.txt").open("w") as f:
    for a in audios: f.write(f"file '{a.resolve()}'\n")
voice=out/"voice.mp3"; run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(out/"audio.txt"),"-c","copy",str(voice)])
def ts(x):
    ms=round(x*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000); return f"{h:02}:{m:02}:{s:02},{ms:03}"
cur=0; subs=[]
for i,(line,d) in enumerate(zip(sentences[:12],durations),1):
    subs.extend([str(i),f"{ts(cur)} --> {ts(cur+d)}",line,""]); cur+=d
(out/"subtitles.srt").write_text("\n".join(subs),encoding="utf8")
(out/"script.txt").write_text(topic+"\n\n"+"\n".join(sentences),encoding="utf8")
w,h=(1080,1920) if aspect=="9:16" else (1920,1080)
vf=f"fps=30,scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},subtitles=output/subtitles.srt:force_style='FontName=DejaVu Sans,FontSize=18,Outline=2,Alignment=2,MarginV=100'"
video=out/"sonex-reel.mp4"
run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(out/"frames.txt"),"-i",str(voice),"-vf",vf,"-map","0:v","-map","1:a","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-shortest",str(video)])
Image.open(images[0]).convert("RGB").save(out/"thumbnail.png")
print("Created",video)
