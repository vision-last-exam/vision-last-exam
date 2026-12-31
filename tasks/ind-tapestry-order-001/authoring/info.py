from pathlib import Path
import json,subprocess,sys
def media(f):
 result=json.loads(subprocess.check_output(['ffprobe','-loglevel','error','-show_format','-show_streams','-show_entries','packet=size','-of','json',str(f)]))
 packets=[int(p['size']) for p in result['packets']]
 s,=result['streams']
 assert s['codec_type']=='video' and s['width']==1920 and s['height']==1080 and s['avg_frame_rate']=='1/1' and int(s['nb_frames'])==len(packets)
 return {'bytes':f.stat().st_size,'packets':packets,'format_tags':result['format'].get('tags',{}),'stream_tags':s.get('tags',{})}
if __name__=='__main__':
 print(json.dumps({f.name:media(f) for f in sorted(Path(sys.argv[1]).glob('*.mp4'))},indent=2))
