import os, re
event=os.environ["EVENT_NAME"]
if event=="issues":
    body=os.environ.get("ISSUE_BODY",""); title=os.environ.get("ISSUE_TITLE","")
    def field(label):
        m=re.search(r"### "+re.escape(label)+r"\s*\n+(.*?)(?=\n### |\Z)",body,re.S|re.I)
        return m.group(1).strip() if m else ""
    values={"topic":field("Topic / Title") or title.replace("[REEL]","").strip(),"story":field("Story (खाली छोड़ें तो Auto Story)") or "","kind":field("Video Type") or "Story","language":field("Language") or "Hindi","aspect":field("Format") or "9:16","photo_paths":"","prompt":field("Prompt / निर्देश") or "","voice":"female"}
else:
    values={k.lower():os.environ.get("INPUT_"+k,"") for k in ["TOPIC","STORY","KIND","LANGUAGE","ASPECT","PHOTO_PATHS","PROMPT","VOICE"]}
values["topic"]=values["topic"] or "आज की प्रेरणादायक कहानी"
for k,v in values.items():
    v=v.replace("%","%25").replace("\r","").replace("\n","%0A")
    with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf8") as f: f.write(f"{k}={v}\n")
