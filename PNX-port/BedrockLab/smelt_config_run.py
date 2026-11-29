"""Validate smelt-map startup in a disposable loopback-only offline server."""
import os, pathlib, shutil, subprocess, sys, time
links = subprocess.check_output(['ip', '-o', 'link', 'show'], text=True)
if [line.split(':',2)[1].strip().split('@')[0] for line in links.splitlines()] != ['lo'] or subprocess.check_output(['ip','-4','route','show'], text=True).strip():
    raise SystemExit('Refusing to start outside loopback-only namespace')
runner=pathlib.Path(os.environ['RUNNER_TEMP']); root=pathlib.Path(os.environ['GITHUB_WORKSPACE'])
work=runner/'pnx-smelt-config-lab'; (work/'plugins'/'VoidEnchants').mkdir(parents=True)
shutil.copy(runner/'pnx-bedrock-build'/'VoidEnchants.jar', work/'plugins')
settings=work/'plugins'/'VoidEnchants'/'config.yml'
(work/'pnx.yml').write_text('settings:\n  ip: 127.0.0.1\n  port: 19198\n  language: eng\n  xboxAuth: false\nnetwork-settings:\n  enableQuery: false\n  nethernet:\n    udpPort: 19199\n    stun-servers: []\n    advertise-addresses: [127.0.0.1]\n',encoding='utf8')
jar=runner/'pnx'/'PowerNukkitX-beta'/'build'/'powernukkitx.jar'
log=work/'server.log'; process=None
try:
    default=(root/'PNX-port/VoidEnchants/src/main/resources/config.yml').read_text(encoding='utf8').replace('experimental-enable: false','experimental-enable: true')
    for text, expected in [(default, True), ('experimental-enable: true\nsmelt-map:\n  RAW_IRON: not_a_real_item\n', False), ('experimental-enable: true\nsmelt-map: [wrong]\n', False)]:
        settings.write_text(text,encoding='utf8')
        with log.open('wb') as output:
            process=subprocess.Popen(['java','-Xmx2g','-DdisableSentry=true','-javaagent:'+str(runner/'pnx-bedrock-build/offline-discovery-agent.jar'),'-jar',str(jar),'--disable-ansi','--skip-setup','--accept-license','--language=eng','--port=19198'],cwd=work,stdin=subprocess.PIPE,stdout=output,stderr=subprocess.STDOUT)
            deadline=time.monotonic()+180
            while time.monotonic()<deadline:
                data=log.read_text(encoding='utf8',errors='replace')
                if process.poll() is not None: raise RuntimeError('server exited early')
                if 'For help, type' in data: break
                time.sleep(1)
            else: raise RuntimeError('server startup timed out')
            if 'BEDROCK_LAB_OFFLINE_DISCOVERY_STUB_ACTIVE' not in data or ('autosmelt only='+str(expected).lower()) not in data: raise RuntimeError('unexpected startup state')
            if not expected and 'Invalid smelt-map' not in data: raise RuntimeError('invalid map not diagnosed')
            process.stdin.write(b'stop\n'); process.stdin.flush(); process.wait(timeout=45)
            if process.returncode: raise RuntimeError('server exited with '+str(process.returncode))
            process=None
        if settings.read_text(encoding='utf8') != text: raise RuntimeError('config overwritten')
    print('SMELT_CONFIG_PASS: default mapping, unknown item and wrong type')
except BaseException:
    detail=log.read_text(encoding='utf8',errors='replace')[-12000:] if log.exists() else ''
    print(detail,file=sys.stderr)
    print('::error title=smelt startup::'+detail[-4000:].replace('%','%25').replace('\r','%0D').replace('\n','%0A'),flush=True)
    raise
finally:
    if process is not None and process.poll() is None:
        process.terminate()
        try: process.wait(timeout=15)
        except subprocess.TimeoutExpired: process.kill(); process.wait()
