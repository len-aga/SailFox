"""Rebuild SailFox's private input module from the pinned GTK source."""
from pathlib import Path
import hashlib, json, os, shutil, subprocess, tarfile, tempfile

ROOT = Path(__file__).resolve().parent
CACHE = Path.home()/'.cache/firefox-sailfish'
lock = json.loads((ROOT/'keyboard-lock.json').read_text())
REVISION = lock['source']['revision']
SOURCE_URL = lock['source']['url']
SOURCE_SHA256 = lock['source']['sha256']

def build(destination, work):
    archive = CACHE/'maliit-inputcontext-gtk-faf373b.tar.gz'
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError('GTK Maliit source hash mismatch')
    tools=CACHE/'keyboard-build-tools';sdk=CACHE/'keyboard-build-sysroot';system=CACHE/'host-test-sysroot'
    cc=tools/'usr/bin/aarch64-linux-gnu-gcc-14';cxx=tools/'usr/bin/aarch64-linux-gnu-g++-14'
    with tarfile.open(archive) as source:
        source.extractall(work,filter='data')
    upstream_root=work/('inputcontext-gtk-'+REVISION)
    patches=lock['patches']
    for item in patches:
        patch=ROOT/item['path']
        if hashlib.sha256(patch.read_bytes()).hexdigest()!=item['sha256']:
            raise ValueError('Keyboard patch hash mismatch')
        subprocess.run(['git','apply','--whitespace=nowarn',str(patch)],cwd=upstream_root,check=True)
    src=upstream_root/'gtk-input-context/client-gtk'
    includes=[sdk/'usr/include'/part for part in ('gtk-3.0','glib-2.0','pango-1.0','gdk-pixbuf-2.0','harfbuzz','cairo','atk-1.0','at-spi2-atk/2.0','at-spi-2.0','dbus-1.0','freetype2','libpng16','maliit-2','aarch64-linux-gnu/qt5','aarch64-linux-gnu/qt5/QtCore','aarch64-linux-gnu/qt5/QtGui')]
    includes += [sdk/'usr/lib/aarch64-linux-gnu/glib-2.0/include',sdk/'usr/lib/aarch64-linux-gnu/dbus-1.0/include',sdk/'usr/include/aarch64-linux-gnu',src]
    flags=['-ffile-prefix-map='+str(work)+'=/usr/src/maliit-inputcontext-gtk','-ffile-prefix-map='+str(sdk)+'=/usr','-fPIC','-O2','-fstack-protector-strong','-D_FORTIFY_SOURCE=2','--sysroot='+str(sdk),'-B'+str(tools/'usr/bin')+'/']
    flags += ['-I'+str(p) for p in includes]
    env=dict(os.environ,LD_LIBRARY_PATH=str(tools/'usr/lib/x86_64-linux-gnu'))
    objects=[]
    for name in ('client-imcontext-gtk.c','gtk-imcontext-plugin.c','debug.c','qt-gtk-translate.cpp','qt-keysym-map.cpp'):
        target=work/(name+'.o');compiler=cxx if name.endswith('.cpp') else cc
        subprocess.run([str(compiler),*flags,'-c',str(src/name),'-o',str(target)],check=True,env=env)
        objects.append(target)
    lib=CACHE/'gtk-runtime/usr/lib/aarch64-linux-gnu';syslib=system/'usr/lib/aarch64-linux-gnu';keylib=Path(destination)/'usr/lib/aarch64-linux-gnu'
    output=keylib/'gtk-3.0/3.0.0/immodules/im-maliit.so';output.parent.mkdir(parents=True,exist_ok=True)
    # No new Qt runtime: only the legacy Qt_5 functions supplied by Sailfish Qt5Core.
    libraries=[lib/'libdconf.so.1',syslib/'libgio-2.0.so.0',lib/'libgtk-3.so.0',lib/'libgdk-3.so.0',lib/'libpango-1.0.so.0',syslib/'libQt5Core.so.5',keylib/'libmaliit-glib.so.2',syslib/'libgobject-2.0.so.0',syslib/'libglib-2.0.so.0',syslib/'libc.so.6']
    subprocess.run([str(cc),'-B'+str(tools/'usr/bin')+'/','-shared','-nostdlib','-Wl,-z,relro,-z,now',*map(str,objects),*map(str,libraries),'-o',str(output)],check=True,env=env)
    subprocess.run([str(tools/'usr/bin/aarch64-linux-gnu-strip'),'--strip-unneeded',str(output)],check=True,env=env)
    copyright=Path(destination)/'usr/share/doc/maliit-inputcontext-gtk3';copyright.mkdir(parents=True,exist_ok=True)
    upstream=src.parents[1]
    for name in ('COPYING','COPYING.LIB','LICENSE','LICENSE.LGPL','README','AUTHORS'):
        if (upstream/name).is_file():shutil.copy2(upstream/name,copyright/('upstream-'+name))
    shutil.copy2(archive,copyright/'upstream-source.tar.gz')
    for item in patches:shutil.copy2(ROOT/item['path'],copyright/Path(item['path']).name)
    (copyright/'upstream-source.txt').write_text(SOURCE_URL+'\nSHA256: '+SOURCE_SHA256+'\nRevision: '+REVISION+'\nBuilt without X11; local focus guard patch applied (included beside source archive).\n')
    print('Built ARM64 GTK Maliit module from pinned upstream source.')

if __name__ == '__main__':
    destination = CACHE/'sailfox-keyboard-runtime'
    shutil.copytree(CACHE/'keyboard-runtime',destination,symlinks=True,dirs_exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        build(destination,Path(work))
