
---

## 1. Необходимые переменные

```bash
docker exec amnezia-awg wg show wg0
```

Отсюда берёшь:

- `public key` → **server_public_key**
    
- `listening port` → **port**
    
- интерфейс → **wg0**
    

❗ **Важно про интерфейс:**

В WireGuard интерфейс — это имя виртуального сетевого устройства.  
В контейнере Amnezia он всегда называется:

```text
wg0
```

👉 Это фиксированное значение, поэтому:

- не нужно его искать
    
- не нужно вычислять
    
- просто используешь `"wg0"` везде в коде
    

---

## 2. Выбор IP для пользователя

Источник данных:

```bash
docker exec amnezia-awg wg show wg0
```

---

### Алгоритм:

1. Найти строки вида:
    

```text
allowed ips: 10.8.1.X/32
```

2. Извлечь IP:
    

```text
10.8.1.X
```

3. Собрать множество занятых IP:
    

```text
used_ips = {10.8.1.1, 10.8.1.2, ...}
```

4. Используя подсеть (например):
    

```text
10.8.1.0/24
```

перебрать диапазон:

```text
10.8.1.2 → 10.8.1.254
```

5. Выбрать первый IP, которого нет в `used_ips`
    

---

❗ Важно:

- `10.8.1.1` обычно уже занят
    
- начинать с `10.8.1.2`
    

---

## 3. Генерация ключей клиента

```bash
wg genkey | tee client_private.key | wg pubkey > client_public.key
```

---

## 4. Чтение ключей

```bash
CLIENT_PRIVATE=$(cat client_private.key)
CLIENT_PUBLIC=$(cat client_public.key)
```

---

## 5. Генерация PSK (pre-shared key)

```bash
wg genpsk > preshared.key
PSK=$(cat preshared.key)
```

---

## 6. Добавление пира в контейнер

```bash
docker exec -i amnezia-awg wg set wg0 \
  peer "$CLIENT_PUBLIC" \
  preshared-key /dev/stdin \
  allowed-ips 10.8.1.2/32 < preshared.key
```

---

❗ Важно:

- конструкция `<(cat file)` НЕ работает с `docker exec`
    
- используется передача через stdin (`< preshared.key`)
    

---

## 7. Проверка состояния

```bash
docker exec amnezia-awg wg show wg0
```

Проверить:

- появился новый `peer`
    
- корректный `allowed ips`
    

---

## 8. Получение параметров обфускации (Amnezia)

```bash
docker exec amnezia-awg wg show wg0
```

Извлечь:

```text
jc, jmin, jmax, s1, s2, h1, h2, h3, h4
```

---

## 9. Сбор данных для VPN-ссылки

```text
client_private_key
client_public_key
preshared_key
client_ip
server_public_key
host (публичный IP сервера)
port (из wg show)
```

---

## 10. Генерация VPN-ссылки

```python
vpn_link = generate_vpn_link(
    client_private_key=CLIENT_PRIVATE,
    client_public_key=CLIENT_PUBLIC,
    preshared_key=PSK,
    client_ip="10.8.1.2",
    server_public_key=SERVER_PUBLIC,
    host="YOUR_SERVER_IP",
    port=45853,
)
```

---

## 11. Результат

```text
vpn://....
```

---

## 12. Что делает клиент

- декодирует base64
    
- распаковывает zlib
    
- получает WireGuard конфиг
    
- поднимает VPN туннель
    

---

# ===============================

# КЛЮЧЕВЫЕ ПРАВИЛА (ВАЖНО)

# ===============================

- Один пользователь = один уникальный keypair
    
- IP должен быть уникальным (нельзя пересекать)
    
- Источник истины для IP — `wg show`, а не конфиг-файл
    
- Интерфейс всегда `wg0` (фиксирован)
    
- `host` — это внешний IP сервера, не из wg
    
- PSK передаётся через stdin при использовании docker exec
    

---

# ===============================

# ИТОГ

# ===============================

Этот алгоритм:

✔ полностью воспроизводим вручную  
✔ соответствует реальной работе WireGuard + Amnezia  
✔ может быть напрямую перенесён в backend (FastAPI / Celery)

---

Если захочешь следующий шаг — можно из этого сделать:

- один endpoint `/create-user`
    
- или полноценный control-plane API
    

Ты уже фактически описал ядро VPN-сервиса.