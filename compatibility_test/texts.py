"""Invented texts for the comparisons, in many languages and shapes. Nothing here comes from a person."""
import random

SENTENCES = [
    "Remind me tomorrow to water the plants.", "The quarterly report is due on Friday.",
    "A small boat drifted slowly past the lighthouse while the gulls cried overhead.",
    "How do I reset the password of my router?", "def add(a, b):\n    return a + b  # the sum",
    "Herinner me morgen om de planten water te geven.", "Het verslag van het kwartaal moet vrijdag klaar zijn.",
    "¿Dónde está el informe del año pasado?", "Rappelle-moi demain d'arroser les plantes, s'il te plaît.",
    "Où est le café où l'on sert des œufs à la crème brûlée ?", "Erinnere mich morgen daran, die Pflanzen zu gießen.",
    "Die Straßenbahn fährt über die große Brücke nach Österreich.", "Ricordami domani di annaffiare le piante.",
    "Lembre-me amanhã de regar as plantas; não há pão nem maçã.", "Напомни мне завтра полить цветы.",
    "Отчёт за квартал нужно сдать в пятницу, ёлка стоит в углу.", "Нагадай мені завтра полити квіти, їжак з'їв яблуко.",
    "明日の朝、植物に水をやるのを忘れないで。", "東京タワーの近くにあるカフェで会いましょう。ﾊﾝｶｸ ガギグ",
    "请提醒我明天给植物浇水。", "季度報告必須在星期五之前完成。", "내일 식물에 물을 주라고 알려 줘.",
    "ذكّرني غدًا بأن أسقي النباتات.", "أين التقرير السنوي للعام الماضي؟", "תזכיר לי מחר להשקות את הצמחים.",
    "मुझे कल पौधों को पानी देने की याद दिलाना।", "আমাকে কাল গাছে জল দিতে মনে করিয়ে দিও।", "ขอบคุณครับ พรุ่งนี้อย่าลืมรดน้ำต้นไม้",
    "Yarın bitkileri sulamamı hatırlat. İstanbul'da ılık bir gün.", "Nhắc tôi tưới cây vào ngày mai nhé, trời đẹp quá.",
    "Przypomnij mi jutro o podlaniu roślin, żółć gęślą jaźń.", "Připomeň mi zítra zalít květiny, příliš žluťoučký kůň.",
    "Θύμισέ μου αύριο να ποτίσω τα φυτά.", "Påminn mig i morgon att vattna växterna.", "Muistuta minua huomenna kastelemaan kasvit.",
    "Emlékeztess holnap, hogy öntözzem meg a növényeket.", "Amintește-mi mâine să ud plantele, vă rog.",
    "Gogorarazi bihar landareak ureztatzeko.", "Kumbusha kesho kumwagilia mimea.", "გამახსენე ხვალ მცენარეების მორწყვა.",
    "Հիշեցրու ինձ վաղը ջրել բույսերը։", "ነገ ተክሎቹን እንዳጠጣ አስታውሰኝ።", "எனக்கு நாளை செடிகளுக்கு தண்ணீர் ஊற்ற நினைவூட்டு.",
]
ODD = [
    " ", "  ", "\n", "\t\n  \r\n", ".", "a", "é", "e\u0301 cafe\u0301", "ﬁn ﬀ ①② ½ ㎏ Ⅷ", "🚀", "👩‍👩‍👧 🇧🇪 👍🏽", "zero\u200bwidth\u00adsoft\ufeffmark",
    "x\ue000y \U0010ffff", "<s> </s> <mask> <pad> <unk>", "[CLS] [SEP] [MASK] [PAD] [UNK]", "<bos><eos> <0x41>", "▁▁ _ __init__", "a▁b ▁ c",
    "a" * 300, "ab" * 150, "supercalifragilisticexpialidocious" * 3, "https://example.org/a?b=c&d=%20#top", '{"json": [1, 2.5, -3e8], "x": null}',
    "I'm you're they've we'll he'd it's DON'T CAN'T", "1234567890 12,345.67 3.14159 0x1F", "A  B   C    D     E", "line one\nline two\n\n\nline three\t\ttabbed",
    "MiXeD CaSe ÀÉÎÕÜ ß ẞ İ ı ǅ", "\u202eright to left\u202c", "\x01\x02 control \x7f", "«quoted» “curly” ‘single’ – — …", "a.b,c;d:e!f?g(h)i[j]k{l}m",
    "||IP_ADDRESS||", "<|endoftext|> <|padding|>", "        eight spaces", "$100 €200 £300 ¥400 + - = < > ^ ~ `", "ｆｕｌｌｗｉｄｔｈ　ｔｅｘｔ",
    "नि के கி กำ เเ", "각 각 한글", "ẹ̀ ọ́ ṣ", "\u00a0nbsp\u00a0here\u2003em\u3000wide",
]


def short():
    return SENTENCES + ODD


def many(n, seed=1):
    """`n` texts put together from the sentences and odd pieces."""
    r = random.Random(seed)
    out = []
    for _ in range(n):
        k = r.choice([1, 1, 2, 3, 5, 9])
        parts = [r.choice(SENTENCES) if r.random() < 0.7 else r.choice(ODD) for _ in range(k)]
        out.append(r.choice([" ", " ", "\n", "", ". "]).join(parts))
    return out


def random_text(n, seed=2):
    """`n` texts of random characters, from the planes that matter."""
    r = random.Random(seed)
    spans = [(32, 126)] * 6 + [(160, 0x24F), (0x300, 0x36F), (0x370, 0x5FF), (0x600, 0x6FF), (0x900, 0xDFF), (0xE00, 0xE7F), (0x1E00, 0x1FFF), (0x2000, 0x2BFF), (0x3000, 0x30FF), (0x4E00, 0x9FFF), (0xAC00, 0xD7A3), (0xF900, 0xFFEF), (0x1F300, 0x1FAFF), (1, 31)]
    out = []
    for _ in range(n):
        s = []
        for _ in range(r.randint(1, 12)):
            a, b = r.choice(spans)
            s += [chr(c) for c in (r.randint(a, b) for _ in range(r.randint(1, 8))) if not 0xD800 <= c <= 0xDFFF]
            if r.random() < 0.5:
                s.append(" ")
        out.append("".join(s))
    return out


def long(words, seed=3):
    r = random.Random(seed)
    s = []
    while sum(len(x.split()) for x in s) < words:
        s.append(r.choice(SENTENCES[:17]))
    return " ".join(s)
