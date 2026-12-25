#!/usr/bin/env python3
"""Native Firefox launch experiment: private runtime/profile and read-only diagnostics."""
from pathlib import Path
import argparse,ctypes,json,os,platform,socket,stat,struct,subprocess,sys,time

ROOT=Path(__file__).resolve().parent
LIBRARIES=('libgtk-3.so.0','libgdk-3.so.0','libgdk_pixbuf-2.0.so.0','libpango-1.0.so.0','libpangocairo-1.0.so.0','libcairo.so.2','libwayland-client.so.0','libwayland-cursor.so.0','libwayland-egl.so.1','libxkbcommon.so.0','libdbus-1.so.3','libstdc++.so.6','libasound.so.2')


def environment(root=ROOT, original=None):
    env=dict(os.environ if original is None else original)
    paths=[root/'firefox',root/'runtime/usr/lib/aarch64-linux-gnu',root/'runtime/lib/aarch64-linux-gnu']
    env['LD_LIBRARY_PATH']=':'.join(map(str,paths))+((':'+env['LD_LIBRARY_PATH']) if env.get('LD_LIBRARY_PATH') else '')
    env['MOZ_ENABLE_WAYLAND']='1';env['GDK_BACKEND']='wayland'
    env['XDG_DATA_DIRS']=str(root/'runtime/usr/share')+':'+env.get('XDG_DATA_DIRS','/usr/local/share:/usr/share')
    env['GSETTINGS_SCHEMA_DIR']=str(root/'runtime/usr/share/glib-2.0/schemas')
    env['GDK_PIXBUF_MODULE_FILE']=str(root/'runtime/loaders.cache')
    env['GDK_PIXBUF_MODULEDIR']=str(root/'runtime/usr/lib/aarch64-linux-gnu/gdk-pixbuf-2.0/2.10.0/loaders')
    env['GTK_PATH']=str(root/'runtime/usr/lib/aarch64-linux-gnu/gtk-3.0')
    # Keep Firefox's own sandbox enabled. No system graphics/GLib/libc overrides.
    return env


def message(object_id,opcode,*values):
    payload=struct.pack('='+'I'*len(values),*values)
    return struct.pack('=II',object_id,((8+len(payload))<<16)|opcode)+payload


def registry(display=None, runtime=None):
    display=display or os.environ.get('WAYLAND_DISPLAY','wayland-0')
    runtime=runtime or os.environ.get('XDG_RUNTIME_DIR','/run/user/'+str(os.getuid()))
    path=Path(display) if display.startswith('/') else Path(runtime)/display
    globals={}
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as client:
        client.settimeout(3);client.connect(str(path))
        # Only get_registry and sync: no surface, screenshot, input or state change.
        client.sendall(message(1,1,2)+message(1,0,3))
        buffer=b'';deadline=time.monotonic()+3
        while time.monotonic()<deadline:
            if len(buffer)<8:
                chunk=client.recv(65536)
                if not chunk:raise ValueError('Wayland connection closed')
                buffer+=chunk;continue
            object_id,word=struct.unpack('=II',buffer[:8]);size=word>>16;opcode=word&65535
            if size<8 or size>65536 or size%4:raise ValueError('Invalid Wayland frame')
            if len(buffer)<size:
                chunk=client.recv(65536)
                if not chunk:raise ValueError('Wayland connection closed')
                buffer+=chunk;continue
            body=buffer[8:size];buffer=buffer[size:]
            if object_id==3 and opcode==0:return globals
            if object_id==1 and opcode==0:raise ValueError('Wayland registry request rejected')
            if object_id==2 and opcode==0:
                if len(body)<12:raise ValueError('Invalid Wayland global')
                name,length=struct.unpack('=II',body[:8]);aligned=(length+3)&~3
                if not 1<=length<=256 or len(body)<12+aligned:raise ValueError('Invalid Wayland name')
                interface=body[8:8+length-1].decode('ascii')
                version=struct.unpack('=I',body[8+aligned:12+aligned])[0]
                globals[interface]=max(globals.get(interface,0),version)
        raise TimeoutError('Wayland registry timeout')


def check_library(name):
    if name not in LIBRARIES:raise ValueError('Unknown library')
    try:
        ctypes.CDLL(name,mode=os.RTLD_NOW);print(json.dumps({'available':True}));return 0
    except OSError as error:
        print(json.dumps({'available':False,'error':str(error)[:512]}));return 1


def check_svg():
    pixbuf=ctypes.CDLL('libgdk_pixbuf-2.0.so.0')
    objects=ctypes.CDLL('libgobject-2.0.so.0');glib=ctypes.CDLL('libglib-2.0.so.0')
    error=ctypes.c_void_p();loader=None
    pixbuf.gdk_pixbuf_loader_new_with_type.argtypes=[ctypes.c_char_p,ctypes.POINTER(ctypes.c_void_p)]
    pixbuf.gdk_pixbuf_loader_new_with_type.restype=ctypes.c_void_p
    pixbuf.gdk_pixbuf_loader_write.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.POINTER(ctypes.c_void_p)]
    pixbuf.gdk_pixbuf_loader_write.restype=ctypes.c_int
    pixbuf.gdk_pixbuf_loader_close.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_void_p)]
    pixbuf.gdk_pixbuf_loader_close.restype=ctypes.c_int
    pixbuf.gdk_pixbuf_loader_get_pixbuf.argtypes=[ctypes.c_void_p];pixbuf.gdk_pixbuf_loader_get_pixbuf.restype=ctypes.c_void_p
    objects.g_object_unref.argtypes=[ctypes.c_void_p];glib.g_error_free.argtypes=[ctypes.c_void_p]
    try:
        loader=pixbuf.gdk_pixbuf_loader_new_with_type(b'svg',ctypes.byref(error))
        if not loader:return 1
        svg=b'<svg xmlns="http://www.w3.org/2000/svg" width="2" height="2"><rect width="2" height="2" fill="red"/></svg>'
        data=ctypes.create_string_buffer(svg)
        if not pixbuf.gdk_pixbuf_loader_write(loader,data,len(svg),ctypes.byref(error)):return 1
        if not pixbuf.gdk_pixbuf_loader_close(loader,ctypes.byref(error)):return 1
        return 0 if pixbuf.gdk_pixbuf_loader_get_pixbuf(loader) else 1
    finally:
        if loader:objects.g_object_unref(loader)
        if error:glib.g_error_free(error)


def direct_wayland_requirements(globals):
    required={'wl_compositor':4,'wl_subcompositor':1,'wl_shm':1,'xdg_wm_base':1}
    return {name:{'required':minimum,'available':globals.get(name,0)} for name,minimum in required.items() if globals.get(name,0)<minimum}


def diagnostics(root=ROOT):
    result={'architecture':platform.machine(),'required_architecture':'aarch64','firefox_present':(root/'firefox/firefox').is_file(),'libraries':{},'library_errors':{},'wayland_globals':{}}
    if result['architecture']!='aarch64':result['ready_for_device_test']=False;return result
    env=environment(root)
    for library in LIBRARIES:
        try:
            checked=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--check-lib',library],env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,timeout=8)
            result['libraries'][library]=checked.returncode==0
            if checked.returncode:
                try:result['library_errors'][library]=json.loads(checked.stdout).get('error','Library check failed')
                except (ValueError,TypeError):result['library_errors'][library]='Library check failed'
        except (OSError,subprocess.TimeoutExpired):result['libraries'][library]=False
    try:
        svg=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--check-svg'],env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=12)
        result['gtk_svg']=svg.returncode==0
    except (OSError,subprocess.TimeoutExpired):result['gtk_svg']=False
    try:result['wayland_globals']=registry()
    except (OSError,ValueError,TimeoutError):result['wayland_error']='Wayland registry not available; run as the logged-in desktop user.'
    result['direct_wayland_missing']=direct_wayland_requirements(result['wayland_globals'])
    result['ready_for_device_test']=result['firefox_present'] and all(result['libraries'].values()) and result.get('gtk_svg',False) and not result['direct_wayland_missing']
    return result


def private_profile():
    data=Path(os.environ.get('XDG_DATA_HOME',str(Path.home()/'.local/share')))
    profile=data/'harbour-firefox-native/profile'
    for path in (data/'harbour-firefox-native',profile):
        if path.is_symlink():raise ValueError('Profilpfad darf kein symbolischer Link sein.')
        path.mkdir(parents=True,exist_ok=True,mode=0o700)
        if path.stat().st_uid!=os.getuid():raise ValueError('Profil gehört einem anderen Benutzer.')
        path.chmod(0o700)
    return profile


def launch_arguments(root,profile,url):
    if url and not (url.startswith(('https://','http://')) or url=='about:blank'):
        raise ValueError('Bitte nur HTTP-/HTTPS-Adressen öffnen.')
    command = [str(root / 'firefox/firefox'), '--class', 'harbour-sailfox',
               '--no-remote', '--profile', str(profile)]
    if url:
        command.append(url)
    return command


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--crash-info',action='store_true')
    parser.add_argument('--dump-id',help='Dump-ID für --crash-info')
    parser.add_argument('--check-svg',action='store_true',help=argparse.SUPPRESS)
    parser.add_argument('--check',action='store_true');parser.add_argument('--check-lib',choices=LIBRARIES,help=argparse.SUPPRESS)
    parser.add_argument('url',nargs='?',default='about:blank');args=parser.parse_args()
    if args.crash_info:
        from crash_find import main as crash_main
        return crash_main(['--dump-id',args.dump_id] if args.dump_id else [])
    if args.check_svg:return check_svg()
    if args.check_lib:return check_library(args.check_lib)
    if args.check:print(json.dumps(diagnostics(),indent=2));return 0
    if os.geteuid()==0:raise ValueError('Firefox als defaultuser starten, nicht als root.')
    if platform.machine()!='aarch64':raise ValueError('Dieser Testaufbau benötigt aarch64.')
    if not (ROOT/'firefox/firefox').is_file():raise ValueError('Firefox-Laufzeit fehlt.')
    missing=direct_wayland_requirements(registry())
    if missing:raise ValueError('Dieser Firefox benötigt neuere Wayland-Schnittstellen. Bitte den Zusatzstarter harbour-firefox-native-bridge verwenden.')
    command=launch_arguments(ROOT,private_profile(),args.url)
    os.execve(command[0],command,environment())

if __name__=='__main__':
    try:sys.exit(main())
    except (OSError,ValueError) as error:print(str(error),file=sys.stderr);sys.exit(1)
