#!/usr/bin/env python3
"""Build an additive description file from the existing test release's defaults."""
from pathlib import Path
import re
root=Path(__file__).resolve().parent.parent
# Labels supplied by the user as Pl-Hide-Pro command names, plus known menu aliases.
entries=[
('menu','Главное меню'),('events','События'),('event','События'),('weeklyreward','Еженедельная награда'),('cf','Монетка'),('sb','Показать или скрыть скорборд'),
('warps','Варпы'),('warp','Варпы'),('hub','Вернуться в лобби'),('sethome','Установить точку дома'),('home','Телепортироваться домой'),
('bp','Боевой пропуск'),('battlepass','Боевой пропуск'),('titul','Титулы'),('titles','Титулы'),('titul_2024','Титулы'),('titul_2026','Титулы'),
('shop','Магазин'),('ushop','Магазин'),('shop2','Вторая страница магазина'),('shopmoney','Магазин за монеты'),('shop_monetka','Магазин за монеты'),('privat_shop','Магазин приватов'),('privshop','Магазин приватов'),('buyer','Скупщик'),('enchantforge','Кузница зачарований'),('baryga','Меню барыги'),('exchange','Обмен валют'),
('strely','Магазин стрел'),('uitems','Донатные предметы'),('pickaxes','Магазин кирок'),('potions','Магазин зелий'),('spawners','Магазин спавнеров'),('sphereupgrade','Улучшение сфер'),('talismanupgrade','Улучшение талисманов'),('talismanshop','Магазин талисманов'),('shars','Магазин сфер'),('klinki','Магазин клинков'),
('zarplata','Получить зарплату'),('salary','Получить зарплату'),('playersalary','Получить зарплату'),('starsalary','Получить зарплату'),('meteorsalary','Получить зарплату'),('guardiansalary','Получить зарплату'),('paladinsalary','Получить зарплату'),('neosalary','Получить зарплату'),('moonsalary','Получить зарплату'),('magistersalary','Получить зарплату'),('rocketsalary','Получить зарплату'),('ytsalary','Получить зарплату'),('ghostsalary','Получить зарплату'),
('xp','Опыт'),('skills','Навыки'),('rtp','Случайная телепортация'),('keys','Ключи'),('kit','Наборы'),('kits','Наборы'),('clans','Кланы'),('clan','Кланы'),('clanchat','Клановый чат'),
('msg','Личные сообщения'),('m','Личные сообщения'),('msgtoggle','Настройки личных сообщений'),('ignore','Игнорирование игроков'),('fisherman','Рыбалка'),('fish','Рыбалка'),
('tpa','Запрос телепортации'),('tpacancel','Отменить запрос телепортации'),('tpadeny','Отклонить запрос телепортации'),('tpdeny','Отклонить запрос телепортации'),('tpahere','Пригласить игрока к себе'),('tpask','Запрос телепортации'),('tpyes','Принять запрос телепортации'),('soultrade','Обмен'),('spawn','Телепортация на спавн'),
('group','Группы'),('links','Полезные ссылки'),('rules','Правила сервера'),('ps','Приваты'),('quest','Задания'),('tops','Топы игроков'),('ec','Открыть эндер-сундук'),
('near','Игроки поблизости'),('hat','Надеть предмет на голову'),('craft','Открыть верстак'),('iteminfo','Информация о предмете'),('loom','Открыть ткацкий станок'),('ext','Потушить огонь'),('clear','Очистить инвентарь'),('heal','Восстановить здоровье'),('feed','Утолить голод'),('ptime','Время для игрока'),('repair','Починить предмет'),('fix','Починить предмет'),('head','Получить голову'),('stonecutter','Открыть камнерез'),('invsee','Посмотреть инвентарь игрока'),('trash','Корзина'),('nick','Изменить ник'),('realname','Узнать настоящий ник'),('free','Бесплатные награды'),('fly','Режим полёта'),('anvil','Открыть наковальню'),('food','Еда'),('baff','Меню баффов'),('broadcast','Объявление для всех игроков'),
('boss','Боссы'),('gladiator','Гладиатор'),('kubikarubika','Кубик Рубика'),('pay','Перевод денег'),
('warn','Предупреждение игрока'),('warnings','Предупреждения игрока'),('mute','Выдать мут'),('unmute','Снять мут'),('mutes','Список мутов'),('kick','Исключить игрока'),('history','История наказаний'),('staffchat','Чат персонала'),('sc','Чат персонала'),('seen','Последний вход игрока'),('watch','Наблюдение за игроком'),('unwatch','Прекратить наблюдение за игроком'),
('ban','Заблокировать игрока'),('unban','Разблокировать игрока'),('tempban','Временно заблокировать игрока'),('banlist','Список блокировок'),('ipban','Блокировка по IP'),('banip','Блокировка по IP'),('unbanip','Снять блокировку по IP'),('tp','Телепортация'),('tphere','Телепортировать игрока к себе'),('vanish','Режим невидимости'),('v','Режим невидимости'),
]
base=(root/'command-descriptions.yml').read_text(encoding='utf-8')
basekeys=re.findall(r'^  ([a-z0-9_:-]+):',base,re.M)
keys=[k for k,_ in entries]
assert len(set(keys))==len(keys) and not set(keys)&set(basekeys)
assert all(re.fullmatch(r'[a-z0-9_:-]+',k) and '\n' not in v and "'" not in v for k,v in entries)
out=base+'\n  # Дополнено по присланному списку Pl-Hide-Pro и меню.\n'+''.join(f"  {k}: '{v}'\n" for k,v in entries)
(root/'config-update/command-descriptions.yml').write_text(out,encoding='utf-8')
print('Добавлено:',len(entries),'всего:',len(entries)+len(basekeys))
