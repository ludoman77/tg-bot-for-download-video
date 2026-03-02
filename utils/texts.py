TEXTS = {
    'ru': {
        'welcome': '👋 Добро пожаловать в бот для скачивания видео!\n\nВыберите язык / Choose language:',
        'choose_lang': 'Выберите язык / Choose language:',
        'lang_set': '✅ Язык установлен: {lang}\n\nФункционал:\n• Скачивание коротких видео (TikTok, YouTube Shorts, Instagram Reels) без водяных знаков\n• Скачивание длинных видео (VK, YouTube)\n• Выбор качества: 480p, 720p, 1080p\n\nТеперь используйте меню ниже!',
        'main_menu': '🏠 Главное меню',
        'short_video': '📱 Скачать короткое видео',
        'long_video': '🎥 Скачать длинное видео',
        'instruction': '📖 Инструкция',
        'support': '💬 Поддержка',
        'instruction_text': '📖 Инструкция по использованию:\n\n1. Выберите тип видео (короткое / длинное)\n2. Выберите источник\n3. Выберите качество\n4. Отправьте ссылку на видео\n\n✅ Видео будет отправлено без водяных знаков (TikTok/IG)\n⚠️ Длинные видео >10 мин скачиваются дольше\n⏰ Видео удаляется через 5 мин\n🚫 Лимит: 5 запросов / 12 часов',
        'support_text': '💬 По всем вопросам обратитесь к владельцу: @LUDOMAH777',
        'choose_source_short': 'Выберите источник короткого видео:',
        'choose_source_long': 'Выберите источник длинного видео:',
        'choose_quality': 'Выберите качество:',
        'send_link': '📎 Отправьте ссылку на видео:',
        'limit_reached': '🚫 Лимит исчерпан! 5 запросов / 12 часов. Подождите или обратитесь в поддержку.',
        'blocked': '⛔ Вы заблокированы и не можете использовать бота.',
        'wrong_type_short': '❌ Это не короткое видео (длительность >60 сек). Выберите "Длинное видео".',
        'processing': '⏳ Обрабатываем... Добавлено в очередь.',
        'long_warning': '⚠️ Видео >10 мин. Скачивание займет время!',
        'downloading': '📥 Скачиваем...',
        'uploading': '📤 Отправляем видео...',
        'error': '❌ Ошибка: {error}',
        'no_video': '❌ Видео не найдено или недоступно.',
        'admin_panel': '🔧 Админ панель',
        'stats': '📊 Статистика: {stats}',
        'broadcast': '📢 Рассылка: отправьте сообщение для всех.',
    },
    'en': {
        'welcome': '👋 Welcome to the video downloader bot!\n\nChoose language / Выберите язык:',
        'choose_lang': 'Choose language / Выберите язык:',
        'lang_set': '✅ Language set: {lang}\n\nFeatures:\n• Short videos (TikTok, YouTube Shorts, Instagram Reels) without watermarks\n• Long videos (VK, YouTube)\n• Quality: 480p, 720p, 1080p\n\nUse the menu below!',
        'main_menu': '🏠 Main menu',
        'short_video': '📱 Download short video',
        'long_video': '🎥 Download long video',
        'instruction': '📖 Instruction',
        'support': '💬 Support',
        'instruction_text': '📖 How to use:\n\n1. Choose video type (short / long)\n2. Choose source\n3. Choose quality\n4. Send video link\n\n✅ No watermarks (TikTok/IG)\n⚠️ Long videos >10 min take longer\n⏰ Video deletes in 5 min\n🚫 Limit: 5 requests / 12 hours',
        'support_text': '💬 Contact owner: @LUDOMAH777',
        'choose_source_short': 'Choose short video source:',
        'choose_source_long': 'Choose long video source:',
        'choose_quality': 'Choose quality:',
        'send_link': '📎 Send video link:',
        'limit_reached': '🚫 Limit reached! 5 requests / 12 hours. Wait or contact support.',
        'blocked': '⛔ You are blocked and cannot use the bot.',
        'wrong_type_short': '❌ Not a short video (duration >60s). Choose "Long video".',
        'processing': '⏳ Processing... Added to queue.',
        'long_warning': '⚠️ Video >10 min. Download will take time!',
        'downloading': '📥 Downloading...',
        'uploading': '📤 Uploading video...',
        'error': '❌ Error: {error}',
        'no_video': '❌ Video not found or unavailable.',
        'admin_panel': '🔧 Admin panel',
        'stats': '📊 Stats: {stats}',
        'broadcast': '📢 Broadcast: send message to all.',
    }
}

SOURCES_SHORT = {
    'ru': {'tiktok': 'TikTok', 'yt_shorts': 'YouTube Shorts', 'ig_reels': 'Instagram Reels'},
    'en': {'tiktok': 'TikTok', 'yt_shorts': 'YouTube Shorts', 'ig_reels': 'Instagram Reels'}
}

SOURCES_LONG = {
    'ru': {'vk': 'VK', 'youtube': 'YouTube'},
    'en': {'vk': 'VK', 'youtube': 'YouTube'}
}

QUALITIES = {
    'ru': {'480': '480p', '720': '720p', '1080': '1080p'},
    'en': {'480': '480p', '720': '720p', '1080': '1080p'}
}
