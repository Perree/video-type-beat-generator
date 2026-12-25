"""Run with python -m pytest scripts/smoke_melodic_saint.py."""
import hashlib
import json
from datetime import date, datetime, timezone
from pathlib import Path
from types import SimpleNamespace as NS
import wave
import pytest
from PIL import Image
from core.ai_contact import CONTACT
from core import melodic_saint as ms, melodic_saint_run as run, melodic_saint_render as render, kit_cloud, melodic_saint_payhip as payhip

NAMES=['Fading Memories_132bpm_F#Major_prod_melodicsaint.mp3','After the Last Call_143bpm_F#Minor_prod_melodicsaint.mp3','Never Coming Back_130bpm_GMajor_prod_melodicsaint.mp3','Silent Goodbye_136bpm_EbMinor_prod_melodicsaint.mp3','Empty Promises_137bpm_AMajor_prod_melodicsaint.mp3','Wish You Stayed_146bpm_EbMinor_prod_melodicsaint.mp3']
PROFILE=json.loads((Path(__file__).resolve().parents[1]/'config/melodic_saint.json').read_text(encoding='utf-8'))

def digest(name):return hashlib.sha256(name.encode()).hexdigest()
def verified_link(name,url):
    return {'content_hash':digest(name),'commercial_rights_confirmed':True,'status':'ready',
            'visibility':'publicly_accessible','sale_link_verified':True,'verification_method':'manual_seller','product_url':url}

def payhip_catalog(entries):
    return {'version':2,'store':payhip.STORE,'products':{digest(n):verified_link(n,u) for n,u in entries.items()}}

class DB:
    def __init__(self):
        self.items={ms.BEATS_DIR:NAMES[:],ms.BACKGROUNDS_DIR:[f'melodic_saint_{i:02}.jpg' for i in range(1,31)]}
        self.state=None;self.rev=None
        self.links=payhip_catalog({n:f'https://payhip.com/b/test{i}' for i,n in enumerate(NAMES)})
    def files_list_folder(self,folder,**kw):
        return NS(entries=[NS(name=n,path_lower=(folder+'/'+n).lower(),size=300,rev='r',id=n,content_hash=digest(n)) for n in self.items[folder]],has_more=False)

@pytest.fixture
def fake(monkeypatch):
    db=DB()
    def read(path,dbx):return (dbx.links,'links-rev') if path==ms.PAYHIP_LINKS_PATH else (dbx.state,dbx.rev)
    def write(path,data,rev,dbx):
        if rev is not kit_cloud.NEW and rev!=dbx.rev:raise kit_cloud.KitCloudConflict('conflict')
        if rev is kit_cloud.NEW and dbx.rev is not None:raise kit_cloud.KitCloudConflict('conflict')
        dbx.state=json.loads(json.dumps(data));dbx.rev=str(int(dbx.rev or 0)+1);return dbx.rev
    monkeypatch.setattr(kit_cloud,'read_json_rev',read);monkeypatch.setattr(kit_cloud,'write_json',write)
    return db

class Assets:
    def __init__(self,db):pass
    def download(self,path,target,limit,rev):target.write_bytes(b'fake media')

def renderer(beat,image,phrase,sound,output):output.write_bytes(b'fake video')
def opts():return dict(renderer=renderer,assets_factory=Assets,verifier=lambda *a:None,clock=lambda:datetime(2026,12,4,12,tzinfo=timezone.utc))

def test_actual_names():
    data=[ms.parse_filename(n) for n in NAMES]
    assert [x['bpm'] for x in data]==[132,143,130,136,137,146]
    assert [x['key'] for x in data]==['F# Major','F# Minor','G Major','Eb Minor','A Major','Eb Minor']

@pytest.mark.parametrize('name',['a.mp3','a_999bpm_AMajor_prod_melodicsaint.mp3','x_120bpm_QMajor_prod_melodicsaint.mp3','x_120bpm_AMajor_prod_melodicsaint.wav'])
def test_invalid_names(name):
    with pytest.raises(ValueError):ms.parse_filename(name)

def test_cycles_and_new_content(fake):
    h=[];beats=ms.list_catalog(fake,ms.BEATS_DIR,beats=True);bg=ms.list_catalog(fake,ms.BACKGROUNDS_DIR)
    for i in range(60):h.append(ms.record(ms.plan(beats,bg,h,str(i))))
    for start in range(0,60,6):assert len({r['beat_id'] for r in h[start:start+6]})==6
    for start in (0,30):
        assert len({r['background_id'] for r in h[start:start+30]})==30
        assert len({r['phrase_id'] for r in h[start:start+30]})==30
    assert all(a['sound_id']!=b['sound_id'] for a,b in zip(h,h[1:]))
    assert len({tuple(r[k] for k in ('beat_id','background_id','phrase_id','sound_id')) for r in h})==60
    fake.items[ms.BEATS_DIR].append('New Song_140bpm_DMinor_prod_melodicsaint.mp3')
    assert ms.plan(ms.list_catalog(fake,ms.BEATS_DIR,beats=True),bg,h,'61')['beat']['name']=='New Song'

def test_dry_run(fake,tmp_path):
    dest=tmp_path/'test.mp4';result=run.run(fake,PROFILE,date(2026,12,5),output=dest,**opts())
    assert result['status']=='dry-run' and result['beats_available']==6 and result['backgrounds_available']==30
    assert dest.read_bytes()==b'fake video' and fake.state is None and len(result['title'])<=100

def test_pilot(fake):
    calls=[]
    def upload(*a,**kw):calls.append(kw);return {'youtube_id':'pilot','url':'https://youtu.be/pilot'}
    assert run.run(fake,PROFILE,date(2026,12,5),mode='private-pilot',uploader=upload,**opts())['status']=='pilot'
    assert calls[0]['privacy']=='private' and calls[0]['publish_at'] is None and fake.state is None

def test_live_gate(fake):
    with pytest.raises(RuntimeError,match='public release disabled'):run.run(fake,dict(PROFILE,public_enabled=False),mode='live',**opts())
    assert fake.state is None

def test_titles_and_descriptions():
    for filename in NAMES:
        meta=ms.metadata(ms.parse_filename(filename),PROFILE,'https://payhip.com/b/test')
        assert meta['title'].startswith('[FREE] Juice WRLD x Guitar Type Beat - ')
        assert len(meta['title'])<=100 and ms.script_name(ms.parse_filename(filename)['name']) in meta['title']
        assert meta['description'].startswith('💰 Purchase This Beat: https://payhip.com/b/test\n'
                                              '⬇️ Free Demo Download: https://payhip.com/b/test\n')
        assert '0:09 Beat' in meta['description'] and CONTACT in meta['description']
        assert '@' not in meta['description'].replace(CONTACT, '')
        assert 'free for profit' not in meta['description'].lower()

def test_payhip_map_and_unmapped_live(fake):
    assert payhip.sale_link({'id':digest(NAMES[0])},fake.links['products'])=='https://payhip.com/b/test0'
    enabled=dict(PROFILE,public_enabled=True,commercial_rights_confirmed=True,metadata_approved=True)
    fake.links=None
    with pytest.raises(RuntimeError,match='no beats with a verified Payhip'):run.run(fake,enabled,date(2026,12,5),mode='live',**opts())
    result=run.run(fake,PROFILE,date(2026,12,5),**opts());assert result['purchase_url'] is None and 'pending' in result['description']
    fake.links=payhip_catalog({NAMES[0]:'https://payhip.com/b/one'})
    fake.links['products'][digest(NAMES[0])]['status']='draft'
    with pytest.raises(RuntimeError,match='no beats with a verified Payhip'):run.run(fake,enabled,date(2026,12,5),mode='live',**opts())
    fake.links['products'][digest(NAMES[0])]['status']='ready'
    def upload(*a,**kw):return {'youtube_id':'one','url':'https://youtu.be/one'}
    result=run.run(fake,enabled,date(2026,12,5),mode='live',uploader=upload,**opts())
    assert result['beat_name']=='Fading Memories' and result['purchase_url']=='https://payhip.com/b/one'

def test_live_reservation(fake):
    enabled=dict(PROFILE,public_enabled=True,commercial_rights_confirmed=True,metadata_approved=True)
    def upload(*a,**kw):
        assert fake.state['pending'] and kw['publish_at']=='2026-12-05T13:00:00Z'
        return {'youtube_id':'ok','url':'https://youtu.be/ok'}
    day=date(2026,12,5)
    assert run.run(fake,enabled,day,mode='live',uploader=upload,**opts())['status']=='uploaded'
    assert fake.state['pending'] is None and len(fake.state['published'])==1
    assert run.run(fake,enabled,day,mode='live',uploader=upload,**opts())['status']=='already'

def test_uncertain_upload(fake):
    enabled=dict(PROFILE,public_enabled=True,commercial_rights_confirmed=True,metadata_approved=True)
    def fail(*a,**kw):raise OSError('lost response')
    with pytest.raises(OSError):run.run(fake,enabled,date(2026,12,5),mode='live',uploader=fail,**opts())
    assert fake.state['pending']
    with pytest.raises(RuntimeError,match='uncertain'):run.run(fake,enabled,date(2026,12,8),mode='live',uploader=fail,**opts())

def test_frames_and_sounds(tmp_path):
    source=tmp_path/'source.png';Image.new('RGB',(500,300),(200,30,50)).save(source)
    a,b=tmp_path/'intro.png',tmp_path/'still.png';render.make_frames(source,ms.PHRASES[0],a,b)
    with Image.open(b) as im:
        assert im.size==(1920,1080)
        for x in (0,419,1500,1919):assert im.getpixel((x,540))==(0,0,0)
        for x in (420,1499):assert im.getpixel((x,540))==(200,30,50)
    with Image.open(a) as im:assert im.getpixel((0,0))==(0,0,0) and im.getbbox() is not None
    hashes=set()
    for i in range(10):
        p=tmp_path/f'{i}.wav';render.phone_effect(i,p)
        with wave.open(str(p),'rb') as f:assert f.getnframes()==9*48000 and f.getframerate()==48000
        hashes.add(hashlib.sha256(p.read_bytes()).hexdigest())
    assert len(hashes)==10


def test_background_fade_only():
    cmd=render.command('ffmpeg','intro.png','still.png','intro.wav','beat.mp3',190.416,'video.mp4')
    graph=cmd[cmd.index('-filter_complex')+1]
    assert '[1:v]trim=duration=190.416000,setpts=PTS-STARTPTS,setsar=1,fade=t=in:st=0:d=3[v1]' in graph
    assert '[0:v]trim=duration=9,setpts=PTS-STARTPTS,setsar=1[v0]' in graph
    assert graph.count('fade=')==1 and 'afade=' not in graph


def test_payhip_metadata_mismatch_not_publishable(fake):
    beat=ms.list_catalog(fake,ms.BEATS_DIR,beats=True)[0]
    fake.links['products'][beat['id']]['public_metadata_matches_local']=False
    eligible=payhip.with_links([beat],fake,required=True)
    assert eligible==[]


def test_three_day_calendar_and_ten_am(fake):
    from datetime import timedelta
    days=[date(2026,12,5)+timedelta(days=i) for i in range(35)]
    assert [d for d in days if run.scheduled_day(PROFILE,d)]==days  # production: daily
    spaced=dict(PROFILE,publish_every_days=3)
    assert [d for d in days if run.scheduled_day(spaced,d)]==days[::3]
    assert run.next_scheduled_day(spaced,datetime(2026,12,5,12,45,tzinfo=timezone.utc))==date(2026,12,8)
    enabled=dict(spaced,public_enabled=True,commercial_rights_confirmed=True,metadata_approved=True)
    with pytest.raises(ValueError,match='outside'):run.run(fake,enabled,date(2026,12,6),mode='live',**opts())


def test_tags_rotate_daily_and_keep_the_fixed_ones():
    from datetime import timedelta
    from core import melodic_saint_tags as tags
    days=[(date(2026,12,5)+timedelta(days=i)).isoformat() for i in range(len(tags.POOL))]
    picks=[tags.pick(d,'2026-12-05') for d in days]
    assert len({tuple(t) for t,_ in picks})==len(days)
    assert all(set(tags.FIXED)<=set(t) and len(set(t))==len(t) and len(', '.join(t))<=480 for t,_ in picks)
    assert all(h[0]==tags.FIXED_HASHTAG and len(set(h))==3 for _,h in picks)
    assert set(tags.POOL)<={x for t,_ in picks for x in t}
    beat={'name':'Silent Goodbye','bpm':136,'key':'Eb Minor'}
    a,b=(ms.metadata(beat,PROFILE,'https://payhip.com/b/abc',d) for d in days[:2])
    assert a['title']!=b['title'] and a['tags']!=b['tags'] and a['description']!=b['description']
    assert ', '.join(a['tags']) in a['description'] and '{' not in a['description']


def test_only_one_title_word_rotates():
    from datetime import timedelta
    from core.melodic_saint_tags import MOODS
    beat={'name':'After the Last Call','bpm':143,'key':'F# Minor'}
    base=ms.metadata(beat,PROFILE)['title']
    assert base.endswith('| Love Melodic Trap Beat | Chill Rap Beat') and len(base)<=100
    for i in range(12):
        day=(date(2026,12,5)+timedelta(days=i)).isoformat()
        title=ms.metadata(beat,PROFILE,None,day)['title']
        assert title==base.replace('| Love ','| '+MOODS[i%len(MOODS)]+' ') and len(title)<=100


def test_beats_in_nested_folders_and_joined_names():
    assert ms.parse_filename('LostInYou_140bpm_BMajor_prod_melodicsaint.mp3')['name']=='Lost In You'
    assert ms.parse_filename('Still Here_136bpm_BMajor_prod_melodicsaint.mp3')['name']=='Still Here'
    from types import SimpleNamespace as N
    def item(path,h): return N(name=path.rsplit('/',1)[1],path_lower=path.lower(),size=10,content_hash=h,rev='r')
    name='A_100bpm_CMajor_prod_melodicsaint.mp3'
    rows=[item('/b/Song/'+name,'1'),item('/b/B_100bpm_CMajor_prod_melodicsaint.mp3','2'),
          item('/b/Song/Stems/C_100bpm_CMajor_prod_melodicsaint.mp3','3'),
          item('/b/Channel/Sold/Song/D_100bpm_CMajor_prod_melodicsaint.mp3','4')]
    dbx=N(files_list_folder=lambda *a,**k:N(entries=rows,has_more=False))
    assert [r['id'] for r in ms.list_catalog(dbx,'/b',beats=True)]==['2','4','1']


def test_failed_thumbnail_is_retried_without_uploading_again(fake,monkeypatch):
    from core import melodic_saint_thumb as thumbs
    enabled=dict(PROFILE,public_enabled=True,commercial_rights_confirmed=True,metadata_approved=True)
    uploads=[]
    def uploader(*a,**k):
        uploads.append(1)
        return {'youtube_id':'id1','url':'https://youtu.be/id1','thumbnail_error':'rejected'}
    first=run.run(fake,enabled,date(2026,12,5),mode='live',uploader=uploader,**opts())
    assert first['thumbnail_ok'] is False and fake.state['published'][0]['thumbnail_ok'] is False
    monkeypatch.setattr(thumbs,'repair',lambda *a,**k:True)
    again=run.run(fake,enabled,date(2026,12,5),mode='live',uploader=uploader,**opts())
    assert again['status']=='already' and fake.state['published'][0]['thumbnail_ok'] is True and len(uploads)==1


def test_live_repeat_stores_bank_name(fake):
    from core import melodic_saint_names as names
    enabled=dict(PROFILE,public_enabled=True,commercial_rights_confirmed=True,metadata_approved=True)
    def upload(*a,**kw):return {'youtube_id':'x','url':'https://youtu.be/x'}
    for i in range(len(NAMES)+1):
        result=run.run(fake,enabled,date(2026,12,5+i),mode='live',uploader=upload,**opts())
    *first,repeat=fake.state['published']
    assert all('title_name' not in r for r in first)
    assert repeat['title_name'] in names.BANK and ms.script_name(repeat['title_name']) in result['title']
    assert f"Original beat name: {repeat['beat_name']}" in result['description']
    assert result['names_left']<len(names.BANK)


def test_beat_rests_half_the_catalog_between_repeats():
    beats=[{'id':f'b{i}','name':f'Beat {i}','bpm':100,'key':'C Major'} for i in range(24)]
    other=[{'id':'bg'}];history=[]
    for i in range(240):
        history.append(ms.record(ms.plan(beats,other,history,str(i))))
    used=[r['beat_id'] for r in history]
    for start in range(0,240,24):assert len(set(used[start:start+24]))==24
    last={}
    for i,beat in enumerate(used):
        assert beat not in last or i-last[beat]>12
        last[beat]=i
