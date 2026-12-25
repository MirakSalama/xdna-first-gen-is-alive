"""Original fiction. Cached Kokoro synthesis only. No microphone."""
import wave,hashlib,json,os
from pathlib import Path
import numpy as np,onnxruntime as ort
from kokoro_onnx import Kokoro
root=Path(os.getenv('VOICE','../../cache/voice'))
v=root/'voices-v1.0.bin';m=root/'kokoro-v1.0.onnx'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
samples=[
('af_heart',1.05,'Please put the blue lantern beside the garden gate. When you see the ferry cross the river, ring the brass bell twice. Leave the keys on the kitchen table.'),
('bm_george',.96,'The museum opens at half past nine on Tuesday. Bring the red folder, three pencils and a blank map of the island. If the main door is locked, walk round to the small entrance by the clock tower and ask for the curator.'),
('am_michael',1.1,'I moved our rehearsal to the old cinema across from the station. The seats are dusty but the sound is wonderful. We can keep the lights low for the opening scene. Please tell the drummer to arrive before noon. The last train leaves at eight so there should be time for dinner. Remember to make a copy of the recording before you leave. On Saturday we will listen together and decide which songs to keep for the first show.'),
('bf_emma',.95,'On the first morning of the survey, a strange noise woke the entire camp. We followed the sound through the trees until we reached the edge of a frozen lake. There was a wooden boat trapped in the ice. An empty tin was rolling backwards and forwards across the deck. We took a photograph and returned to the tents for breakfast. That evening the wind changed direction and the air began to warm. By the time we walked back to the lake the following morning, the boat had drifted to the opposite shore. We marked the spot on our map and continued north along the narrow path.')]
opts=ort.SessionOptions();opts.intra_op_num_threads=4
session=ort.InferenceSession(str(m),sess_options=opts,providers=['CPUExecutionProvider'])
engine=Kokoro.from_session(session,str(v))
info=dict(model=sha(m),voices=sha(v),clips=[])
for i,(voice,pace,text) in enumerate(samples):
    a,sr=engine.create(text,voice=voice,speed=pace,lang='en-gb' if voice[0]=='b' else 'en-us')
    assert sr==24000
    # 2:3 polyphase resampling via a windowed lowpass filter.
    z=np.zeros(a.size*2,dtype='f');z[::2]=a
    h=np.sinc(np.arange(-48,49)/3)*np.hamming(97)
    pcm=np.rint(np.clip(np.convolve(z,2*h/h.sum(),'same')[::3],-1,1)*32767).astype('<i2')
    f=Path(f'sample{i}.wav')
    with wave.open(str(f),'wb') as q:
        q.setparams((1,2,16000,0,'NONE','none'));q.writeframes(pcm.tobytes())
    info['clips'].append(dict(voice=voice,speed=pace,ref=text,duration=len(pcm)/16000,sha=sha(f)))
    print(i,voice,len(pcm)/16000,flush=True)
Path('voices.json').write_text(json.dumps(info,indent=1))
