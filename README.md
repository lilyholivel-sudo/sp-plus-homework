# Скрепыш++

Программа обходит папку, извлекает метаданные файлов и сохраняет их в одну таблицу SQLite. По умолчанию обрабатывается набор в [`data/original/`](data/original/).

## Возможности

- Сбор общих свойств: путь, расширение, размер, время изменения и создания файла.
- Извлечение свойств форматов из таблицы ниже с помощью готовых библиотек.
- Полное обновление таблицы при каждом запуске; ошибки чтения отдельного файла записываются в `metadata_error`.
- Выбор входной папки и файла базы через аргументы командной строки.

## Поддерживаемые форматы

| Группа | Расширения | Примеры метаданных |
| --- | --- | --- |
| Изображения | JPG, JPEG, PNG, GIF, WebP, BMP | Размеры, режим цвета, кадры, EXIF |
| Видео | MP4, MKV, MOV, AVI, WebM, MPG, MPEG | Длительность, разрешение, кодеки, битрейт |
| Аудио | WAV | Длительность, кодек, каналы, частота дискретизации |
| Офисные файлы | DOCX, XLSX, PPTX | Автор, заголовок, количество абзацев, листов или слайдов |
| Текст | TXT, RTF | Кодировка, символы, слова, строки |
| Документы | PDF | Страницы, размеры страницы, свойства документа |
| Веб-страницы | HTML, HTM | Заголовок, язык, ссылки, изображения, метатеги |

Для других расширений сохраняются общие свойства файла.

## Требования и установка

Проверено на Python 3.13 и Windows. Зависимости перечислены в [`requirements.txt`](requirements.txt):

```powershell
pip install -r requirements.txt
```

## Быстрый запуск

Из корня репозитория:

```powershell
python sp.py
python sp.py --input data/samples
python sp.py --input data/samples --output output/test.sqlite3
python sp.py --help
```

Первый запуск обрабатывает 2783 файла из `data/original/` и записывает результат в `output/sp.sqlite3`. Пример вывода (время и абсолютный путь зависят от компьютера):

```text
Итого обработано: 2783 файлов.
Время работы: 3.09 секунд.
База данных: C:\путь\sp-plus-homework\output\sp.sqlite3
```

Запуск с `--input data/samples` без `--output` заменит эту базу результатом для 16 примеров. Чтобы сохранить оба результата, используйте отдельный `--output`.

## Собственные файлы

Укажите папку и, при необходимости, другой файл базы:

```powershell
python sp.py --input "C:\путь\к\моим_файлам" --output output/my-files.sqlite3
```

Папка для базы создаётся автоматически. Повторный запуск с тем же `--output` полностью заменит прежние записи.

## Структура проекта

```text
sp-plus-homework/
├── src/                    # Извлечение метаданных и работа с базой
│   ├── __init__.py
│   ├── info.py
│   ├── letopis.py
│   ├── settings.py
│   └── vseved.py
├── data/
│   ├── original/           # Присланный набор: 2783 файла
│   └── samples/            # 16 примеров форматов из задания
├── output/
│   └── sp.sqlite3          # Результат обработки original/
├── tests/
│   └── test_letopis.py
├── .gitattributes
├── .gitignore
├── README.md
├── requirements.txt
└── sp.py                   # Точка входа
```

Основные файлы: [`sp.py`](sp.py), [`src/letopis.py`](src/letopis.py), [`src/info.py`](src/info.py), [`src/settings.py`](src/settings.py), [`tests/test_letopis.py`](tests/test_letopis.py).

## Как работает Летописец

[`Vseved`](src/vseved.py) перечисляет файлы. [`Letopis`](src/letopis.py) добавляет общие свойства и вызывает подходящую функцию из [`info.py`](src/info.py). Затем в одной транзакции пересоздаёт таблицу `letopis` и записывает по строке на файл. Контроллер [`sp.py`](sp.py) разбирает аргументы и запускает Летописца.

## База SQLite

В `output/sp.sqlite3` находится одна таблица `letopis`. `path` — уникальный путь относительно входной папки. Общие столбцы заполнены у всех файлов; неприменимые к формату поля содержат `NULL`. Подробные свойства некоторых форматов хранятся в столбцах `metadata_json` и `exif_json`.

Примеры запросов в любой программе для SQLite:

```sql
SELECT COUNT(*) FROM letopis;
SELECT ext, COUNT(*) FROM letopis GROUP BY ext ORDER BY ext;
SELECT path, width, height FROM letopis WHERE ext = 'jpg' LIMIT 10;
SELECT path, metadata_error FROM letopis WHERE metadata_error IS NOT NULL;
```

## Тесты

```powershell
python -m unittest discover -s tests -v
```

Тесты проверяют 16 форматов в `data/samples/`, обновление и удаление записей при повторном запуске, создание папки базы и аргументы командной строки.

## Библиотеки

| Библиотека | Назначение |
| --- | --- |
| Pillow | Изображения и EXIF |
| pymediainfo | Видео и WAV |
| python-docx, openpyxl, python-pptx | DOCX, XLSX, PPTX |
| pypdf | PDF |
| Beautiful Soup | HTML |
| striprtf, charset-normalizer | RTF и кодировки TXT |

Для SQLite и аргументов запуска используются стандартные модули Python `sqlite3` и `argparse`.
