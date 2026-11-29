"""Disposable offline PvP event fixture; never runs on a real server."""
import os, pathlib, shutil, subprocess, sys, time
links = subprocess.check_output(['ip', '-o', 'link', 'show'], text=True)
names = [line.split(':', 2)[1].strip().split('@')[0] for line in links.splitlines()]
if names != ['lo'] or subprocess.check_output(['ip', '-4', 'route', 'show'], text=True).strip():
    raise SystemExit('Refusing to start: expected loopback-only network namespace without routes')
runner = pathlib.Path(os.environ['RUNNER_TEMP']); root = pathlib.Path(os.environ['GITHUB_WORKSPACE'])
work = runner/'pnx-feature-lab'; (work/'plugins').mkdir(parents=True)
for name in ('VoidTab', 'VoidEnchants', 'BedrockLabProbe'):
    shutil.copy(runner/'pnx-bedrock-build'/(name+'.jar'), work/'plugins')
for plugin in ('VoidTab', 'VoidEnchants'):
    settings = work/'plugins'/plugin; settings.mkdir()
    if plugin == 'VoidTab':
        (settings/'config.yml').write_text("experimental-enable: true\njoin-delay-ticks: 10\nupdate-interval-ticks: 40\njoin-title:\n  enabled: true\n  title: '&b&lVoidPE'\nscoreboard:\n  title: '&b&lVoidPE'\n  lines: ['&fИмя: {player}', '&fМир: {world}', '&fОнлайн: {online}', '', '']\n", encoding='utf8')
    else: (settings/'config.yml').write_text('experimental-enable: true\nsmelt-map:\n  RAW_IRON: IRON_INGOT\n  RAW_COPPER: DIAMOND\n', encoding='utf8')
(work/'pnx.yml').write_text('settings:\n  ip: 127.0.0.1\n  port: 19198\n  language: eng\n  xboxAuth: false\nnetwork-settings:\n  enableQuery: false\n  nethernet:\n    udpPort: 19199\n    stun-servers: []\n    advertise-addresses: [127.0.0.1]\n', encoding='utf8')
jar=runner/'pnx'/'PowerNukkitX-beta'/'build'/'powernukkitx.jar'; log=work/'server.log'
with log.open('wb') as stream:
    p=subprocess.Popen(['java','-Xmx2g','-DdisableSentry=true','-javaagent:'+str(runner/'pnx-bedrock-build/offline-discovery-agent.jar'),'-jar',str(jar),'--disable-ansi','--skip-setup','--accept-license','--language=eng','--port=19198'], cwd=work, stdin=subprocess.PIPE, stdout=stream, stderr=subprocess.STDOUT)
    bots=[]
    try:
        deadline=time.monotonic()+180
        while time.monotonic()<deadline:
            text=log.read_text(encoding='utf8',errors='replace')
            if p.poll() is not None: raise RuntimeError('server exited during startup')
            if 'For help, type' in text: break
            time.sleep(1)
        else: raise RuntimeError('server startup timed out')
        for marker in ('BEDROCK_LAB_OFFLINE_DISCOVERY_STUB_ACTIVE', 'Enabling VoidTab', 'Enabling VoidEnchants', 'autosmelt only=true', 'Enabling BedrockLabProbe'):
            if marker not in text: raise RuntimeError('startup marker missing: '+marker)
        for number in (1,2):
            path=work/f'bot-{number}.log'; out=path.open('w',encoding='utf8')
            env=dict(os.environ,BEDROCK_LAB_USERNAME=f'ArenaTestBot{number}')
            proc=subprocess.Popen(['node',str(root/'PNX-port/BedrockLab/feature-client.js')],cwd=root/'PNX-port/BedrockLab',stdout=out,stderr=subprocess.STDOUT,env=env)
            bots.append((proc,out,path))
        deadline=time.monotonic()+110
        for proc,out,path in bots:
            proc.wait(timeout=max(1,deadline-time.monotonic())); out.flush()
            result=path.read_text(encoding='utf8',errors='replace'); print('--- '+path.name+' ---\n'+result)
            if proc.returncode or 'FEATURE_BOT_PASS' not in result: raise RuntimeError('feature bot failed: '+result[-5000:])
        p.stdin.write(b'stop\n'); p.stdin.flush(); p.wait(timeout=45)
        if p.returncode: raise RuntimeError('server exit '+str(p.returncode))
        for _,out,_ in bots: out.close()
        bots=[]
        hidden = (work/'plugins'/'VoidTab'/'hidden.yml').read_text(encoding='utf8')
        if hidden.count('- ') != 2: raise RuntimeError('expected two persisted hidden UUIDs: '+hidden)
        stream.seek(0); stream.truncate()
        p=subprocess.Popen(['java','-Xmx2g','-DdisableSentry=true','-javaagent:'+str(runner/'pnx-bedrock-build/offline-discovery-agent.jar'),'-jar',str(jar),'--disable-ansi','--skip-setup','--accept-license','--language=eng','--port=19198'], cwd=work, stdin=subprocess.PIPE, stdout=stream, stderr=subprocess.STDOUT)
        deadline=time.monotonic()+180
        while time.monotonic()<deadline:
            text=log.read_text(encoding='utf8',errors='replace')
            if p.poll() is not None: raise RuntimeError('server exited during restart')
            if 'For help, type' in text: break
            time.sleep(1)
        else: raise RuntimeError('restart timed out')
        for number in (1,2):
            path=work/f'restart-bot-{number}.log'; out=path.open('w',encoding='utf8')
            env=dict(os.environ,BEDROCK_LAB_USERNAME=f'ArenaTestBot{number}',BEDROCK_LAB_RESUME='1')
            proc=subprocess.Popen(['node',str(root/'PNX-port/BedrockLab/feature-client.js')],cwd=root/'PNX-port/BedrockLab',stdout=out,stderr=subprocess.STDOUT,env=env)
            bots.append((proc,out,path))
        deadline=time.monotonic()+110
        for proc,out,path in bots:
            proc.wait(timeout=max(1,deadline-time.monotonic())); out.flush()
            result=path.read_text(encoding='utf8',errors='replace'); print('--- '+path.name+' ---\n'+result)
            if proc.returncode or 'FEATURE_RESTART_PASS' not in result: raise RuntimeError('restart bot failed: '+result[-5000:])
        p.stdin.write(b'stop\n'); p.stdin.flush(); p.wait(timeout=45)
        if p.returncode: raise RuntimeError('server exit '+str(p.returncode))
        print('FEATURE_LAB_PASS: sidebar, title, persistent toggles after restart and synthetic block-break autosmelt')
    except BaseException as e:
        print('--- PNX log ---\n'+log.read_text(encoding='utf8',errors='replace')[-16000:],file=sys.stderr)
        # Keep failure details available as annotations even when CI log archives
        # cannot be downloaded. These are disposable offline test identities.
        for proc,out,path in bots:
            out.flush()
            detail = path.read_text(encoding='utf8', errors='replace')[-3500:]
            escaped = detail.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A')
            print('::error title=' + path.name + '::' + escaped, flush=True)
        raise
    finally:
        for proc,out,path in bots:
            if proc.poll() is None:
                proc.terminate()
                try: proc.wait(timeout=10)
                except subprocess.TimeoutExpired: proc.kill(); proc.wait()
            out.close()
        if p.poll() is None:
            p.terminate()
            try: p.wait(timeout=15)
            except subprocess.TimeoutExpired: p.kill(); p.wait()
