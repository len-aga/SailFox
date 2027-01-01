"""Install managed mobile UI settings into the isolated Firefox test profile."""
from pathlib import Path
import json,os,re,tempfile

ROOT=Path(__file__).resolve().parent
BEGIN='/* Sailfish Firefox mobile UI: managed begin */'
END='/* Sailfish Firefox mobile UI: managed end */'
TOOLBAR_STATE={'placements':{'nav-bar':['back-button','forward-button','stop-reload-button','urlbar-container'],'TabsToolbar':['alltabs-button','new-tab-button']},'seen':[],'dirtyAreaCache':[],'currentVersion':28,'newElementCount':0}
PREFS='''user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);
user_pref("browser.uidensity", 2);
user_pref("sidebar.verticalTabs", false);
user_pref("ui.click_hold_context_menus", true);
user_pref("ui.click_hold_context_menus.delay", 600);
'''+'user_pref("browser.uiCustomization.state", '+json.dumps(json.dumps(TOOLBAR_STATE,separators=(',',':')))+');\n'


def read_private(path):
    try:fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    except FileNotFoundError:return ''
    with os.fdopen(fd,'r') as stream:
        if os.fstat(stream.fileno()).st_uid!=os.getuid():raise ValueError('Firefox-Einstellungsdatei gehört nicht zum Benutzer.')
        text=stream.read(1048577)
        if len(text)>1048576:raise ValueError('Firefox-Einstellungsdatei ist zu groß.')
        return text


def write_private(path,text):
    fd,name=tempfile.mkstemp(prefix='.sailfish-',dir=path.parent)
    try:
        with os.fdopen(fd,'w') as stream:stream.write(text)
        os.replace(name,path)
    finally:
        if os.path.exists(name):os.unlink(name)


def managed(existing,body,prepend=True):
    pattern=re.escape(BEGIN)+r'.*?'+re.escape(END)+r'\n?'
    remaining=re.sub(pattern,'',existing,flags=re.S)
    block=BEGIN+'\n'+body+END+'\n'
    return block+remaining if prepend else remaining+('\n' if remaining and not remaining.endswith('\n') else '')+block


def prepare(profile,root=ROOT):
    profile=Path(profile);chrome=profile/'chrome'
    if chrome.is_symlink():raise ValueError('Firefox-Chrome-Verzeichnis darf kein symbolischer Link sein.')
    chrome.mkdir(mode=0o700,exist_ok=True)
    if chrome.stat().st_uid!=os.getuid():raise ValueError('Firefox-Chrome-Verzeichnis gehört nicht zum Benutzer.')
    userjs=profile/'user.js';css=chrome/'userChrome.css'
    content=chrome/'userContent.css'
    content_styles=read_private(content)
    write_private(chrome/'sailfish-touch-content.css',(Path(root)/'ui/sailfish-touch-content.css').read_text())
    write_private(content,managed(content_styles,'@import url("sailfish-touch-content.css");\n'))
    settings=read_private(userjs);stylesheet=read_private(css)
    write_private(chrome/'sailfish-tabs.svg',(Path(root)/'ui/sailfish-tabs.svg').read_text())
    write_private(chrome/'sailfish-mobile.css',(Path(root)/'ui/sailfish-mobile.css').read_text())
    write_private(css,managed(stylesheet,'@import url("sailfish-mobile.css");\n'))
    write_private(userjs,managed(settings,PREFS,prepend=False))


def refresh_resources(profile, root, env):
    resource_id = root / "resource-id"
    if not resource_id.is_file():
        return
    version = resource_id.read_text()
    marker = profile / ".sailfox-resource-id"
    if read_private(marker) != version:
        env["MOZ_PURGE_CACHES"] = "1"
        write_private(marker, version)
