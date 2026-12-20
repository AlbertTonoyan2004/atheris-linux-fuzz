# Atheris в Linux: экспериментальный стенд

Автор: Тоноян Альберт Каренович, ИУ8-91.
Руководитель: Д. В. Ефанов.
Курсовая работа по дисциплине «Защита в операционных системах».

Проект сравнивает Atheris (coverage-guided) и независимые случайные мутации без обратной связи на двух локальных целях: учебном парсере записей и функции idna.decode. Отдельно проверяется обнаружение заранее предусмотренного дефекта в учебном парсере. Новая уязвимость IDNA не заявляется. Код работает локально, сетевые обращения не выполняются.

## 1. Подготовка Linux

Требуется Linux x86_64 с Python 3.12 и pip (например, Ubuntu с Python 3.12 или Debian с установленным CPython 3.12). На Ubuntu 24.04:

```bash
sudo apt update
sudo apt install python3 python3-venv git unzip
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
```

Зависимости зафиксированы в requirements.txt. Изученные версии: Atheris 3.1.0, coverage.py 7.10.7, IDNA 3.10, Radon 6.0.1. Установку выполняйте без прав root внутри venv. Окружение venv изолирует зависимости, но не права процесса: запускайте тесты в локальной выделенной среде без секретов, без внешнего сетевого доступа и от непривилегированного пользователя.

## 2. Запуск всех опытов

```bash
python bench.py --output runs --runs 10000 --seeds 11 23 47
```

В каждом из 30 независимых процессов используется новая копия исходного корпуса. При повторном запуске укажите пустой каталог, например `runs/repeat` (вложенный каталог можно использовать, если он ещё не существует). Фиксированы seed, максимальный размер входа (64 байта), бюджет вызовов (10000). Для Atheris установлен тайм-аут 3 с/вход и RSS-лимит 1024 МБ, общий тайм-аут процесса — 120 с для обоих вариантов. Каждый одиночный процесс запускается последовательно.

- `coverage`: отдельный прогон с coverage.py и --branch; метрики для targets.py или idna/core.py.
- `speed`: отдельный прогон без coverage.py; количество вызовов в секунду считается по времени в worker от первого вызова до завершения.
- `finding`: намеренный дефект только в учебном парсере; запись первого неожиданного исключения.

Файлы `runs/metrics.csv`, environment.json и каталоги отдельных запусков содержат логи, покрытие и данные о сбоях. Сохранённые в `results/` результаты получены в Debian 13, Linux x86_64, CPython 3.12.16; время и покрытие могут отличаться при повторе. Ноль найденных сбоев не доказывает безопасность.

## 3. Одиночный запуск и отчёт покрытия

Не передавайте исходный каталог corpus напрямую: Atheris добавляет в него новые входы.
```bash
mkdir -p runs/single-record
cp -r corpus/record runs/single-record/corpus
COVERAGE_FILE=runs/single-record/.coverage python -m coverage run --branch --include='*/targets.py' worker.py atheris record runs/single-record/corpus runs/single-record --seed 11 --runs 10000
COVERAGE_FILE=runs/single-record/.coverage python -m coverage report -m
COVERAGE_FILE=runs/single-record/.coverage python -m coverage html -d runs/single-record/htmlcov
```
Откройте runs/single-record/htmlcov/index.html локально. Для IDNA подставьте `idna` вместо `record`, другой рабочий каталог и `--include='*/idna/core.py'`. В логе libFuzzer значения cov/ft отражают внутренние признаки, а не проценты покрытия. При слишком коротких прогонах exec/s иногда равен 0 из-за округления времени; используйте metrics.csv.

## 4. Повтор сбоя и проверка исправления

```bash
python -m unittest -v test_targets.TargetTests.test_regression
python -m radon cc targets.py idna_target.py -s
python -m radon mi targets.py idna_target.py -s
```

При наличии сохранённого finding.bin его можно проверить:
```bash
python - <<'PY'
from pathlib import Path
from targets import parse_record
data = Path('results/raw/bug-finding-atheris-11/finding.bin').read_bytes()
for fixed in (False, True):
    try:
        print(parse_record(data, fixed=fixed))
    except Exception as exc:
        print(fixed, type(exc).__name__, str(exc))
PY
```
Ожидается ZeroDivisionError для дефектного варианта и штатный ValueError для исправленного.

## 5. Загрузка на GitHub

Распакуйте архив и откройте терминал в папке atheris-linux-fuzz. Войдите в GitHub, нажмите New repository и введите имя **atheris-linux-fuzz**. Создайте пустой репозиторий (не добавляйте автоматически README, .gitignore или лицензию, поскольку эти файлы могут различаться в локальной и удалённой истории). Выберите публичный или приватный доступ в соответствии с требованиями кафедры. Проверьте содержимое перед публикацией: не публикуйте личные данные, токены, конфигурации с паролями и лишние файлы.

```bash
git init
git branch -M main
git add .
git status
git commit -m "Initial Atheris fuzzing benchmark"
git remote add origin https://github.com/AlbertTonoyan2004/atheris-linux-fuzz.git
git push -u origin main
```

Если Git требует авторство, задайте имя и email своего аккаунта через `git config user.name` и `git config user.email`. При запросе авторизации используйте GitHub CLI (`gh auth login`) или настроенный credential manager/SSH; пароль GitHub не используется для HTTPS push. Не помещайте токен в файлы. Если origin уже существует, выполните `git remote -v` и проверьте адрес перед сменой.

Проверьте страницу https://github.com/AlbertTonoyan2004/atheris-linux-fuzz только после создания и загрузки. Ссылка не считается действующей до публикации. В README уже есть описание проекта; папка results содержит проверяемые измерения. Для следующих изменений:

```bash
git add .
git commit -m "Update experiment results"
git push
```

## Структура

- targets.py — учебный парсер и обёртка;
- idna_target.py — обёртка IDNA;
- worker.py — обработка одного входа и два режима генерации;
- bench.py — запуск серии и сбор метрик;
- test_targets.py — проверка ожидаемого поведения и исправления;
- corpus/ — исходные примеры;
- results/ — фактически полученные результаты, включая сырой лог и отчёты coverage.py;
- requirements.txt — версии зависимостей.

## Источники

- Google Atheris: https://github.com/google/atheris
- libFuzzer: https://llvm.org/docs/LibFuzzer.html
- Coverage.py: https://coverage.readthedocs.io/en/latest/branch.html
- IDNA: https://github.com/kjd/idna
- Radon: https://radon.readthedocs.io/en/stable/intro.html
