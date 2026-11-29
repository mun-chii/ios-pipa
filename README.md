# ios-pipa, ветка `ipados-17`: iPadOS 17.7.11 на Xiaomi Pad 6

> [!WARNING]
> **Эта ветка пока не собирается в загрузочный образ и не запускалась на устройстве.**
> Рабочий порт (iPadOS 16.7.16) остаётся в ветке `main`.
> Прошивка образа iPadOS 17 в `userdata` сотрёт и Android, и установленный корень iPadOS 16.

Основа: [BxiiDN/UniXNU-pipa](https://github.com/BxiiDN/UniXNU-pipa), история коммитов сохранена.
Прежнее описание: [docs/README-BxiiDN.md](docs/README-BxiiDN.md). Это не самостоятельный порт, а файлы устройства для
фреймворка [UniXNU](https://github.com/UniXNU/UniXNU).

## Кто что проверял на железе

Всё это заявления авторов репозиториев. В рамках этой ветки на устройстве не проверялось ничего.

| Проект | iPadOS | Что заявлено |
| --- | --- | --- |
| ветка `main` | 16.7.16 | Загрузка, интерфейс, тач на CSOT, Wi-Fi, Metal (нестабильно) |
| [xVanTuring/UniXNU-pipa](https://github.com/xVanTuring/UniXNU-pipa) | 17.7.11 | На модифицированном планшете с 16 ГБ: домашний экран, 8 ядер, тач (прошивка `tm`), кнопки, Metal на Adreno 650, 40–54 кадр/с при листании; артефакты скруглённых углов и редкие остановки render server |
| [BxiiDN/UniXNU-pipa](https://github.com/BxiiDN/UniXNU-pipa) | 17.7.11 | Переработка под новую структуру UniXNU, не запускалась |
| [EsaiJJ/UniXNU-pipa](https://github.com/EsaiJJ/UniXNU-pipa) | 17.7.11 | Форк BxiiDN: замеры планшета 8 ГБ / 256 ГБ с панелью CSOT |

Звук и датчики не реализованы ни в одном из этих проектов (по их описаниям и вашему опыту с `main`).
Регулировки яркости в этой ветке тоже нет.

## Что изменено относительно BxiiDN

| Изменение | Зачем |
| --- | --- |
| `unixnu.pin`: UniXNU `62f203c` | С UniXNU `4765758` (29.11.2026) два патча платы не накладываются. Коммит `4a41c7e` переименовал boot-аргументы (убрал префикс `sheng-`), и старые имена из `board.toml` новый код не читает. На `62f203c` накладываются все 65 патчей XNU |
| `scripts/check-unixnu.py` и workflow `unixnu-check` | Проверяют версию UniXNU, все патчи и наличие скриптов сборки |
| `scripts/configure-pipa.py` | Карта памяти 8/16 ГБ, граница `userdata`, панель тача |
| Прошивка тача `csot` или `tm` (`package/TouchPanel.txt`) | BxiiDN всегда берёт `tm`; в `main` проверена панель CSOT. Идея и замеры CSOT взяты у EsaiJJ. По умолчанию остаётся `tm` |
| `package/NativeBattery.cpp` | Возвращён разбор заряда и температуры из xVanTuring. Эвристика BxiiDN могла при реальных ≤5 % показать по напряжению заметно больше, а температуры ниже 5 °C отбрасывала |
| CI | Убраны `build.yml` (клонировал чужой репозиторий и не собирал ядро) и `porting-record.yml` (брал инструменты из UniXNU `main`) |

## Что мешает сборке

1. **Нет `scripts/build-verified-root-key.py`.** `board.toml` вызывает его для `libVerifiedRootKey.a`. Я не нашёл его
   в истории UniXNU, в BxiiDN и xVanTuring `UniXNU-pipa`, в xVanTuring `UniXNU-tb128fu` (там он только упоминается).
   Репозиторий Riceneeder/UniXNU-tb128fu клонировать не удалось.
2. **Чужой ключ подписи.** Параметр `--pin 70a5ea34…` задаёт открытый ключ владельца образа. Для своего образа нужны
   свой ключ (`scripts/make-root-policies.py` в UniXNU), свои подписанные политики разделов и таблицы хешей в
   `userdata`.

Что уже известно о недостающей части: UFS-драйвер ссылается на `verified_root_key` (395 байт),
`verified_root_policies` и `verified_root_policy_count` (`drivers/ShengUfs`); есть исходники
`kits/VerifiedRoot` с крипто-адаптером `vr_xnu_crypto`. Генерацию массива ключа показывает
`scripts/build-sheng-source-storage.py` в UniXNU. Полный список символов и формат политик в `userdata` ещё нужно
подтвердить сборкой. Самый короткий путь: попросить скрипт у xVanTuring.

Что не проверено: компиляция ядра и драйверов, UEFI-прошивка, образ `userdata`, загрузка.
UFS-драйвер BxiiDN (`ShengUfs`) сильно отличается от `PipaUfs`, с которым запускался порт xVanTuring.
При проблемах с накопителем сравнивать нужно с ним.

## Проверить ветку

Нужны Python 3.11+, git и доступ к GitHub. Из каталога, где лежит этот репозиторий:

```sh
git clone https://github.com/UniXNU/UniXNU
git -C UniXNU checkout "$(cat ios-pipa/unixnu.pin)"
git -C UniXNU submodule update --init --recursive
cd UniXNU
./unixnu defconfig pipa_defconfig -D ../ios-pipa
./unixnu fetch
python3 ../ios-pipa/scripts/check-unixnu.py .
```

Сейчас ожидается: `65/65 apply`, затем `BLOCKER ... build-verified-root-key.py` и код выхода 2.

## Настроить под свой планшет

Значения по умолчанию взяты от чужого планшета (16 ГБ, 128 ГБ, панель `tm`).
**Неверная граница `userdata` может привести к записи за пределы раздела.**

### Узнать параметры планшета

В Android через `adb`; для части команд может понадобиться root.

```sh
adb shell ls -l /dev/block/by-name/userdata        # имя раздела, например sda34
adb shell cat /sys/class/block/sda34/start         # в секторах по 512 байт
adb shell cat /sys/class/block/sda34/size          # в секторах по 512 байт
adb shell 'xxd /proc/device-tree/memory*/reg'      # банки памяти
adb shell cat /proc/cmdline                        # имя панели: m82_42... или m82_36...
```

* `first_lba = start / 8`; должно совпасть с `0x293000` из `board.toml`. Если не совпало, не продолжайте.
* `last_lba = (start + size) / 8 - 1`.
* Панель `m82_42_02_0b`: `csot`; панель `m82_36_02_0a`: `tm`.
* Банки памяти сравните с таблицей `MAPS` в `scripts/configure-pipa.py`. Для 6 ГБ замеров нет.

```sh
python3 scripts/configure-pipa.py --ddr 8 --userdata-last-lba <ваш last_lba> --panel csot --dry-run
# если вывод верный, повторить без --dry-run
python3 scripts/check-pipa-board.py --ddr-gb 8 --storage-gb 256
```

Проприетарные прошивки (GPU, тач) в репозиторий не входят, см. `proprietary-files.txt`.

## Перед первой загрузкой

* Сделайте резервную копию и проверьте способ вернуться в Android.
* UEFI-образ пробуйте через `fastboot boot`, без прошивки в слот. Но корень iPadOS всё равно требует
  записи в `userdata`, а ядро пишет в этот раздел.
* Патч `pipa-appsync-and-sandbox-wildcard` по умолчанию включает AppSync, который ослабляет проверку подписи
  приложений. Отключение: boot-аргумент `appsync=0` (на устройстве не проверялось).

## Что делать дальше

1. Получить или восстановить `build-verified-root-key.py` и собрать ядро (macOS с Xcode либо Linux-тулчейн UniXNU).
2. Яркость: в `main` есть `tools/patch_xnu_ktz8866.py`. Это бинарный патч конкретного ядра iOS 16, перенести его
   напрямую нельзя, и работает ли он, мне неизвестно. Из него можно взять данные для нового драйвера: KTZ8866, адрес
   I2C `0x11`, QUP SE11 `0xa8c000`, GPIO 60/61; регистры `0x04` (младшие 3 бита), `0x05` (старшие 8 бит),
   `0x08` (`0x5f` включить, `0x1f` выключить).
3. Wi-Fi: в `main` он работает с board-файлом `bd_m82.elf`; здесь код Wi-Fi другой и выключен по умолчанию.

## Авторы и лицензии

BxiiDN, Myst1cH3r0, xVanTuring, EsaiJJ и проект UniXNU. Лицензии: [LICENSE](LICENSE) и файлы `LICENSE`
в каталогах компонентов.
