import unittest

from tests.helpers.support import client_page_payload
from vpn_monitor.admin.keyboards import client_keyboard, users_keyboard
from vpn_monitor.admin.sessions import AdminSessions
from vpn_monitor.admin.views import (
    country_flag,
    device_text,
    normalize_search_query,
)
from vpn_monitor.panel.models import ClientPage, HwidDevice


class ViewTests(unittest.TestCase):
    def test_country_flags_are_scalable_and_support_fl_alias(self) -> None:
        self.assertEqual(country_flag("DE-02"), "🇩🇪")
        self.assertEqual(country_flag("FL-01"), "🇫🇮")
        self.assertEqual(country_flag("US-10"), "🇺🇸")
        self.assertEqual(country_flag("custom"), "🌐")

    def test_subscription_url_search_uses_last_path_segment(self) -> None:
        result = normalize_search_query("https://vpn.example/sub/abcd1234")
        self.assertEqual(result, "abcd1234")

    def test_device_view_contains_hwid_details(self) -> None:
        device = HwidDevice(
            id=1,
            first_seen=1_795_997_944_000,
            last_seen=1_795_997_944_000,
            user_agent="INCY/2.6.1/ios CFNetwork/3860 Darwin/25.6.0",
            device_os="iOS",
            os_version="26.6.1",
            device_model="iPhone 16 Pro",
            fingerprint="5c522a1bae55",
        )
        text = device_text(device)
        self.assertIn("iPhone 16 Pro", text)
        self.assertIn("iOS 26.6.1", text)
        self.assertIn("5c522a1bae55", text)

    def test_long_email_does_not_overflow_callback_data(self) -> None:
        payload = client_page_payload()
        payload["items"][0]["email"] = "a" * 180 + "@example.com"
        page = ClientPage.from_payload(payload)
        keyboard = users_keyboard(page, AdminSessions(), mode="u")
        callback_data = keyboard.inline_keyboard[0][0].callback_data
        self.assertLessEqual(len(callback_data.encode("utf-8")), 64)

    def test_client_keyboard_has_native_copy_button(self) -> None:
        url = "https://sub.example.com/sub/abcd1234"
        keyboard = client_keyboard(
            token="token",
            mode="u",
            page=1,
            has_devices=False,
            subscription_url=url,
        )
        button = keyboard.inline_keyboard[0][0]
        self.assertEqual(button.copy_text.text, url)
