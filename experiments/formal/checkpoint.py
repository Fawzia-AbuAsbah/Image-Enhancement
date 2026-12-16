"""Atomic case transactions with checksums, locks, and strict replay validation."""
import csv
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import socket

from .design import canonical, fingerprint

def now(): return datetime.now(timezone.utc).isoformat()

def json_safe(value):
    if isinstance(value,float) and not math.isfinite(value):
        if math.isnan(value): raise ValueError('NaN cannot be persisted')
        return 'inf' if value>0 else '-inf'
    if isinstance(value,dict): return {k:json_safe(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)): return [json_safe(v) for v in value]
    return value

def atomic_json(path, value):
    path=Path(path)
    if path.is_symlink(): raise ValueError('Redirected output')
    temp=path.with_suffix(path.suffix+'.part')
    if temp.is_symlink(): raise ValueError('Redirected temporary output')
    with temp.open('w',encoding='utf-8',newline='\n') as f:
        f.write(canonical(json_safe(value))+'\n')
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp,path)

def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def write_csv(path, rows):
    if not rows: return
    fields=list(dict.fromkeys(k for r in rows for k in r))
    temp=Path(path).with_suffix('.csv.part')
    with temp.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n')
        w.writeheader()
        w.writerows([{k:canonical(v) if isinstance(v,(list,dict)) else v for k,v in json_safe(r).items()} for r in rows])
        f.flush(); os.fsync(f.fileno())
    os.replace(temp,path)

class Store:
    def __init__(self, path, identity, cases, resume=False):
        self.path=Path(path)
        if self.path.absolute()!=self.path.resolve(): raise ValueError('Redirected run directory')
        self.identity=json_safe(identity)
        self.identity_hash=fingerprint(self.identity)
        self.cases={c.case_id:c for c in cases}
        if len(self.cases)!=len(cases): raise ValueError('Duplicate planned cases')
        self.resume=resume
        self.rows={}
        self.locked=False

    def __enter__(self):
        self.path.mkdir(parents=True,exist_ok=True)
        lock=self.path/'writer.lock'
        try:
            with lock.open('x',encoding='utf-8') as f:
                json.dump(dict(pid=os.getpid(),host=socket.gethostname(),created=now()),f)
        except FileExistsError:
            raise ValueError('Run locked; verify owner is absent before explicit recover-lock') from None
        self.locked=True
        try:
            state=self.path/'run_manifest.json'
            if state.is_symlink() or (self.path/'checkpoints').is_symlink(): raise ValueError('Redirected run state')
            if state.exists():
                if not self.resume: raise ValueError('Existing run requires --resume')
                old=read_json(state)
                if old['identity']!=self.identity or old['identity_hash']!=self.identity_hash:
                    raise ValueError('Configuration, inputs, code, plan or environment mismatch')
                if old['status']=='complete': raise ValueError('Completed runs are immutable')
                self.manifest=old
            else:
                if self.resume: raise ValueError('No manifest to resume')
                if any(p.name!='writer.lock' for p in self.path.iterdir()): raise ValueError('Run directory is not empty')
                self.manifest=dict(identity=self.identity,identity_hash=self.identity_hash,status='running',
                                   started=now(),segments=[],failures=[])
            (self.path/'checkpoints').mkdir(exist_ok=True)
            for path in (self.path/'checkpoints').glob('*.json'):
                if path.is_symlink(): raise ValueError('Redirected checkpoint')
                bundle=read_json(path)
                payload=bundle['payload']
                if fingerprint(payload)!=bundle['sha256']: raise ValueError('Corrupt checkpoint checksum')
                cid=payload['row']['case_id']
                if cid not in self.cases or cid in self.rows or payload['identity_hash']!=self.identity_hash:
                    raise ValueError('Unexpected or duplicate checkpoint')
                if path.name!=self.filename(cid): raise ValueError('Misnamed checkpoint')
                self.validate(payload,self.cases[cid])
                self.rows[cid]=payload
            for temp in (self.path/'checkpoints').glob('*.part'):
                # Never treat an uncommitted transaction as a completed case.
                quarantine=self.path/'quarantine'; quarantine.mkdir(exist_ok=True)
                os.replace(temp,quarantine/(temp.name+'.'+fingerprint(now())[:8]))
            self.manifest['segments'].append(dict(start=now(),offset=len(self.rows)))
            self.manifest['status']='running'
            self.save()
            return self
        except BaseException:
            self.__exit__(None,None,None)
            raise

    @staticmethod
    def filename(cid): return fingerprint(cid)+'.json'

    def validate(self,payload,case):
        row=payload['row']; samples=payload['samples']
        if row.get('case')!=case.record() or row.get('case_status')!='success': raise ValueError('Checkpoint case mismatch')
        expected=0 if case.method=='baseline' else 5
        if len(samples)!=expected: raise ValueError('Incomplete timing samples')
        if [s['repetition_index'] for s in samples]!=list(range(1,expected+1)): raise ValueError('Invalid sample order')
        if any(s['case_id']!=case.case_id or s['measurement_origin']!='new' or not math.isfinite(s['runtime_ms']) or s['runtime_ms']<=0 for s in samples):
            raise ValueError('Invalid runtime sample')
        h=row.get('output_pixel_sha256','')
        if len(h)!=64 or any(c not in '0123456789abcdef' for c in h): raise ValueError('Invalid pixel hash')
        if row.get('reference_status')!='available' or any(k not in row for k in ['mse','psnr_db','ssim','edge_f1_t0','edge_f1_t1']):
            raise ValueError('Incomplete numerical checkpoint')
        if not isinstance(row['mse'],(int,float)) or not math.isfinite(row['mse']) or not 0<=row['mse']<=65025:
            raise ValueError('Invalid MSE')
        if not isinstance(row['ssim'],(int,float)) or not math.isfinite(row['ssim']) or not -1<=row['ssim']<=1:
            raise ValueError('Invalid SSIM')
        psnr=float(row['psnr_db'])
        if math.isnan(psnr) or psnr<0: raise ValueError('Invalid PSNR')
        for tolerance in (0,1):
            for key in ('edge_f1','edge_precision','edge_recall'):
                value=row[f'{key}_t{tolerance}']
                if value is not None and (not isinstance(value,(int,float)) or not math.isfinite(value) or not 0<=value<=1):
                    raise ValueError('Invalid edge score')
        if row.get('width')!=case.width or row.get('height')!=case.height or row.get('parameters_json')!=case.parameters_json:
            raise ValueError('Checkpoint shape/parameter mismatch')
        if samples:
            import statistics as st
            values=[s['runtime_ms'] for s in samples]
            for key,fn in [('median',st.median),('mean',st.fmean),('min',min),('max',max),('std',st.pstdev)]:
                if not math.isclose(row['runtime_'+key+'_ms'],fn(values),rel_tol=1e-12): raise ValueError('Timing summary mismatch')

    def commit(self,row,samples):
        cid=row['case_id']
        if cid in self.rows: raise ValueError('Duplicate case commit')
        if cid not in self.cases: raise ValueError('Unplanned case')
        payload=json_safe(dict(identity_hash=self.identity_hash,row=row,samples=samples))
        self.validate(payload,self.cases[cid])
        atomic_json(self.path/'checkpoints'/self.filename(cid),dict(payload=payload,sha256=fingerprint(payload)))
        self.rows[cid]=payload

    def save(self): atomic_json(self.path/'run_manifest.json',self.manifest)

    def projections(self):
        payloads=[self.rows[k] for k in self.cases if k in self.rows]
        write_csv(self.path/'raw_results.csv',[{k:v for k,v in p['row'].items() if k!='case'} for p in payloads])
        write_csv(self.path/'runtime_samples.csv',[s for p in payloads for s in p['samples']])

    def __exit__(self,*exc):
        if self.locked:
            (self.path/'writer.lock').unlink()
            self.locked=False

def recover_lock(path):
    """Explicit same-host dead-owner recovery; never infer liveness from age."""
    path=Path(path)
    owner=read_json(path/'writer.lock')
    if owner['host']!=socket.gethostname(): raise ValueError('Cannot verify remote lock owner')
    if os.name=='nt':
        import ctypes
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.OpenProcess.restype=ctypes.c_void_p
        handle=kernel.OpenProcess(0x1000,False,int(owner['pid']))
        if handle:
            kernel.CloseHandle(ctypes.c_void_p(handle)); raise ValueError('Lock owner is alive')
        if ctypes.get_last_error()!=87: raise ValueError('Cannot prove lock owner is absent')
    else:
        try: os.kill(int(owner['pid']),0)
        except ProcessLookupError: pass
        else: raise ValueError('Lock owner is alive')
    atomic_json(path/('recovered-lock-'+fingerprint(now())[:12]+'.json'),owner)
    (path/'writer.lock').unlink()
