"""guard.py LIMIT_GB LOG -- command ...: runs the command with its output in LOG, stops it if its memory passes
LIMIT_GB, and writes the peak at the end of LOG (and on screen). Standard library only; works on Windows and macOS.
It replaces the Mac's guard.sh. Run the program itself (blender.exe), not a shell around it: only the process it
starts is measured.

  python guard.py 24 render.log -- "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b ...

Exit code: the command's own, or 137 when the guard stopped it.
"""
import os
import subprocess
import sys
import time


def meter(pid):
    """A function that returns the process's resident memory in bytes (0 once it is gone)."""
    if os.name != "nt":
        def rss():
            out = subprocess.run(["ps", "-o", "rss=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
            return int(out) * 1024 if out.isdigit() else 0
        return rss
    import ctypes
    from ctypes import wintypes as wt

    class Counters(ctypes.Structure):   # PROCESS_MEMORY_COUNTERS
        _fields_ = [("cb", wt.DWORD), ("PageFaultCount", wt.DWORD)] + [(n, ctypes.c_size_t) for n in (
            "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
            "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wt.HANDLE
    k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
    k32.K32GetProcessMemoryInfo.restype = wt.BOOL
    k32.K32GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.POINTER(Counters), wt.DWORD]
    handle = k32.OpenProcess(0x1000 | 0x0010, False, pid)    # PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_VM_READ
    if not handle:
        raise SystemExit(f"guard: cannot watch process {pid} (Windows error {ctypes.get_last_error()})")

    def rss():
        c = Counters()
        c.cb = ctypes.sizeof(Counters)
        return c.WorkingSetSize if k32.K32GetProcessMemoryInfo(handle, ctypes.byref(c), c.cb) else 0
    return rss


def main():
    if len(sys.argv) < 5 or "--" not in sys.argv:
        raise SystemExit(__doc__)
    limit = float(sys.argv[1]) * 1024 ** 3
    log = sys.argv[2]
    cmd = sys.argv[sys.argv.index("--") + 1:]
    stopped = 0
    peak = 0
    with open(log, "ab") as fh:
        proc = subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT)
        rss = meter(proc.pid)
        while proc.poll() is None:
            now = rss()
            peak = max(peak, now)
            if now > limit:
                proc.kill()
                stopped = now
                break
            time.sleep(0.5)
        code = proc.wait()
    note = f"GUARD: peak {peak / 1024 ** 2:.0f} MB" + (f", stopped at {stopped / 1024 ** 3:.1f} GB" if stopped else "")
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(note + "\n")
    print(note, flush=True)
    sys.exit(137 if stopped else code)


if __name__ == "__main__":
    main()
