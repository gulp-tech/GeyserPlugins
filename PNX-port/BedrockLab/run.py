"""Disposable local-only PNX process + unsigned Bedrock-protocol client, for CI."""
import hashlib, json, os, pathlib, shutil, subprocess, sys, time, zipfile

# Refuse to start a server if isolation is absent, even when called directly.
links = subprocess.check_output(['ip', '-o', 'link', 'show'], text=True)
names = [line.split(':', 2)[1].strip().split('@')[0] for line in links.splitlines()]
if names != ['lo'] or subprocess.check_output(['ip', '-4', 'route', 'show'], text=True).strip():
    raise SystemExit('Refusing to start: expected loopback-only network namespace without routes')
runner = pathlib.Path(os.environ['RUNNER_TEMP'])
root = pathlib.Path(os.environ['GITHUB_WORKSPACE'])
work = runner / 'pnx-bedrock-lab'
(work / 'plugins').mkdir(parents=True, exist_ok=True)
(work / 'resource_packs').mkdir(exist_ok=True)
for name in ('VoidNV', 'VoidMusic', 'VoidRtpZone', 'VoidGifts', 'BedrockLabProbe'):
    shutil.copy(runner / 'pnx-bedrock-build' / (name + '.jar'), work / 'plugins')
shutil.copy(root / 'VoidMusicPack-v1.0.1.mcpack', work / 'resource_packs' / 'VoidMusicPack.mcpack')
# Real Ogg asset exercises auto-pack generation, staging and cold restart.
gift_dir = work / 'plugins' / 'VoidGifts'
(gift_dir / 'music').mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(root / 'VoidMusicPack-v1.0.1.mcpack') as archive:
    track = archive.read('sounds/voidpe/spawn_music.ogg')
(gift_dir / 'music' / 'first.ogg').write_bytes(track)
zone_dir = work / 'plugins' / 'VoidRtpZone'
zone_dir.mkdir()
(zone_dir / 'config.yml').write_text("enabled: true\ntrigger:\n  commands: ['labmark {player}']\n  as-console: true\n  cooldown-seconds: 1\n  skip-gamemodes: []\n", encoding='utf-8')
(zone_dir / 'zones.yml').write_text("zones:\n  testzone:\n    world: world\n    dimension: 0\n    min-x: 100\n    min-y: -64\n    min-z: 100\n    max-x: 110\n    max-y: 319\n    max-z: 110\n", encoding='utf-8')
# Unsigned login is ONLY for the network-namespace-isolated disposable test server.
# Keep PNX's default spawn threshold; bots request radius 8 to load enough
# chunks for it. Never use this offline configuration publicly.
(work / 'pnx.yml').write_text('settings:\n  ip: 127.0.0.1\n  port: 19198\n  language: eng\n  xboxAuth: false\nnetwork-settings:\n  enableQuery: false\n  nethernet:\n    udpPort: 19199\n    stun-servers: []\n    advertise-addresses: [127.0.0.1]\n', encoding='utf-8')
jar = runner / 'pnx' / 'PowerNukkitX-beta' / 'build' / 'powernukkitx.jar'
log = work / 'server.log'
with log.open('wb') as out:
    p = subprocess.Popen(['java','-Xmx2g','-DdisableSentry=true','-javaagent:'+str(runner/'pnx-bedrock-build/offline-discovery-agent.jar'),'-jar',str(jar),'--disable-ansi','--skip-setup','--accept-license','--language=eng','--port=19198'], cwd=work, stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT)
    try:
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            text = log.read_text(encoding='utf-8', errors='replace')
            if p.poll() is not None: raise RuntimeError('PNX exited during startup')
            if 'For help, type' in text: break
            time.sleep(1)
        else: raise RuntimeError('PNX startup timed out')
        if 'BEDROCK_LAB_OFFLINE_DISCOVERY_STUB_ACTIVE' not in text: raise RuntimeError('offline test shim not active')
        for name in ('VoidNV', 'VoidMusic', 'VoidRtpZone', 'VoidGifts', 'BedrockLabProbe'):
            if 'Enabling ' + name not in text or 'Disabling ' + name in text: raise RuntimeError(name + ' failed to enable')
        # Two independent protocol clients exercise per-player behaviour concurrently.
        # Write to files rather than pipes so an unconsumed log cannot deadlock a bot.
        bots = []
        try:
            for number in (1, 2):
                bot_log = work / ('bot-' + str(number) + '.log')
                stream = bot_log.open('w', encoding='utf-8')
                env = dict(os.environ, BEDROCK_LAB_USERNAME='ArenaTestBot' + str(number))
                process = subprocess.Popen(['node', str(root/'PNX-port/BedrockLab/client.js')], cwd=root/'PNX-port/BedrockLab', stdout=stream, stderr=subprocess.STDOUT, env=env)
                bots.append((process, stream, bot_log))
            deadline = time.monotonic() + 110
            for process, stream, bot_log in bots:
                process.wait(timeout=max(1, deadline - time.monotonic()))
                stream.flush()
                output = bot_log.read_text(encoding='utf-8', errors='replace')
                print('--- ' + bot_log.name + ' ---\n' + output)
                if process.returncode != 0 or 'BEDROCK_LAB_PASS' not in output:
                    raise RuntimeError('Bedrock bot test failed: ' + output[-5000:])
        finally:
            for process, stream, _ in bots:
                if process.poll() is None:
                    process.terminate()
                    try: process.wait(timeout=10)
                    except subprocess.TimeoutExpired: process.kill(); process.wait()
                stream.close()
        def command_and_wait(command, marker):
            start = log.stat().st_size
            p.stdin.write((command + '\n').encode()); p.stdin.flush()
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                with log.open('rb') as current:
                    current.seek(start)
                    text = current.read().decode('utf-8', errors='replace')
                if marker in text: return text
                if p.poll() is not None: raise RuntimeError('server stopped during ' + command)
                time.sleep(.2)
            raise RuntimeError('Timeout waiting for ' + marker + ' after ' + command)
        active = work / 'resource_packs' / 'VoidGiftsPack.mcpack'
        def pack_sounds(path):
            with zipfile.ZipFile(path) as z:
                return json.loads(z.read('sounds/sound_definitions.json'))['sound_definitions']
        assert len(pack_sounds(active)) == 1, 'initial gift music pack did not load'
        before = hashlib.sha256(active.read_bytes()).hexdigest()
        gifts_yml = gift_dir / 'gifts.yml'
        original = gifts_yml.read_text(encoding='utf8')
        gifts_yml.write_text('gifts: [invalid\n', encoding='utf8')
        command_and_wait('gift reload', 'Gift reload refused')
        # A failed reload must leave the previously loaded type available.
        command_and_wait('gift list', 'present')
        gifts_yml.write_text(original + "  second:\n    display-name: 'Second'\n", encoding='utf8')
        (gift_dir / 'music' / 'second.ogg').write_bytes(track)
        command_and_wait('gift reload', 'Изменённый музыкальный пак активируется после полного перезапуска')
        command_and_wait('gift list', 'second')
        assert hashlib.sha256(active.read_bytes()).hexdigest() == before, 'live gift pack was overwritten'
        assert len(pack_sounds(gift_dir / 'staging' / 'VoidGiftsPack.pending.mcpack')) == 2, 'pending gift pack incorrect'
        p.stdin.write(b'stop\n'); p.stdin.flush(); p.wait(timeout=45)
        if p.returncode: raise RuntimeError('PNX exit code ' + str(p.returncode))
        # Restart the same disposable server: pending music becomes active only now.
        p = subprocess.Popen(['java','-Xmx2g','-DdisableSentry=true','-javaagent:'+str(runner/'pnx-bedrock-build/offline-discovery-agent.jar'),'-jar',str(jar),'--disable-ansi','--skip-setup','--accept-license','--language=eng','--port=19198'], cwd=work, stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            if p.poll() is not None: raise RuntimeError('PNX exited on gift-pack restart')
            if 'Gift music pack loaded: 2 tracks' in log.read_text(encoding='utf8', errors='replace'): break
            time.sleep(1)
        else: raise RuntimeError('Gift pack did not activate after restart')
        assert len(pack_sounds(active)) == 2, 'restarted server did not activate updated gift pack'
        p.stdin.write(b'stop\n'); p.stdin.flush(); p.wait(timeout=45)
        if p.returncode: raise RuntimeError('PNX restart exit code ' + str(p.returncode))
        print('Bedrock lab passed: two clients, gift reload failures and pack cold restart')
    except BaseException as exc:
        if p.poll() is None:
            p.terminate()
            try: p.wait(timeout=15)
            except subprocess.TimeoutExpired: p.kill(); p.wait()
        tail = log.read_text(encoding='utf-8',errors='replace')[-18000:]
        print('--- PNX log ---\n' + tail, file=sys.stderr)
        message = (str(exc)+'\n'+tail[-5000:]).replace('%','%25').replace('\r','%0D').replace('\n','%0A')
        print('::error::'+message)
        raise
