"""Find this test browser's crash dumps after Mozilla moves them to pending."""
from pathlib import Path
import argparse,json,os,stat,time,uuid
from crash_summary import summarize


def locations(profile,home=None,environ=None):
    home=Path.home() if home is None else Path(home);env=os.environ if environ is None else environ
    config=Path(env.get('XDG_CONFIG_HOME',str(home/'.config')))
    entries=[('test-profile',Path(profile)/'minidumps'),
             ('profile-pending',Path(profile)/'Crash Reports/pending'),
             ('mozilla-config-pending',config/'mozilla/firefox/Crash Reports/pending'),
             ('mozilla-legacy-pending',home/'.mozilla/firefox/Crash Reports/pending')]
    result=[];seen=set()
    for label,path in entries:
        key=str(path.absolute())
        if key not in seen:result.append((label,path));seen.add(key)
    return result


def belongs_to_profile(path,profile):
    extra=path.with_suffix('.extra')
    try:
        fd=os.open(extra,os.O_RDONLY|os.O_NOFOLLOW)
        with os.fdopen(fd,'rb') as source:
            info=os.fstat(source.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size>1024*1024:return False
            data=json.load(source)
        value=data.get('ProfileDirectory') if isinstance(data,dict) else None
        return isinstance(value,str) and Path(value).resolve()==Path(profile).resolve()
    except (OSError,ValueError,TypeError,RecursionError,RuntimeError):return False


def find_dump(profile,dump_id=None,home=None,environ=None):
    if dump_id is not None:
        try:dump_id=str(uuid.UUID(dump_id))
        except (ValueError,AttributeError):raise ValueError('Ungültige Dump-ID.')
    inventory=[];candidates=[]
    for label,directory in locations(profile,home,environ):
        count=matched=0
        try:
            with os.scandir(directory) as entries:
                for index,entry in enumerate(entries):
                    if index>=8192:raise ValueError('Zu viele Einträge im Absturzverzeichnis.')
                    if not entry.name.endswith('.dmp') or not entry.is_file(follow_symlinks=False):continue
                    count+=1;path=Path(entry.path)
                    if dump_id is not None:
                        if path.stem.lower()!=dump_id:continue
                    elif label not in ('test-profile','profile-pending') and not belongs_to_profile(path,profile):continue
                    try:stamp=entry.stat(follow_symlinks=False).st_mtime_ns
                    except FileNotFoundError:continue
                    matched+=1;candidates.append((stamp,label,path))
        except (FileNotFoundError,NotADirectoryError):pass
        except PermissionError:
            inventory.append({'location':label,'accessible':False});continue
        inventory.append({'location':label,'dump_count':count,'matching_count':matched})
    if not candidates:return None,inventory
    stamp,label,path=max(candidates,key=lambda item:item[0])
    return (label,path),inventory


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dump-id',help='UUID aus der Firefox-Startausgabe')
    args=parser.parse_args(argv)
    profile=Path(os.environ.get('XDG_DATA_HOME',str(Path.home()/'.local/share')))/'harbour-firefox-native/profile'
    for attempt in range(3):
        found,inventory=find_dump(profile,args.dump_id)
        if found is None:
            print(json.dumps({'found':False,'checked_locations':inventory,'hint':'Die Datei wurde noch nicht gefunden oder bereits entfernt. Kein Speicherinhalt wurde ausgegeben.'},indent=2));return 1
        label,path=found
        try:result=summarize(path)
        except FileNotFoundError:
            if attempt<2:time.sleep(.1);continue
            raise ValueError('Dump wurde während der Auswertung verschoben. Bitte erneut ausführen.')
        print(json.dumps({'found':True,'location':label,**result},indent=2));return 0

if __name__=='__main__':
    try:raise SystemExit(main())
    except (OSError,ValueError) as error:
        print(json.dumps({'found':False,'error':str(error)},indent=2));raise SystemExit(1)
