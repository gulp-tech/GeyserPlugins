"""Disposable offline PvP event fixture; never runs on a real server."""
import os, pathlib, shutil, subprocess, sys, time
links = subprocess.check_output(['ip', '-o', 'link', 'show'], text=True)
names = [line.split(':', 2)[1].strip().split('@')[0] for line in links.splitlines()]
if names != ['lo'] or subprocess.check_output(['ip', '-4', 'route', 'show'], text=True).strip():
    raise SystemExit('Refusing to start: expected loopback-only network namespace without routes')
runner = pathlib.Path(os.environ['RUNNER_TEMP']); root = pathlib.Path(os.environ['GITHUB_WORKSPACE'])
work = runner/'pnx-combat-lab'; (work/'plugins').mkdir(parents=True)
for name in ('VoidNV', 'VoidMusic', 'VoidCombat', 'BedrockLabProbe'):
    shutil.copy(runner/'pnx-bedrock-build'/(name+'.jar'), work/'plugins')
settings = work/'plugins'/'VoidCombat'; settings.mkdir()
(settings/'config.yml').write_text('experimental-enable: true\ncombat:\n  duration-seconds: 15\n  allowed-commands: [combat, labattack]\n  safe:\n    worlds: [world@1]\ncooldowns:\n  vanilla:\n    golden-apple: 2\n    enchanted-golden-apple: 4\n    healing-potion: 4\nfireworks:\n  block-in-combat: true\n  banned-worlds: [world@1]\nelytra:\n  banned-worlds: [world@1]\n', encoding='utf8')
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
        for marker in ('BEDROCK_LAB_OFFLINE_DISCOVERY_STUB_ACTIVE', 'Enabling VoidCombat', 'combat=true', 'Enabling BedrockLabProbe', 'Enabling VoidNV', 'Enabling VoidMusic'):
            if marker not in text: raise RuntimeError('startup marker missing: '+marker)
        for number in (1,2):
            path=work/f'bot-{number}.log'; out=path.open('w',encoding='utf8')
            env=dict(os.environ,BEDROCK_LAB_USERNAME=f'ArenaTestBot{number}')
            proc=subprocess.Popen(['node',str(root/'PNX-port/BedrockLab/combat-client.js')],cwd=root/'PNX-port/BedrockLab',stdout=out,stderr=subprocess.STDOUT,env=env)
            bots.append((proc,out,path))
        deadline=time.monotonic()+110
        for proc,out,path in bots:
            proc.wait(timeout=max(1,deadline-time.monotonic())); out.flush()
            result=path.read_text(encoding='utf8',errors='replace'); print('--- '+path.name+' ---\n'+result)
            if proc.returncode or 'COMBAT_BOT_PASS' not in result: raise RuntimeError('combat bot failed: '+result[-5000:])
        p.stdin.write(b'stop\n'); p.stdin.flush(); p.wait(timeout=45)
        if p.returncode: raise RuntimeError('server exit '+str(p.returncode))
        print('COMBAT_LAB_PASS: synthetic combat, firework network use, glide rules, cooldowns, bossbar and expiry')
    except BaseException as e:
        print('--- PNX log ---\n'+log.read_text(encoding='utf8',errors='replace')[-16000:],file=sys.stderr)
        server_detail = log.read_text(encoding='utf8', errors='replace')[-6000:]
        escaped_server = server_detail.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A')
        print('::error title=offline PNX server log::' + escaped_server, flush=True)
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
