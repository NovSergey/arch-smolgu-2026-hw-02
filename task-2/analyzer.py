import math
import struct

WORDS = [
    0x41200000,
    0x7FC00001,
    0x41400000,
    0x7FC00002,
    0x7FC00001,
    0xFFC00001,
    0x41600000,
]


def parse_words(words: list[int]):
    records = []
    for word in words:
        if not isinstance(word, int) or isinstance(word, bool) or not (0 <= word <= 0xFFFFFFFF):
            raise ValueError(f"Некорректное 32-битное слово: {word!r}")

        sign = (word >> 31) & 1
        exp = (word >> 23) & 0xFF
        frac = word & 0x7FFFFF

        if exp == 0xFF:
            if frac == 0:
                raise ValueError(f"Встречена бесконечность (0x{word:08X}), ожидалось измерение или NaN")
            records.append(("message", sign, frac))
        else:
            value = struct.unpack(">f", struct.pack(">I", word))[0]
            records.append(("measurement", value))

    return records


def mean_measurement(records) -> float:
    values = [rec[1] for rec in records if rec[0] == "measurement"]
    if not values:
        raise ValueError("Нет успешных измерений для вычисления среднего")
    return math.fsum(values) / len(values)


def count_messages(records) -> dict:
    counts = {}
    for rec in records:
        if rec[0] == "message":
            _, sign, frac = rec
            word = (sign << 31) | (0xFF << 23) | frac
            key = f"0x{word:08X}"
            counts[key] = counts.get(key, 0) + 1
    return counts


def restore_words(records) -> list[int]:
    restored = []
    for rec in records:
        if rec[0] == "measurement":
            word = struct.unpack(">I", struct.pack(">f", rec[1]))[0]
            restored.append(word)
        elif rec[0] == "message":
            _, sign, frac = rec
            word = (sign << 31) | (0xFF << 23) | frac
            restored.append(word)
        else:
            raise ValueError(f"Неизвестный тип записи: {rec!r}")
    return restored


def main():
    records = parse_words(WORDS)
    print("Среднее:", mean_measurement(records))
    print("Сообщения:", count_messages(records))
    restored = restore_words(records)
    print("Восстановленные слова:", [f"0x{word:08X}" for word in restored])
    print("Совпадают с исходными:", restored == WORDS)


if __name__ == "__main__":
    main()
