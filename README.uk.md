<img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/custom_components/advanced_climate/brand/icon@2x.png" alt="Smart Heating Control" width="128" align="right">

# Smart Heating Control

[English](README.md) | [Română](README.ro.md) | [Deutsch](README.de.md) | [Nederlands](README.nl.md) | [Français](README.fr.md) | [Italiano](README.it.md) | [Español](README.es.md) | [Svenska](README.sv.md) | [Dansk](README.da.md) | [Русский](README.ru.md) | [Magyar](README.hu.md) | [Čeština](README.cs.md) | [Polski](README.pl.md) | **Українська**

[![Home Assistant Marketplace Default](https://img.shields.io/badge/Home%20Assistant%20Marketplace-Default-41BDF5.svg?logo=homeassistant&logoColor=white)](https://hacs.xyz/)
[![Validate](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/validate.yml/badge.svg)](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/validate.yml)
[![Tests](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/tests.yml/badge.svg)](https://github.com/sandreialexandru/Smart-Heating-Control/actions/workflows/tests.yml)

**Подобається Smart Heating Control? Підтримайте його розвиток:**

<a href="https://ko-fi.com/sandreialexandru"><img src="https://ko-fi.com/img/githubbutton_sm.svg" alt="Підтримати на Ko-fi" height="44"></a>

**Опалення для Home Assistant, яке знає, хто вдома, вивчає, як нагрівається
кожна кімната, і пояснює, чому робить те, що робить.**

Тепло, коли ви повертаєтеся додому, прохолодніше, коли нікого немає, жодного
опалення при відчиненому вікні і жодних правил, які треба писати. Працює з
тим, що у вас уже є: Generic Thermostat, термоголовки (TRV), розумні
термостати або звичайне реле.

<p align="center"><a href="https://sandreialexandru.github.io/Smart-Heating-Control/images/card-demo.mp4"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-demo.gif?v=20261222" alt="Картка в роботі · вигадані люди й дані" width="440"></a></p>

<p align="center"><sub>Картка в роботі · вигадані люди й дані · <a href="https://sandreialexandru.github.io/Smart-Heating-Control/images/card-demo.mp4">відео в кращій якості</a></sub></p>

## Що воно робить

**Знає, хто вдома.** Кожна людина або *вдома*, або *поруч* (десь у вашому
місті), або *далеко*. Будинок гріє для тих, хто в ньому, тримає *eco*, поки
ви лише поруч, переходить на *away*, коли всі далеко, а з Proximity
(рекомендовано, з напрямком руху) або датчиком часу в дорозі знову починає
гріти, коли хтось повертається.

**Сам вивчає кожну кімнату.** Кожна кімната дізнається, як швидко вона
нагрівається, як охолоджується, як повільно реагують її радіатори чи тепла
підлога, скільки більше дає котел з погодозалежною кривою в мороз і, з
погодною сутністю, наскільки її гріє сонце. Потім вона починає гріти рівно
настільки заздалегідь, щоб було тепло вчасно, і зупиняється раніше, коли в
кімнаті й так буде комфортно. Нічого не треба налаштовувати: кімнаті потрібна
приблизно доба, 4 години з опаленням і 4 без.

**Розклади під ваш тиждень.** Профілі для робочих днів, вихідних, окремих
днів або свят (з інтеграції Workday), календар, що вибирає профіль дня, або
наявний помічник Schedule. Редагуються в картці перетягуванням часу.

**Відчинені вікна й ручні зміни під контролем.** Датчик вікна або різке
падіння температури зменшує опалення; сусідні кімнати можуть зробити те саме.
Поверніть термостат вручну, і зміна триматиметься стільки, скільки ви
вибрали, а потім повернеться розклад.

**Зважає на погоду.** Вимикає опалення, коли надворі тепло (також за
прогнозом), тримає опалювальний сезон, додає тепла в сильний мороз і знижує
температуру в сонячній кімнаті.

**Енергія.** Запускає котел, лише коли кімнаті це потрібно, враховує
динамічний тариф або надлишок сонячної енергії, перемикається на друге
джерело тепла (тепловий насос, поки світить сонце, котел, коли дуже холодно) і
рахує час опалення за день, тиждень або місяць.

**Безпечно.** Завжди захист від замерзання, максимальна температура, кожна
команда перевіряється й надсилається знову, якщо не дійшла, сповіщення про
відчинені вікна, недоступні пристрої, слабкі батареї та **ризик плісняви**
біля найхолоднішої стіни, а також щотижневе тренування клапанів TRV.

**Пояснює себе.** Кожна кімната має датчик *Рішення* з правилом, яке
спрацювало, і причиною, подію при кожній зміні та діагностику з останніми 100
рішеннями.

**Підходить до вашого дому.** Generic Thermostat (вибирається лише пресет;
ваш термостат працює як раніше), термоголовки з калібруванням за кімнатним
датчиком, інші термостати, реле. °C або °F для будинку. Англійською,
румунською, німецькою, нідерландською, французькою, італійською, іспанською,
шведською, данською, російською, угорською, чеською, польською та
українською.

## Картка

Картка Lovelace постачається з інтеграцією і сама додається до ресурсів
дашборду.

<table>
  <tr>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-hero.png?v=20261222" alt="Будинок з мешканцями, режимом і кнопками, відкрита кімната та інші згорнуті" width="360"><br><sub>Будинок і його кімнати</sub></td>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-details.png?v=20261222" alt="Подробиці кімнати: температури, вологість, наступна оптимальна зупинка і те, що кімната вивчила" width="360"><br><sub>Що вивчила кімната</sub></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-chart.png?v=20261222" alt="Графік: температура, ціль, опалення, зовнішня температура і прогнозована температура" width="720"><br><sub>7 днів історії та наступні 12 годин, з температурою, яку очікує кімната</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-light.png?v=20261222" alt="Ручна зміна з відкритим розділом Тимчасово встановити, світла тема" width="360"><br><sub>Рівень або температура на якийсь час</sub></td>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/card-compact.png?v=20261222" alt="Компактна картка: одна плитка на кімнату" width="360"><br><sub>Компактно: одна плитка на кімнату</sub></td>
  </tr>
</table>

```yaml
type: custom:smart-heating-control-card
```

У кутку відкрита кімната може показувати фото і світло залежно від
температури, від синього до помаранчевого (обидва типово вимкнені).

Кожну частину можна сховати; параметри є в [посібнику](docs/guide/10-card.md).

## Панель

Окрема сторінка на бічній панелі, **SHC**, для кожного користувача: увесь
будинок на одному екрані, розклад кожної кімнати на тиждень уперед (копіюється
в інші кімнати одним дотиком), статистика (час опалення й температури за
день, тиждень або місяць, і коли кожна кімната гріє, година за годиною),
історія рішень і сповіщень з поточними сповіщеннями вгорі, вологість кімнат з
ризиком плісняви та кожен пристрій кімнат з його батареєю. Нічого не треба
налаштовувати; подробиці в [посібнику](docs/guide/13-panel.md).

<table>
  <tr>
    <td colspan="2" align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-rooms.png?v=20261222" alt="Увесь будинок на одному екрані, кімнати за поверхами · вигадані люди й дані" width="720"><br><sub>Увесь будинок на одному екрані, кімнати за поверхами</sub></td>
  </tr>
  <tr>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-schedule.png?v=20261222" alt="Тиждень уперед для кожної кімнати, з календарем · вигадані люди й дані" width="360"><br><sub>Тиждень уперед для кожної кімнати, з календарем</sub></td>
    <td align="center" width="50%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-stats.png?v=20261222" alt="Час опалення залежно від зовнішньої температури · вигадані люди й дані" width="360"><br><sub>Час опалення залежно від зовнішньої температури</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-heatmap.png?v=20261222" alt="Коли кожна кімната гріє, година за годиною · вигадані люди й дані" width="360"><br><sub>Коли кожна кімната гріє, година за годиною</sub></td>
    <td align="center"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/panel-devices.png?v=20261222" alt="Вологість і ризик плісняви, кожен пристрій з батареєю · вигадані люди й дані" width="360"><br><sub>Вологість і ризик плісняви, кожен пристрій з батареєю</sub></td>
  </tr>
</table>

<table>
  <tr>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-rooms.png?v=20261222" alt="На телефоні · вигадані люди й дані" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-room.png?v=20261222" alt="На телефоні · вигадані люди й дані" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-schedule.png?v=20261222" alt="На телефоні · вигадані люди й дані" width="180"></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/phone-heatmap.png?v=20261222" alt="На телефоні · вигадані люди й дані" width="180"></td>
  </tr>
</table>

<p align="center"><sub>На телефоні · вигадані люди й дані</sub></p>

## Початок роботи

[![Open your Home Assistant and add this repository](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=sandreialexandru&repository=Smart-Heating-Control&category=integration)

1. **Встановіть** з **Marketplace** (**Налаштування → Marketplace**, Home
   Assistant 2026.11 або новіший): знайдіть **Smart Heating Control** і
   встановіть або відкрийте кнопкою вище; перезапустіть Home Assistant, якщо
   він попросить. До 2026.11 те саме робиться в HACS, потім перезапуск. Без
   жодного з них скопіюйте `custom_components/advanced_climate` у
   `config/custom_components` і перезапустіть.
2. **Додайте будинок**: **Налаштування → Пристрої та служби → Додати
   інтеграцію → Smart Heating Control** або цією кнопкою:

   [![Open your Home Assistant and add Smart Heating Control](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=advanced_climate)

   Виберіть людей і термостат, який гріє будинок, і для будинку з одним
   термостатом усе готово.
3. **Додайте кімнати** (необов'язково) з їхніми власними клапанами чи
   термостатами, зі сторінки інтеграції, і розмістіть картку на дашборді.

Потрібен Home Assistant **2026.6.0** або новіший.

<a href="https://github.com/sandreialexandru/Smart-Heating-Control/blob/main/docs/configurator.html"><img src="https://raw.githubusercontent.com/sandreialexandru/Smart-Heating-Control/main/docs/images/configurator.png?v=20261222" alt="Конфігуратор: кожен вибір пояснено, що він змінює, з прикладом" width="420" align="right"></a>

**Не знаєте, що вибрати?** [Інтерактивний конфігуратор](https://github.com/sandreialexandru/Smart-Heating-Control/blob/main/docs/configurator.html)
починає з того, що гріє ваш дім, і заповнює відповідні відповіді, потім
проходить кожну форму, англійською або румунською, пояснює кожен вибір, що він
змінює, з прикладом, і наприкінці підсумовує, що налаштувати, та проблеми, які
він знайшов (наприклад, один пристрій у двох ролях). Завантажте файл і
відкрийте його в браузері.

<br clear="right">

## Документація

Документація англійською та румунською.

| Документ | Про що |
|---|---|
| [Посібник](docs/guide/README.md) | Крок за кроком, простими словами: кожне налаштування, кожен вид опалення, приклади |
| [Перевірені пристрої](docs/tested-with.md) | Опалювальні пристрої, перевірені з SHC |
| [Як інтеграція навчається](docs/learning.md) | Модель кімнати, з розрахованими прикладами та симуляціями |
| [Довідник](docs/reference.md) | Кожне правило, датчик, атрибут, служба і параметр картки, з технічними подробицями |
| [Специфікація](docs/SPEC.md) | Повна специфікація |
| [Зміни](CHANGELOG.md) | Що змінилося, версія за версією |

## Питання та ідеї

- Питання про налаштування: в [обговореннях Q&A](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/q-a).
- Ідея або запит на функцію: в [обговореннях Ideas](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/ideas), де інші можуть голосувати. Як ухвалюються рішення: [CONTRIBUTING](CONTRIBUTING.md).
- Помилка: [issue](https://github.com/sandreialexandru/Smart-Heating-Control/issues/new/choose).
- Нові версії: в [Announcements](https://github.com/sandreialexandru/Smart-Heating-Control/discussions/categories/announcements).

## Переклади

Інтеграція та картка: англійська (також британська), румунська, німецька,
нідерландська, французька, італійська, іспанська, шведська, данська,
російська, угорська, чеська, польська та українська. Документація: англійська
та румунська.

Українські тексти нові. Щось звучить дивно або ви сказали б інакше? Напишіть
[у цьому issue](https://github.com/sandreialexandru/Smart-Heating-Control/issues/12).

## Підтримка

Якщо Smart Heating Control вам корисний, ви можете пригостити мене кавою на
[Ko-fi](https://ko-fi.com/sandreialexandru). Дякую!

## Ліцензія

MIT
