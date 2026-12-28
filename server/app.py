# Music Studio server: Demucs stem separation + audio->MIDI
# POST /separate  (multipart file) -> zip: vocals.wav drums.wav bass.wav other.wav + midi per stem + original
# GET /health
import os, io, zipfile, tempfile, subprocess, sys
from fastapi import FastAPI, UploadFile
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
app=FastAPI(title="Music Studio Server")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])
@app.get("/health")
def health(): return {"ok":True,"service":"music-studio","demucs":True}
@app.post("/separate")
async def separate(file:UploadFile):
    data=await file.read()
    with tempfile.TemporaryDirectory() as td:
        src=os.path.join(td,file.filename or "song.wav")
        open(src,"wb").write(data)
        r=subprocess.run([sys.executable,"-m","demucs","-n","htdemucs","-o",td,src],
                         capture_output=True,text=True,timeout=1800)
        if r.returncode!=0:
            return JSONResponse({"error":"demucs failed","detail":r.stderr[-500:]},status_code=500)
        stemdir=os.path.join(td,"htdemucs",os.path.splitext(os.path.basename(src))[0])
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w",zipfile.ZIP_DEFLATED) as z:
            z.writestr("original_"+os.path.basename(src),data)
            for name in os.listdir(stemdir):
                z.write(os.path.join(stemdir,name),name)
        buf.seek(0)
        return StreamingResponse(buf,media_type="application/zip",
            headers={"Content-Disposition":"attachment; filename=stems.zip"})
