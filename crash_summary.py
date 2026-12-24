"""Bounded local minidump metadata reader; no memory, URLs or crash extras emitted."""
from pathlib import Path
import os,re,stat,struct


def summarize(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as stream:
        info=os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or not 32<=info.st_size<=128*1024*1024:raise ValueError('Ungültiger oder zu großer Minidump.')
        def read(offset,size):
            if offset<0 or size<0 or offset+size>info.st_size:raise ValueError('Ungültiger Minidump-Verweis.')
            stream.seek(offset);data=stream.read(size)
            if len(data)!=size:raise ValueError('Unvollständiger Minidump.')
            return data
        header=read(0,32)
        if header[:4]!=b'MDMP':raise ValueError('Kein Minidump.')
        count,directory=struct.unpack_from('<II',header,8)
        if count>4096:raise ValueError('Zu viele Minidump-Streams.')
        streams={}
        for index in range(count):
            kind,size,rva=struct.unpack('<III',read(directory+index*12,12))
            if rva+size>info.st_size:raise ValueError('Ungültiger Stream-Verweis.')
            streams[kind]=(rva,size)
        result={'format':'firefox-sailfish-crash-summary-1'}
        if 6 not in streams:raise ValueError('Kein Ausnahme-Stream vorhanden.')
        rva,size=streams[6]
        if size<168:raise ValueError('Unvollständiger Ausnahme-Stream.')
        exception=read(rva,168);thread=struct.unpack_from('<I',exception,0)[0]
        code=struct.unpack_from('<I',exception,8)[0]
        result['exception_code']=hex(code)
        result['signal']={4:'SIGILL',5:'SIGTRAP',6:'SIGABRT',7:'SIGBUS',8:'SIGFPE',11:'SIGSEGV'}.get(code,'unknown')
        cpu=None
        if 7 in streams and streams[7][1]>=2:cpu=struct.unpack('<H',read(streams[7][0],2))[0]
        result['architecture']='aarch64' if cpu in (12,0x8003) else 'unknown'
        modules=[]
        if 4 in streams:
            at,total=streams[4]
            if total<4:raise ValueError('Ungültige Modulliste.')
            number=struct.unpack('<I',read(at,4))[0]
            if number>8192 or 4+108*number>total:raise ValueError('Ungültige Modulanzahl.')
            for index in range(number):
                module=read(at+4+index*108,108);base,length=struct.unpack_from('<QI',module,0)
                name_rva=struct.unpack_from('<I',module,20)[0];name_size=struct.unpack('<I',read(name_rva,4))[0]
                if name_size>8192 or name_size%2:raise ValueError('Ungültiger Modulname.')
                name=read(name_rva+4,name_size).decode('utf-16-le',errors='replace').replace('\\','/').rsplit('/',1)[-1]
                if not re.fullmatch(r'(?:lib[A-Za-z0-9_.+-]+\.so(?:\.[0-9.]+)?|firefox(?:-bin)?|crashhelper|crashreporter|ld-linux-aarch64\.so\.1)',name):name='<other module>'
                modules.append((base,length,name))
        def location(address):
            for base,length,name in modules:
                if base<=address<base+length:return {'module':name,'offset':hex(address-base)}
            return {'module':'<unmapped>'}
        exception_address=struct.unpack_from('<Q',exception,24)[0]
        result['exception_location']=location(exception_address)
        context_size,context_rva=struct.unpack_from('<II',exception,160)
        frames=[]
        if cpu in (12,0x8003) and context_size>=272:
            context=read(context_rva,272);flags=struct.unpack_from('<I',context,0)[0]
            if flags&(0x00400000|0x80000000):
                fp,lr,sp,pc=struct.unpack_from('<QQQQ',context,240)
                frames.append(location(pc))
                if lr:frames.append(location(lr))
                # Frame-pointer walk reads only saved frame pointers/return addresses.
                ranges=[]
                if 3 in streams:
                    at,total=streams[3]
                    if total<4:raise ValueError('Ungültige Threadliste.')
                    number=struct.unpack('<I',read(at,4))[0]
                    if number>4096 or 4+48*number>total:raise ValueError('Ungültige Threadliste.')
                    for index in range(number):
                        entry=read(at+4+index*48,48)
                        if struct.unpack_from('<I',entry,0)[0]!=thread:continue
                        start,stack_size,stack_rva=struct.unpack_from('<QII',entry,24)
                        if stack_size<=32*1024*1024:ranges.append((start,stack_size,stack_rva))
                seen=set()
                for index in range(10):
                    if fp in seen or fp<sp or fp%8:break
                    seen.add(fp);saved=None
                    for start,length,stack_rva in ranges:
                        if start<=fp and fp+16<=start+length:saved=read(stack_rva+fp-start,16);break
                    if saved is None:break
                    following,address=struct.unpack('<QQ',saved)
                    if address:frames.append(location(address))
                    if following<=fp:break
                    fp=following
        result['frames']=frames
        result['scope']='Only signal, CPU and relative module locations; no memory contents or crash extras.'
        return result


def latest(profile):
    from crash_find import find_dump
    found,inventory=find_dump(profile)
    if found is None:raise ValueError('Kein zugeordneter Firefox-Minidump gefunden. Verschobene Dateien lassen sich mit ihrer Dump-ID prüfen.')
    return found[1]
