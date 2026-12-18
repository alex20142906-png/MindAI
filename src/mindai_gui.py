import tkinter as tk
from tkinter import scrolledtext, messagebox, filedialog
import numpy as np
import pymorphy3
from functools import lru_cache
import os, sys, re, json, random, shutil, threading, traceback
from datetime import datetime

def show_crash_report(exc_type, exc_value, exc_tb):
    err_text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    try:
        r = tk.Tk()
        r.withdraw()
        messagebox.showerror("Ошибка MindAI", f"Произошла ошибка:\n\n{err_text}")
    except Exception:
        pass
    sys.__excepthook__(exc_type, exc_value, exc_tb)

sys.excepthook = show_crash_report

_morph_instance = None

def get_morph():
    global _morph_instance
    if _morph_instance is None:
        _morph_instance = pymorphy3.MorphAnalyzer()
    return _morph_instance

@lru_cache(maxsize=15000)
def parse_word(word):
    return get_morph().parse(word)[0]

@lru_cache(maxsize=15000)
def get_lemma(word):
    return parse_word(word).normal_form

# 1. ПУТИ И АВТО-РАСПАКОВКА ВШИТОГО МОЗГА
if getattr(sys, 'frozen', False):
    bundled_data = os.path.join(getattr(sys, '_MEIPASS', os.path.dirname(sys.executable)), "data")
    user_data_dir = os.path.join(os.path.dirname(sys.executable), "MindAI_Data")
else:
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    bundled_data = os.path.join(base_dir, "data")
    user_data_dir = bundled_data

os.makedirs(user_data_dir, exist_ok=True)
for fname in ("grammar_brain.npz", "knowledge.txt"):
    src_f, dst_f = os.path.join(bundled_data, fname), os.path.join(user_data_dir, fname)
    if os.path.exists(src_f) and not os.path.exists(dst_f):
        shutil.copy2(src_f, dst_f)

brain_file = os.path.join(user_data_dir, "grammar_brain.npz")
private_file = os.path.join(user_data_dir, "private_memory.txt")
public_file = os.path.join(user_data_dir, "knowledge.txt")
history_file = os.path.join(user_data_dir, "chat_history.json")

# 2. ЖИВОЙ ЛЕКСИКОН И НАСТРОЙКИ МОРФОЛОГИИ
CORE_VERBS = [
    "прыгнуть", "убежать", "лететь", "скользить", "заметить", "вспыхнуть", "исчезнуть",
    "найти", "исследовать", "осветить", "приближаться", "подняться", "спуститься",
    "вращаться", "запустить", "спасти", "наблюдать", "увидеть", "услышать", "открыть",
    "поймать", "отправить", "создать", "преодолеть", "изучить", "построить", "защитить",
    "изменить", "ускорить", "передать", "проверить", "достичь", "покинуть", "встретить",
    "разгадать", "активировать", "остановить", "продолжить", "почувствовать", "вспомнить",
    "пролететь", "мелькнуть", "загудеть", "озарить", "скрыться", "появиться", "шагнуть",
    "взлететь", "приземлиться", "отразить", "поглотить", "соединить", "удержать", "раскрыть"
]

CORE_ADJS = [
    "отважный", "загадочный", "серебристый", "далёкий", "древний", "яркий", "стремительный",
    "невидимый", "таинственный", "гигантский", "тихий", "неизвестный", "автономный",
    "космический", "квантовый", "световой", "холодный", "раскалённый", "глубокий",
    "прозрачный", "мощный", "быстрый", "бескрайний", "звёздный", "орбитальный", "секретный",
    "удивительный", "сложный", "надёжный", "современный", "редкий", "опасный", "смелый",
    "невероятный", "сверкающий", "ледяной", "цифровой", "виртуальный", "живой", "одинокий"
]

CORE_PREPS = [
    "в темноте", "сквозь туман", "над поверхностью", "в глубине", "на горизонте",
    "среди звёзд", "в тишине", "за пределами", "навстречу свету", "в открытом космосе",
    "на орбите", "в далёком будущем", "внутри лаборатории", "под куполом", "в пустоте",
    "сквозь пространство", "в потоке света", "на краю галактики", "в неизвестном мире"
]

LEXICON_SEED_CONTEXTS = [
    "отважный робот прыгнуть в темноте и заметить яркий сигнал",
    "одинокий корабль лететь среди звёзд и преодолеть гравитацию",
    "серебристый дрон скользить над поверхностью и осветить кратер",
    "загадочный импульс вспыхнуть на горизонте и исчезнуть в пустоте",
    "смелый исследователь убежать от опасности и найти древний артефакт",
    "автономный аппарат подняться на орбиту и передать секретный сигнал",
    "квантовый двигатель загудеть внутри лаборатории и запустить телепортацию"
]

STOP_WORDS = {
    "что", "какой", "какую", "какие", "как", "где", "расскажи", "напомни", "про", "о", "об",
    "такое", "у", "или", "нет", "да", "это", "и", "в", "на", "с", "а", "но", "не", "знаешь",
    "привет", "здравствуй", "кем", "чем", "кого", "чего", "кому", "чему", "зачем", "почему",
    "ещё", "еще", "подробнее", "давай", "подробней", "детальнее", "продолжай", "связаны",
    "связано", "общего", "отличается", "отличие", "сравни", "разница", "между", "нужен",
    "нужна", "нужно", "нужны", "работает", "придумай", "идею", "думаешь", "мнение", "пофантазируй",
    "будет", "если", "соединить", "историю", "сюжет", "представь", "сочини", "напиши", "выдумай", "опиши",
    "делает", "делают", "делать", "сделать", "используется", "используют", "служит", "нужен", "помогает",
    "длинный", "длинную", "большой", "большую", "подробный", "подробную", "текст", "рассказ"
}

PRONOUNS = {
    "я", "меня", "мне", "мной", "мой", "моя", "моё", "мое", "мои",
    "ты", "тебя", "тебе", "тобой", "твой", "твоя", "твоё", "твое", "твои",
    "мы", "вы", "наш", "ваш", "он", "она", "оно", "они", "его", "её", "ее", "их", "ним", "ней", "ними"
}

PROPER_NAMES = {
    "c#": "C#", "c++": "C++", ".net": ".NET", "unity": "Unity", "python": "Python",
    "microsoft": "Microsoft", "ии": "ИИ", "пк": "ПК", "ос": "ОС", "fps": "FPS", "vr": "VR", "api": "API", "gps": "GPS"
}

def clean_words(text):
    return [t for t in re.findall(r'\.?[а-яёa-z0-9#+]+(?:[-.][а-яёa-z0-9#+]+)*', text.lower()) if t not in {".", "-"}]

def split_sentences(text):
    return [p.strip() for p in re.split(r'[!?]+(?:\s+|$)|\.(?=\s+[А-ЯЁA-Z0-9«"]|\s*$)', text) if p.strip()]

def inflect_adj_for_noun(adj_lemma, noun_parse, case="nomn"):
    p_adj = parse_word(adj_lemma)
    gender = noun_parse.tag.gender
    animacy = noun_parse.tag.animacy or "inan"
    tags = {"sing", case}
    if gender in ("masc", "femn", "neut"):
        tags.add(gender)
    if case == "accs":
        tags.add(animacy)
    inf = p_adj.inflect(tags)
    if not inf:
        tags.discard(animacy)
        inf = p_adj.inflect(tags)
    return inf.word if inf else adj_lemma

def inflect_verb_for_subject(verb_lemma, gender="masc", is_story=False):
    p = parse_word(verb_lemma)
    if is_story:
        g_tag = gender if gender in ("masc", "femn", "neut") else "masc"
        inf = p.inflect({"past", g_tag})
        if inf:
            return inf.word
    inflected = p.inflect({"pres", "3per", "sing"})
    if not inflected:
        inflected = p.inflect({"futr", "3per", "sing"}) or p.inflect({"past", "masc"})
    return inflected.word if inflected else verb_lemma

def inflect_object_for_verb(noun_lemma, verb_lemma):
    v = verb_lemma.lower()
    intransitive = {
        "двигаться", "вращаться", "работать", "летать", "лететь", "улететь", "прилететь",
        "существовать", "возникать", "происходить", "царить", "лежать", "находиться",
        "участвовать", "зависеть", "отвечать", "приближаться", "светиться", "сиять",
        "прыгнуть", "убежать", "вспыхнуть", "исчезнуть", "подняться", "спуститься",
        "пролететь", "мелькнуть", "загудеть", "скрыться", "появиться", "шагнуть",
        "взлететь", "приземлиться", "замереть", "остановиться"
    }
    if v.endswith(("ся", "сь")) or v in intransitive:
        return "", None

    p = parse_word(noun_lemma)
    if v in {"обладать", "управлять", "владеть", "служить", "стать", "руководить", "наполнять"}:
        inf = p.inflect({"ablt", "sing"})
        return (inf.word if inf else noun_lemma), "ablt"
    if v in {"достигать", "касаться", "избегать", "требовать"}:
        inf = p.inflect({"gent", "sing"})
        return (inf.word if inf else noun_lemma), "gent"

    inf = p.inflect({"accs", "sing"})
    return (inf.word if inf else noun_lemma), "accs"

# ==========================================
# 3. НЕЙРОННЫЙ ГРАММАТИЧЕСКИЙ КОНСТРУКТОР
# ==========================================
class GrammarNeuralComposer:
    def __init__(self):
        self.embed_dim = 48
        self.vocab = []
        self.word2idx = {}
        self.pos_buckets = {"ADJ": [], "SUBJ": [], "VERB": [], "OBJ": [], "PREP": []}
        self.trained = False

    def analyze_corpus(self, texts):
        lemmas_set = set()
        sentences_lemmas = []
        for k in self.pos_buckets:
            self.pos_buckets[k] = []

        for v in CORE_VERBS:
            lem = get_lemma(v)
            self.pos_buckets["VERB"].append(lem)
            lemmas_set.add(lem)
        for a in CORE_ADJS:
            lem = get_lemma(a)
            self.pos_buckets["ADJ"].append(lem)
            lemmas_set.add(lem)
        for pr in CORE_PREPS:
            self.pos_buckets["PREP"].append(pr)
            for w in clean_words(pr):
                lemmas_set.add(get_lemma(w))

        preps = {"в", "на", "из", "к", "по", "вокруг", "внутри", "среди", "над", "под", "сквозь"}
        dry_verbs = {"являться", "называться", "относиться", "состоять", "делиться", "представлять", "иметь", "быть", "считаться"}
        bad_noun_tags = {"Name", "Surn", "Patr", "Geox", "Orgn", "Trad", "Abbr"}
        bad_nouns = {"вид", "часть", "мера", "роль", "форма", "тип", "ряд", "процент", "единица", "класс", "уровень", "медицина", "наука", "быт", "завод"}

        all_training_texts = list(texts) + LEXICON_SEED_CONTEXTS

        for t in all_training_texts:
            for sent in split_sentences(t):
                toks = clean_words(sent)
                if len(toks) < 3:
                    continue

                sent_lems = []
                for i in range(len(toks) - 1):
                    if toks[i] in preps and len(toks[i + 1]) > 3 and toks[i + 1] not in STOP_WORDS and not toks[i + 1].isdigit():
                        p1 = parse_word(toks[i + 1])
                        if p1.tag.POS == "NOUN" and not (bad_noun_tags & set(p1.tag.grammemes)):
                            if p1.normal_form not in bad_nouns:
                                self.pos_buckets["PREP"].append(f"{toks[i]} {toks[i + 1]}")

                for w in toks:
                    if len(w) < 3 or w in STOP_WORDS or w in PRONOUNS or w.isdigit():
                        continue
                    p = parse_word(w)
                    pos = p.tag.POS
                    lemma = p.normal_form

                    p_norm = parse_word(lemma)
                    if p_norm.tag.POS != pos:
                        continue

                    lemmas_set.add(lemma)
                    sent_lems.append(lemma)

                    if pos == "ADJF" and "nomn" in p_norm.tag:
                        self.pos_buckets["ADJ"].append(lemma)
                    elif pos in ("VERB", "INFN"):
                        if lemma not in dry_verbs:
                            self.pos_buckets["VERB"].append(lemma)
                    elif pos == "NOUN" and "nomn" in p_norm.tag:
                        if not (bad_noun_tags & set(p_norm.tag.grammemes)) and lemma not in bad_nouns:
                            self.pos_buckets["SUBJ"].append(lemma)
                            self.pos_buckets["OBJ"].append(lemma)

                if len(sent_lems) >= 3:
                    sentences_lemmas.append(sent_lems)

        for k in self.pos_buckets:
            self.pos_buckets[k] = sorted(list(set(self.pos_buckets[k])))

        self.vocab = sorted(list(lemmas_set))
        self.word2idx = {w: i for i, w in enumerate(self.vocab)}
        return sentences_lemmas

    def train(self, texts, epochs=22, lr=0.06):
        sentences_lemmas = self.analyze_corpus(texts)
        V = len(self.vocab)
        if V < 10 or not sentences_lemmas:
            self.trained = False
            return

        np.random.seed(42)
        self.E = np.random.randn(V, self.embed_dim) * 0.08
        self.W = np.random.randn(self.embed_dim, V) * 0.08

        pairs = []
        for lems in sentences_lemmas:
            ids = [self.word2idx[w] for w in lems if w in self.word2idx]
            for i in range(len(ids)):
                for j in range(max(0, i - 4), min(len(ids), i + 5)):
                    if i != j:
                        pairs.append((ids[i], ids[j]))

        if not pairs:
            self.trained = False
            return

        pairs_arr = np.array(pairs, dtype=np.int32)
        N = len(pairs_arr)
        batch_size = 256

        for _ in range(epochs):
            perm = np.random.permutation(N)
            shuf = pairs_arr[perm]
            for start in range(0, N, batch_size):
                batch = shuf[start:start + batch_size]
                m = len(batch)
                h = self.E[batch[:, 0]]
                logits = np.clip(np.dot(h, self.W), -20.0, 20.0)
                exp_l = np.exp(logits - np.max(logits, axis=1, keepdims=True))
                probs = exp_l / np.sum(exp_l, axis=1, keepdims=True)

                dlogits = probs
                dlogits[np.arange(m), batch[:, 1]] -= 1.0
                dlogits /= m

                dW = np.clip(np.dot(h.T, dlogits), -1.0, 1.0)
                dh = np.clip(np.dot(dlogits, self.W.T), -1.0, 1.0)

                self.W -= lr * dW
                np.add.at(self.E, batch[:, 0], -lr * dh)

        norms = np.linalg.norm(self.E, axis=1, keepdims=True) + 1e-8
        self.E_norm = self.E / norms
        self.trained = True

        np.savez(
            brain_file, E_norm=self.E_norm, vocab=np.array(self.vocab, dtype=object),
            buckets=json.dumps(self.pos_buckets, ensure_ascii=False)
        )

    def load(self):
        if os.path.exists(brain_file):
            try:
                d = np.load(brain_file, allow_pickle=True)
                if d["E_norm"].shape[1] != self.embed_dim:
                    return False
                self.E_norm = d["E_norm"]
                self.vocab = list(d["vocab"])
                self.word2idx = {w: i for i, w in enumerate(self.vocab)}
                self.pos_buckets = json.loads(str(d["buckets"]))
                if "прыгнуть" not in self.word2idx or "джеймс" in self.pos_buckets.get("OBJ", []):
                    return False
                self.trained = True
                return True
            except Exception:
                pass
        return False

    def get_topic_vector(self, query_lemmas, related_texts):
        vec = np.zeros(self.embed_dim)
        if not self.trained:
            return vec

        for lem in query_lemmas:
            if lem in self.word2idx:
                vec += self.E_norm[self.word2idx[lem]] * 3.0

        for t in related_texts[:5]:
            for w in clean_words(t):
                lem = get_lemma(w)
                if lem in self.word2idx and w not in STOP_WORDS:
                    vec += self.E_norm[self.word2idx[lem]] * 0.6

        norm = np.linalg.norm(vec)
        return (vec / norm) if norm > 0 else vec

    def pick_compatible_word(self, candidates, topic_vec, anchor_lemma, theme_lemmas, used_words, temperature=0.45, allow_core_lexicon=True):
        if not candidates:
            return ""
        avail = [c for c in candidates if c not in used_words] or candidates

        core_set = set(CORE_VERBS) | set(CORE_ADJS) | set(CORE_PREPS)
        in_theme = [
            c for c in avail
            if get_lemma(c.split()[-1]) in theme_lemmas or (allow_core_lexicon and c in core_set)
        ]
        pool = in_theme if len(in_theme) >= 3 else avail

        anchor_id = self.word2idx.get(anchor_lemma, -1) if anchor_lemma else -1
        scores = []
        for cand in pool:
            key_lem = get_lemma(cand.split()[-1])
            cid = self.word2idx.get(key_lem, -1)
            topic_sim = float(np.dot(self.E_norm[cid], topic_vec)) if (cid >= 0 and np.linalg.norm(topic_vec) > 0) else 0.0
            pair_sim = float(np.dot(self.E_norm[cid], self.E_norm[anchor_id])) if (cid >= 0 and anchor_id >= 0) else 0.0
            bonus = 0.7 if key_lem in theme_lemmas else (0.45 if cand in core_set else 0.0)
            scores.append(0.5 * topic_sim + 0.5 * pair_sim + bonus)

        scores_arr = np.array(scores) / max(temperature, 0.15)
        exp_s = np.exp(scores_arr - np.max(scores_arr))
        probs = exp_s / np.sum(exp_s)
        chosen = str(np.random.choice(pool, p=probs))
        used_words.add(chosen)
        return chosen

    def build_single_clause(self, hero_override, hero_gender_override, topic_vec, theme_lemmas, used_words, is_story=False, case_map=None, last_obj_lemma=None):
        case_map = case_map or {}
        temp = 0.40 if is_story else 0.25

        # Разделяем слова на физические объекты (что можно встретить/осветить/поймать) и среды (где можно лететь)
        abstract_suffixes = ("ость", "ение", "ание", "ика", "изм", "ция", "ство", "логия", "графия", "ид")
        environments = {"атмосфера", "орбита", "пространство", "космос", "пустота", "тишина", "темнота", "поверхность", "среда", "почва", "вода", "воздух"}
        physical_objs = [
            n for n in self.pos_buckets["OBJ"]
            if len(n) > 3 and not n.endswith(abstract_suffixes) and n not in environments and n not in {"тяга", "транспорт", "тело"}
        ]

        if hero_override:
            hero_word = hero_override
            hero_gender = hero_gender_override or "masc"
            allow_adj_on_hero = hero_word.lower() not in {"он", "она", "оно"}
            hero_parse = parse_word(hero_word)
        else:
            hero_lemma = self.pick_compatible_word(physical_objs or self.pos_buckets["SUBJ"], topic_vec, None, theme_lemmas, used_words, temp, allow_core_lexicon=False)
            if not hero_lemma:
                return "", None
            hero_word = hero_lemma
            hero_parse = parse_word(hero_lemma)
            hero_gender = hero_parse.tag.gender or "masc"
            allow_adj_on_hero = True

        anchor_noun = last_obj_lemma if (last_obj_lemma and last_obj_lemma in self.word2idx) else (
            hero_word.lower() if hero_word.lower() in self.word2idx else None
        )

        # Фильтруем глаголы для историй (убираем канцеляризмы вроде "вывести", "проверить", "реализовать")
        story_bad_verbs = {"вывести", "проверить", "реализовать", "обеспечить", "использовать", "применять", "создавать"}
        verb_pool = [v for v in self.pos_buckets["VERB"] if v not in story_bad_verbs] if is_story else self.pos_buckets["VERB"]

        verb_lemma = self.pick_compatible_word(verb_pool, topic_vec, anchor_noun, theme_lemmas, used_words, temp, allow_core_lexicon=is_story)
        verb_agreed = inflect_verb_for_subject(verb_lemma, gender=hero_gender, is_story=is_story) if verb_lemma else ""

        forbidden_objs = {hero_word.lower(), "робот", "аппарат", "машина"} if is_story else {hero_word.lower()}
        obj_cands = [o for o in physical_objs if o not in forbidden_objs]

        noun_link_vec = topic_vec.copy()
        if anchor_noun and anchor_noun in self.word2idx:
            noun_link_vec = 0.5 * noun_link_vec + 0.5 * self.E_norm[self.word2idx[anchor_noun]]

        obj_lemma = self.pick_compatible_word(obj_cands, noun_link_vec, verb_lemma, theme_lemmas, used_words, temp, allow_core_lexicon=False)
        obj_agreed, obj_case = inflect_object_for_verb(obj_lemma, verb_lemma) if (obj_lemma and verb_lemma) else ("", None)
        obj_parse = parse_word(obj_lemma) if obj_lemma else None

        # Выбираем лаконичную схему (не перегружаем фразу сразу и объектом, и местом, чтобы избежать "орбиту на орбите")
        if obj_agreed:
            pattern = random.choice([
                ["ADJ", "SUBJ", "VERB", "OBJ"],
                ["SUBJ", "VERB", "ADJ", "OBJ"],
                ["PREP", "SUBJ", "VERB", "OBJ"]
            ])
        else:
            pattern = random.choice([
                ["ADJ", "SUBJ", "VERB", "PREP"],
                ["PREP", "ADJ", "SUBJ", "VERB"]
            ])

        adj_pool = CORE_ADJS if is_story else self.pos_buckets["ADJ"]
        adj_before_obj = ("ADJ" in pattern and "OBJ" in pattern and pattern.index("ADJ") > pattern.index("VERB"))

        if adj_before_obj and obj_agreed and obj_case and obj_parse:
            adj_lemma = self.pick_compatible_word(adj_pool, noun_link_vec, obj_lemma, theme_lemmas, used_words, temp, allow_core_lexicon=True)
            adj_agreed = inflect_adj_for_noun(adj_lemma, obj_parse, case=obj_case) if adj_lemma else ""
        elif not adj_before_obj and allow_adj_on_hero:
            adj_lemma = self.pick_compatible_word(adj_pool, noun_link_vec, hero_word.lower(), theme_lemmas, used_words, temp, allow_core_lexicon=True)
            adj_agreed = inflect_adj_for_noun(adj_lemma, hero_parse, case="nomn") if adj_lemma else ""
        else:
            adj_agreed = ""

        # Обстоятельство места не должно повторять корень дополнения ("орбиту на орбите")
        obj_stem = obj_lemma[:4] if obj_lemma else ""
        prep_pool = [
            p for p in (CORE_PREPS + [pr for pr in self.pos_buckets["PREP"] if any(get_lemma(w) in theme_lemmas for w in clean_words(pr))])
            if not obj_stem or obj_stem not in p
        ]
        prep_phrase = self.pick_compatible_word(prep_pool, noun_link_vec, obj_lemma or verb_lemma, theme_lemmas, used_words, temp, allow_core_lexicon=True)

        parts = []
        for role in pattern:
            if role == "ADJ" and adj_agreed:
                parts.append(adj_agreed)
            elif role == "SUBJ" and hero_word:
                parts.append(hero_word)
            elif role == "VERB" and verb_agreed:
                parts.append(verb_agreed)
            elif role == "OBJ" and obj_agreed:
                parts.append(obj_agreed)
            elif role == "PREP" and prep_phrase:
                parts.append(prep_phrase)

        if len(parts) < 3:
            return "", None
        clause_str = " ".join(case_map.get(w, w) for w in parts)
        return clause_str, (obj_lemma if obj_agreed else last_obj_lemma)


    def compose_narrative(self, query_lemmas, related_texts, is_story=False, case_map=None):
        if not self.trained:
            return ""
        used_words = set()
        topic_vec = self.get_topic_vector(query_lemmas, related_texts)

        theme_lemmas = set(query_lemmas)
        for t in related_texts[:6]:
            for w in clean_words(t):
                if w not in STOP_WORDS and len(w) > 3:
                    theme_lemmas.add(get_lemma(w))

        main_hero = query_lemmas[0] if query_lemmas else "робот"
        hero_parse = parse_word(main_hero)
        h_gender = hero_parse.tag.gender or "masc"
        pronoun = "она" if h_gender == "femn" else ("оно" if h_gender == "neut" else "он")

        hero_chain = [main_hero, pronoun, "аппарат", pronoun, main_hero, "машина", pronoun]
        target_sentences = random.randint(5, 7) if is_story else random.randint(2, 3)
        transitions = ["", "Вскоре ", "Внезапно ", "После этого ", "Затем ", "Тем временем "]
        connectors = [", где ", ", поэтому ", ", а затем ", ", и вдруг "]

        result_sentences = []
        last_obj = None

        for i in range(target_sentences):
            if is_story:
                h_word = hero_chain[i % len(hero_chain)]
                h_gen = "femn" if h_word == "машина" else h_gender
            else:
                h_word = main_hero if i == 0 else None
                h_gen = h_gender

            c1, obj1 = self.build_single_clause(h_word, h_gen, topic_vec, theme_lemmas, used_words, is_story, case_map, last_obj)
            if not c1:
                continue
            last_obj = obj1

            if is_story and i > 0 and random.random() < 0.65:
                tr = transitions[i % len(transitions)]
                if tr:
                    c1 = f"{tr}{c1[0].lower() + c1[1:]}"

            if is_story and random.random() < 0.50:
                c2, obj2 = self.build_single_clause(pronoun, h_gender, topic_vec, theme_lemmas, used_words, is_story, case_map, last_obj)
                if c2 and c2 != c1:
                    conn = random.choice(connectors)
                    c1 = f"{c1}{conn}{c2[0].lower() + c2[1:]}"
                    if obj2:
                        last_obj = obj2

            formatted_sent = c1[0].upper() + c1[1:] + "."
            if formatted_sent not in result_sentences:
                result_sentences.append(formatted_sent)

        return " ".join(result_sentences)

# ==========================================
# 4. ДВИЖОК ЗНАНИЙ И ПОИСКА
# ==========================================
class DeepMindEngine:
    def __init__(self):
        self.composer = GrammarNeuralComposer()
        self.needs_training = not self.composer.load()
        self.is_busy = self.needs_training
        past = self.load_chat_history()
        self.context_topic_lemmas = past[-1].get("topic", []) if past else []

    def get_all_texts(self):
        texts = []
        for p in (private_file, public_file):
            if os.path.exists(p):
                with open(p, "r", encoding="utf-8") as f:
                    texts.extend([l.strip() for l in f if l.strip()])
        return texts

    def search_tfidf(self, query_lemmas, top_k=6):
        memories = []
        for path, tag in [(private_file, "Личное"), (public_file, "База знаний")]:
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    memories.extend([(l.strip(), tag) for l in f if l.strip()])
        if not memories or not query_lemmas:
            return []

        q_set = set(query_lemmas)
        doc_lemmas = [[get_lemma(w) for w in clean_words(m) if w not in STOP_WORDS] for m, _ in memories]
        all_lems = sorted(list(q_set | {l for d in doc_lemmas for l in d}))
        vocab_sz, num_docs = len(all_lems), len(memories)

        idf = np.array([np.log((num_docs + 1) / (sum(1 for d in doc_lemmas if l in d) + 1)) + 1.0 for l in all_lems])
        q_vec = np.zeros(vocab_sz)
        for l in query_lemmas: q_vec[all_lems.index(l)] += 1.0
        q_vec = (q_vec / len(query_lemmas)) * idf
        q_norm = np.linalg.norm(q_vec)
        if q_norm == 0: return []

        scored = []
        for i, (mem, tag) in enumerate(memories):
            dlems = doc_lemmas[i]
            if not dlems or not (q_set & set(dlems)): continue
            d_vec = np.zeros(vocab_sz)
            for l in dlems: d_vec[all_lems.index(l)] += 1.0
            d_vec = (d_vec / len(dlems)) * idf
            d_norm = np.linalg.norm(d_vec)
            if d_norm > 0:
                sim = float(np.dot(q_vec, d_vec) / (q_norm * d_norm))
                m_clean = clean_words(mem)
                if m_clean and get_lemma(m_clean[0]) in q_set: sim += 0.45
                elif q_set & set(dlems): sim += 0.20
                if sim > 0.05: scored.append((sim, mem, tag))

        scored.sort(key=lambda x: x[0], reverse=True)
        return scored[:top_k]

    def generate_response(self, query_lemmas, is_story=False):
        if self.is_busy:
            return "Система", "Подожди секунду, я завершаю фоновую калибровку словаря..."
        if not self.composer.trained:
            return "Система", "Моя база знаний пока пуста — нажми «+ Импорт фактов» в верхней панели!"

        hits = self.search_tfidf(query_lemmas, top_k=6)
        related_texts = [h[1] for h in hits]
        cmap = dict(PROPER_NAMES)

        # 1. РЕЖИМ ТОЧНЫХ ФАКТОВ
        if not is_story and hits:
            main_fact, tag = hits[0][1].strip(), hits[0][2]
            fact_lemmas = {get_lemma(w) for w in clean_words(main_fact)}

            # Проверяем нехватку ТОЛЬКО значимых существительных/прилагательных (не глаголов вроде "делать")
            key_nouns_adjs = [w for w in query_lemmas if parse_word(w).tag.POS in ("NOUN", "ADJF")]
            missing_words = [w for w in key_nouns_adjs if w not in fact_lemmas]

            prefix = ""
            if missing_words and len(key_nouns_adjs) >= 2:
                prefix = "ℹ️ В моей базе знаний пока нет отдельной статьи по точному запросу, но есть связанный факт:\n\n"

            # Добавляем второй факт ТОЛЬКО если у него высокий вес (> 0.45) И он пересекается с ключевыми словами темы!
            if len(hits) > 1 and hits[1][0] > 0.45:
                second_fact = hits[1][1].strip()
                second_lemmas = {get_lemma(w) for w in clean_words(second_fact)}
                if set(key_nouns_adjs) & second_lemmas:
                    extra_sent = split_sentences(second_fact)[0]
                    return tag, f"{prefix}{main_fact}\n\n🔗 Связанный факт: {extra_sent}."

            return tag, f"{prefix}{main_fact}"

        # 2. РЕЖИМ ХУДОЖЕСТВЕННОГО СИНТЕЗА И ИСТОРИЙ
        narrative = self.composer.compose_narrative(query_lemmas, related_texts, is_story=True, case_map=cmap)
        if narrative:
            return "Творческий синтез", narrative
        return "Размышление", "Мне нужно чуть больше слов в словаре, чтобы развить эту мысль."


    def is_question(self, text):
        ct = text.strip().lower()
        starters = ("что", "какой", "какую", "какие", "как", "где", "кто", "кем", "чем", "расскажи", "напомни", "зачем", "почему", "а ", "давай", "подробнее", "сравни", "придумай", "пофантазируй", "представь", "сочини", "напиши")
        return ct.endswith("?") or ct.startswith(starters)

    def load_chat_history(self):
        if os.path.exists(history_file):
            try:
                with open(history_file, "r", encoding="utf-8") as f: return json.load(f)
            except Exception: return []
        return []

    def append_chat_history(self, u, a):
        h = self.load_chat_history()
        h.append({"time": datetime.now().strftime("%Y-%m-%d %H:%M"), "user": u, "ai": a, "topic": self.context_topic_lemmas})
        with open(history_file, "w", encoding="utf-8") as f: json.dump(h[-300:], f, ensure_ascii=False, indent=2)

    def save_line(self, path, line):
        ex = []
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f: ex = [l.strip() for l in f]
        if line not in ex:
            with open(path, "a", encoding="utf-8") as f: f.write(line + "\n")
            return True
        return False

    def remove_line(self, path, line):
        if not os.path.exists(path): return
        with open(path, "r", encoding="utf-8") as f:
            lines = [l.strip() for l in f if l.strip() != line]
        with open(path, "w", encoding="utf-8") as f:
            for l in lines: f.write(l + "\n")

    def export_pack(self, fp):
        facts = []
        if os.path.exists(public_file):
            with open(public_file, "r", encoding="utf-8") as f: facts = [l.strip() for l in f if l.strip()]
        with open(fp, "w", encoding="utf-8") as f:
            json.dump({"app": "MindAI Facts Pack", "facts": facts}, f, ensure_ascii=False, indent=2)
        return len(facts)

    def import_facts(self, fp):
        raw = None
        for enc in ("utf-8-sig", "utf-8", "cp1251"):
            try:
                with open(fp, "r", encoding=enc) as f: raw = f.read()
                break
            except UnicodeDecodeError: continue
        if not raw: raise ValueError("Ошибка кодировки файла.")
        if fp.lower().endswith(".txt"):
            inc = [l.strip() for l in raw.splitlines() if len(l.strip()) > 3]
        else:
            data = json.loads(raw)
            inc = data["facts"] if isinstance(data, dict) and "facts" in data else list(data)

        added = sum(1 for f in inc if f and self.save_line(public_file, str(f).strip()))
        if added > 0:
            self.is_busy = True
            self.composer.train(self.get_all_texts())
            self.is_busy = False
        return added, len(inc)

# ==========================================
# 5. СОВРЕМЕННЫЙ ИНТЕРФЕЙС ПРИЛОЖЕНИЯ (GUI)
# ==========================================
COLORS = {
    "bg_main": "#0F172A",
    "bg_header": "#1E293B",
    "bg_input": "#334155",
    "border": "#334155",
    "accent": "#3B82F6",
    "emerald": "#10B981",
    "amber": "#F59E0B",
    "danger": "#EF4444",
    "text_main": "#F8FAFC",
    "text_muted": "#94A3B8",
    "chip_bg": "#1E293B"
}

class MindAIApp:
    def __init__(self, root):
        self.root = root
        self.root.title("MindAI Studio — Neural Knowledge & Story Engine")
        self.root.geometry("960x700")
        self.root.minsize(780, 560)
        self.root.configure(bg=COLORS["bg_main"])
        self.engine = DeepMindEngine()
        self.setup_ui()

        if self.engine.needs_training:
            self.append_sys_msg("⏳ Первичная калибровка нейронной сети и живого лексикона (1–2 сек)...")
            threading.Thread(target=self._initial_train_worker, daemon=True).start()
        else:
            b = self.engine.composer.pos_buckets
            self.status_dot.config(fg=COLORS["emerald"])
            self.stats_lbl.config(text=f"Активен • {len(self.engine.composer.vocab)} лемм • {len(b.get('VERB', []))} глаголов")
            self.append_sys_msg("✨ MindAI готов к работе! Задавай вопросы по базе знаний или проси придумать историю.")

    def _initial_train_worker(self):
        try:
            texts = self.engine.get_all_texts()
            self.engine.composer.train(texts)
            self.engine.is_busy = False
            b = self.engine.composer.pos_buckets
            self.root.after(0, lambda: [
                self.status_dot.config(fg=COLORS["emerald"]),
                self.stats_lbl.config(text=f"Активен • {len(self.engine.composer.vocab)} лемм • {len(b.get('VERB', []))} глаголов"),
                self.append_sys_msg("✨ Нейросеть обучена и готова! Спрашивай о фактах или проси сочинить сюжет.")
            ])
        except Exception:
            self.engine.is_busy = False
            err_msg = traceback.format_exc()
            self.root.after(0, lambda: messagebox.showerror("Ошибка обучения", f"Не удалось обучить словарь:\n{err_msg}"))

    def _make_btn(self, parent, text, cmd, bg, fg="#FFFFFF", padx=12, pady=6):
        return tk.Button(
            parent, text=text, command=cmd, font=("Segoe UI", 9, "bold"),
            bg=bg, fg=fg, activebackground=bg, activeforeground=fg,
            bd=0, padx=padx, pady=pady, cursor="hand2", relief=tk.FLAT
        )

    def setup_ui(self):
        # 1. ВЕРХНЯЯ ПАНЕЛЬ (HEADER)
        header = tk.Frame(self.root, bg=COLORS["bg_header"], height=62)
        header.pack(fill=tk.X, side=tk.TOP)
        header.pack_propagate(False)

        left_box = tk.Frame(header, bg=COLORS["bg_header"])
        left_box.pack(side=tk.LEFT, padx=20)

        title_row = tk.Frame(left_box, bg=COLORS["bg_header"])
        title_row.pack(anchor="w", pady=(8, 0))
        tk.Label(title_row, text="◈ MindAI", font=("Segoe UI", 16, "bold"), bg=COLORS["bg_header"], fg=COLORS["text_main"]).pack(side=tk.LEFT)
        tk.Label(title_row, text="STUDIO", font=("Segoe UI", 9, "bold"), bg=COLORS["accent"], fg="#FFFFFF", padx=6, pady=1).pack(side=tk.LEFT, padx=8)

        stat_row = tk.Frame(left_box, bg=COLORS["bg_header"])
        stat_row.pack(anchor="w", pady=(1, 6))
        self.status_dot = tk.Label(stat_row, text="●", font=("Segoe UI", 9), bg=COLORS["bg_header"], fg=COLORS["amber"])
        self.status_dot.pack(side=tk.LEFT)
        self.stats_lbl = tk.Label(stat_row, text="Калибровка словаря...", font=("Segoe UI", 9), bg=COLORS["bg_header"], fg=COLORS["text_muted"])
        self.stats_lbl.pack(side=tk.LEFT, padx=(4, 0))

        right_box = tk.Frame(header, bg=COLORS["bg_header"])
        right_box.pack(side=tk.RIGHT, padx=16)

        self._make_btn(right_box, "Очистить", self.clear_chat, "#334155", COLORS["text_muted"]).pack(side=tk.RIGHT, padx=(4, 0))
        self._make_btn(right_box, "Забыть...", self.open_forget, "#334155", COLORS["text_main"]).pack(side=tk.RIGHT, padx=4)
        self._make_btn(right_box, "Память", self.show_mem, "#334155", COLORS["text_main"]).pack(side=tk.RIGHT, padx=4)
        self._make_btn(right_box, "Экспорт", self.export_ui, "#0D9488", "#FFFFFF").pack(side=tk.RIGHT, padx=4)
        self._make_btn(right_box, "+ Импорт фактов", self.import_facts_ui, COLORS["emerald"], "#FFFFFF").pack(side=tk.RIGHT, padx=4)

        tk.Frame(self.root, bg=COLORS["border"], height=1).pack(fill=tk.X, side=tk.TOP)

        # 2. НИЖНЯЯ ПАНЕЛЬ ВВОДА (УПАКОВЫВАЕМ ДО ЧАТА, ЧТОБЫ ОНА ВСЕГДА БЫЛА ВИДНА!)
        bottom_outer = tk.Frame(self.root, bg=COLORS["bg_header"], pady=12)
        bottom_outer.pack(fill=tk.X, side=tk.BOTTOM)

        input_box = tk.Frame(bottom_outer, bg=COLORS["bg_input"], padx=12, pady=4)
        input_box.pack(fill=tk.X, padx=20)

        self.entry = tk.Entry(
            input_box, font=("Segoe UI", 12),
            bg=COLORS["bg_input"], fg="#FFFFFF", insertbackground="#FFFFFF", bd=0
        )
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=7)
        self.entry.bind("<Return>", lambda e: self.send())
        self.entry.focus()

        send_btn = self._make_btn(input_box, "Отправить ➤", self.send, COLORS["accent"], "#FFFFFF", padx=18, pady=7)
        send_btn.pack(side=tk.RIGHT, padx=(8, 0))

        # 3. ПАНЕЛЬ БЫСТРЫХ ПОДСКАЗОК (CHIPS) НАД СТРОКОЙ ВВОДА
        chips_bar = tk.Frame(self.root, bg=COLORS["bg_main"])
        chips_bar.pack(fill=tk.X, side=tk.BOTTOM, padx=20, pady=(4, 8))
        tk.Label(chips_bar, text="Быстрый старт:", font=("Segoe UI", 9), bg=COLORS["bg_main"], fg=COLORS["text_muted"]).pack(side=tk.LEFT, padx=(0, 8))

        sample_prompts = [
            "Что такое файл?",
            "Что такое нейронная сеть?",
            "Напиши историю про робота в космосе",
            "Придумай сюжет про квантовый компьютер"
        ]
        for pr in sample_prompts:
            chip = tk.Button(
                chips_bar, text=pr, font=("Segoe UI", 8),
                bg=COLORS["chip_bg"], fg="#CBD5E1", activebackground="#334155", activeforeground="#FFFFFF",
                bd=0, padx=10, pady=4, cursor="hand2",
                command=lambda p=pr: self.send_preset(p)
            )
            chip.pack(side=tk.LEFT, padx=3)

        # 4. ОБЛАСТЬ ЧАТА (ЗАНИМАЕТ ВСЁ ОСТАВШЕЕСЯ МЕСТО МЕЖДУ ШАПКОЙ И ПОДСКАЗКАМИ)
        chat_wrap = tk.Frame(self.root, bg=COLORS["bg_main"])
        chat_wrap.pack(fill=tk.BOTH, expand=True, padx=18, pady=(12, 4))

        self.chat = scrolledtext.ScrolledText(
            chat_wrap, wrap=tk.WORD, font=("Segoe UI", 11),
            bg=COLORS["bg_main"], fg=COLORS["text_main"],
            bd=0, padx=10, pady=8, state=tk.DISABLED,
            selectbackground=COLORS["accent"], spacing1=3, spacing2=2, spacing3=4
        )
        self.chat.pack(fill=tk.BOTH, expand=True)

        self.chat.tag_config("time", foreground="#64748B", font=("Segoe UI", 8))
        self.chat.tag_config("u_name", foreground="#38BDF8", font=("Segoe UI", 11, "bold"))
        self.chat.tag_config("u_text", foreground="#F1F5F9", font=("Segoe UI", 11), lmargin1=14, lmargin2=14)
        self.chat.tag_config("a_name", foreground=COLORS["emerald"], font=("Segoe UI", 11, "bold"))
        self.chat.tag_config("badge_fact", foreground="#34D399", background="#064E3B", font=("Segoe UI", 8, "bold"))
        self.chat.tag_config("badge_story", foreground="#C4B5FD", background="#3B0764", font=("Segoe UI", 8, "bold"))
        self.chat.tag_config("badge_other", foreground="#93C5FD", background="#1E3A8A", font=("Segoe UI", 8, "bold"))
        self.chat.tag_config("a_text", foreground="#E2E8F0", font=("Segoe UI", 11), lmargin1=14, lmargin2=14, rmargin=14)
        self.chat.tag_config("divider", foreground="#1E293B", font=("Segoe UI", 7))
        self.chat.tag_config("sys", foreground=COLORS["amber"], font=("Segoe UI", 9, "italic"), justify="center")

    def append_sys_msg(self, text):
        self.chat.config(state=tk.NORMAL)
        self.chat.insert(tk.END, f"{text}\n\n", "sys")
        self.chat.config(state=tk.DISABLED)
        self.chat.see(tk.END)

    def append_user_msg(self, text):
        now = datetime.now().strftime("%H:%M")
        self.chat.config(state=tk.NORMAL)
        self.chat.insert(tk.END, "Ты ", "u_name")
        self.chat.insert(tk.END, f"• {now}\n", "time")
        self.chat.insert(tk.END, f"{text}\n\n", "u_text")
        self.chat.config(state=tk.DISABLED)
        self.chat.see(tk.END)

    def append_ai_msg(self, text, badge=None):
        now = datetime.now().strftime("%H:%M")
        self.chat.config(state=tk.NORMAL)
        self.chat.insert(tk.END, "◈ MindAI ", "a_name")
        if badge:
            b_tag = "badge_story" if "Творческий" in badge else ("badge_fact" if "База" in badge else "badge_other")
            self.chat.insert(tk.END, f" {badge} ", b_tag)
        self.chat.insert(tk.END, f" • {now}\n", "time")
        self.chat.insert(tk.END, f"{text}\n", "a_text")
        self.chat.insert(tk.END, "─" * 95 + "\n\n", "divider")
        self.chat.config(state=tk.DISABLED)
        self.chat.see(tk.END)

    def clear_chat(self):
        self.chat.config(state=tk.NORMAL)
        self.chat.delete("1.0", tk.END)
        self.chat.config(state=tk.DISABLED)
        self.append_sys_msg("История окна очищена.")

    def send_preset(self, prompt_text):
        self.entry.delete(0, tk.END)
        self.entry.insert(0, prompt_text)
        self.send()

    def send(self):
        txt = self.entry.get().strip()
        if not txt:
            return
        self.entry.delete(0, tk.END)
        self.append_user_msg(txt)

        utok = set(clean_words(txt))
        q_lemmas = [get_lemma(w) for w in clean_words(txt) if w not in STOP_WORDS and w not in PRONOUNS and w != "кто"]
        q_lemmas = list(dict.fromkeys(q_lemmas))

        if not q_lemmas and self.engine.context_topic_lemmas:
            q_lemmas = self.engine.context_topic_lemmas
        elif q_lemmas:
            self.engine.context_topic_lemmas = q_lemmas[:5]

        is_personal = (not self.engine.is_question(txt)) and bool(utok & {"я", "меня", "мне", "мой", "моя", "моё", "мои", "мы", "наш"})
        if is_personal:
            self.engine.save_line(private_file, txt)

        is_story = any(w in txt.lower() for w in ("истор", "сюжет", "придумай", "пофантаз", "сочини", "представь", "напиши", "сказк", "рассказ"))
        badge, ans = self.engine.generate_response(query_lemmas=q_lemmas, is_story=is_story)
        self.append_ai_msg(ans, badge)
        self.engine.append_chat_history(txt, ans)

    def export_ui(self):
        fp = filedialog.asksaveasfilename(defaultextension=".json", initialfile="MindAI_Facts.json", filetypes=[("JSON", "*.json")])
        if fp:
            messagebox.showinfo("Экспорт", f"Выгружено фактов: {self.engine.export_pack(fp)}")

    def import_facts_ui(self):
        fp = filedialog.askopenfilename(title="Загрузить ФАКТЫ в базу знаний", filetypes=[("Базы (*.txt; *.json)", "*.txt *.json")])
        if not fp:
            return
        self.append_sys_msg(f"📥 Импортирую факты из «{os.path.basename(fp)}» и обновляю матрицу...")
        def work():
            try:
                added, tot = self.engine.import_facts(fp)
                b = self.engine.composer.pos_buckets
                self.root.after(0, lambda: [
                    self.stats_lbl.config(text=f"Активен • {len(self.engine.composer.vocab)} лемм • {len(b.get('VERB', []))} глаголов"),
                    self.append_sys_msg(f"✅ Готово! Добавлено новых фактов: {added} из {tot}.")
                ])
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Ошибка", str(e)))
        threading.Thread(target=work, daemon=True).start()

    def show_mem(self):
        win = tk.Toplevel(self.root)
        win.title("Память MindAI")
        win.geometry("660x500")
        win.configure(bg=COLORS["bg_main"])
        box = scrolledtext.ScrolledText(win, wrap=tk.WORD, font=("Segoe UI", 10), bg=COLORS["bg_header"], fg=COLORS["text_main"], bd=0, padx=14, pady=14)
        box.pack(fill=tk.BOTH, expand=True, padx=14, pady=14)
        priv = open(private_file, encoding="utf-8").read().strip() if os.path.exists(private_file) else "Пусто."
        pub = open(public_file, encoding="utf-8").read().strip() if os.path.exists(public_file) else "Пусто."
        box.insert(tk.END, f"=== ЛИЧНАЯ ПАМЯТЬ ===\n{priv}\n\n=== БАЗА ЗНАНИЙ (knowledge.txt) ===\n{pub}")
        box.config(state=tk.DISABLED)

    def open_forget(self):
        entries = [(p, t, l.strip()) for p, t in [(private_file, "Личное"), (public_file, "Факты")] if os.path.exists(p) for l in open(p, encoding="utf-8") if l.strip()]
        if not entries:
            return
        win = tk.Toplevel(self.root)
        win.title("Управление памятью — Удалить запись")
        win.geometry("580x420")
        win.configure(bg=COLORS["bg_main"])
        lb = tk.Listbox(win, font=("Segoe UI", 10), bg=COLORS["bg_header"], fg=COLORS["text_main"], bd=0, selectbackground=COLORS["accent"])
        lb.pack(fill=tk.BOTH, expand=True, padx=14, pady=14)
        for _, t, txt in entries:
            lb.insert(tk.END, f"[{t}] {txt}")
        def del_sel():
            if lb.curselection():
                p, t, txt = entries[lb.curselection()[0]]
                self.engine.remove_line(p, txt)
                self.append_sys_msg(f"🗑️ Удалено из базы: {txt}")
                win.destroy()
        self._make_btn(win, "Удалить выбранную запись", del_sel, COLORS["danger"], "#FFFFFF", pady=8).pack(fill=tk.X, padx=14, pady=(0, 14))

if __name__ == "__main__":
    root = tk.Tk()
    app = MindAIApp(root)
    root.mainloop()
