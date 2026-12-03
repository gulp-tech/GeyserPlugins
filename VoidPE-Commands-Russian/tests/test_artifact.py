#!/usr/bin/env python3
"""Check the test JAR and coverage for the repository's PluginHide config."""
import hashlib
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_SHA256 = 'a11e4cc14effc45b07a3cd77337ec4fb9392a82535e1603418dcef474441f468'
TRANSLATOR = 'org/geysermc/geyser/translator/protocol/java/JavaCommandsTranslator.class'
SPIGOT = 'org/geysermc/geyser/platform/spigot/GeyserSpigotPlugin.class'
HELPER = 'ru/voidpe/geyser/description/RussianCommandDescriptions.class'
GUARD = 'ru/voidpe/geyser/description/DeluxeCommandGuard.class'
DICT = 'voidpe-command-descriptions.properties'


def main():
    if len(sys.argv) != 3:
        raise SystemExit('Usage: test_artifact.py original.jar repository-PluginHidePro-config.yml')
    original = Path(sys.argv[1]); config = Path(sys.argv[2]); result = ROOT / 'Geyser-Spigot-Russian-v2-test.jar'
    assert hashlib.sha256(original.read_bytes()).hexdigest() == ORIGINAL_SHA256
    dictionary_lines = (ROOT / 'src' / DICT).read_text(encoding='utf-8').splitlines()
    dictionary = {}
    for line in dictionary_lines:
        if not line or line.startswith('#'): continue
        key, value = line.split('=', 1)
        assert key not in dictionary and key == key.lower() and value.strip()
        assert '\n' not in value and len(value) < 200
        dictionary[key] = value
    # PyYAML is a build/test dependency only, not packaged.
    import yaml
    groups = yaml.safe_load(config.read_text(encoding='utf-8'))['groups']
    for name, group in groups.items():
        for command in set(group['commands']) | set(group['tabcomplete']):
            if command != '*': assert command in dictionary, f'{name}: no description for {command}'
    with zipfile.ZipFile(original) as before, zipfile.ZipFile(result) as after:
        old = set(before.namelist()); new = set(after.namelist())
        assert not old - new and new - old == {HELPER, GUARD, DICT}
        assert after.testzip() is None
        assert after.read(DICT) == (ROOT / 'src' / DICT).read_bytes()
        changed = [n for n in old if before.read(n) != after.read(n)]
        assert set(changed) == {TRANSLATOR, SPIGOT}, changed
    print('Dictionary entries:', len(dictionary), '; all explicit repo PluginHide commands covered')
    print('Original entries unchanged except command translator and Geyser-Spigot entrypoint; JAR CRC verified')
    print('SHA256', hashlib.sha256(result.read_bytes()).hexdigest())

if __name__ == '__main__': main()
