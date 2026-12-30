import os, re, subprocess, asyncio, requests, shutil
from pathlib import Path
from PIL import Image
import edge_tts
out=Path("output"); out.mkdir(exist_ok=True)
topic=os.getenv("TOPIC","आज की कहानी"); story=os.getenv("STORY","").strip()
kind=os.getenv("KIND","Story"); lang=os.getenv("LANGUAGE","Hindi"); aspect=os.getenv("ASPECT","9:16"); creative_prompt=os.getenv("PROMPT","").strip(); voice_gender=os.getenv("VOICE","female").lower()
photo_paths=[p.strip() for p in os.getenv("PHOTO_PATHS","").split(",") if p.strip()]
templates={"Story":"एक साधारण इंसान के जीवन में एक चुनौती आई। उसने हार मानने के बजाय एक छोटा कदम उठाया। रास्ते में मुश्किलें आईं, लेकिन उसने सीखते हुए आगे बढ़ना जारी रखा। आखिरकार उसकी मेहनत ने उसे नई उम्मीद और सफलता दी।","Motivational":"सपने तभी पूरे होते हैं जब हम आज से शुरुआत करते हैं। छोटी कोशिश भी बड़ा बदलाव ला सकती है। असफलता से सीखें और हर दिन आगे बढ़ें। खुद पर भरोसा रखें, आपकी मेहनत एक दिन रंग लाएगी।","Kids":"एक छोटे से गाँव में एक जिज्ञासु बच्चा रहता था। एक दिन उसे एक अनोखी चीज मिली। उसने समझदारी और दयालुता से समस्या हल की। उस दिन उसने सीखा कि ज्ञान और मदद करने का भाव सबसे बड़ा खजाना है।","News":"इस विषय पर जानकारी साझा करने से पहले विश्वसनीय स्रोतों से तथ्यों की पुष्टि जरूरी है। उपलब्ध जानकारी को सरल भाषा में समझें। अपुष्ट दावों और अफवाहों से बचें। नई जानकारी मिलने पर अपडेट करें।","Business":"हर सफल बिजनेस किसी ग्राहक की असली जरूरत समझने से शुरू होता है। पहले छोटे स्तर पर शुरुआत करें और ग्राहकों की प्रतिक्रिया सुनें। खर्च और कमाई का हिसाब रखें। भरोसेमंद सेवा दें और धीरे-धीरे आगे बढ़ें।"}
if not story:
    prompts={"Hindi":"हिंदी में","English":"in English","Hinglish":"natural Hinglish (Hindi in Roman script)","Gujarati":"ગુજરાતીમાં"}
    creator_instructions=creative_prompt if creative_prompt else "Use your creative judgment."
    prompt=f"Write an original, engaging short voiceover script for a 30-45 second social media reel. Topic: {topic}. Creator instructions: {creator_instructions}. Type: {kind}. Language: {prompts.get(lang, 'Hindi में')}. Make it coherent with a strong opening hook, a clear middle, and a memorable ending. Use 6 to 8 short spoken sentences. Return only the script, no title, labels, markdown, or scene directions."
    try:
        response=requests.get("https://text.pollinations.ai/"+requests.utils.quote(prompt,safe=""),timeout=90); response.raise_for_status()
        generated=response.text.strip()
        if 80<len(generated)<5000: story=generated
    except Exception as exc: print("AI story service unavailable; using built-in fallback:",exc)
    if not story: story=topic+"। "+templates.get(kind,templates["Story"])
sentences=[s.strip() for s in re.split(r'(?<=[.!?।])\s+',story) if s.strip()]
sentences=(sentences or [topic])*3
voices={"Hindi":{"female":"hi-IN-SwaraNeural","male":"hi-IN-MadhurNeural"},"English":{"female":"en-US-AriaNeural","male":"en-US-GuyNeural"},"Hinglish":{"female":"hi-IN-SwaraNeural","male":"hi-IN-MadhurNeural"},"Gujarati":{"female":"gu-IN-DhwaniNeural","male":"gu-IN-NiranjanNeural"}}
selected_voice=voices.get(lang,voices["Hindi"]).get(voice_gender,voices.get(lang,voices["Hindi"])["female"])
def run(cmd): subprocess.run(cmd,check=True)
def duration(p): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(p)]).decode().strip())
user_images=[]
for p in photo_paths:
    src=Path(p)
    if not src.is_file(): raise FileNotFoundError(f"Uploaded photo not found: {p}")
    im=Image.open(src); im.verify(); user_images.append(src)
images=[]; audios=[]; durations=[]
default_visual="Indian cinematic 3D animated cartoon style"
visual_style=creative_prompt if creative_prompt else default_visual
for i,line in enumerate(sentences[:12],1):
    img=out/f"scene-{i:02}.jpg"
    if user_images:
        src=user_images[(i-1)%len(user_images)]
        with Image.open(src) as photo:
            photo.convert("RGB").save(img,quality=94)
    else:
        prompt=f"Create a visual for this social media reel. Overall creator prompt: {visual_style}. Scene: {line}. Colorful, expressive, coherent visuals, no text, no watermark"
        url="https://image.pollinations.ai/prompt/"+requests.utils.quote(prompt,safe="")+f"?width=768&height=1365&seed={700+i}&nologo=true"
        image_ok=False
        for attempt in range(3):
            try:
                response=requests.get(url,timeout=150)
                response.raise_for_status()
                img.write_bytes(response.content)
                with Image.open(img) as check:
                    check.verify()
                image_ok=True
                break
            except Exception as exc:
                print(f"AI image attempt {attempt+1}/3 failed: {exc}")
                import time
                time.sleep(4*(attempt+1))
        if not image_ok:
            print("AI image service unavailable; creating a designed fallback visual.")
            from PIL import ImageDraw
            fallback=Image.new("RGB",(768,1365))
            px=fallback.load()
            for y in range(1365):
                for x in range(768):
                    t=y/1365
                    px[x,y]=(int(12+28*t),int(28+24*t),int(58+48*t))
            draw=ImageDraw.Draw(fallback)
            draw.ellipse((110,230,660,780),outline=(255,159,28),width=14)
            draw.ellipse((190,310,580,700),outline=(255,247,232),width=5)
            draw.rounded_rectangle((90,900,678,1080),radius=28,fill=(255,159,28))
            draw.text((130,965),"SONEX AI REEL",fill=(15,31,55))
            fallback.save(img,quality=92)
    images.append(img)
    audio=out/f"voice-{i:02}.mp3"
    async def save(): await edge_tts.Communicate(line,selected_voice).save(str(audio))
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
vf=f"fps=30,scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},zoompan=z='min(zoom+0.0015,1.12)':d=1:s={w}x{h}:fps=30,subtitles=output/subtitles.srt:force_style='FontName=Noto Sans Devanagari,FontSize=18,Outline=2,Alignment=2,MarginV=100'"
video=out/"sonex-reel.mp4"
run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(out/"frames.txt"),"-i",str(voice),"-vf",vf,"-map","0:v","-map","1:a","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-shortest",str(video)])
Image.open(images[0]).convert("RGB").save(out/"thumbnail.png")
print("Created",video)
