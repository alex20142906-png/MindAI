import numpy as np
import os
import re
import json
import random
from datetime import datetime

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
    "кем", "чем", "кого", "чего", "кому", "чему", "зачем", "почему", "ещё", "еще", "подробнее"
}

PRONOUNS = {
    "я", "меня", "мне", "мной", "мой", "моя", "моё", "мое", "мои",
    "ты", "тебя", "тебе", "тобой", "твой", "твоя", "твоё", "твое", "твои",
    "мы", "вы", "наш", "ваш", "он", "она", "оно", "они", "его", "её", "ее", "их", "ним", "ней", "ними"
}

CONCEPT_GROUPS = {
    "обуч": "learn_concept",
    "учит": "learn_concept",
    "учиш": "learn_concept",
    "дела": "make_concept",
    "созд": "make_concept",
    "разр": "make_concept",
    "пише": "make_concept",
    "пишу": "make_concept",
    "зову": "name_concept",
    "имя": "name_concept",
    "нуже": "use_concept",
    "нужн": "use_concept",
    "испо": "use_concept",
    "прим": "use_concept"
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
    clauses = []
    for sent in split_sentences(text):
        sub_parts = re.split(r';\s*|,\s+(?:и|а|но|однако|зато)\s+', sent, flags=re.IGNORECASE)
        for part in sub_parts:
            if part.strip():
                clauses.append(part.strip())
    return clauses

def extract_relevant_clauses(facts, question, already_shown=None):
    already_shown = already_shown or set()
    raw_q = clean_words(question)
    q_words = [w for w in raw_q if w not in STOP_WORDS and w not in PRONOUNS and w != "кто"]
    q_stems = {normalize_stem(w) for w in q_words}

    # Если у главного найденного факта (facts[0]) ещё остались нерассказанные части — берем строго их!
    if facts:
        primary_clauses = split_into_clauses(facts[0])
        fresh_primary = [c for c in primary_clauses if c not in already_shown]
        if fresh_primary and already_shown:
            return fresh_primary

    all_clauses = []
    for fact in facts:
        all_clauses.extend(split_into_clauses(fact))


    fresh_clauses = [c for c in all_clauses if c not in already_shown]
    pool = fresh_clauses if fresh_clauses else all_clauses

    if "кто" in raw_q and not q_stems:
        defs = [c for c in pool if "—" in c or " - " in c or "это" in clean_words(c)]
        return defs[:1] if defs else pool[:1]

    if not q_stems:
        return pool

    relevant = []
    for clause in pool:
        c_stems = {normalize_stem(w) for w in clean_words(clause) if w not in STOP_WORDS}
        if q_stems & c_stems:
            relevant.append(clause)

    # Если среди свежих предложений не нашлось повтора слова темы (потому что там местоимение "Он"), берем свежие!
    if not relevant and fresh_clauses:
        return fresh_clauses

    return relevant if relevant else pool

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
history_file = os.path.join(data_dir, "chat_history.json") # Эпизодическая память диалогов

# 2. ЭПИЗОДИЧЕСКАЯ ПАМЯТЬ ДИАЛОГОВ (ЖУРНАЛ БЕСЕД)
def load_chat_history():
    if os.path.exists(history_file):
        try:
            with open(history_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def append_chat_history(user_msg, ai_msg, topic_words=None):
    history = load_chat_history()
    entry = {
        "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "user": user_msg,
        "ai": ai_msg,
        "topic": topic_words or []
    }
    history.append(entry)
    # Храним последние 300 реплик, чтобы файл оставался быстрым
    if len(history) > 300:
        history = history[-300:]
    with open(history_file, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)

# 3. ЗАГРУЗКА СЛОВАРЯ И ОБУЧАЮЩЕЙ БАЗЫ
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

# 4. НЕЙРОСЕТЬ-КЛАССИФИКАТОР С НУЛЯ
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

# 5. ГЕНЕРАТОР РЕЧИ НА ТРИГРАММАХ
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
    visited_pairs = {current_pair}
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

def generate_reply(user_text="", topic_facts=None, sentences_count=1, perspective=None, filter_clauses=False, already_shown=None):
    if topic_facts is not None and filter_clauses:
        source = extract_relevant_clauses(topic_facts, user_text, already_shown=already_shown)
    else:
        source = topic_facts

    if not source:
        return "Мне пока не хватает слов для ответа."

    tokens = clean_words(user_text)
    meaningful = [w for w in tokens if w not in STOP_WORDS]
    target_stems = {normalize_stem(w) for w in (meaningful if meaningful else tokens)}

    reply_parts = []
    # Идем по отобранным свежим кускам по очереди и сразу помечаем каждый как озвученный!
    for i in range(min(sentences_count, len(source))):
        chunk = source[i]
        if already_shown is not None:
            already_shown.add(chunk)

        trigrams, start_pairs, case_map = build_trigram_model(source_texts=[chunk])
        if not start_pairs:
            t_list = apply_perspective(tokenize_for_speech(chunk), perspective)
            sent = " ".join(case_map.get(w, w) for w in t_list)
            sent = sent[0].upper() + sent[1:] + "."
        else:
            bigrams = {}
            for (w1, w2), next_words in trigrams.items():
                bigrams.setdefault(w1, []).append(w2)
                for nw in next_words:
                    if nw != "<END>":
                        bigrams.setdefault(w2, []).append(nw)
            sent = generate_single_sentence(trigrams, start_pairs, bigrams, case_map, target_stems, set(), perspective=perspective)

        if sent not in reply_parts:
            reply_parts.append(sent)

    return " ".join(reply_parts)


# 6. МАТЕМАТИЧЕСКИЙ ПОИСК ПО ПАМЯТИ И ИСТОРИИ РАЗГОВОРОВ (TF-IDF)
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

def search_chat_history_meta(question):
    """Отвечает на вопросы о самом ходе беседы ('О чём мы говорили?', 'Что я спрашивал?')."""
    q_lower = question.lower()
    meta_triggers = ("о чём мы", "о чем мы", "мы говорили", "мы общались", "в прошлый раз", "ранее говорил", "что я спрашивал", "что ты отвечал")
    if not any(t in q_lower for t in meta_triggers):
        return None

    history = load_chat_history()
    if not history:
        return "Мы ещё не общались раньше, это наш первый диалог!"

    # Берем последние несколько реплик из истории
    recent = history[-4:]
    topics = []
    for item in recent:
        if item.get("topic"):
            topics.extend(item["topic"])
    unique_topics = list(dict.fromkeys(topics))[:5]

    last_item = history[-1]
    if unique_topics:
        return f"Недавно ({last_item['time']}) мы обсуждали темы: {', '.join(unique_topics)}. Последнее, о чём ты говорил: «{last_item['user']}»."
    return f"В прошлый раз ({last_item['time']}) ты писал: «{last_item['user']}», а я ответил: «{last_item['ai']}»."

def search_all_memories_tfidf(question, required_topic_words=None):
    memories = []
    for path, tag in [(private_file, "Личное"), (public_file, "База знаний")]:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        memories.append((line.strip(), tag))

    # Также подключаем прошлые реплики пользователя из истории диалогов как запасной источник памяти
    for entry in load_chat_history()[-50:]:
        u_text = entry.get("user", "").strip()
        if u_text and not is_question(u_text) and len(clean_words(u_text)) >= 3:
            if not any(u_text == m[0] for m in memories):
                memories.append((u_text, "Из диалога"))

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
    req_stems = {normalize_stem(w) for w in required_topic_words} if required_topic_words else set()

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

        # В режиме контекста требуем обязательного присутствия слова из текущей темы
        if req_stems and not (req_stems & set(doc_stems)):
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
            # Записи из диалога имеют чуть меньший приоритет, чем проверенные факты
            if tag == "Из диалога":
                cosine_sim *= 0.85
                            # Бонус, если запись начинается прямо со слова вопроса ("Текст — это...")
            mem_clean_words = clean_words(mem)
            if mem_clean_words and mem_clean_words[0] in active_query_tokens:
                cosine_sim += 0.50
            # Бонус за точное совпадение формы слова ("текст" == "текст", а не "текста")
            elif set(active_query_tokens) & set(mem_clean_words):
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
        "расскажи", "напомни", "помнишь", "у кого", "ты знаешь", "зачем", "почему", "а ", "о чём", "о чем",
        "давай", "подробнее", "подробней", "детальнее", "продолжай"
    )
    clean_t = text.strip().lower()
    tokens = set(clean_words(clean_t))
    has_followup_word = bool(tokens & {"подробнее", "подробней", "детальнее", "продолжай"})
    return clean_t.endswith("?") or clean_t.startswith(q_starters) or has_followup_word


def is_followup_question(text):
    tokens = clean_words(text)
    meaningful = [w for w in tokens if w not in STOP_WORDS and w not in PRONOUNS and w != "кто"]
    followup_triggers = {"подробнее", "ещё", "еще", "дальше", "зачем", "почему", "подробней", "детальнее"}
    has_trigger = bool(set(tokens) & followup_triggers)
    has_reference_pronoun = bool(set(tokens) & {"он", "она", "оно", "они", "его", "её", "ее", "их", "ним", "ней", "это"})
    return (not meaningful) or (has_trigger and len(meaningful) <= 1) or (has_reference_pronoun and len(meaningful) <= 1)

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
    return reply

# 7. ГЛАВНЫЙ ЦИКЛ ОБЩЕНИЯ
waiting_for_explanation = False
last_phrase = None
last_class = None

# Восстанавливаем тему из прошлого диалога при запуске!
past_history = load_chat_history()
context_topic_words = past_history[-1].get("topic", []) if past_history else []
context_shown_clauses = set()

if past_history:
    last_time = past_history[-1].get("time", "")
    topic_hint = f" (последняя тема: {', '.join(context_topic_words)})" if context_topic_words else ""
    print(f"Вспомнил нашу прошлую беседу от {last_time}{topic_hint}.")

print("--- ИИ готов! Команды: 'память', '/история', '/исправь', '/забудь', 'выход' ---")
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

    if user_input.lower() in ("/история", "история"):
        hist = load_chat_history()
        print("\n--- [ИСТОРИЯ ПОСЛЕДНИХ ДИАЛОГОВ] ---")
        if not hist:
            print("История пока пуста.")
        else:
            for item in hist[-10:]:
                print(f"[{item['time']}] Ты: {item['user']}")
                print(f"                 ИИ: {item['ai']}")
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
            ai_reply = process_and_reply(last_phrase, new_class, 1.0, learned_now=True)
            append_chat_history(f"/исправь -> {last_phrase}", ai_reply, context_topic_words)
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
            context_topic_words = []
            context_shown_clauses.clear()
            print(f"-> ИИ: Удалил из раздела «{target_tag}»: «{target_text}»\n")
        else:
            print("   Отменено.\n")
        continue

    if user_input.startswith("/"):
        print("-> ИИ: Неизвестная команда. Доступны: 'память', '/история', '/исправь', '/забудь', 'выход'.\n")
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
    if small_talk_match and len(user_tokens) <= 4:
        key = random.choice(list(small_talk_match))
        reply_text = f"{greeting_prefix}{random.choice(SMALL_TALK[key])}"
        print(f"-> ИИ: {reply_text}\n")
        append_chat_history(user_input, reply_text, context_topic_words)
        continue

    if not greeting_prefix and (user_tokens & {"привет", "здравствуй"}) and len(user_tokens) <= 2:
        reply_text = random.choice(SMALL_TALK['привет'])
        print(f"-> ИИ: {reply_text}\n")
        append_chat_history(user_input, reply_text, context_topic_words)
        continue

    if waiting_for_explanation and not is_question(effective_input):
        waiting_for_explanation = False
        personal_pronouns = {"я", "меня", "мне", "мой", "моя", "моё", "мои", "мы", "наш"}
        auto_class = 1 if (user_tokens & personal_pronouns) else 2
        weights_input_hidden, weights_hidden_output = learn_and_classify(effective_input, auto_class)
        last_phrase, last_class = effective_input, auto_class
        context_topic_words = [w for w in clean_words(effective_input) if w not in STOP_WORDS and w not in PRONOUNS]
        context_shown_clauses.clear()
        ai_reply = process_and_reply(effective_input, auto_class, 1.0, learned_now=True)
        append_chat_history(user_input, ai_reply, context_topic_words)
        continue

    waiting_for_explanation = False

    if is_question(effective_input):
        # 1. Проверяем, не спрашивает ли пользователь о самой истории диалога ("О чём мы говорили?")
        meta_answer = search_chat_history_meta(effective_input)
        if meta_answer:
            print(f"-> ИИ [История]: {greeting_prefix}{meta_answer}\n")
            append_chat_history(user_input, meta_answer, context_topic_words)
            continue

        query_for_search = effective_input
        using_context = False

        if context_topic_words and is_followup_question(effective_input):
            query_for_search = effective_input + " " + " ".join(context_topic_words)
            using_context = True
        else:
            new_topic = [w for w in clean_words(effective_input) if w not in STOP_WORDS and w not in PRONOUNS and w != "кто"]
            if new_topic:
                context_topic_words = new_topic
                context_shown_clauses.clear()

        matched_facts, tag = search_all_memories_tfidf(
            query_for_search,
            required_topic_words=context_topic_words if using_context else None
        )
        if matched_facts:
            for mf in matched_facts[:1]:
                fact_keywords = [w for w in clean_words(mf) if w not in STOP_WORDS and w not in PRONOUNS]
                if fact_keywords and not context_topic_words:
                    context_topic_words = fact_keywords[:4]

            relevant_clauses = extract_relevant_clauses(
                matched_facts,
                query_for_search,
                already_shown=context_shown_clauses if using_context else None
            )
            num_sentences = min(2, len(relevant_clauses)) if using_context else 1
            persp = "to_user" if tag == "Личное" else "to_ai"
            own_words = generate_reply(
                user_text=query_for_search,
                topic_facts=matched_facts,
                sentences_count=num_sentences,
                perspective=persp,
                filter_clauses=True,
                already_shown=context_shown_clauses
            )
            ctx_badge = " [контекст]" if using_context else ""
            full_reply = f"{greeting_prefix}{own_words}"
            print(f"-> ИИ ({tag}{ctx_badge}): {full_reply}\n")
            append_chat_history(user_input, full_reply, context_topic_words)
        else:
            full_reply = f"{greeting_prefix}Я пока не знаю об этом. Объясни мне, и я запомню!"
            print(f"-> ИИ: {full_reply}\n")
            waiting_for_explanation = True
            append_chat_history(user_input, full_reply, context_topic_words)
        continue

    new_statement_topic = [w for w in clean_words(effective_input) if w not in STOP_WORDS and w not in PRONOUNS]
    if new_statement_topic:
        context_topic_words = new_statement_topic[:5]
        context_shown_clauses.clear()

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
            ai_reply = process_and_reply(effective_input, chosen_class, 1.0, learned_now=True)
            append_chat_history(user_input, ai_reply, context_topic_words)
        else:
            ai_reply = f"{greeting_prefix}{generate_reply(user_text=effective_input, perspective='to_ai')}"
            print(f"-> ИИ: {ai_reply}\n")
            append_chat_history(user_input, ai_reply, context_topic_words)
    else:
        last_phrase, last_class = effective_input, best_class
        ai_reply = process_and_reply(effective_input, best_class, confidence)
        append_chat_history(user_input, ai_reply, context_topic_words)
