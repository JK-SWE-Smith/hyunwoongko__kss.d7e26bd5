# Copyright (C) 2021 Hyunwoong Ko <kevin.brain@kakaobrain.com> and Sang Park <sang.park@dnotitia.com>
# All rights reserved.

import math
import re

ENGLISH = "rRseEfaqQtTdwWczxvgASDFGZXCVkoiOjpuPhynbmlYUIHJKLBNM"
HANGUL = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎㅁㄴㅇㄹㅎㅋㅌㅊㅍㅏㅐㅑㅒㅓㅔㅕㅖㅗㅛㅜㅠㅡㅣㅛㅕㅑㅗㅓㅏㅣㅠㅜㅡ"
LEADS = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
VOWELS = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
TAILS = "ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ"

HANGUL_FIRST = 44032
HANGUL_LAST = 55203
VOWELS_FIRST = 28
CONSONANT_FIRST = 12593
VOWEL_LAST = 12643

ENGLISH_INDEX = (lambda en: {en[i]: i for i in range(len(en))})(ENGLISH)
HANGUL_INDEX = (lambda kr: {i: w for i, w in enumerate(kr)})(HANGUL)

CONNECTABLE_CONSONANTS = {
    'ㄱㅅ': 'ㄳ',
    'ㄴㅈ': 'ㄵ',
    'ㄴㅎ': 'ㄶ',
    'ㄹㄱ': 'ㄺ',
    'ㄹㅁ': 'ㄻ',
    'ㄹㅂ': 'ㄼ',
    'ㄹㅅ': 'ㄽ',
    'ㄹㅌ': 'ㄾ',
    'ㄹㅍ': 'ㄿ',
    'ㄹㅎ': 'ㅀ',
    'ㅂㅅ': 'ㅄ'
}

CONNECTABLE_VOWELS = {
    'ㅗㅏ': 'ㅘ',
    'ㅗㅐ': 'ㅙ',
    'ㅗㅣ': 'ㅚ',
    'ㅜㅓ': 'ㅝ',
    'ㅜㅔ': 'ㅞ',
    'ㅜㅣ': 'ㅟ',
    'ㅡㅣ': 'ㅢ'
}


def is_vowel(e):
    return [k for k, v in HANGUL_INDEX.items() if v == e][0] >= VOWELS_FIRST


def is_hangul(char):
    if len(char) > 1:
        raise Exception("`char` must be a single character.")
    return re.match("[ㄱ-ㅎㅏ-ㅣ가-힣]", char) is not None


def index_of(val, _list):
    try:
        return _list.index(val)
    except ValueError:
        return -1


def generate_hangul(*args):
    return chr(44032 + args[0][0] * 588 + args[0][1] * 28 + args[0][2] + 1)


def separate_hangul(hangul_text):
    """TODO: Implement this function"""
    result = []
    for char in hangul_text:
        code = ord(char)
        if 0xAC00 <= code <= 0xD7A3:
            lead_index = (code - 0xAC00) // 588
            vowel_index = ((code - 0xAC00) % 588) // 28
            tail_index = (code - 0xAC00) % 28
            result.append((LEADS[lead_index], VOWELS[vowel_index], TAILS[tail_index]))
        else:
            result.append(char)
    return result
