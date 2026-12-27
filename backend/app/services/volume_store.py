
import uuid

# Temporary in-memory storage for reconstructed volumes.
VOLUME_STORE = {}


def save_volume(volume):
    volume_id = str(uuid.uuid4())

    VOLUME_STORE[volume_id] = volume

    return volume_id


def get_volume(volume_id):
    return VOLUME_STORE.get(volume_id)


def delete_volume(volume_id):
    return VOLUME_STORE.pop(volume_id, None)
