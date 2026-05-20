# Text Binder (Windows)

Минимальное приложение для биндов текста:
- создаете бинд `горячая клавиша -> текст`;
- приложение работает в трее;
- горячие клавиши остаются активными даже когда окно скрыто;
- бинды можно редактировать в любой момент.

## Возможности

- глобальные хоткеи;
- вставка текста в активное поле ввода;
- хранение биндов в JSON;
- включение/выключение всех биндов одной кнопкой;
- запуск и работа через системный трей.

## Запуск на любом ПК без Python

Конечному пользователю Python не нужен.

- Вы собираете `TextBinder.exe` один раз.
- Передаете файл `TextBinder.exe` на любой Windows-компьютер.
- Пользователь просто запускает `.exe`.

## Установка

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Запуск в режиме разработки

```powershell
python -m app.main
```

## Тесты

```powershell
pytest -q
```

## Сборка в .exe (PyInstaller)

```powershell
.\build_windows.ps1 -Clean
```

Готовый файл будет в `dist/TextBinder.exe`.

Альтернативно вручную:

```powershell
pyinstaller --noconfirm --clean TextBinder.spec
```

## Автосборка в GitHub Actions

В проект добавлен workflow `.github/workflows/build-windows-exe.yml`.

- Запускается вручную (`workflow_dispatch`) или на `push`.
- На выходе дает артефакт `TextBinder-windows-exe` с файлом `TextBinder.exe`.
- Этот `.exe` можно скачать и запускать на ПК без установленного Python.

## Где хранятся бинды и лог

- бинды: `%APPDATA%/TextBinder/binds.json`;
- лог: `%APPDATA%/TextBinder/app.log`.

## Примечания

- Формат хоткея: `ctrl+alt+1`, `ctrl+shift+q`, `f8` и т.д.
- Дублирующиеся хоткеи запрещены.
