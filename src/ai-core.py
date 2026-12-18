import numpy as np
import os
import re
import json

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

def clean_words(text):
    return re.findall(r'[а-яёa-z0-9]+', text.lower())

# Пути к файлам
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data_dir = os.path.join(base_dir, "data")
os.makedirs(data_dir, exist_ok=True)

brain_file = os.path.join(data_dir, "brain.npz")
vocab_file = os.path.join(data_dir, "vocab.json")        # Словарь и примеры (в GitHub)
private_file = os.path.join(data_dir, "private_memory.txt") # Только на ПК
public_file = os.path.join(data_dir, "knowledge.txt")       # Для GitHub

# 2. ЗАГРУЗКА ИЛИ СОЗДАНИЕ СЛОВАРЯ И ОБУЧАЮЩЕЙ БАЗЫ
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

# 3. МАТЕМАТИКА И ОБУЧЕНИЕ НЕЙРОСЕТИ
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

# Загружаем мозг или обучаем заново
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

# 4. РАБОТА С ПАМЯТЬЮ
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

def search_all_memories(question):
    memories = []
    for path, tag in [(private_file, "Личное"), (public_file, "База знаний")]:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        memories.append((line.strip(), tag))
    if not memories:
        return None, None

    stop_words = {"что", "какой", "какую", "какие", "как", "где", "кто", "расскажи", "напомни", "про", "о", "об", "я", "мой", "моя", "мои", "такое", "у"}
    q_words = set(clean_words(question)) - stop_words
    if not q_words:
        return memories[-1]

    best_match, best_tag, max_overlap = None, None, 0
    for mem, tag in memories:
        m_words = set(clean_words(mem))
        overlap = sum(1 for qw in q_words for mw in m_words if len(qw) >= 3 and len(mw) >= 3 and qw[:4] == mw[:4])
        if overlap > max_overlap:
            max_overlap = overlap
            best_match, best_tag = mem, tag

    return best_match, best_tag

def is_question(text):
    q_starters = ("что", "какой", "какую", "какие", "как", "где", "кто", "расскажи", "напомни", "помнишь", "у кого")
    clean_t = text.strip().lower()
    return clean_t.endswith("?") or clean_t.startswith(q_starters)

def handle_classification(text, best_class, confidence, learned_now=False):
    prefix = "[Выучил и понял]" if learned_now else f"[Уверенность: {confidence*100:.0f}%]"
    if best_class == 0:
        print(f"{prefix} -> ИИ: Понял, просто болтаем.\n")
    elif best_class == 1:
        if save_fact(private_file, text):
            print(f"{prefix} -> ИИ: Записал в личную память (на GitHub не попадёт).\n")
        else:
            print("-> ИИ: Это уже есть в твоей личной памяти.\n")
    elif best_class == 2:
        if save_fact(public_file, text):
            print(f"{prefix} -> ИИ: Сохранил в общую базу знаний (для GitHub)!\n")
        else:
            print("-> ИИ: Этот факт уже есть в общей базе.\n")

# 5. ГЛАВНЫЙ ЦИКЛ ОБЩЕНИЯ
print("--- ИИ готов! Команды: 'память', 'выход' ---")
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

    if is_question(user_input):
        answer, tag = search_all_memories(user_input)
        if answer:
            print(f"-> ИИ [{tag}]: {answer}\n")
        else:
            print("-> ИИ: Я пока ничего об этом не знаю.\n")
        continue

    # Проверяем фразу через нейросеть
    vec = text_to_vector(user_input).reshape(1, -1)
    hidden = sigmoid(np.dot(vec, weights_input_hidden))
    probs = sigmoid(np.dot(hidden, weights_hidden_output))[0]
    
    best_class = int(np.argmax(probs))
    confidence = probs[best_class]

    personal_pronouns = {"я", "меня", "мне", "мой", "моя", "моё", "мои", "мы", "наш"}
    if set(clean_words(user_input)) & personal_pronouns and best_class == 2:
        best_class = 1

    # Если уверенность низкая (незнакомые слова) — просим пользователя обучить нейросеть!
    if confidence < 0.60:
        print(f"-> ИИ: Я не совсем понял эту фразу (уверенность всего {confidence*100:.0f}%).")
        choice = input("   Подскажи, что это? (0 = болтовня, 1 = личное, 2 = факт для базы, Enter = пропустить): ").strip()
        if choice in ("0", "1", "2"):
            chosen_class = int(choice)
            # Добавляем новые слова в словарь
            for w in clean_words(user_input):
                if w not in word_list:
                    word_list.append(w)
            word_list.sort()
            # Добавляем фразу в примеры и переобучаем мозг
            training_data.append((user_input.lower(), chosen_class))
            print("   Секунду, перестраиваю нейроны под новые слова...")
            weights_input_hidden, weights_hidden_output = train_network(epochs=3000)
            handle_classification(user_input, chosen_class, 1.0, learned_now=True)
        else:
            print("   Пропустили.\n")
    else:
        handle_classification(user_input, best_class, confidence)
