"""Disposable offline integration test for combat state; never run on a real server."""
import os, pathlib, shutil, subprocess, sys, time
links = subprocess.check_output(['ip', '-o', 'link', 'show'], text=True)
names = [line.split(':', 2)[1].strip().split('@')[0] for line in links.splitlines()]
if names != ['lo'] or subprocess.check_output(['ip', '-4', 'route', 'show'], text=True).strip():
    raise SystemExit('Refusing to start: expected loopback-only network namespace without routes')
runner = pathlib.Path(os.environ['RUNNER_TEMP']); root = pathlib.Path(os.environ['GITHUB_WORKSPACE'])
work = runner/'pnx-state-lab'; (work/'plugins').mkdir(parents=True)
for name in ('VoidCombat', 'BedrockLabProbe'):
    shutil.copy(runner/'pnx-bedrock-build'/(name+'.jar'), work/'plugins')
settings = work/'plugins'/'VoidCombat'; settings.mkdir()
(settings/'config.yml').write_text('experimental-enable: true\ncombat:\n  duration-seconds: 15\n  allowed-commands: [combat, labattack]\n  safe:\n    worlds: []\nfireworks:\n  banned-worlds: []\nelytra:\n  banned-worlds: []\n', encoding='utf8')
(work/'pnx.yml').write_text('settings:\n  ip: 127.0.0.1\n  port: 19198\n  language: eng\n  xboxAuth: false\nnetwork-settings:\n  enableQuery: false\n  nethernet:\n    udpPort: 19199\n    stun-servers: []\n    advertise-addresses: [127.0.0.1]\n', encoding='utf8')
jar=runner/'pnx'/'PowerNukkitX-beta'/'build'/'powernukkitx.jar'; log=work/'server.log'; bots=[]; p=None
try:
    with log.open('wb') as stream:
        def launch():
            stream.seek(0); stream.truncate()
            server=subprocess.Popen(['java','-Xmx2g','-DdisableSentry=true','-javaagent:'+str(runner/'pnx-bedrock-build/offline-discovery-agent.jar'),'-jar',str(jar),'--disable-ansi','--skip-setup','--accept-license','--language=eng','--port=19198'], cwd=work, stdin=subprocess.PIPE, stdout=stream, stderr=subprocess.STDOUT)
            try:
                deadline=time.monotonic()+180
                while time.monotonic()<deadline:
                    text=log.read_text(encoding='utf8',errors='replace')
                    if server.poll() is not None: raise RuntimeError('server exited during startup')
                    if 'For help, type' in text:
                        for marker in ('BEDROCK_LAB_OFFLINE_DISCOVERY_STUB_ACTIVE','Enabling VoidCombat','Enabling BedrockLabProbe'):
                            if marker not in text: raise RuntimeError('missing startup marker '+marker)
                        return server, text
                    time.sleep(1)
                raise RuntimeError('server startup timed out')
            except BaseException:
                if server.poll() is None:
                    server.terminate()
                    try: server.wait(timeout=15)
                    except subprocess.TimeoutExpired: server.kill(); server.wait()
                raise
        def stop(server):
            server.stdin.write(b'stop\n'); server.stdin.flush(); server.wait(timeout=45)
            if server.returncode: raise RuntimeError('server exit '+str(server.returncode))
        def play(resume):
            nonlocal_bots=[]
            for number in (1,2):
                path=work/f'{"restart-" if resume else ""}bot-{number}.log'; out=path.open('w',encoding='utf8')
                env=dict(os.environ,BEDROCK_LAB_USERNAME=f'ArenaTestBot{number}',BEDROCK_LAB_RESUME='1' if resume else '0')
                proc=subprocess.Popen(['node',str(root/'PNX-port/BedrockLab/state-client.js')],cwd=root/'PNX-port/BedrockLab',stdout=out,stderr=subprocess.STDOUT,env=env)
                nonlocal_bots.append((proc,out,path)); bots.append((proc,out,path))
            deadline=time.monotonic()+130
            for proc,out,path in nonlocal_bots:
                proc.wait(timeout=max(1,deadline-time.monotonic())); out.flush()
                result=path.read_text(encoding='utf8',errors='replace'); print('--- '+path.name+' ---\n'+result)
                marker='STATE_RESTART_PASS' if resume else 'STATE_BOT_PASS'
                if proc.returncode or marker not in result: raise RuntimeError('state bot failed: '+result[-5000:])
        p,text=launch()
        if 'combat=true' not in text: raise RuntimeError('experimental combat failed to activate')
        play(False); stop(p); p=None
        statefile=settings/'state.yml'
        if not statefile.is_file(): raise RuntimeError('state.yml missing')
        p,text=launch(); play(True); stop(p); p=None
        # Corruption must disable the experiment and never rewrite the file.
        bad='zones: [broken\n'; statefile.write_text(bad,encoding='utf8')
        p,text=launch()
        if 'эксперимент выключен' not in text or 'combat=false' not in text: raise RuntimeError('corrupt state did not fail closed')
        stop(p); p=None
        if statefile.read_text(encoding='utf8') != bad: raise RuntimeError('corrupt state was overwritten')
        print('STATE_LAB_PASS: two bots, safe zones, admin permissions, mode and duration after cold restart; malformed state refused')
except BaseException:
    detail=log.read_text(encoding='utf8',errors='replace')[-6000:] if log.exists() else ''
    print('--- PNX log ---\n'+detail, file=sys.stderr)
    print('::error title=state server log::'+detail.replace('%','%25').replace('\r','%0D').replace('\n','%0A'),flush=True)
    for proc,out,path in bots:
        if not out.closed: out.flush()
        detail=path.read_text(encoding='utf8',errors='replace')[-4000:]
        print('::error title='+path.name+'::'+detail.replace('%','%25').replace('\r','%0D').replace('\n','%0A'),flush=True)
    raise
finally:
    for proc,out,path in bots:
        if proc.poll() is None:
            proc.terminate()
            try: proc.wait(timeout=10)
            except subprocess.TimeoutExpired: proc.kill(); proc.wait()
        out.close()
    if p is not None and p.poll() is None:
        p.terminate()
        try: p.wait(timeout=15)
        except subprocess.TimeoutExpired: p.kill(); p.wait()
