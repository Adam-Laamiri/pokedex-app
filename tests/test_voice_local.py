"""No neural weights required. DSP and local validation only, not a voice quality test."""
import sys,unittest,tempfile,io
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'voice'))
from engine import LocalVoice,VoiceError,validate,reference_path,process_audio,wav_bytes,PROFILES
import numpy as np,soundfile as sf
class VoiceTests(unittest.TestCase):
 def test_profiles(self):self.assertEqual(list(PROFILES),['classic','rotom','kalos']);self.assertEqual(reference_path('rotom','en').name,'rotom_ref.wav')
 def test_no_missing_ref_fallback(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaisesRegex(VoiceError,'Missing authorized reference'):LocalVoice(root=d).generate('Pikachu!')
 def test_no_fake_swedish_xtts(self):
  with self.assertRaisesRegex(VoiceError,'does not support Swedish'):LocalVoice().generate('Hej','sv')
 def test_input_validation(self):
  for profile in ('bad','../rotom'):
   with self.assertRaises(VoiceError):validate('Pikachu','en',profile)
 def test_dsp_wav(self):
  sr=24000;t=np.arange(sr)/sr;x=.95*np.sin(2*np.pi*440*t);y=process_audio(x,sr,'rotom');self.assertLessEqual(np.max(np.abs(y)),.721);self.assertEqual(float(y[0]),0.0);data=wav_bytes(y,sr);a,rate=sf.read(io.BytesIO(data));self.assertEqual(rate,sr);self.assertEqual(len(a),sr);self.assertTrue(np.isfinite(a).all())
if __name__=='__main__':unittest.main()
