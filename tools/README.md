# Сборка страниц

- `artifact.html` — исходная страница (версия для claude.ai).
- `python3 tools/build_site.py tools/artifact.html docs/index.html` — сайт для GitHub Pages (Firebase, живой сканер).
- `python3 tools/build_app.py docs/index.html android/app/src/main/assets/index.html` — страница для Android-приложения
  (база в телефоне, живой сканер, копия базы в файл).

APK собирает GitHub Actions (`.github/workflows/android.yml`) и выкладывает в релиз `apk`.
