
# payment method card data encryption

from djstripe.models import PaymentMethod

from django.dispatch import receiver
from django.db.models.signals import post_save

from cryptography.fernet import Fernet
import json

# Generate a key (store securely)
key = Fernet.generate_key()
f = Fernet(key)

def encrypt_json(data):
    json_string = json.dumps(data)
    encrypted_data = f.encrypt(json_string.encode())
    return encrypted_data

def decrypt_json(encrypted_data):
    decrypted_data = f.decrypt(encrypted_data).decode()
    return json.loads(decrypted_data)
@receiver(post_save, sender=PaymentMethod)
def encrypt_card_data(sender, instance, **kwargs):
    if instance.card:
        # instance.card = encrypt_json(instance.card)
        # instance.save()
        print(instance.card)

    