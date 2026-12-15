"""Add an Xfce panel and desktop to the existing private Openbox session."""
import os
from pathlib import Path
import pwd
import signal
import stat
import subprocess
import time
import xml.etree.ElementTree as ET


def configure(home):
    channels = home / '.config/xfce4/xfconf/xfce-perchannel-xml'
    channels.mkdir(parents=True, exist_ok=True)
    (home / 'Desktop').mkdir(exist_ok=True)
    panel = channels / 'xfce4-panel.xml'
    if not panel.exists():
        tree = ET.parse('/etc/xdg/xfce4/panel/default.xml')
        panels = tree.find("./property[@name='panels']")
        plugins = tree.find("./property[@name='plugins']")
        bar = panels.find("./property[@name='panel-1']")
        panels.remove(panels.find("./property[@name='panel-2']"))
        panels.remove(panels.find("./value[@value='2']"))
        bar.find("./property[@name='size']").set('value', '34')
        bar.find("./property[@name='icon-size']").set('value', '22')
        ids = bar.find("./property[@name='plugin-ids']")
        keep = ('1', '15', '17', '18', '2', '3', '12')
        ids[:] = [ET.Element('value', type='int', value=i) for i in keep]
        plugins[:] = [p for p in plugins if p.get('name').split('-')[-1] in keep]
        if len(plugins) != len(keep):
            raise ValueError('Unexpected Xfce default panel')
        for n, name, icon, cmd in (
            ('17', 'Terminal', 'utilities-terminal', '/usr/bin/xterm -title E850'),
            ('18', 'Files', 'system-file-manager', '/usr/bin/thunar'),
        ):
            filename = n + '.desktop'
            folder = home / ('.config/xfce4/panel/launcher-' + n)
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / filename
            path.write_text('[Desktop Entry]\nType=Application\nName=' + name +
                            '\nIcon=' + icon + '\nExec=' + cmd + '\nTerminal=false\n')
            path.chmod(0o700)
            plugins.find("./property[@name='plugin-" + n + "']/property/value").set('value', filename)
        tree.write(panel, encoding='UTF-8', xml_declaration=True)


def main():
    uid = os.geteuid()
    runtime = Path('/run/e850-desktop-' + pwd.getpwuid(uid).pw_name)
    info = runtime.lstat()
    if not (1000 <= uid < 60000 and info.st_uid == uid and stat.S_ISDIR(info.st_mode)
            and stat.S_IMODE(info.st_mode) == 0o700 and (runtime / 'Xauthority').is_file()):
        raise RuntimeError('Untrusted display session')
    os.umask(0o077)
    home = runtime / 'workspace'
    home.mkdir(exist_ok=True)
    if home.resolve(strict=True) != home or home.stat().st_uid != uid:
        raise RuntimeError('Untrusted workspace')
    os.chdir(home)
    configure(home)
    env = dict(PATH='/usr/bin:/bin', HOME=str(home), LANG='C.UTF-8',
               XDG_RUNTIME_DIR=str(runtime), DISPLAY=':90', XAUTHORITY=str(runtime / 'Xauthority'),
               XDG_MENU_PREFIX='xfce-', XDG_CURRENT_DESKTOP='XFCE', LIBGL_ALWAYS_SOFTWARE='1',
               DBUS_SESSION_BUS_ADDRESS=os.environ['DBUS_SESSION_BUS_ADDRESS'])
    children = []
    def finish(*args):
        raise SystemExit(0)
    signal.signal(signal.SIGTERM, finish)
    try:
        for exe in ('xfdesktop', 'xfce4-panel'):
            children.append(subprocess.Popen([exe], env=env))
        while all(p.poll() is None for p in children):
            time.sleep(1)
        raise RuntimeError('Xfce session component exited')
    finally:
        for p in children:
            if p.poll() is None:
                p.terminate()
        for p in children:
            p.wait(timeout=4)


if __name__ == '__main__':
    main()
