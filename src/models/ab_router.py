import hashlib


# Распределяем клиентов между моделями
def get_model_version(client_id):

    value = str(client_id).encode()

    client_hash = hashlib.sha256(value).hexdigest()

    group = int(client_hash, 16) % 100

    if group < 50:
        return "A"

    return "B"