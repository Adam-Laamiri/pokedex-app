"""Loopback-only local TTS server; no public access or automatic billing."""
import argparse,json,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from engine import LocalVoice,VoiceError
p=argparse.ArgumentParser();p.add_argument('--engine',choices=['xtts','chatterbox'],default='xtts');p.add_argument('--port',type=int,default=8787);p.add_argument('--device',choices=['auto','cpu','cuda'],default='auto');a=p.parse_args();voice=LocalVoice(a.engine,a.device);busy=threading.Lock()
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def reply(self,status,data,mime='application/json'):
        if not isinstance(data,bytes):data=json.dumps(data).encode()
        self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.end_headers()
        try:self.wfile.write(data)
        except (BrokenPipeError,ConnectionResetError):pass
    def do_GET(self):
        if self.path=='/health':self.reply(200,{'engine':a.engine,'languages':['en'] if a.engine=='xtts' else ['en','sv'],'model_loaded':voice.model is not None})
        else:self.reply(404,{'error':'Not found'})
    def do_POST(self):
        if self.path!='/tts':return self.reply(404,{'error':'Not found'})
        if self.headers.get('Origin'):return self.reply(403,{'error':'Use CardDex local same-origin proxy.'})
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 1<=n<=6000:return self.reply(413,{'error':'Invalid request size.'})
            payload=json.loads(self.rfile.read(n));assert isinstance(payload,dict)
        except (ValueError,AssertionError):return self.reply(400,{'error':'Invalid JSON.'})
        if not busy.acquire(False):return self.reply(429,{'error':'Voice engine busy. Try again.'})
        try:self.reply(200,voice.generate(payload.get('text'),payload.get('language','en'),payload.get('profile','rotom')),'audio/wav')
        except VoiceError as e:self.reply(422,{'error':str(e)})
        except ImportError:self.reply(503,{'error':'Install the voice dependencies from voice/README.md.'})
        except Exception as e:print(type(e).__name__,flush=True);self.reply(503,{'error':'Model inference failed. Check the local voice terminal.'})
        finally:busy.release()
if __name__=='__main__':
    print(f'CardDex {a.engine} voice server: http://127.0.0.1:{a.port}/tts',flush=True);ThreadingHTTPServer(('127.0.0.1',a.port),Handler).serve_forever()
