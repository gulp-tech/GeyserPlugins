#!/usr/bin/env python3
"""Create reviewable menu copies with only navigation model_data added.
Usage: python3 patch_menus.py <DeluxeMenus/gui_menus> <new-output-directory>
Does not write to the input directory. No third-party packages required.
"""
import argparse
import re
from pathlib import Path

BACK = 733001
FORWARD = 733002
TARGETS = {
    'keys_shop.yml': ('Назад /menu', 'ARROW', BACK),
    'privat_shop.yml': ('Назад /menu', 'ARROW', BACK),
    'shop.yml': ('Назад /menu', 'ARROW', BACK),
    'shop_2.yml': ('Назад /shop', 'ARROW', BACK),
    **{f'market/{p}.yml': ('Назад /shop', 'ARROW', BACK) for p in ('armore','klinok','sfr','spawners','talisman')},
    **{f'shop_monetka_gui/{p}.yml': ('Назад /shop_monetka', 'ARROW', BACK) for p in ('armor','consumables','food','resources','tools','weapons')},
    'shop_monetka_gui/shop_monetka.yml': ('Назад /shop', 'ARROW', BACK),
}
FORWARD_TARGET = ('shop.yml', 'Магазин II /shop2', 'ENDER_CHEST', FORWARD)

def transform(text, name, material, value):
    pattern = re.compile(r'(?m)^  ' + re.escape(name) + r':[^\S\r\n]*(?:\r?\n|$)')
    matches = list(pattern.finditer(text))
    if len(matches) != 1:
        raise ValueError(f'Не найден единственный пункт {name!r}')
    start = matches[0].end()
    next_item = re.search(r'(?m)^  [^\s#][^\r\n]*:\s*(?:\r?\n|$)', text[start:])
    end = start + next_item.start() if next_item else len(text)
    block = text[start:end]
    if re.search(r'(?m)^    (model_data|custom_model_data)\s*:', block):
        raise ValueError(f'У {name!r} уже есть model_data; требуется ручное объединение')
    line = re.compile(r'(?m)^(    material:\s*)([A-Za-z_]+)([^\S\r\n]*(?:\r?\n|$))')
    found = list(line.finditer(block))
    if len(found) != 1 or found[0].group(2).upper() != material:
        raise ValueError(f'У {name!r} материал отличается от {material}; требуется ручная проверка')
    newline = '\r\n' if '\r\n' in text else '\n'
    m = found[0]
    tail = m.group(0)
    if not tail.endswith(('\n','\r')): tail += newline
    block = block[:m.start()] + tail + '    model_data: ' + str(value) + newline + block[m.end():]
    return text[:start] + block + text[end:]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path); p.add_argument('output', type=Path)
    a = p.parse_args(); source=a.source.resolve(); out=a.output.resolve()
    if not source.is_dir(): p.error('Папка исходных меню не найдена')
    if out.exists(): p.error('Папка результата уже существует; выберите новую')
    if out == source or source in out.parents: p.error('Результат должен быть вне исходной папки')
    planned = {}; errors=[]
    for rel,(name,mat,cmd) in TARGETS.items():
        file=source / rel
        if not file.is_file():
            print('ПРОПУЩЕН отсутствующий файл:', rel);continue
        try:
            with file.open('r', encoding='utf-8', newline='') as f: text=f.read()
            text=transform(text,name,mat,cmd)
            if rel==FORWARD_TARGET[0]: text=transform(text,*FORWARD_TARGET[1:])
            planned[rel]=text
        except (ValueError,UnicodeError) as exc: errors.append(f'{rel}: {exc}')
    if errors:
        for err in errors: print('ОШИБКА:',err)
        raise SystemExit('Ничего не записано. Проверьте отличающиеся меню вручную.')
    if not planned: raise SystemExit('Подходящие файлы не найдены; ничего не записано.')
    for rel,text in planned.items():
        f=out / rel;f.parent.mkdir(parents=True,exist_ok=True)
        with f.open('w', encoding='utf-8', newline='') as h: h.write(text)
        print('ГОТОВО:',rel)
    print('Результаты находятся отдельно. Сравните их с текущими файлами перед заменой.')
if __name__=='__main__': main()
