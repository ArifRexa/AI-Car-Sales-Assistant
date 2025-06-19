from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from authentication.models import Dealer, Customer, Visitor
from djstripe.models import Customer as StripeCustomer
from unittest.mock import patch

User = get_user_model()

class UserModelTests(TestCase):
    def setUp(self):
        self.user_data = {
            'email': 'test@example.com',
            'name': 'Test User',
            'password': 'securepassword123'
        }

    def test_create_user(self):
        user = User.objects.create_user(**self.user_data)
        self.assertEqual(user.email, self.user_data['email'])
        self.assertTrue(user.check_password(self.user_data['password']))
        self.assertFalse(user.is_admin)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.is_verified)
        self.assertEqual(user.user_type, 'dealer')

    def test_create_superuser(self):
        superuser = User.objects.create_superuser(
            email='admin@example.com',
            password='adminpass123',
            name='Admin User'
        )
        self.assertTrue(superuser.is_admin)
        self.assertTrue(superuser.is_staff)
        self.assertTrue(superuser.is_superuser)
        self.assertTrue(superuser.is_verified)
        self.assertEqual(superuser.user_type, 'admin')

    def test_create_dealer(self):
        with patch('djstripe.models.Customer.objects.get_or_create') as mock_stripe:
            mock_stripe.return_value = (None, True)
            user = User.objects.create_dealer(**self.user_data)
            self.assertEqual(user.user_type, 'dealer')
            self.assertTrue(Dealer.objects.filter(user=user).exists())

    def test_email_uniqueness(self):
        User.objects.create_user(**self.user_data)
        with self.assertRaises(Exception):  # Catch database-level errors
            User.objects.create_user(**self.user_data)

    def test_dealer_active_subscription(self):
        user = User.objects.create_dealer(**self.user_data)
        dealer = Dealer.objects.get(user=user)
        self.assertIsNone(dealer.active_subscription)

class CustomerModelTests(TestCase):
    def test_create_customer(self):
        customer = Customer.objects.create(
            email='customer@example.com',
            name='Customer Name'
        )
        self.assertEqual(str(customer), 'customer@example.com')

class VisitorModelTests(TestCase):
    def test_create_visitor(self):
        visitor = Visitor.objects.create(
            session_key='testsession123',
            ip_address='127.0.0.1',
            user_agent='Mozilla/5.0'
        )
        self.assertEqual(str(visitor), 'testsession123')