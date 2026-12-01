from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .forms import TellerSignUpForm
from .models import Service, Teller, Ticket
from .phone import format_phone


class PhoneFormatTests(SimpleTestCase):
    def test_local_zimbabwe_number(self):
        self.assertEqual(format_phone("0771234567", "+263"), "+263771234567")

    def test_number_without_leading_zero(self):
        self.assertEqual(format_phone("771234567", "+263"), "+263771234567")

    def test_spaces_and_dashes_are_removed(self):
        self.assertEqual(format_phone("077-123 4567", "+263"), "+263771234567")

    def test_international_number_is_kept(self):
        self.assertEqual(format_phone("+44 7700 900123", "+263"), "+447700900123")

    def test_country_code_typed_without_plus(self):
        self.assertEqual(format_phone("263771234567", "+263"), "+263771234567")

    def test_empty_or_invalid(self):
        self.assertIsNone(format_phone("", "+263"))
        self.assertIsNone(format_phone("abc", "+263"))


class CheckInTests(TestCase):
    def setUp(self):
        self.service = Service.objects.create(name="Deposit", code="DP")

    @patch("queueing.views.send_sms_notification")
    def test_check_in_creates_ticket(self, mock_sms):
        response = self.client.post(
            reverse("check_in"),
            {
                "customer_name": "Tendai",
                "phone_number": "0771234567",
                "country_code": "+263",
                "service": self.service.id,
            },
        )
        ticket = Ticket.objects.get()
        self.assertRedirects(response, reverse("ticket_success", args=[ticket.id]))
        self.assertEqual(ticket.phone_number, "+263771234567")
        self.assertEqual(ticket.status, "waiting")
        self.assertTrue(ticket.ticket_number.startswith("DP-"))
        mock_sms.assert_called_once()

    def test_missing_fields_are_rejected(self):
        self.client.post(reverse("check_in"), {"customer_name": "", "phone_number": "", "service": ""})
        self.assertEqual(Ticket.objects.count(), 0)


class AccessControlTests(TestCase):
    def test_manager_dashboard_requires_login(self):
        response = self.client.get(reverse("manager_dashboard"))
        self.assertEqual(response.status_code, 302)

    def test_teller_cannot_open_manager_dashboard(self):
        user = User.objects.create_user("teller_a", password="x")
        Teller.objects.create(user=user, name="A", counter_number=1)
        self.client.force_login(user)
        response = self.client.get(reverse("manager_dashboard"))
        self.assertEqual(response.status_code, 302)

    def test_manager_dashboard_works_with_teller_without_user(self):
        manager = User.objects.create_user("boss", password="x", is_staff=True)
        Teller.objects.create(name="No Login", counter_number=9)
        self.client.force_login(manager)
        response = self.client.get(reverse("manager_dashboard"))
        self.assertEqual(response.status_code, 200)


class TellerSignUpFormTests(TestCase):
    def _data(self, **overrides):
        data = {
            "username": "newteller",
            "first_name": "Rudo",
            "last_name": "Moyo",
            "email": "rudo@example.com",
            "password": "Str0ng!Pass#2026",
            "password_confirm": "Str0ng!Pass#2026",
            "counter_number": 3,
        }
        data.update(overrides)
        return data

    def test_valid_form_creates_teller_with_name(self):
        form = TellerSignUpForm(self._data())
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        teller = Teller.objects.get(counter_number=3)
        self.assertEqual(teller.name, "Rudo Moyo")

    def test_duplicate_counter_number_is_rejected(self):
        Teller.objects.create(name="Existing", counter_number=3)
        form = TellerSignUpForm(self._data())
        self.assertFalse(form.is_valid())
        self.assertIn("counter_number", form.errors)

    def test_password_mismatch_is_rejected(self):
        form = TellerSignUpForm(self._data(password_confirm="different"))
        self.assertFalse(form.is_valid())
