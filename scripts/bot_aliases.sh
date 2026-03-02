# Алиасы для управления телеграм ботом
# Добавь это в ~/.zshrc или ~/.bash_profile
# Замени /path/to/telegram-bot/bot на свой путь

alias botstart='cd "/path/to/telegram-bot/bot" && ./scripts/start_bot.sh'
alias botstop='cd "/path/to/telegram-bot/bot" && ./scripts/stop_bot.sh'
alias botrestart='cd "/path/to/telegram-bot/bot" && ./scripts/stop_bot.sh && ./scripts/start_bot.sh'
alias botlogs='tail -f "/path/to/telegram-bot/bot/bot.log"'
