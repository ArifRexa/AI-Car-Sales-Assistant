from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model
from authentication.serializers import (
    UserRegistrationSerializer,
    DealerRegistrationSerializer,
    UserProfileUpdateSerializer,
)
from authentication.models import Dealer
from django.core.files.uploadedfile import SimpleUploadedFile
from io import BytesIO
from PIL import Image

User = get_user_model()

class SerializerTests(APITestCase):
    def setUp(self):
        self.user_data = {
            'email': 'test@example.com',
            'name': 'Test User',
            'password': 'securepassword123'
        }
        self.user = User.objects.create_user(**self.user_data)

    def test_user_registration_serializer(self):
        data = {
            'name': 'New User',
            'email': 'new@example.com',
            'password': 'securepassword123'
        }
        serializer = UserRegistrationSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        self.assertTrue(User.objects.filter(email='new@example.com').exists())

    def test_dealer_registration_serializer(self):
        data = {
            'email': 'dealer@example.com',
            'name': 'Dealer User',
            'password': 'securepassword123'
        }
        serializer = DealerRegistrationSerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        self.assertTrue(User.objects.filter(email='dealer@example.com').exists())
        self.assertTrue(Dealer.objects.filter(user__email='dealer@example.com').exists())

    def test_user_profile_update_serializer(self):
        # Create a valid JPEG image
        image = Image.new('RGB', (100, 100), color='red')
        image_io = BytesIO()
        image.save(image_io, format='JPEG')
        image_io.seek(0)
        uploaded_image = SimpleUploadedFile("test.jpg", image_io.read(), content_type="image/jpeg")
        
        data = {
            'name': 'Updated Name',
            'profile_picture': uploaded_image
        }
        serializer = UserProfileUpdateSerializer(instance=self.user, data=data, partial=True)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        self.user.refresh_from_db()
        self.assertEqual(self.user.name, 'Updated Name')
        self.assertTrue(self.user.profile_picture)

    def test_invalid_password(self):
        data = {
            'name': 'Invalid User',
            'email': 'invalid@example.com',
            'password': 'short'
        }
        serializer = UserRegistrationSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('password', serializer.errors)