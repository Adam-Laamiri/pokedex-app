"""Local, reference-conditioned narration. Only load official, trusted weights and authorized WAVs."""
from pathlib import Path
import hashlib,io,os,re,threading
ROOT=Path(__file__).resolve().parent
PROFILES={'classic':{'ref':'classic_ref.wav','speed':.96,'temp':.60,'wet':.035,'exaggeration':.35},'rotom':{'ref':'rotom_ref.wav','speed':1.07,'temp':.72,'wet':.055,'exaggeration':.72},'kalos':{'ref':'kalos_ref.wav','speed':1.0,'temp':.65,'wet':.015,'exaggeration':.48}}
class VoiceError(Exception): pass

def validate(text,language,profile):
    if profile not in PROFILES:raise VoiceError('Unknown voice profile.')
    if language not in ('en','sv'):raise VoiceError('Unsupported language.')
    if not isinstance(text,str) or not text.strip() or len(text)>900:raise VoiceError('Narration must contain 1–900 characters.')
    return ' '.join(text.split())

def reference_path(profile,language,root=ROOT):
    if profile not in PROFILES or language not in ('en','sv'):raise VoiceError('Invalid reference request.')
    return root/'refs'/language/PROFILES[profile]['ref']

def process_audio(wav,sr,profile):
    import numpy as np
    from scipy.signal import butter,sosfilt
    x=np.asarray(wav,dtype=np.float32).reshape(-1)
    if not len(x) or not np.isfinite(x).all():raise VoiceError('Invalid generated audio.')
    # Subtle parallel telephone texture, never a harsh full-band distortion.
    x=x-x.mean(); wet=PROFILES[profile]['wet']; t=np.arange(len(x))/sr
    band=sosfilt(butter(2,[280,min(3400,sr*.4)],btype='bandpass',fs=sr,output='sos'),x)
    y=(1-wet)*x+wet*band*(1+.035*np.sin(2*np.pi*38*t)); peak=float(np.max(np.abs(y)))
    if peak<1e-5:raise VoiceError('Generated audio was silent.')
    y=y*min(2.0,.72/peak); fade=min(int(sr*.018),len(y)//2)
    if fade:y[:fade]*=np.linspace(0,1,fade);y[-fade:]*=np.linspace(1,0,fade)
    return np.clip(y,-.72,.72).astype(np.float32)

def wav_bytes(x,sr):
    import soundfile as sf
    b=io.BytesIO();sf.write(b,x,sr,format='WAV',subtype='PCM_16');return b.getvalue()

class LocalVoice:
    def __init__(self,engine='xtts',device='auto',root=ROOT):
        self.engine=engine;self.device=device;self.root=Path(root);self.model=None;self.cond={};self.lock=threading.Lock()
    def _load(self):
        if self.model is not None:return
        import torch
        device=('cuda' if torch.cuda.is_available() else 'cpu') if self.device=='auto' else self.device
        if self.engine=='xtts':
            folder=self.root/'models'/'xtts-v2';required=['config.json','model.pth','vocab.json','speakers_xtts.pth']
            if any(not (folder/f).is_file() for f in required):raise VoiceError('XTTS model files missing. Run voice/download_models.py after reading its licence.')
            from TTS.tts.configs.xtts_config import XttsConfig
            from TTS.tts.models.xtts import Xtts
            config=XttsConfig();config.load_json(str(folder/'config.json'));model=Xtts.init_from_config(config);model.load_checkpoint(config,checkpoint_dir=str(folder),eval=True,use_deepspeed=False);self.model=model.to(device).eval()
        elif self.engine=='chatterbox':
            folder=self.root/'models'/'chatterbox';required=['ve.pt','t3_23lang.safetensors','s3gen.pt','mtl_tokenizer.json']
            if any(not (folder/f).is_file() for f in required):raise VoiceError('Swedish model files missing. See voice/README.md.')
            from chatterbox.mtl_tts import ChatterboxMultilingualTTS
            self.model=ChatterboxMultilingualTTS.from_local(folder,device)
        else:raise VoiceError('Unknown speech engine.')
    def generate(self,text,language='en',profile='rotom'):
        text=validate(text,language,profile)
        if self.engine=='xtts' and language!='en':raise VoiceError('XTTS-v2 does not support Swedish. Start the optional Swedish Chatterbox server.')
        ref=reference_path(profile,language,self.root)
        if not ref.is_file():raise VoiceError(f'Missing authorized reference: refs/{language}/{ref.name}')
        import soundfile as sf
        inf=sf.info(ref)
        if not 6<=inf.duration<=30:raise VoiceError('Reference WAV must be 6–30 seconds; about 10 seconds recommended.')
        settings=PROFILES[profile]; digest=hashlib.sha256(ref.read_bytes()).hexdigest(); key=hashlib.sha256(f'v6.1|{self.engine}|{language}|{profile}|{digest}|{text}'.encode()).hexdigest(); cache=self.root/'cache'/f'{key}.wav'
        with self.lock:
            if cache.is_file():return cache.read_bytes()
            self._load()
            if self.engine=='xtts':
                k=(profile,digest)
                if k not in self.cond:self.cond[k]=self.model.get_conditioning_latents(audio_path=[str(ref)])
                gpt,embedding=self.cond[k]
                out=self.model.inference(text,language,gpt,embedding,temperature=settings['temp'],speed=settings['speed'],enable_text_splitting=True)
                raw,sr=out['wav'],24000
            else:
                import unicodedata
                raw=self.model.generate(unicodedata.normalize('NFKD',text),language_id=language,audio_prompt_path=str(ref),exaggeration=settings['exaggeration'],cfg_weight=.45,temperature=.75).detach().cpu().numpy();sr=self.model.sr
            data=wav_bytes(process_audio(raw,sr,profile),sr);cache.parent.mkdir(parents=True,exist_ok=True);tmp=cache.with_suffix('.tmp');tmp.write_bytes(data);os.replace(tmp,cache)
            files=sorted(cache.parent.glob('*.wav'),key=lambda p:p.stat().st_mtime,reverse=True)
            for old in files[80:]:old.unlink(missing_ok=True)
            return data
