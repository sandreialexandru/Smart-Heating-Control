<img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/custom_components/advanced_climate/brand/icon@2x.png" alt="Smart Heating Control" width="128" align="right">

# Smart Heating Control

[English](README.md) | [Română](README.ro.md) | [Deutsch](README.de.md) | [Nederlands](README.nl.md) | [Français](README.fr.md) | [Italiano](README.it.md) | [Español](README.es.md) | [Svenska](README.sv.md) | [Dansk](README.da.md) | **Русский** | [Magyar](README.hu.md) | [Čeština](README.cs.md) | [Polski](README.pl.md) | [Українська](README.uk.md)

[![Home Assistant Marketplace Default](https://img.shields.io/badge/Home%20Assistant%20Marketplace-Default-41BDF5.svg?logo=homeassistant&logoColor=white)](https://hacs.xyz/)
[![Validate](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/validate.yml/badge.svg)](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/validate.yml)
[![Tests](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/tests.yml/badge.svg)](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/tests.yml)

**Нравится Smart Heating Control? Поддержите разработку:**

<a href="https://ko-fi.com/sandreialexandru"><img src="https://ko-fi.com/img/githubbutton_sm.svg" alt="Поддержать на Ko-fi" height="44"></a>

**Управление отоплением для Home Assistant, которое знает, кто дома, само
узнаёт, как прогревается каждая комната, и объясняет, почему поступает так,
а не иначе.**

Тепло, когда вы приходите домой, прохладнее, когда никого нет, никакого
тепла в открытое окно и никаких правил, которые надо писать. Работает с тем,
что у вас уже есть: Generic Thermostat, термоголовки, умные термостаты или
простое реле.

<p align="center"><a href="https://sandreialexandru.github.io/Smart-Heating-Control/images/card-demo.mp4"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-demo.gif?v=20261222" alt="Карточка в работе · вымышленные люди и данные" width="440"></a></p>

<p align="center"><sub>Карточка в работе · вымышленные люди и данные · <a href="https://sandreialexandru.github.io/Smart-Heating-Control/images/card-demo.mp4">видео в лучшем качестве</a></sub></p>

## Что оно делает

**Знает, кто дома.** Каждый человек либо *дома*, либо *рядом* (где-то в
вашем городе), либо *далеко*. Дом греет для тех, кто в нём, держит *Eco*,
пока вы только рядом, переходит в *Away*, когда все далеко, и с
Proximity (рекомендуется, с направлением) или датчиком времени в пути снова
начинает греть, когда кто-то едет домой.

**Само изучает каждую комнату.** Каждая комната узнаёт, как быстро она
нагревается, как остывает, как медленно реагируют её радиаторы или тёплый
пол, как котёл с погодозависимой кривой даёт больше в холод и, при наличии
погодной сущности, насколько её греет солнце. Затем она начинает греть ровно
настолько заранее, чтобы было тепло вовремя, и раньше останавливается, когда
в комнате и так останется тепло. Ничего настраивать не нужно: комнате нужны
примерно сутки, 4 часа с отоплением и 4 без.

**Расписания под вашу неделю.** Профили для будней, выходных, отдельных дней
или праздников (из интеграции Workday), календарь, который выбирает профиль
дня, или уже существующий помощник «Расписание». Редактируются в карточке
перетаскиванием времени.

**Открытые окна и ручные изменения под контролем.** Датчик окна или резкое
падение температуры снижают отопление; соседние комнаты могут последовать.
Повернули термостат вручную — изменение держится столько, сколько вы
выбрали, затем возвращается расписание.

**Учитывает погоду.** Выключает отопление, когда на улице тепло (в том числе
по прогнозу), ведёт отопительный сезон, добавляет тепла в сильный мороз и
снижает температуру в солнечной комнате.

**Энергия.** Запускает котёл только тогда, когда он нужен комнате, следует
динамическому тарифу или излишкам солнечной энергии, переключается на второй
источник тепла (тепловой насос, пока светит солнце, котёл в сильный холод) и
считает время нагрева за день, неделю или месяц.

**Безопасно.** Всегда защита от замерзания, максимальная температура, каждая
команда проверяется и отправляется повторно, если не дошла, оповещения об
открытых окнах, недоступных устройствах, разряженных батареях и **риске
плесени** у самой холодной стены, и еженедельная прокрутка клапанов
термоголовок.

**Объясняет себя.** У каждой комнаты есть датчик *Решение* с правилом,
которое сработало, и причиной, событие при каждом изменении и диагностика с
последними 100 решениями.

**Подходит к вашему дому.** Generic Thermostat (выбирается только
предустановка; ваш термостат работает как прежде), термоголовки с калибровкой
по датчику в комнате, другие термостаты, реле. °C или °F для каждого дома.
На русском, английском, румынском, немецком, нидерландском, французском,
итальянском, испанском, шведском, датском, венгерском, чешском, польском и украинском.

## Карточка

Карточка Lovelace идёт вместе с интеграцией и сама добавляется в ресурсы
панелей.

<table>
  <tr>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-hero.png?v=20261222" alt="Дом и его комнаты" width="360"><br><sub>Дом и его комнаты</sub></td>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-details.png?v=20261222" alt="Что узнала комната" width="360"><br><sub>Что узнала комната</sub></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-chart.png?v=20261222" alt="7 дней истории и следующие 12 часов, с температурой, которую ожидает комната" width="720"><br><sub>7 дней истории и следующие 12 часов, с температурой, которую ожидает комната</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-light.png?v=20261222" alt="Задать уровень или температуру на время" width="360"><br><sub>Задать уровень или температуру на время</sub></td>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-compact.png?v=20261222" alt="Компактно: плитка на комнату" width="360"><br><sub>Компактно: плитка на комнату</sub></td>
  </tr>
</table>

```yaml
type: custom:smart-heating-control-card
```

В углу открытая комната может показывать изображение и свет по своей температуре,
от синего до оранжевого (по умолчанию выключены).

Любую часть можно скрыть; параметры описаны в
[руководстве](docs/guide/10-card.md) (на английском).

## Панель

Собственная страница на боковой панели, **SHC**, для всех пользователей: весь
дом на одном экране, расписание каждой комнаты на неделю вперёд (копируется в
другие комнаты одним нажатием), статистика (время нагрева и температуры по
дням, неделям или месяцам, и когда греет каждая комната, час за часом),
история решений и оповещений с текущими оповещениями наверху, влажность в
комнатах с риском плесени и все устройства комнат с их батареями. Настраивать
ничего не нужно; подробности в [руководстве](docs/guide/13-panel.md) (на
английском).

<table>
  <tr>
    <td colspan="2" align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-rooms.png?v=20261222" alt="Весь дом на одном экране, комнаты по этажам · вымышленные люди и данные" width="720"><br><sub>Весь дом на одном экране, комнаты по этажам</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-schedule.png?v=20261222" alt="Неделя вперёд для каждой комнаты, с календарём · вымышленные люди и данные" width="360"><br><sub>Неделя вперёд для каждой комнаты, с календарём</sub></td>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-stats.png?v=20261222" alt="Время нагрева в зависимости от уличной температуры · вымышленные люди и данные" width="360"><br><sub>Время нагрева в зависимости от уличной температуры</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-heatmap.png?v=20261222" alt="Когда греет каждая комната, час за часом · вымышленные люди и данные" width="360"><br><sub>Когда греет каждая комната, час за часом</sub></td>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-devices.png?v=20261222" alt="Влажность и риск плесени, каждое устройство с его батареей · вымышленные люди и данные" width="360"><br><sub>Влажность и риск плесени, каждое устройство с его батареей</sub></td>
  </tr>
</table>

<table>
  <tr>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-rooms.png?v=20261222" alt="На телефоне · вымышленные люди и данные" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-room.png?v=20261222" alt="На телефоне · вымышленные люди и данные" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-schedule.png?v=20261222" alt="На телефоне · вымышленные люди и данные" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-heatmap.png?v=20261222" alt="На телефоне · вымышленные люди и данные" width="180"></td>
  </tr>
</table>

<p align="center"><sub>На телефоне · вымышленные люди и данные</sub></p>

## Начало работы

[![Откройте Home Assistant и добавьте этот репозиторий](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=sandreialexandru&repository=Smart-Heating-Control&category=integration)

1. **Установите** из **Marketplace** (**Настройки → Marketplace**, Home
   Assistant 2026.11 или новее): найдите **Smart Heating Control** и
   установите, или откройте кнопкой выше; перезапустите Home Assistant, если
   он попросит. До 2026.11 то же самое делается в HACS, после чего нужен
   перезапуск. Без них скопируйте `custom_components/advanced_climate` в
   `config/custom_components` и перезапустите.
2. **Добавьте дом**: **Настройки → Устройства и службы → Добавить
   интеграцию → Smart Heating Control**, или этой кнопкой:

   [![Откройте Home Assistant и добавьте Smart Heating Control](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=advanced_climate)

   Выберите людей и термостат, который греет дом, — для дома с одним
   термостатом на этом всё.
3. **Добавьте комнаты** (необязательно) с их собственными клапанами или
   термостатами на странице интеграции и поместите карточку на панель.

Нужен Home Assistant **2026.6.0** или новее.

<a href="https://github.com/sandreialexandru/Smart-Heating-Control/blob/main/docs/configurator.html"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/configurator.png?v=20261222" alt="Конфигуратор: каждый выбор объяснён, с тем, что он меняет, и примером" width="420" align="right"></a>

**Не знаете, что выбрать?**
[Интерактивный конфигуратор](https://github.com/sandreialexandru/Smart-Heating-Control/blob/main/docs/configurator.html)
(на английском или румынском) начинает с того, чем отапливается ваш дом, и
заполняет подходящие ответы, проводит через каждую форму, объясняет каждый
выбор — что он меняет, с примером, — и в конце даёт сводку того, что нужно
настроить, и найденных проблем (например, одно устройство в двух ролях).
Скачайте файл и откройте его в браузере.

<br clear="right">

## Документация

Документация есть на английском и румынском.

| Документ | О чём он |
|---|---|
| [Руководство](docs/guide/README.md) | Шаг за шагом, простыми словами: каждая настройка, каждый вид отопления, примеры |
| [Проверено с](docs/tested-with.md) | Устройства, подтверждённые пользователями |
| [Как интеграция учится](docs/learning.md) | Модель комнаты, с разобранными примерами и симуляциями |
| [Справочник](docs/reference.md) | Каждое правило, датчик, атрибут, служба и параметр карточки, в технических деталях |
| [Спецификация](docs/SPEC.md) | Полная спецификация |
| [Изменения](CHANGELOG.md) | Что изменилось, от версии к версии |

## Вопросы и идеи

- Вопрос о настройке: в [обсуждениях Q&A](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/q-a).
- Идея или пожелание: в [обсуждениях Ideas](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/ideas), где другие могут голосовать. Как принимаются решения о пожеланиях: [CONTRIBUTING](CONTRIBUTING.md).
- Ошибка: [issue](https://github.com/sandreialexandru/Smart-Heating-Control/issues/new/choose).
- Новые версии: в [Announcements](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/announcements).

## Переводы

Интеграция и карточка: английский (также британский английский), румынский,
немецкий, нидерландский, французский, итальянский, испанский, шведский,
датский, русский, венгерский, чешский, польский и украинский. Документация: английский и румынский.

Русские тексты новые. Что-то звучит странно или не так, как сказали бы вы?
Помогите в [этом issue](https://github.com/sandreialexandru/Smart-Heating-Control/issues/12).

## Поддержка

Если Smart Heating Control вам полезен, вы можете угостить меня кофе на
[Ko-fi](https://ko-fi.com/sandreialexandru). Спасибо!

## Лицензия

MIT
