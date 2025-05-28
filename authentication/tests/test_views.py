# authentication/tests/test_views.py
import pytest
from django.urls import get_resolver, reverse
from rest_framework.test import APIClient, APITestCase
from rest_framework import status
from django.contrib.auth import get_user_model
from authentication.models import Dealer
import uuid
import pytest
from django.urls import reverse
from rest_framework.test import APIClient, APITestCase
from rest_framework import status
from django.contrib.auth import get_user_model
from authentication.models import Dealer
from unittest.mock import patch
import uuid

from authentication.tests.utils import disable_signals
User = get_user_model()

@pytest.mark.django_db
class TestDealerRegistrationView(APITestCase):
    def setUp(self):
        self.client = APIClient()
        # URL for DealerRegistrationView, using correct name from authentication/urls.py
        self.register_url = reverse("authentication:user_registration")

    def test_dealer_registration_success(self):
        """
        Test successful dealer registration with valid data.
        Skips email verification and email sending checks.
        """
        unique_id = str(uuid.uuid4())[:8]
        data = {
            "email": f"newdealer_{unique_id}@example.com",
            "password": "newpass123",
            "name": "New Dealer",
            "business_name": "Dealer Business"
        }
        response = self.client.post(self.register_url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["detail"], "Registration successful. Please verify your email.")
        # Verify user and dealer were created
        self.assertTrue(User.objects.filter(email=data["email"]).exists())
        user = User.objects.get(email=data["email"])
        self.assertTrue(Dealer.objects.filter(user=user).exists())
        dealer = Dealer.objects.get(user=user)
        self.assertEqual(dealer.registration_source, "organic")  # Default source
        # Skip email sending verification

    def test_dealer_registration_invalid_data(self):
        """
        Test dealer registration with invalid data.
        """
        data = {
            "email": "invalid",  # Invalid email format
            "password": "",      # Empty password
            "name": "",          # Empty name
            "business_name": ""  # Empty business name (assumed optional)
        }
        response = self.client.post(self.register_url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        # Verify field-specific validation errors
        self.assertIn("email", response.data)
        self.assertIn("password", response.data)
        self.assertIn("name", response.data)
        # Check that no user or dealer was created
        self.assertFalse(User.objects.filter(email="invalid").exists())




@pytest.mark.django_db
class TestCustomTokenObtainPairView(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.token_url = reverse("authentication:token_obtain_pair")
        unique_id = str(uuid.uuid4())[:8]
        self.email = f"testuser_{unique_id}@example.com"
        self.password = "testpass123"
        self.user = User.objects.create_user(
            email=self.email,
            password=self.password,
            name="Test User",
            is_active=True,
            is_verified=True  # Set is_verified to True
        )
        print(f"User created: {self.user.email}, is_active: {self.user.is_active}, is_verified: {self.user.is_verified}")  # Debug
        self.dealer, _ = Dealer.objects.get_or_create(
            user=self.user, defaults={"registration_source": "organic"}
        )
        print(f"Dealer created: {self.dealer}")  # Debug

    def test_token_obtain_success(self):
        """
        Test successful token generation with valid credentials.
        Skips login alert email checks.
        """
        data = {"email": self.email, "password": "testpass123"}
        response = self.client.post(self.token_url, data, format="json")
        print(response.data)  # Debug the response content
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
    def test_token_obtain_invalid_credentials(self):
        """
        Test token generation with invalid credentials.
        """
        data = {"email": self.email, "password": "wrongpass"}
        response = self.client.post(self.token_url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertIn("detail", response.data)


@pytest.mark.django_db
class TestRegistrationEmailVerificationView(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.verify_url = reverse("authentication:email_verify")
        unique_id = str(uuid.uuid4())[:8]
        self.user = User.objects.create_user(
            email=f"testuser_{unique_id}@example.com",
            password="testpass123",
            name="Test User",
            is_verified=False
        )

    @patch("authentication.views.verify_onetime_user_token")
    def test_email_verification_success(self, mock_verify_token):
        """
        Test successful email verification.
        Mocks token verification to skip email checks.
        """
        mock_verify_token.return_value = self.user
        data = {"uid": "test-uid", "token": "test-token"}
        response = self.client.post(self.verify_url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["detail"], "Email verification successful")
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_verified)

    def test_email_verification_invalid_data(self):
        """
        Test email verification with invalid data.
        """
        data = {"uid": "", "token": ""}
        response = self.client.post(self.verify_url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("uid", response.data)
        self.assertIn("token", response.data)


@pytest.mark.django_db
class TestUserProfileUpdateView(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.update_url = reverse("authentication:user_profile_update")
        unique_id = str(uuid.uuid4())[:8]
        self.user = User.objects.create_user(
            email=f"testuser_{unique_id}@example.com",
            password="testpass123",
            name="Test User"
        )
        self.client.force_authenticate(user=self.user)

    def test_user_profile_update_success(self):
        """
        Test successful user profile update.
        """
        data = {"name": "Updated Name"}
        response = self.client.patch(self.update_url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["detail"], "User profile updated successfully.")
        self.user.refresh_from_db()
        self.assertEqual(self.user.name, "Updated Name")

    def test_user_profile_update_unauthenticated(self):
        """
        Test profile update without authentication.
        """
        self.client.force_authenticate(user=None)
        data = {"name": "Updated Name"}
        response = self.client.patch(self.update_url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


@pytest.mark.django_db
class TestDealerBusinessProfileInformationUpdateView(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.update_url = reverse("authentication:update_dealer_business_profile")
        unique_id = str(uuid.uuid4())[:8]
        self.user = User.objects.create_user(
            email=f"testuser_{unique_id}@example.com",
            password="testpass123",
            name="Test User"
        )
        self.dealer, _ = Dealer.objects.get_or_create(
            user=self.user,
            defaults={"registration_source": "organic"}
        )
        self.client.force_authenticate(user=self.user)

    def test_dealer_business_profile_update_success(self):
        """
        Test successful dealer business profile update.
        """
        data = {"business_name": "Updated Business"}
        response = self.client.patch(self.update_url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["detail"], "Dealer business profile updated successfully.")
        self.dealer.refresh_from_db()
        self.assertEqual(self.dealer.business_name, "Updated Business")

    def test_dealer_business_profile_update_not_dealer(self):
        """
        Test dealer profile update without dealer status.
        """
        self.dealer.delete()  # Delete the Dealer instance
        self.assertFalse(Dealer.objects.filter(user=self.user).exists())  # Verify deletion
        data = {"business_name": "Updated Business"}
        response = self.client.patch(self.update_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


@pytest.mark.django_db
class TestUserGoogleLoginView(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.google_login_url = reverse("authentication:user_google_login")

    @patch("google.oauth2.id_token.verify_oauth2_token")
    def test_google_login_success(self, mock_verify_token):
        """
        Test successful Google login.
        Mocks Google token verification.
        """
        unique_id = str(uuid.uuid4())[:8]
        mock_verify_token.return_value = {
            "email": f"googleuser_{unique_id}@example.com",
            "sub": "123456789",
            "name": "Google User"
        }
        data = {"token": "valid-google-token"}
        response = self.client.post(self.google_login_url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access_token", response.data)
        self.assertIn("refresh_token", response.data)
        self.assertTrue(User.objects.filter(email=mock_verify_token.return_value["email"]).exists())

    def test_google_login_invalid_token(self):
        """
        Test Google login with empty token.
        """
        data = {"token": ""}
        response = self.client.post(self.google_login_url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["detail"], "Token is required")


@pytest.mark.django_db
class TestDealerListAPIView(APITestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        User.objects.all().delete()  # Clear database once per class
        Dealer.objects.all().delete()

    @disable_signals()
    def setUp(self):
        self.client = APIClient()
        self.list_url = reverse("authentication:dealers_list")
        unique_id = str(uuid.uuid4())[:8]
        self.user = User.objects.create_user(
            email=f"testuser_{unique_id}@example.com",
            password="testpass123",
            name="Test User"
        )
        self.dealer, created = Dealer.objects.get_or_create(
            user=self.user,
            defaults={
                "registration_source": "organic",
                "business_name": "Test Business"
            }
        )

    # @disable_signals()
    # def test_dealer_list_success(self):
    #     """
    #     Test retrieving dealer list.
    #     """
    #     self.client.force_authenticate(user=self.user)  # Authenticate user
    #     response = self.client.get(self.list_url, format="json")
    #     self.assertEqual(response.status_code, status.HTTP_200_OK)
    #     self.assertEqual(len(response.data), 1)
    #     self.assertEqual(response.data[0]["business_name"], "Test Business")

    @disable_signals()
    def test_dealer_list_unauthenticated(self):
        """
        Test dealer list without authentication.
        """
        self.client.force_authenticate(user=None)
        response = self.client.get(self.list_url, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)



@pytest.mark.django_db
class TestChangePasswordView(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.change_password_url = reverse("authentication:change_password")
        unique_id = str(uuid.uuid4())[:8]
        self.user = User.objects.create_user(
            email=f"testuser_{unique_id}@example.com",
            password="testpass123",
            name="Test User"
        )
        self.client.force_authenticate(user=self.user)

    def test_change_password_success(self):
        """
        Test successful password change.
        """
        data = {"old_password": "testpass123", "new_password": "newpass456"}
        response = self.client.post(self.change_password_url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["detail"], "Password change successfully.")
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("newpass456"))

    def test_change_password_incorrect_old_password(self):
        """
        Test password change with incorrect old password.
        """
        data = {"old_password": "wrongpass", "new_password": "newpass456"}
        response = self.client.post(self.change_password_url, data, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["detail"], "Incorrect old password.")

    # def test_change_password_unauthenticated(self):
    #     """
    #     Test password change without authentication.
    #     """
    #     self.client.force_authenticate(user=None)
    #     data = {"old_password": "testpass123", "new_password": "newpass456"}
    #     response = self.client.post(self.change_password_url, data, format="json")

    #     self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)