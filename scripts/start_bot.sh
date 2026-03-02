#!/bin/bash
# Скрипт для безопасного запуска бота

cd "$(dirname "$0")"

echo "🔍 Проверка запущенных процессов..."
EXISTING=$(pgrep -f "python.*main.py")

if [ ! -z "$EXISTING" ]; then
    echo "⚠️  Найдены запущенные процессы бота (PID: $EXISTING)"
    echo "🛑 Остановка..."
    pkill -9 -f "python.*main.py"
    sleep 2
fi

echo "✅ Запуск бота..."
source .venv/bin/activate
python main.py
