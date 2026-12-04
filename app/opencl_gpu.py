"""GPU-only OpenCL detection and a fixed non-AI pixel-filter diagnostic."""
import ctypes as C
from functools import lru_cache
import json
import subprocess
import sys
import time

P, U, I, Q, S = C.c_void_p, C.c_uint32, C.c_int32, C.c_uint64, C.c_size_t
PP, PU, PI = C.POINTER(P), C.POINTER(U), C.POINTER(I)
KERNEL = """
__kernel void invert(__global uchar *out) {
    size_t i = get_global_id(0);
    out[i] = (uchar)(255U - ((i * 7U + (i >> 8)) & 255U));
}
"""
SIZE = 256 * 256


def library():
    if sys.platform == "win32":
        return C.WinDLL("OpenCL.dll", winmode=0x800)
    if sys.platform == "darwin":
        return C.CDLL("/System/Library/Frameworks/OpenCL.framework/OpenCL")
    return C.CDLL("libOpenCL.so.1")


def function(lib, name, result, *args):
    f = getattr(lib,name)
    f.restype, f.argtypes = result, args
    return f


def check(code):
    if code != 0:
        raise RuntimeError(f"OpenCL error {code}")


def devices(lib):
    plats = function(lib,"clGetPlatformIDs",I,U,PP,PU)
    ids = function(lib,"clGetDeviceIDs",I,P,Q,U,PP,PU)
    info = function(lib,"clGetDeviceInfo",I,P,U,S,P,C.POINTER(S))
    count = U()
    check(plats(0,None,C.byref(count)))
    platforms = (P * min(count.value,32))()
    check(plats(len(platforms),platforms,None))
    def value(device,key,obj):
        check(info(device,key,C.sizeof(obj),C.byref(obj),None))
        return obj.value
    rows=[]
    for platform in platforms:
        n=U()
        if ids(platform,4,0,None,C.byref(n)) != 0 or not n.value:
            continue
        items=(P*min(n.value,32))()
        if ids(platform,4,len(items),items,None) != 0:
            continue
        for dev in items:
            def label(key):
                buf=C.create_string_buffer(1024)
                check(info(dev,key,len(buf),buf,None))
                return "".join(x for x in buf.value.decode("utf8","replace") if x.isprintable())[:100]
            try:
                vendor_id=value(dev,0x1001,U())
                unified=value(dev,0x1035,U())
                available=value(dev,0x1027,U()) and value(dev,0x1028,U())
                memory=value(dev,0x101F,Q())
                rows.append((dev,dict(name=label(0x102B),vendor=label(0x102C),vendor_id=vendor_id,
                          vram_gib=0 if unified else round(memory/1024**3,2),ready=bool(available))))
            except RuntimeError:
                continue
    return rows


def choose(rows, ready=False):
    eligible=[row for row in rows if not ready or row[1]["ready"]]
    if not eligible:
        raise RuntimeError("No usable OpenCL GPU")
    return max(eligible,key=lambda row:(row[1]["vendor_id"]==0x1002,row[1]["vram_gib"]))


def pixel_test(lib, device, desc):
    started=time.perf_counter()
    devs=(P*1)(device)
    releases=[]
    err=I()
    def make(kind, call, *args):
        value=call(*args,C.byref(err))
        check(err.value)
        if not value:
            raise RuntimeError("OpenCL returned a null handle")
        releases.append((function(lib,"clRelease"+kind,I,P),value))
        return value
    try:
        ctx=make("Context",function(lib,"clCreateContext",P,P,U,PP,P,P,PI),None,1,devs,None,None)
        queue=make("CommandQueue",function(lib,"clCreateCommandQueue",P,P,P,Q,PI),ctx,device,0)
        source=(C.c_char_p*1)(KERNEL.encode("ascii"))
        program=make("Program",function(lib,"clCreateProgramWithSource",P,P,U,C.POINTER(C.c_char_p),C.POINTER(S),PI),ctx,1,source,None)
        check(function(lib,"clBuildProgram",I,P,U,PP,C.c_char_p,P,P)(program,1,devs,None,None,None))
        kernel=make("Kernel",function(lib,"clCreateKernel",P,P,C.c_char_p,PI),program,b"invert")
        buf=make("MemObject",function(lib,"clCreateBuffer",P,P,Q,S,P,PI),ctx,2,SIZE,None)
        check(function(lib,"clSetKernelArg",I,P,U,S,P)(kernel,0,C.sizeof(P),C.byref(P(buf))))
        global_size=(S*1)(SIZE)
        check(function(lib,"clEnqueueNDRangeKernel",I,P,P,U,P,C.POINTER(S),P,U,P,P)(
            queue,kernel,1,None,global_size,None,0,None,None))
        out=(C.c_ubyte*SIZE)()
        check(function(lib,"clEnqueueReadBuffer",I,P,P,U,S,S,P,U,P,P)(
            queue,buf,1,0,SIZE,out,0,None,None))
        expected=bytes(255-((i*7+(i>>8))&255) for i in range(SIZE))
        if bytes(out)!=expected:
            raise RuntimeError("GPU output did not match reference")
        return {"ok":True,"name":desc["name"],"vendor":desc["vendor"],
                "pixels":SIZE,"elapsed_ms":round((time.perf_counter()-started)*1000,1)}
    finally:
        for release,handle in reversed(releases):
            release(handle)


def run(mode):
    """Isolate driver faults/hangs; never accept caller-controlled Python or kernel source."""
    if mode not in {"probe","pixel-test"}:
        raise ValueError("unknown GPU operation")
    python=sys.executable
    flags=getattr(subprocess,"CREATE_NO_WINDOW",0)
    if sys.platform=="win32" and python.lower().endswith("pythonw.exe"):
        from pathlib import Path
        candidate=Path(python).with_name("python.exe")
        if candidate.is_file():
            python=str(candidate)
    if getattr(sys,"frozen",False):
        return {"ok":False,"error":"GPU worker requires the Python source build"}
    try:
        from pathlib import Path
        process=subprocess.run([python,"-I","-B",str(Path(__file__).resolve()),mode],
                               capture_output=True,timeout=12,creationflags=flags)
        if process.returncode or len(process.stdout)>4096:
            return {"ok":False,"error":"OpenCL driver process failed"}
        return json.loads(process.stdout)
    except (OSError,ValueError,subprocess.TimeoutExpired):
        return {"ok":False,"error":"OpenCL driver unavailable or timed out"}


@lru_cache(maxsize=1)
def detect():
    return run("probe")


if __name__=="__main__":
    try:
        mode=sys.argv[1]
        lib=library()
        rows=devices(lib)
        if mode=="probe":
            if not rows:
                raise RuntimeError("No OpenCL GPU detected")
            result={"ok":True,**choose(rows)[1],"compute_ready":any(x[1]["ready"] for x in rows)}
        elif mode=="pixel-test":
            result=pixel_test(lib,*choose(rows,True))
        else:
            raise ValueError("unknown GPU operation")
    except (OSError,RuntimeError,ValueError,AttributeError,IndexError) as exc:
        result={"ok":False,"error":str(exc)[:160]}
    print(json.dumps(result))
