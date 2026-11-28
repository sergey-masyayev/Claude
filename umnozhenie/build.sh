#!/bin/sh
# Копирует страницу umnozhenie.html в Android-приложение, добавляя полный HTML-каркас
cd "$(dirname "$0")"
{ printf '<!doctype html>\n<html lang="ru">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n<style>:root{color-scheme:light}body{margin:0}[hidden]{display:none!important}</style>\n</head>\n<body>\n'; cat umnozhenie.html; printf '\n</body>\n</html>\n'; } > android/app/src/main/assets/index.html
