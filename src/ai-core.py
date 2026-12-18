import numpy as np
import os
import re
import json
import random

# 1. НАЧАЛЬНЫЙ НАБОР ФРАЗ ДЛЯ ОБУЧЕНИЯ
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
    "что", "какой", "какую", "какие", "как", "где", "кто", "расскажи",
    "напомни", "про", "о", "об", "я", "мой", "моя", "моё", "мои", "такое",
    "у", "или", "нет", "да", "это", "и", "в", "на", "с", "а", "но", "не", "знаешь"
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

def clean_words(text):
    raw_tokens = re.findall(r'\.?[а-яёa-z0-9#+]+(?:[-.][а-яёa-z0-9#+]+)*', text.lower())
    return [t for t in raw_tokens if t not in {".", "-"}]

def split_sentences(text):
    parts = re.split(r'[!?]+(?:\s+|$)|\.(?=\s+[А-ЯЁA-Z0-9«"]|\s*$)', text)
    return [p.strip() for p in parts if p.strip()]

# Пути к файлам
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data_dir = os.path.join(base_dir, "data")
os.makedirs(data_dir, exist_ok=True)

brain_file = os.path.join(data_dir, "brain.npz")
vocab_file = os.path.join(data_dir, "vocab.json")
private_file = os.path.join(data_dir, "private_memory.txt")
public_file = os.path.join(data_dir, "knowledge.txt")

# 2. ЗАГРУЗКА СЛОВАРЯ И БАЗЫ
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

# 3. НЕЙРОСЕТЬ-КЛАССИФИКАТОР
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

# 4. УМНЫЙ ГЕНЕРАТОР РЕЧИ ПО НЕСКОЛЬКИМ ФАКТАМ ТЕМЫ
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

    for raw in raw_texts:
        for sent in split_sentences(raw):
            tokens = clean_words(sent)
            if len(tokens) < 2:
                continue
            start_pairs.append((tokens[0], tokens[1]))
            for i in range(len(tokens) - 2):
                pair = (tokens[i], tokens[i + 1])
                next_w = tokens[i + 2]
                trigrams.setdefault(pair, []).append(next_w)
            last_pair = (tokens[-2], tokens[-1])
            trigrams.setdefault(last_pair, []).append("<END>")

    return trigrams, start_pairs

def generate_single_sentence(trigrams, start_pairs, bigrams, target_words, used_starts, max_length=45):
    available_starts = [p for p in start_pairs if p not in used_starts] or start_pairs
    matching_starts = [p for p in available_starts if p[0] in target_words or p[1] in target_words]
    matching_pairs = [p for p in trigrams.keys() if p[0] in target_words]

    if matching_starts:
        current_pair = random.choice(matching_starts)
    elif matching_pairs:
        current_pair = random.choice(matching_pairs)
    else:
        current_pair = random.choice(available_starts)

    used_starts.add(current_pair)
    result = [current_pair[0], current_pair[1]]

    for _ in range(max_length - 2):
        if random.random() < 0.25 and current_pair[1] not in STOP_WORDS and current_pair[1] in bigrams:
            next_word = random.choice(bigrams[current_pair[1]])
        else:
            next_options = trigrams.get(current_pair, ["<END>"])
            next_word = random.choice(next_options)

        if next_word == "<END>":
            break
        result.append(next_word)
        current_pair = (current_pair[1], next_word)

    paraphrased = []
    for w in result:
        if w in SYNONYMS and random.random() < 0.5:
            paraphrased.append(random.choice(SYNONYMS[w]))
        else:
            paraphrased.append(w)

    formatted = [PROPER_NAMES.get(w, w) for w in paraphrased]
    sentence = " ".join(formatted)
    return sentence[0].upper() + sentence[1:] + "."

def generate_reply(user_text="", topic_facts=None, sentences_count=1):
    trigrams, start_pairs = build_trigram_model(source_texts=topic_facts)
    if not start_pairs:
        return topic_facts[0] if topic_facts else "Мне пока не хватает слов для ответа."

    bigrams = {}
    for (w1, w2), next_words in trigrams.items():
        bigrams.setdefault(w1, []).append(w2)
        for nw in next_words:
            if nw != "<END>":
                bigrams.setdefault(w2, []).append(nw)

    tokens = clean_words(user_text)
    meaningful = [w for w in tokens if w not in STOP_WORDS]
    target_words = meaningful if meaningful else tokens

    used_starts = set()
    reply_parts = []
    for _ in range(sentences_count):
        sent = generate_single_sentence(trigrams, start_pairs, bigrams, target_words, used_starts)
        if sent not in reply_parts:
            reply_parts.append(sent)

    return " ".join(reply_parts)

# 5. РАБОТА С ПАМЯТЬЮ И ПОИСКОМ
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

def search_all_memories(question):
    memories = []
    for path, tag in [(private_file, "Личное"), (public_file, "База знаний")]:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        memories.append((line.strip(), tag))
    if not memories:
        return [], None

    q_words = set(clean_words(question)) - STOP_WORDS
    if not q_words:
        last_mem, last_tag = memories[-1]
        return [last_mem], last_tag

    scored_matches = []
    for mem, tag in memories:
        m_words = set(clean_words(mem))
        overlap = 0
        for qw in q_words:
            if qw in m_words:
                overlap += 2
            else:
                for mw in m_words:
                    if len(qw) >= 4 and len(mw) >= 4 and qw[:4] == mw[:4]:
                        overlap += 1
        if overlap > 0:
            scored_matches.append((overlap, mem, tag))

    if not scored_matches:
        return [], None

    scored_matches.sort(key=lambda x: x[0], reverse=True)
    top_matches = scored_matches[:3]
    matched_texts = [item[1] for item in top_matches]
    main_tag = top_matches[0][2]

    return matched_texts, main_tag

def is_question(text):
    q_starters = ("что", "какой", "какую", "какие", "как", "где", "кто", "расскажи", "напомни", "помнишь", "у кого", "ты знаешь")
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
        reply = generate_reply(user_text=text, sentences_count=1)
    elif best_class == 1:
        saved = save_fact(private_file, text)
        mem_note = "Личное: сохранил" if saved else "Личное: уже помню"
        reply = generate_reply(user_text=text, topic_facts=[text], sentences_count=1)
    elif best_class == 2:
        saved = save_fact(public_file, text)
        mem_note = "База: сохранил" if saved else "База: уже помню"
        reply = generate_reply(user_text=text, topic_facts=[text], sentences_count=1)

    print(f"[{mem_note} | {status}] -> ИИ: {reply}\n")

# 6. ГЛАВНЫЙ ЦИКЛ ОБЩЕНИЯ
waiting_for_explanation = False
last_phrase = None
last_class = None

print("--- ИИ готов! Команды: 'память', '/исправь', 'выход' ---")
while True:
    user_input = input("Ты: ").strip()
    if not user_input:
        continue
    if user_input.lower() == "выход":
        break
    
    if user_input.lower() == "память":
        print("\n--- [ЛИЧНАЯ ПАМЯТЬ (только на ПК)] ---")
        print(open(private_file, encoding="utf-8").read().strip() if os.path.exists(private_file) else "Пусто.")
        print("\n--- [ОБЩАЯ БАЗА ЗНАНИЙ (для GitHub)] ---")
        print(open(public_file, encoding="utf-8").read().strip() if os.path.exists(public_file) else "Пусто.")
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

    # Защита от сохранения неизвестных системных команд со слэшем
    if user_input.startswith("/"):
        print("-> ИИ: Неизвестная команда. Доступны: 'память', '/исправь', 'выход'.\n")
        continue

    if waiting_for_explanation and not is_question(user_input):
        waiting_for_explanation = False
        personal_pronouns = {"я", "меня", "мне", "мой", "моя", "моё", "мои", "мы", "наш"}
        auto_class = 1 if (set(clean_words(user_input)) & personal_pronouns) else 2
        weights_input_hidden, weights_hidden_output = learn_and_classify(user_input, auto_class)
        last_phrase, last_class = user_input, auto_class
        process_and_reply(user_input, auto_class, 1.0, learned_now=True)
        continue

    waiting_for_explanation = False

    if is_question(user_input):
        matched_facts, tag = search_all_memories(user_input)
        if matched_facts:
            num_sentences = min(2, len(matched_facts))
            own_words = generate_reply(user_text=user_input, topic_facts=matched_facts, sentences_count=num_sentences)
            print(f"-> ИИ ({tag}): {own_words}\n")
        else:
            print("-> ИИ: Я пока не знаю об этом. Объясни мне, и я запомню!\n")
            waiting_for_explanation = True
        continue

    vec = text_to_vector(user_input).reshape(1, -1)
    hidden = sigmoid(np.dot(vec, weights_input_hidden))
    probs = sigmoid(np.dot(hidden, weights_hidden_output))[0]
    
    best_class = int(np.argmax(probs))
    confidence = probs[best_class]

    personal_pronouns = {"я", "меня", "мне", "мой", "моя", "моё", "мои", "мы", "наш"}
    if set(clean_words(user_input)) & personal_pronouns and best_class == 2:
        best_class = 1

    if confidence < 0.60:
        print(f"-> ИИ: Незнакомые слова (уверенность {confidence*100:.0f}%).")
        choice = input("   Что это? (0 = болтовня, 1 = личное, 2 = факт для базы, Enter = пропустить): ").strip()
        if choice in ("0", "1", "2"):
            chosen_class = int(choice)
            weights_input_hidden, weights_hidden_output = learn_and_classify(user_input, chosen_class)
            last_phrase, last_class = user_input, chosen_class
            process_and_reply(user_input, chosen_class, 1.0, learned_now=True)
        else:
            print(f"-> ИИ: {generate_reply(user_text=user_input)}\n")
    else:
        last_phrase, last_class = user_input, best_class
        process_and_reply(user_input, best_class, confidence)
