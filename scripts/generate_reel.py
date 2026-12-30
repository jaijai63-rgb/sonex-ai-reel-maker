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
        prompt=f"Create a premium cinematic keyframe for a professional social media film. Art direction: {visual_style}. Story topic: {topic}. Scene action: {line}. Use dramatic cinematic lighting, volumetric light, rich but controlled color grading, realistic depth, layered foreground and background, expressive subject, polished composition, subtle film grain, high detail, consistent visual identity across scenes. Vertical 9:16 composition with clear central subject and safe margins. No text, no letters, no logos, no watermark."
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
            from PIL import ImageDraw, ImageFont
            import math
            fallback=Image.new("RGB",(768,1365))
            px=fallback.load()
            palette=[(13,35,68),(34,24,72),(10,58,65),(62,29,48),(22,42,78)]
            base=palette[(i-1)%len(palette)]
            for y in range(1365):
                t=y/1365
                for x in range(768):
                    glow=max(0,1-math.sqrt(((x-590)/850)**2+((y-260)/1100)**2))
                    px[x,y]=(min(255,int(base[0]+28*t+25*glow)),min(255,int(base[1]+22*t+30*glow)),min(255,int(base[2]+35*t+42*glow)))
            draw=ImageDraw.Draw(fallback,"RGBA")
            cx=384+int(28*math.sin(i)); cy=470+int(20*math.cos(i))
            for radius,width,alpha in [(285,12,190),(225,6,145),(160,3,110)]:
                draw.ellipse((cx-radius,cy-radius,cx+radius,cy+radius),outline=(255,159,28,alpha),width=width)
            for k in range(9):
                angle=(i*0.42+k*math.tau/9)
                x=cx+int(245*math.cos(angle)); y=cy+int(245*math.sin(angle))
                draw.ellipse((x-7,y-7,x+7,y+7),fill=(255,247,232,220))
            draw.rounded_rectangle((54,865,714,1215),radius=34,fill=(4,12,26,205),outline=(255,159,28,220),width=3)
            try:
                font_path="/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf" if lang in ("Hindi","Hinglish") else ("/usr/share/fonts/truetype/noto/NotoSansGujarati-Regular.ttf" if lang=="Gujarati" else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
                font=ImageFont.truetype(font_path,39)
                small=ImageFont.truetype(font_path,25)
            except OSError:
                font=ImageFont.load_default(); small=font
            draw.text((88,905),"SONEX  /  AI REEL",font=small,fill=(255,177,65,255))
            words=line.split()
            wrapped=[]; current=""
            for word in words:
                trial=(current+" "+word).strip()
                if draw.textbbox((0,0),trial,font=font)[2] > 585 and current:
                    wrapped.append(current); current=word
                else: current=trial
            if current: wrapped.append(current)
            for row,text_line in enumerate(wrapped[:5]):
                draw.text((88,970+row*53),text_line,font=font,fill=(255,247,232,255),stroke_width=1,stroke_fill=(0,0,0,150))
            draw.text((88,1160),f"SCENE {i:02d}",font=small,fill=(255,177,65,255))
            fallback.save(img,quality=93)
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
w,h=(1080,1920) if aspect=="9:16" else (1920,1080)\ncur=0; subs=[]; ass_events=[]
def ass_time(x):
    total=round(x*100); hh,rem=divmod(total,360000); mm,rem=divmod(rem,6000); ss,cc=divmod(rem,100)
    return f"{hh}:{mm:02}:{ss:02}.{cc:02}"
def ass_escape(value):
    return value.replace("\\","\\\\").replace("{","\\{").replace("}","\\}").replace("\\n","\\N")
for i,(line,d) in enumerate(zip(sentences[:12],durations),1):
    subs.extend([str(i),f"{ts(cur)} --> {ts(cur+d)}",line,""])
    # Scale-pop + fade + slight upward movement gives each spoken line a kinetic entrance.
    start=ass_time(cur); end=ass_time(cur+d); text_line=ass_escape(line)
    ass_events.append(f"Dialogue: 0,{start},{end},Kinetic,,0,0,0,,{{\\an5\\pos({w//2},{int(h*.73)})\\fad(180,220)\\fscx72\\fscy72\\t(0,260,\\fscx100\\fscy100)\\blur0.4}}{text_line}")
    cur+=d
(out/"subtitles.srt").write_text("\\n".join(subs),encoding="utf8")
(out/"kinetic.ass").write_text(
    "[Script Info]\\nScriptType: v4.00+\\nPlayResX: "+str(w)+"\\nPlayResY: "+str(h)+"\\nScaledBorderAndShadow: yes\\n\\n"
    "[V4+ Styles]\\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\\n"
    f"Style: Kinetic,{ {'Hindi':'Noto Sans Devanagari','Hinglish':'Noto Sans Devanagari','Gujarati':'Noto Sans Gujarati','English':'DejaVu Sans'}.get(lang,'Noto Sans Devanagari')},{int(h*.027)},&H00FFF7E8,&H000000FF,&H00101A2B,&H9904101A,-1,0,0,0,100,100,1,0,1,4,2,5,70,70,0,1\\n\\n"
    "[Events]\\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\\n"+"\\n".join(ass_events)+"\\n",encoding="utf8")
(out/"script.txt").write_text(topic+"\\n\\n"+"\\n".join(sentences),encoding="utf8")
w,h=(1080,1920) if aspect=="9:16" else (1920,1080)
vf=f"fps=30,scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},zoompan=z='min(zoom+0.0018,1.14)':d=1:s={w}x{h}:fps=30,subtitles=output/kinetic.ass"
video=out/"sonex-reel.mp4"
run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(out/"frames.txt"),"-i",str(voice),"-vf",vf,"-map","0:v","-map","1:a","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-shortest",str(video)])
Image.open(images[0]).convert("RGB").save(out/"thumbnail.png")
print("Created",video)
