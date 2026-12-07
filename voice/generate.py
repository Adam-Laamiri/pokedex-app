from pathlib import Path
import argparse,sys
from engine import LocalVoice,VoiceError,ROOT,PROFILES
p=argparse.ArgumentParser(description='Generate a real local voice preview from an authorized WAV and local model.')
p.add_argument('--profile',choices=PROFILES,default='rotom');p.add_argument('--language',choices=['en','sv'],default='en');p.add_argument('--engine',choices=['xtts','chatterbox'],default='xtts');p.add_argument('--device',choices=['auto','cpu','cuda'],default='auto');p.add_argument('--text');p.add_argument('--out',type=Path);a=p.parse_args()
text=a.text or ('Pikachu! The Mouse Pokémon. Wow, fifty hit points! Its attack, Gnaw, deals ten damage. Another amazing card discovered!' if a.language=='en' else 'Pikachu! En elektrisk Pokémon. Wow, femtio hälsopoäng! Gnaw gör tio skadepoäng. Ännu ett fantastiskt kort upptäckt!')
try:
    data=LocalVoice(a.engine,a.device).generate(text,a.language,a.profile);out=a.out or ROOT/'output'/f'{a.profile}_test_{a.language}.wav';out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(data);print(f'Generated {out}')
except (VoiceError,ImportError) as e:sys.exit(str(e))
