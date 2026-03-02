#!/bin/bash
# Скрипт для очистки папки downloads

cd "$(dirname "$0")"

# Активация виртуального окружения
source .venv/bin/activate

# Запуск очистки
python -m utils.cleanup delete
