"""Логика игры «Склад-симулятор».
Здесь нет кода Telegram — только расчёты и уровни.
"""
import random
from dataclasses import dataclass


# ---------- Форматирование ----------
def rub(x):
    """5000 -> '5 000 ₽'"""
    return f"{round(x):,}".replace(",", "\u00a0") + "\u00a0₽"


def describe(batches):
    """Список закупок в виде текста."""
    lines = []
    for i, (qty, price) in enumerate(batches, start=1):
        lines.append(f"  {i}) {qty} пар по {rub(price)}")
    return "\n".join(lines)


# ---------- Методы списания ----------
def fifo(batches, qty):
    """FIFO: сначала списываем самые ранние (старые) партии."""
    total, left = 0, qty
    for q, p in batches:
        take = min(q, left)
        total += take * p
        left -= take
        if left == 0:
            break
    return total


def lifo(batches, qty):
    """LIFO: сначала списываем самые поздние партии (нужен для неверных ответов)."""
    return fifo(batches[::-1], qty)


def average(batches, qty):
    """Средневзвешенная: общая стоимость / общее количество * проданное."""
    total_qty = sum(q for q, _ in batches)
    total_cost = sum(q * p for q, p in batches)
    return total_cost / total_qty * qty


def simple_average(batches, qty):
    """Типичная ошибка: простое среднее цен без учёта количества."""
    return sum(p for _, p in batches) / len(batches) * qty


# ---------- Уровни ----------
@dataclass
class Level:
    title: str
    text: str
    options: list
    correct: int
    explanation: str


def numeric_level(title, text, correct, wrong):
    """Вопрос «посчитай число»: правильный ответ + 2 неправильных (типичные ошибки)."""
    wrong_values = []
    for value in wrong:
        if round(value) != round(correct) and round(value) not in [round(w) for w in wrong_values]:
            wrong_values.append(value)
    values = [correct] + random.sample(wrong_values, k=min(2, len(wrong_values)))
    random.shuffle(values)
    options = [rub(v) for v in values]
    return options, values.index(correct)


def build_levels():
    levels = []

    # --- Уровень 1: FIFO ---
    b = [(10, 5000), (10, 6000)]
    sold, price = 12, 9000
    c = fifo(b, sold)
    opts, idx = numeric_level("", "", c, [average(b, sold), lifo(b, sold), sold * b[-1][1]])
    levels.append(Level(
        title="Уровень 1. Метод FIFO",
        text=(
            "Вы директор магазина кроссовок.\n\n"
            f"Закупки:\n{describe(b)}\n"
            f"Продали: {sold} пар по {rub(price)}.\n\n"
            "Метод списания — <b>FIFO</b> (первым продаём то, что купили первым).\n"
            "Чему равна <b>себестоимость</b> проданных кроссовок?"
        ),
        options=opts, correct=idx,
        explanation=(
            "При FIFO сначала уходят самые первые пары.\n"
            f"10 пар × {rub(5000)} + 2 пары × {rub(6000)} = <b>{rub(c)}</b>.\n"
            f"Выручка: {sold} × {rub(price)} = {rub(sold * price)}.\n"
            f"Прибыль: {rub(sold * price)} − {rub(c)} = <b>{rub(sold * price - c)}</b>."
        ),
    ))

    # --- Уровень 2: средняя цена ---
    b = [(10, 5000), (30, 6000)]
    sold, price = 20, 9000
    c = average(b, sold)
    avg_price = c / sold
    opts, idx = numeric_level("", "", c, [fifo(b, sold), lifo(b, sold), simple_average(b, sold)])
    levels.append(Level(
        title="Уровень 2. Средняя цена",
        text=(
            "Новая партия кроссовок.\n\n"
            f"Закупки:\n{describe(b)}\n"
            f"Продали: {sold} пар по {rub(price)}.\n\n"
            "Метод списания — <b>по средней цене</b> (средневзвешенной).\n"
            "Чему равна <b>себестоимость</b> проданных кроссовок?"
        ),
        options=opts, correct=idx,
        explanation=(
            "Сначала считаем среднюю цену одной пары с учётом количества:\n"
            f"({10} × {rub(5000)} + {30} × {rub(6000)}) / {40} = {rub(avg_price)}.\n"
            f"Дальше: {sold} × {rub(avg_price)} = <b>{rub(c)}</b>.\n"
            "Важно: простое среднее цен (5 000 и 6 000) было бы ошибкой — "
            "партии разного размера."
        ),
    ))

    # --- Уровень 3: цены растут ---
    b = [(10, 5000), (10, 6000), (10, 7000)]
    sold = 15
    f_c, a_c = fifo(b, sold), average(b, sold)
    options = ["FIFO", "По средней цене", "Одинаково"]
    correct = 0 if f_c < a_c else (1 if a_c < f_c else 2)
    levels.append(Level(
        title="Уровень 3. Цены растут",
        text=(
            "Поставщик поднимает цены.\n\n"
            f"Закупки:\n{describe(b)}\n"
            f"Продали: {sold} пар по {rub(9000)}.\n\n"
            "Какой метод покажет <b>бо́льшую прибыль</b>?"
        ),
        options=options, correct=correct,
        explanation=(
            f"FIFO: себестоимость {rub(f_c)}. По средней: {rub(a_c)}.\n"
            "Когда цены растут, FIFO списывает старые <i>дешёвые</i> партии, "
            "себестоимость меньше, а <b>прибыль больше</b>.\n"
            "Метод меняет прибыль, хотя товар и продажи те же!"
        ),
    ))

    # --- Уровень 4: цены падают ---
    b = [(10, 8000), (10, 6000)]
    sold = 12
    f_c, a_c = fifo(b, sold), average(b, sold)
    correct = 0 if f_c < a_c else (1 if a_c < f_c else 2)
    levels.append(Level(
        title="Уровень 4. Цены падают",
        text=(
            "Теперь цены на кроссовки падают.\n\n"
            f"Закупки:\n{describe(b)}\n"
            f"Продали: {sold} пар по {rub(9000)}.\n\n"
            "Какой метод покажет <b>бо́льшую прибыль</b>?"
        ),
        options=options, correct=correct,
        explanation=(
            f"FIFO: себестоимость {rub(f_c)}. По средней: {rub(a_c)}.\n"
            "Когда цены падают, FIFO списывает старые <i>дорогие</i> партии, "
            "себестоимость больше, а прибыль <b>меньше</b>. "
            "Поэтому здесь выигрывает метод средней цены."
        ),
    ))

    # --- Уровень 5: недостача ---
    bought, price_in, sold = 20, 5000, 15
    book_left, real_left = bought - sold, 3
    missing = book_left - real_left
    c = missing * price_in
    opts, idx = numeric_level("", "", c, [book_left * price_in, real_left * price_in, bought * price_in])
    levels.append(Level(
        title="Уровень 5. Недостача",
        text=(
            "Инвентаризация на складе.\n\n"
            f"Купили {bought} пар по {rub(price_in)}, продали {sold}.\n"
            f"По учёту на складе должно остаться {book_left} пар, "
            f"а при пересчёте нашли только {real_left}.\n\n"
            "На какую сумму <b>недостача</b>?"
        ),
        options=opts, correct=idx,
        explanation=(
            f"Не хватает {book_left} − {real_left} = {missing} пары.\n"
            f"{missing} × {rub(price_in)} = <b>{rub(c)}</b>.\n"
            "Эту сумму нужно разобрать: найти виновных или списать в расходы."
        ),
    ))

    # --- Уровень 6: уценка ---
    left, cost, market = 10, 5000, 3500
    c = (cost - market) * left
    opts, idx = numeric_level("", "", c, [cost * left, market * left, cost * left - 1000])
    levels.append(Level(
        title="Уровень 6. Уценка",
        text=(
            "Сезон закончился, кроссовки вышли из моды.\n\n"
            f"На складе осталось {left} пар. Купили по {rub(cost)}, "
            f"а продать теперь можно только по {rub(market)}.\n\n"
            "Запасы в отчётности нельзя показывать дороже, чем за них реально "
            "можно получить.\n"
            "На сколько нужно <b>уменьшить стоимость</b> запасов?"
        ),
        options=opts, correct=idx,
        explanation=(
            f"Разница на одной паре: {rub(cost)} − {rub(market)} = {rub(cost - market)}.\n"
            f"{left} × {rub(cost - market)} = <b>{rub(c)}</b>.\n"
            "Это убыток от обесценения запасов: запасы оценивают по меньшей из двух величин — "
            "себестоимости или цены, за которую их реально продадут."
        ),
    ))

    return levels


LEVELS = build_levels()


def rank(score):
    total = len(LEVELS)
    if score == total:
        return "Финансовый директор 👑"
    if score >= total - 2:
        return "Финансовый контролёр 📊"
    if score >= 2:
        return "Менеджер склада 📦"
    return "Кладовщик 🧤"


if __name__ == "__main__":
    # быстрая самопроверка без Telegram
    for lv in LEVELS:
        print(lv.title, "->", lv.options, "верный:", lv.options[lv.correct])
