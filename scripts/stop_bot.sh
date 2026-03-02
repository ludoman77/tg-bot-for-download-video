#!/bin/bash
# Скрипт для остановки бота

echo "🔍 Поиск процессов бота..."
EXISTING=$(pgrep -f "python.*main.py")

if [ ! -z "$EXISTING" ]; then
    echo "🛑 Остановка бота (PID: $EXISTING)..."
    pkill -9 -f "python.*main.py"
    sleep 1
    
    # Проверка что остановился
    if pgrep -f "python.*main.py" > /dev/null; then
        echo "❌ Не удалось остановить"
        exit 1
    else
        echo "✅ Бот остановлен"
    fi
else
    echo "ℹ️  Бот не запущен"
fi
