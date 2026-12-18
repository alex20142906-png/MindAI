import numpy as np
import os

# 1. НАЧАЛЬНЫЙ НАБОР ФРАЗ ДЛЯ ОБУЧЕНИЯ
# 1 = важный факт о тебе/проекте, 0 = обычная болтовня
training_data = [
    ("я делаю игру", 1),
    ("мой проект на юнити", 1),
    ("я пишу музыку", 1),
    ("меня зовут", 1),
    ("привет как дела", 0),
    ("какая сегодня погода", 0),
    ("просто смотрю видео", 0),
    ("ничего не делаю", 0)
]

# 2. СЛОВАРЬ (Перевод слов в векторы из 0 и 1)
words = set()
for text, _ in training_data:
    for word in text.lower().split():
        words.add(word)
word_list = sorted(list(words))

def text_to_vector(text):
    vector = np.zeros(len(word_list))
    for word in text.lower().split():
        if word in word_list:
            vector[word_list.index(word)] = 1
    return vector

# 3. МАТЕМАТИКА НЕЙРОСЕТИ
def sigmoid(x):
    return 1 / (1 + np.exp(-x))

def sigmoid_derivative(x):
    return x * (1 - x)

input_size = len(word_list)
hidden_size = 8

# Определяем путь к папке data рядом с папкой src
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data_dir = os.path.join(base_dir, "data")
os.makedirs(data_dir, exist_ok=True)
brain_file = os.path.join(data_dir, "brain.npz")

# Загрузка весов или обучение с нуля
if os.path.exists(brain_file):
    data = np.load(brain_file)
    weights_input_hidden = data["w1"]
    weights_hidden_output = data["w2"]
    print("Мозг загружен из файла data/brain.npz!")
else:
    np.random.seed(42)
    weights_input_hidden = np.random.uniform(-1, 1, (input_size, hidden_size))
    weights_hidden_output = np.random.uniform(-1, 1, (hidden_size, 1))
    print("Создан новый мозг. Начинаю обучение...")

    learning_rate = 0.5
    for epoch in range(5000):
        for text, label in training_data:
            inputs = text_to_vector(text).reshape(1, -1)
            target = np.array([[label]])

            # Прямой проход
            hidden_layer = sigmoid(np.dot(inputs, weights_input_hidden))
            output = sigmoid(np.dot(hidden_layer, weights_hidden_output))

            # Обратное распространение ошибки
            error = target - output
            d_output = error * sigmoid_derivative(output)
            
            error_hidden = d_output.dot(weights_hidden_output.T)
            d_hidden = error_hidden * sigmoid_derivative(hidden_layer)

            weights_hidden_output += hidden_layer.T.dot(d_output) * learning_rate
            weights_input_hidden += inputs.T.dot(d_hidden) * learning_rate

    np.savez(brain_file, w1=weights_input_hidden, w2=weights_hidden_output)
    print("Обучение завершено! Веса сохранены в data/brain.npz\n")

# 4. ТЕСТ В КОНСОЛИ
while True:
    user_input = input("Напиши фразу (или 'выход'): ")
    if user_input.lower() == "выход":
        break
    
    vec = text_to_vector(user_input).reshape(1, -1)
    hidden = sigmoid(np.dot(vec, weights_input_hidden))
    prediction = sigmoid(np.dot(hidden, weights_hidden_output))[0][0]
    
    print(f"Уверенность ИИ, что это важный факт: {prediction * 100:.1f}%")
    if prediction > 0.6:
        print("-> ИИ: Понял, это важно! Буду запоминать.\n")
    else:
        print("-> ИИ: Просто болтовня.\n")
