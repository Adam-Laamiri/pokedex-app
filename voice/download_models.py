"""Download trusted official models into local folders, after you review and accept their licences."""
from pathlib import Path
import argparse
p=argparse.ArgumentParser();p.add_argument('--engine',choices=['xtts','chatterbox'],default='xtts');p.add_argument('--license-accepted',action='store_true');a=p.parse_args()
if not a.license_accepted:p.error('Review model licence first. XTTS weights/output are non-commercial unless separately licensed.')
from huggingface_hub import snapshot_download
root=Path(__file__).resolve().parent/'models'
if a.engine=='xtts':snapshot_download(repo_id='coqui/XTTS-v2',revision='v2.0.2',local_dir=root/'xtts-v2',allow_patterns=['config.json','model.pth','vocab.json','speakers_xtts.pth','LICENSE.txt'])
else:snapshot_download(repo_id='ResembleAI/chatterbox',local_dir=root/'chatterbox',allow_patterns=['ve.pt','t3_23lang.safetensors','s3gen.pt','mtl_tokenizer.json','conds.pt','Cangjie5_TC.json','LICENSE'])
print('Model download finished; add your authorized reference WAVs before testing.')
