"""Process-local benchmark configuration and observational resource monitoring."""
import contextlib
import ctypes
import importlib.metadata
import io
import os
import platform
import threading
import time

THREAD_VARIABLES=('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS',
                  'NUMEXPR_NUM_THREADS','VECLIB_MAXIMUM_THREADS','BLIS_NUM_THREADS')

def configure_threads():
    # CLI calls this before importing NumPy/OpenCV. Never invoked by app imports.
    for k in THREAD_VARIABLES: os.environ[k]='1'
    import cv2
    cv2.setNumThreads(1)

def memory(pid=None):
    if os.name=='nt':
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_=[('cb',wintypes.DWORD),('faults',wintypes.DWORD)]+[(n,ctypes.c_size_t) for n in
                ['peak_working_set','working_set','peak_paged_pool','paged_pool','peak_nonpaged_pool','nonpaged_pool','pagefile','peak_pagefile']]
        c=Counters(); c.cb=ctypes.sizeof(c)
        kernel=ctypes.WinDLL('kernel32'); kernel.GetCurrentProcess.restype=ctypes.c_void_p
        handle=kernel.GetCurrentProcess()
        if pid is not None:
            kernel.OpenProcess.restype=ctypes.c_void_p
            handle=kernel.OpenProcess(0x1000|0x0010,False,int(pid))
            if not handle: raise OSError('Cannot query monitored process')
        ok=ctypes.WinDLL('psapi').GetProcessMemoryInfo(ctypes.c_void_p(handle),ctypes.byref(c),c.cb)
        if pid is not None: kernel.CloseHandle(ctypes.c_void_p(handle))
        if not ok: raise OSError('Cannot read process memory counters')
        class Status(ctypes.Structure):
            _fields_=[('length',wintypes.DWORD),('load',wintypes.DWORD)]+[(n,ctypes.c_ulonglong) for n in
                ['total','available','total_pagefile','available_pagefile','total_virtual','available_virtual','extended']]
        status=Status(); status.length=ctypes.sizeof(status)
        if not kernel.GlobalMemoryStatusEx(ctypes.byref(status)): raise OSError('Cannot read system memory')
        return {'working_set_bytes':c.working_set,'peak_working_set_bytes':c.peak_working_set,
                'available_system_bytes':status.available,'total_system_bytes':status.total}
    import resource
    peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if platform.system()=='Darwin' else 1024)
    return {'working_set_bytes':None,'peak_working_set_bytes':peak}

def environment():
    import cv2
    import numpy as np
    versions={d.metadata['Name']:d.version for d in importlib.metadata.distributions() if d.metadata['Name']}
    buffer=io.StringIO()
    with contextlib.redirect_stdout(buffer): np.show_config()
    try:
        from threadpoolctl import threadpool_info
        pools=threadpool_info()
    except ImportError:
        pools='threadpoolctl unavailable; native BLAS thread count not independently queried'
    return dict(python=platform.python_version(),executable=os.path.abspath(os.sys.executable),
                system=platform.platform(),machine=platform.machine(),processor=platform.processor(),
                logical_cpus=os.cpu_count(),packages=dict(sorted(versions.items())),
                opencv=cv2.__version__,opencv_threads=cv2.getNumThreads(),
                thread_environment={k:os.environ.get(k) for k in THREAD_VARIABLES},
                numerical_threadpools=pools,numpy_build=buffer.getvalue(),opencv_build=cv2.getBuildInformation(),
                fft='numpy.fft; no FFT worker parallelism requested',timer='perf_counter_ns / 1e6 ms')

class MemoryMonitor:
    """Windows external sampler; POSIX resource counters are sampled outside calls."""
    def __init__(self): self.stop_event=threading.Event(); self.samples=[]
    def __enter__(self):
        if os.name=='nt':
            import subprocess,tempfile
            from pathlib import Path
            fd,name=tempfile.mkstemp(prefix='docurestore-memory-',suffix='.json')
            os.close(fd)
            self.sample_path=Path(name)
            self.process=subprocess.Popen([os.sys.executable,'-m','experiments.formal.runtime',str(os.getpid()),name],
                stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NO_WINDOW)
            return self
        def sample():
            while not self.stop_event.is_set():
                self.samples.append(dict(monotonic=time.perf_counter(),**memory()))
                self.stop_event.wait(.25)
        self.thread=threading.Thread(target=sample,daemon=True); self.thread.start(); return self
    def __exit__(self,*exc):
        if os.name=='nt':
            import json
            self.process.communicate(input=b'stop',timeout=15)
            if self.process.returncode: raise RuntimeError('External memory monitor failed')
            self.samples=json.loads(self.sample_path.read_text())
            self.sample_path.unlink()
            self.samples.append(dict(monotonic=time.perf_counter(),**memory()))
            return
        self.stop_event.set(); self.thread.join()
        self.samples.append(dict(monotonic=time.perf_counter(),**memory()))

if __name__=='__main__':
    import json,sys
    samples=[]; stop=threading.Event()
    def observe_stop():
        sys.stdin.buffer.read(); stop.set()
    threading.Thread(target=observe_stop,daemon=True).start()
    while not stop.is_set():
        samples.append(dict(monotonic=time.perf_counter(),**memory(int(sys.argv[1]))))
        stop.wait(.25)
    with open(sys.argv[2],'w',encoding='utf-8') as f: json.dump(samples,f)

