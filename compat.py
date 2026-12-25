"""Кроссплатформенные мелочи: UTF-8 в stdout/stderr.

На Windows при перенаправлении вывода в файл или пайп Python берёт кодировку локали
(cp1251/cp866), и печать русского текста и символов вроде «→» падает. Импорт этого модуля
переключает потоки на UTF-8 с заменой непечатаемых символов.
"""
import sys


def utf8_stdio():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


utf8_stdio()
