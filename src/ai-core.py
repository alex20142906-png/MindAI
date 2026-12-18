import numpy as np
import os
import re
import json
import random

# 1. НАЧАЛЬНЫЙ НАБОР ФРАЗ ДЛЯ ОБУЧЕНИЯ НЕЙРОСЕТИ-КЛАССИФИКАТОРА
default_training_data = [
    ("привет как дела", 0),
    ("какая сегодня погода", 0),
    ("просто смотрю видео", 0),
    ("ничего не делаю", 0),
    ("расскажи шутку", 0),

    ("я делаю игру", 1),
    ("мой проект на юнити", 1),
    ("я пишу музыку", 1),
    ("меня зовут", 1),
    ("у меня есть команда", 1),
    ("моя любимая игра", 1),

    ("земля вращается вокруг солнца", 2),
    ("вода кипит при ста градусах", 2),
    ("скорость света триста тысяч километров", 2),
    ("пайтон это язык программирования", 2),
    ("юнити это игровой движок", 2),
    ("научный факт о космосе", 2)
]

STOP_WORDS = {
    "что", "какой", "какую", "какие", "как", "где", "расскажи",
    "напомни", "про", "о", "об", "такое", "у", "или", "нет", "да",
    "это", "и", "в", "на", "с", "а", "но", "не", "знаешь", "привет", "здравствуй",
    "кем", "чем", "кого", "чего", "кому", "чему"
}

PRONOUNS = {
    "я", "меня", "мне", "мной", "мой", "моя", "моё", "мое", "мои",
    "ты", "тебя", "тебе", "тобой", "твой", "твоя", "твоё", "твое", "твои",
    "мы", "вы", "наш", "ваш"
}

SYNONYMS = {
    "файл": ["документ", "объект данных"],
    "данных": ["информации", "сведений"],
    "информации": ["данных"],
    "проще": ["короче", "иными словами"],
    "большие": ["огромные", "крупные"],
    "делаю": ["создаю", "разрабатываю"]
}

PROPER_NAMES = {
    "c#": "C#",
    "c++": "C++",
    ".net": ".NET",
    "unity": "Unity",
    "python": "Python",
    "microsoft": "Microsoft",
    "ии": "ИИ",
    "пк": "ПК",
    "ос": "ОС"
}

TO_AI_MAP = {
    "ты": "я", "тебя": "меня", "тебе": "мне", "тобой": "мной",
    "твой": "мой", "твоя": "моя", "твоё": "моё", "твое": "мое",
    "твои": "мои", "твоих": "моих", "твоим": "моим",
    "пишешь": "пишу", "хочешь": "хочу", "можешь": "могу",
    "видишь": "вижу", "любишь": "люблю", "спишь": "сплю",
    "сидишь": "сижу", "идёшь": "иду", "идешь": "иду",
    "живёшь": "живу", "живешь": "живу", "берёшь": "беру",
    "берешь": "беру", "ждёшь": "жду", "ждешь": "жду",
    "ешь": "ем", "дашь": "дам", "создаёшь": "создаю", "создаешь": "создаю"
}

TO_USER_MAP = {
    "я": "ты", "меня": "тебя", "мне": "тебе", "мной": "тобой",
    "мой": "твой", "моя": "твоя", "моё": "твоё", "мое": "твое",
    "мои": "твои", "моих": "твоих", "моим": "твоим",
    "мы": "вы", "наш": "ваш",
    "пишу": "пишешь", "хочу": "хочешь", "могу": "можешь",
    "вижу": "видишь", "люблю": "любишь", "сплю": "спишь",
    "сижу": "сидишь", "иду": "идёшь", "живу": "живёшь",
    "беру": "берёшь", "жду": "ждёшь", "ем": "ешь", "дам": "дашь",
    "говорю": "говоришь", "смотрю": "смотришь", "учу": "учишь",
    "учусь": "учишься", "создаю": "создаёшь"
}

def conjugate_to_ai(word):
    if word in TO_AI_MAP:
        return TO_AI_MAP[word]
    if word.endswith(("ешься", "ёшься", "ишься")) and len(word) > 5:
        stem = word[:-4]
        base = stem[:-1]
        ending = "усь" if base.endswith(("ж", "ш", "ч", "щ", "ц")) else "юсь"
        return base + ending
    if word.endswith(("ешь", "ёшь", "ишь")) and len(word) > 3:
        stem = word[:-2]
        base = stem[:-1]
        ending = "у" if base.endswith(("ж", "ш", "ч", "щ", "ц")) else "ю"
        return base + ending
    return word

def conjugate_to_user(word):
    if word in TO_USER_MAP:
        return TO_USER_MAP[word]
    if word.endswith(("аюсь", "яюсь", "еюсь", "уюсь")) and len(word) > 4:
        return word[:-3] + "ешься"
    if word.endswith(("аю", "яю", "ею", "ую")) and len(word) > 3:
        return word[:-1] + "ешь"
    return word

SMALL_TALK = {
    "привет": [
        "Привет! Готов к работе и новым знаниям.",
        "Здравствуй! О чём пообщаемся сегодня?"
    ],
    "здравствуй": [
        "Привет! Что нового расскажешь?"
    ],
    "дела": [
        "Отлично! В моём словаре уже немало слов, готов учиться дальше.",
        "Всё супер, нейроны в порядке! А как твои дела?"
    ],
    "делаешь": [
        "Анализирую твои сообщения и связываю факты в памяти.",
        "Жду новых интересных фактов или вопросов!"
    ],
    "спасибо": [
        "Всегда рад помочь!",
        "Обращайся, я всё запомню."
    ],
    "круто": [
        "Спасибо! Стараюсь становиться умнее с каждым запуском."
    ]
}
CONCEPT_GROUPS = {
    "обуч": "learn_concept",
    "учит": "learn_concept",
    "учиш": "learn_concept",
    "дела": "make_concept",
    "созд": "make_concept",
    "разр": "make_concept",
    "пише": "make_concept",
    "зову": "name_concept",
    "имя": "name_concept"
}

def clean_words(text):
    raw_tokens = re.findall(r'\.?[а-яёa-z0-9#+]+(?:[-.][а-яёa-z0-9#+]+)*', text.lower())
    return [t for t in raw_tokens if t not in {".", "-"}]

def normalize_stem(word):
    stem = word if len(word) <= 4 else word[:4]
    return CONCEPT_GROUPS.get(stem, stem)

def tokenize_for_speech(text):
    raw_tokens = re.findall(r'\.?[а-яёa-z0-9#+]+(?:[-.][а-яёa-z0-9#+]+)*|[,—]|(?<=\s)-(?=\s)', text.lower())
    result = []
    for t in raw_tokens:
        if t == ".":
            continue
        elif t == "-":
            result.append("—")
        else:
            result.append(t)
    return result

def split_sentences(text):
    parts = re.split(r'[!?]+(?:\s+|$)|\.(?=\s+[А-ЯЁA-Z0-9«"]|\s*$)', text)
    return [p.strip() for p in parts if p.strip()]

def split_into_clauses(text):
    """Разбивает длинные предложения на независимые смысловые части (по ';', ', и ', ', а ', ', но ')."""
    clauses = []
    for sent in split_sentences(text):
        sub_parts = re.split(r';\s*|,\s+(?:и|а|но|однако|зато)\s+', sent, flags=re.IGNORECASE)
        for part in sub_parts:
            if part.strip():
                clauses.append(part.strip())
    return clauses

def extract_relevant_clauses(facts, question):
    """Вырезает из найденных фактов только те смысловые части, которые отвечают на вопрос."""
    raw_q = clean_words(question)
    q_words = [w for w in raw_q if w not in STOP_WORDS and w not in PRONOUNS and w != "кто"]
    q_stems = {normalize_stem(w) for w in q_words}

    all_clauses = []
    for fact in facts:
        all_clauses.extend(split_into_clauses(fact))

    # Если спросили "Кто ты?" или "Кто я?", берем только части-определения (с тире или словом "это")
    if "кто" in raw_q and not q_stems:
        defs = [c for c in all_clauses if "—" in c or " - " in c or "это" in clean_words(c)]
        return defs[:1] if defs else all_clauses[:1]

    if not q_stems:
        return all_clauses

    relevant = []
    for clause in all_clauses:
        c_stems = {normalize_stem(w) for w in clean_words(clause) if w not in STOP_WORDS}
        if q_stems & c_stems:
            relevant.append(clause)

    return relevant if relevant else all_clauses


    return relevant if relevant else all_clauses

def build_case_map(raw_texts):
    case_map = dict(PROPER_NAMES)
    for raw in raw_texts:
        for sent in split_sentences(raw):
            words = re.findall(r'\.?[А-ЯЁA-Zа-яёa-z0-9#+]+(?:[-.][А-ЯЁA-Zа-яёa-z0-9#+]+)*', sent)
            for idx, w in enumerate(words):
                upper_count = sum(1 for c in w if c.isupper())
                if upper_count >= 2 or (idx > 0 and w[0].isupper()):
                    case_map[w.lower()] = w
    return case_map

# Пути к файлам в папке data
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data_dir = os.path.join(base_dir, "data")
os.makedirs(data_dir, exist_ok=True)

brain_file = os.path.join(data_dir, "brain.npz")
vocab_file = os.path.join(data_dir, "vocab.json")
private_file = os.path.join(data_dir, "private_memory.txt")
public_file = os.path.join(data_dir, "knowledge.txt")

# 2. ЗАГРУЗКА СЛОВАРЯ И ОБУЧАЮЩЕЙ БАЗЫ
if os.path.exists(vocab_file):
    with open(vocab_file, "r", encoding="utf-8") as f:
        saved_vocab = json.load(f)
        word_list = saved_vocab["words"]
        training_data = [tuple(item) for item in saved_vocab["training_data"]]
else:
    words = set()
    for text, _ in default_training_data:
        words.update(clean_words(text))
    word_list = sorted(list(words))
    training_data = list(default_training_data)

def save_vocab():
    with open(vocab_file, "w", encoding="utf-8") as f:
        json.dump({"words": word_list, "training_data": training_data}, f, ensure_ascii=False, indent=2)

def text_to_vector(text):
    vector = np.zeros(len(word_list))
    for word in clean_words(text):
        if word in word_list:
            vector[word_list.index(word)] = 1
    return vector

def label_to_onehot(label):
    vec = np.zeros(3)
    vec[label] = 1
    return vec

# 3. НЕЙРОСЕТЬ-КЛАССИФИКАТОР С НУЛЯ
def sigmoid(x):
    return 1 / (1 + np.exp(-x))

def sigmoid_derivative(x):
    return x * (1 - x)

hidden_size = 16
output_size = 3

def train_network(epochs=4000):
    input_size = len(word_list)
    np.random.seed(42)
    w1 = np.random.uniform(-1, 1, (input_size, hidden_size))
    w2 = np.random.uniform(-1, 1, (hidden_size, output_size))
    learning_rate = 0.5

    for _ in range(epochs):
        for text, label in training_data:
            inputs = text_to_vector(text).reshape(1, -1)
            target = label_to_onehot(label).reshape(1, -1)

            hidden = sigmoid(np.dot(inputs, w1))
            output = sigmoid(np.dot(hidden, w2))

            error = target - output
            d_output = error * sigmoid_derivative(output)
            error_hidden = d_output.dot(w2.T)
            d_hidden = error_hidden * sigmoid_derivative(hidden)

            w2 += hidden.T.dot(d_output) * learning_rate
            w1 += inputs.T.dot(d_hidden) * learning_rate

    np.savez(brain_file, w1=w1, w2=w2)
    save_vocab()
    return w1, w2

if os.path.exists(brain_file):
    data = np.load(brain_file)
    if data["w1"].shape[0] == len(word_list) and data["w2"].shape[1] == output_size:
        weights_input_hidden = data["w1"]
        weights_hidden_output = data["w2"]
        print(f"Мозг загружен! В словаре {len(word_list)} слов.")
    else:
        print("Обновляю мозг под новый словарь...")
        weights_input_hidden, weights_hidden_output = train_network()
else:
    print("Создаю и обучаю мозг с нуля...")
    weights_input_hidden, weights_hidden_output = train_network()
    print("Обучение завершено!\n")

# 4. ГЕНЕРАТОР РЕЧИ НА ТРИГРАММАХ БЕЗ ПОВТОРОВ И ЛИШНЕЙ ВОДЫ
def build_trigram_model(source_texts=None):
    if source_texts is not None:
        raw_texts = source_texts
    else:
        raw_texts = [text for text, _ in training_data]
        for path in (private_file, public_file):
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    raw_texts.extend([line.strip() for line in f if line.strip()])

    trigrams = {}
    start_pairs = []
    case_map = build_case_map(raw_texts)

    for raw in raw_texts:
        # Используем смысловые части предложений, чтобы фразы не были громоздкими
        for clause in split_into_clauses(raw):
            tokens = tokenize_for_speech(clause)
            if len(tokens) < 2:
                continue
            start_pairs.append((tokens[0], tokens[1]))
            for i in range(len(tokens) - 2):
                pair = (tokens[i], tokens[i + 1])
                next_w = tokens[i + 2]
                trigrams.setdefault(pair, []).append(next_w)
            last_pair = (tokens[-2], tokens[-1])
            trigrams.setdefault(last_pair, []).append("<END>")

    return trigrams, start_pairs, case_map

def apply_perspective(tokens, perspective):
    if perspective == "to_ai":
        return [conjugate_to_ai(w) for w in tokens]
    elif perspective == "to_user":
        return [conjugate_to_user(w) for w in tokens]
    return tokens

def generate_single_sentence(trigrams, start_pairs, bigrams, case_map, target_stems, used_starts, perspective=None, max_length=40):
    available_starts = [p for p in start_pairs if p not in used_starts] or start_pairs
    # Ищем начало фразы, совпадающее по основе слова с вопросом
    matching_starts = [
        p for p in available_starts
        if normalize_stem(p[0]) in target_stems or normalize_stem(p[1]) in target_stems
    ]
    matching_pairs = [
        p for p in trigrams.keys()
        if normalize_stem(p[0]) in target_stems
    ]

    if matching_starts:
        current_pair = random.choice(matching_starts)
    elif matching_pairs:
        current_pair = random.choice(matching_pairs)
    else:
        current_pair = random.choice(available_starts)

    used_starts.add(current_pair)
    visited_pairs = {current_pair} # Защита от зацикливания внутри предложения!
    result = [current_pair[0], current_pair[1]]

    for _ in range(max_length - 2):
        if (random.random() < 0.20 and current_pair[1] not in STOP_WORDS
                and current_pair[1] not in {",", "—"} and current_pair[1] in bigrams):
            next_word = random.choice(bigrams[current_pair[1]])
        else:
            next_options = trigrams.get(current_pair, ["<END>"])
            next_word = random.choice(next_options)

        if next_word == "<END>":
            break

        next_pair = (current_pair[1], next_word)
        # Если генератор пытается пойти по второму кругу — останавливаем фразу
        if next_pair in visited_pairs:
            break

        visited_pairs.add(next_pair)
        result.append(next_word)
        current_pair = next_pair

    while result and result[-1] in {",", "—"}:
        result.pop()

    shifted = apply_perspective(result, perspective)

    paraphrased = []
    for w in shifted:
        if w in SYNONYMS and random.random() < 0.5:
            paraphrased.append(random.choice(SYNONYMS[w]))
        else:
            paraphrased.append(w)

    formatted = [case_map.get(w, w) for w in paraphrased]
    sentence = " ".join(formatted)
    sentence = re.sub(r'\s+,', ',', sentence)
    return sentence[0].upper() + sentence[1:] + "."

def generate_reply(user_text="", topic_facts=None, sentences_count=1, perspective=None, filter_clauses=False):
    # Если отвечаем на вопрос, вырезаем из фактов только нужные куски по теме
    if topic_facts is not None and filter_clauses:
        source = extract_relevant_clauses(topic_facts, user_text)
    else:
        source = topic_facts

    trigrams, start_pairs, case_map = build_trigram_model(source_texts=source)
    if not start_pairs:
        if source:
            tokens = apply_perspective(tokenize_for_speech(source[0]), perspective)
            sent = " ".join(case_map.get(w, w) for w in tokens)
            return sent[0].upper() + sent[1:] + "."
        return "Мне пока не хватает слов для ответа."

    bigrams = {}
    for (w1, w2), next_words in trigrams.items():
        bigrams.setdefault(w1, []).append(w2)
        for nw in next_words:
            if nw != "<END>":
                bigrams.setdefault(w2, []).append(nw)

    tokens = clean_words(user_text)
    meaningful = [w for w in tokens if w not in STOP_WORDS]
    target_stems = {normalize_stem(w) for w in (meaningful if meaningful else tokens)}

    used_starts = set()
    reply_parts = []
    for _ in range(sentences_count):
        sent = generate_single_sentence(trigrams, start_pairs, bigrams, case_map, target_stems, used_starts, perspective=perspective)
        if sent not in reply_parts:
            reply_parts.append(sent)

    return " ".join(reply_parts)

# 5. МАТЕМАТИЧЕСКИЙ ПОИСК ПО СМЫСЛУ (TF-IDF НА ЧИСТОМ NUMPY)
def save_fact(filepath, fact):
    existing = []
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            existing = [line.strip() for line in f.readlines()]
    if fact not in existing:
        with open(filepath, "a", encoding="utf-8") as f:
            f.write(fact + "\n")
        return True
    return False

def remove_fact(filepath, fact):
    if not os.path.exists(filepath):
        return
    with open(filepath, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f.readlines()]
    new_lines = [line for line in lines if line != fact]
    with open(filepath, "w", encoding="utf-8") as f:
        for line in new_lines:
            f.write(line + "\n")

def search_all_memories_tfidf(question):
    memories = []
    for path, tag in [(private_file, "Личное"), (public_file, "База знаний")]:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        memories.append((line.strip(), tag))
    if not memories:
        return [], None

    raw_q_words = [w for w in clean_words(question) if w not in STOP_WORDS]
    if not raw_q_words:
        last_mem, last_tag = memories[-1]
        return [last_mem], last_tag

    q_set = set(raw_q_words)
    asks_about_user = bool(q_set & {"я", "меня", "мне", "мой", "моя", "моё", "мои"})
    asks_about_ai = bool(q_set & {"ты", "тебя", "тебе", "твой", "твоя", "твоё", "твои"})

    topic_words = [w for w in raw_q_words if w not in PRONOUNS and w != "кто"]
    is_identity_question = ("кто" in q_set) and not topic_words

    active_query_tokens = [w for w in raw_q_words if w != "кто"] if is_identity_question else topic_words
    if not active_query_tokens:
        return [], None

    query_stems = [normalize_stem(w) for w in active_query_tokens]

    doc_stems_list = []
    for mem, _ in memories:
        stems = [normalize_stem(w) for w in clean_words(mem) if w not in STOP_WORDS]
        doc_stems_list.append(stems)

    all_stems = sorted(list(set(query_stems + [s for doc in doc_stems_list for s in doc])))
    vocab_size = len(all_stems)
    num_docs = len(memories)

    idf = np.zeros(vocab_size)
    for idx, stem in enumerate(all_stems):
        doc_freq = sum(1 for doc in doc_stems_list if stem in doc)
        idf[idx] = np.log((num_docs + 1) / (doc_freq + 1)) + 1.0

    q_vec = np.zeros(vocab_size)
    for stem in query_stems:
        if stem in all_stems:
            q_vec[all_stems.index(stem)] += 1.0
    q_vec = (q_vec / max(len(query_stems), 1)) * idf
    q_norm = np.linalg.norm(q_vec)
    if q_norm == 0:
        return [], None

    scored_matches = []
    for i, (mem, tag) in enumerate(memories):
        doc_stems = doc_stems_list[i]
        if not doc_stems:
            continue

        if not (set(query_stems) & set(doc_stems)):
            continue

        d_vec = np.zeros(vocab_size)
        for stem in doc_stems:
            d_vec[all_stems.index(stem)] += 1.0
        d_vec = (d_vec / len(doc_stems)) * idf
        d_norm = np.linalg.norm(d_vec)

        if d_norm > 0:
            cosine_sim = float(np.dot(q_vec, d_vec) / (q_norm * d_norm))
            if asks_about_user and tag == "Личное":
                cosine_sim += 0.25
            elif asks_about_ai and tag == "База знаний":
                cosine_sim += 0.25

            if cosine_sim > 0.05:
                scored_matches.append((cosine_sim, mem, tag))

    if not scored_matches:
        return [], None

    scored_matches.sort(key=lambda x: x[0], reverse=True)
    top_matches = scored_matches[:3]
    matched_texts = [item[1] for item in top_matches]
    main_tag = top_matches[0][2]

    return matched_texts, main_tag

def is_question(text):
    q_starters = (
        "что", "какой", "какую", "какие", "как", "где", "кто", "кем", "чем", "кого", "чего",
        "расскажи", "напомни", "помнишь", "у кого", "ты знаешь", "зачем", "почему"
    )
    clean_t = text.strip().lower()
    return clean_t.endswith("?") or clean_t.startswith(q_starters)

def learn_and_classify(text, chosen_class):
    for w in clean_words(text):
        if w not in word_list:
            word_list.append(w)
    word_list.sort()
    lower_t = text.lower()
    updated = False
    for i, (t, _) in enumerate(training_data):
        if t == lower_t:
            training_data[i] = (lower_t, chosen_class)
            updated = True
            break
    if not updated:
        training_data.append((lower_t, chosen_class))

    print("   Перестраиваю нейроны...")
    w1, w2 = train_network(epochs=3500)
    return w1, w2

def process_and_reply(text, best_class, confidence, learned_now=False):
    status = "Выучил" if learned_now else f"{confidence*100:.0f}%"
    
    if best_class == 0:
        mem_note = "Болтовня"
        reply = generate_reply(user_text=text, sentences_count=1, perspective="to_ai")
    elif best_class == 1:
        saved = save_fact(private_file, text)
        mem_note = "Личное: сохранил" if saved else "Личное: уже помню"
        reply = generate_reply(user_text=text, topic_facts=[text], sentences_count=1, perspective="to_user")
    elif best_class == 2:
        saved = save_fact(public_file, text)
        mem_note = "База: сохранил" if saved else "База: уже помню"
        reply = generate_reply(user_text=text, topic_facts=[text], sentences_count=1, perspective="to_ai")

    print(f"[{mem_note} | {status}] -> ИИ: {reply}\n")

# 6. ГЛАВНЫЙ ЦИКЛ ОБЩЕНИЯ
waiting_for_explanation = False
last_phrase = None
last_class = None

print("--- ИИ (TF-IDF) готов! Команды: 'память', '/исправь', '/забудь', 'выход' ---")
while True:
    user_input = input("Ты: ").strip()
    if not user_input:
        continue
    if user_input.lower() == "выход":
        break
    
    if user_input.lower() == "память":
        print("\n--- [ЛИЧНАЯ ПАМЯТЬ (только на ПК)] ---")
        if os.path.exists(private_file):
            with open(private_file, "r", encoding="utf-8") as f:
                print(f.read().strip() or "Пусто.")
        else:
            print("Пусто.")

        print("\n--- [ОБЩАЯ БАЗА ЗНАНИЙ (для GitHub)] ---")
        if os.path.exists(public_file):
            with open(public_file, "r", encoding="utf-8") as f:
                print(f.read().strip() or "Пусто.")
        else:
            print("Пусто.")
        print()
        continue

    if user_input.lower() in ("/исправь", "исправь"):
        if not last_phrase:
            print("-> ИИ: Пока нечего исправлять (сначала напиши фразу в этом сеансе).\n")
            continue
        print(f"   Исправляем фразу: «{last_phrase}»")
        choice = input("   Куда её отнести? (0 = болтовня, 1 = личное, 2 = база знаний): ").strip()
        if choice in ("0", "1", "2"):
            new_class = int(choice)
            if last_class == 1:
                remove_fact(private_file, last_phrase)
            elif last_class == 2:
                remove_fact(public_file, last_phrase)

            weights_input_hidden, weights_hidden_output = learn_and_classify(last_phrase, new_class)
            last_class = new_class
            process_and_reply(last_phrase, new_class, 1.0, learned_now=True)
        else:
            print("   Отменено.\n")
        continue

    if user_input.lower() in ("/забудь", "забудь"):
        all_entries = []
        for path, tag in [(private_file, "Личное"), (public_file, "База знаний")]:
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    for line in f:
                        if line.strip():
                            all_entries.append((path, tag, line.strip()))
        if not all_entries:
            print("-> ИИ: В памяти пока нет ни одной записи.\n")
            continue

        print("\n--- [ЧТО УДАЛИТЬ ИЗ ПАМЯТИ?] ---")
        for idx, (_, tag, text) in enumerate(all_entries, 1):
            print(f"  {idx}. [{tag}] {text}")
        del_choice = input("Введи номер записи для удаления (или Enter для отмены): ").strip()
        if del_choice.isdigit() and 1 <= int(del_choice) <= len(all_entries):
            target_path, target_tag, target_text = all_entries[int(del_choice) - 1]
            remove_fact(target_path, target_text)
            print(f"-> ИИ: Удалил из раздела «{target_tag}»: «{target_text}»\n")
        else:
            print("   Отменено.\n")
        continue

    if user_input.startswith("/"):
        print("-> ИИ: Неизвестная команда. Доступны: 'память', '/исправь', '/забудь', 'выход'.\n")
        continue

    sentences = split_sentences(user_input)
    greeting_prefix = ""
    effective_input = user_input

    if len(sentences) > 1:
        first_tokens = set(clean_words(sentences[0]))
        if first_tokens & {"привет", "здравствуй"}:
            greeting_prefix = "Привет! "
            effective_input = " ".join(sentences[1:])

    user_tokens = set(clean_words(effective_input))
    small_talk_match = user_tokens & set(SMALL_TALK.keys())
    if small_talk_match and len(user_tokens) <= 4 and not is_question(effective_input):
        key = random.choice(list(small_talk_match))
        print(f"-> ИИ: {random.choice(SMALL_TALK[key])}\n")
        continue

    if not greeting_prefix and (user_tokens & {"привет", "здравствуй"}) and len(user_tokens) <= 2:
        print(f"-> ИИ: {random.choice(SMALL_TALK['привет'])}\n")
        continue

    if waiting_for_explanation and not is_question(effective_input):
        waiting_for_explanation = False
        personal_pronouns = {"я", "меня", "мне", "мой", "моя", "моё", "мои", "мы", "наш"}
        auto_class = 1 if (user_tokens & personal_pronouns) else 2
        weights_input_hidden, weights_hidden_output = learn_and_classify(effective_input, auto_class)
        last_phrase, last_class = effective_input, auto_class
        process_and_reply(effective_input, auto_class, 1.0, learned_now=True)
        continue

    waiting_for_explanation = False

    if is_question(effective_input):
        matched_facts, tag = search_all_memories_tfidf(effective_input)
        if matched_facts:
            # Считаем, сколько релевантных смысловых частей нашлось
            relevant_clauses = extract_relevant_clauses(matched_facts, effective_input)
            num_sentences = min(2, len(relevant_clauses))
            persp = "to_user" if tag == "Личное" else "to_ai"
            own_words = generate_reply(
                user_text=effective_input,
                topic_facts=matched_facts,
                sentences_count=num_sentences,
                perspective=persp,
                filter_clauses=True
            )
            print(f"-> ИИ ({tag}): {greeting_prefix}{own_words}\n")
        else:
            print(f"-> ИИ: {greeting_prefix}Я пока не знаю об этом. Объясни мне, и я запомню!\n")
            waiting_for_explanation = True
        continue

    vec = text_to_vector(effective_input).reshape(1, -1)
    hidden = sigmoid(np.dot(vec, weights_input_hidden))
    probs = sigmoid(np.dot(hidden, weights_hidden_output))[0]
    
    best_class = int(np.argmax(probs))
    confidence = probs[best_class]

    personal_pronouns = {"я", "меня", "мне", "мой", "моя", "моё", "мои", "мы", "наш"}
    if (user_tokens & personal_pronouns) and best_class == 2:
        best_class = 1

    if confidence < 0.60:
        print(f"-> ИИ: {greeting_prefix}Незнакомые слова (уверенность {confidence*100:.0f}%).")
        choice = input("   Что это? (0 = болтовня, 1 = личное, 2 = факт для базы, Enter = пропустить): ").strip()
        if choice in ("0", "1", "2"):
            chosen_class = int(choice)
            weights_input_hidden, weights_hidden_output = learn_and_classify(effective_input, chosen_class)
            last_phrase, last_class = effective_input, chosen_class
            process_and_reply(effective_input, chosen_class, 1.0, learned_now=True)
        else:
            print(f"-> ИИ: {greeting_prefix}{generate_reply(user_text=effective_input, perspective='to_ai')}\n")
    else:
        last_phrase, last_class = effective_input, best_class
        process_and_reply(effective_input, best_class, confidence)
