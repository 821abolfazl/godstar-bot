# تست‌های v1.0.15: ردیف اول منوی اصلی دکمه‌ی متنی «ورود به فروشگاه»
# است (تمام‌عرض)؛ با زدن آن ربات دکمه‌ی شیشه‌ای فروشگاه را می‌فرستد
# که با initData باز می‌شود. دکمه‌ی وب‌اپ کیبورد در ۱٫۰٫۱۴ بود و
# برداشته شد: تلگرام به باز شدن از کیبورد initData نمی‌دهد و داده‌ی
# واقعی از آن مسیر 401 می‌خورد.
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db import Store
import bot as godstar


class MainKeyboardTest(unittest.TestCase):
    def test_first_row_is_full_width_text_button(self):
        for is_admin in (False, True):
            keyboard = godstar.main_keyboard(is_admin)["keyboard"]
            first = keyboard[0]
            self.assertEqual(len(first), 1)
            button = first[0]
            self.assertEqual(button["text"], "🛍 ورود به فروشگاه")
            self.assertNotIn("web_app", button)

    def test_shop_button_is_first_and_services_still_present(self):
        texts = [b["text"] for row in godstar.main_keyboard()["keyboard"]
                 for b in row]
        self.assertEqual(texts[0], "🛍 ورود به فروشگاه")
        self.assertIn("🛍 خدمات", texts)
        self.assertIn("📦 سفارش‌های من", texts)


class ServicesButtonTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(state_file=os.path.join(self.tmp.name, "state.json"))
        self.store.load()
        godstar.ensure_defaults(self.store)
        self.sent = []
        self._orig_send = godstar.send_message
        self._orig_api = godstar.api
        self._orig_admin = godstar.ADMIN_CHAT_ID
        godstar.send_message = lambda chat_id, text, reply_markup=None: self.sent.append(
            (chat_id, text, reply_markup)) or {"message_id": 1}
        godstar.api = lambda method, **data: {"message_id": 99}
        godstar.ADMIN_CHAT_ID = "278899906"

    def tearDown(self):
        godstar.send_message = self._orig_send
        godstar.api = self._orig_api
        godstar.ADMIN_CHAT_ID = self._orig_admin
        self.tmp.cleanup()

    def test_services_button_shows_services_and_points_to_blue_button(self):
        msg = {"chat": {"id": 111},
               "from": {"id": 111, "username": "tester_x",
                        "first_name": "Test"},
               "text": "🛍 خدمات"}
        godstar.handle_message(self.store, msg)
        self.assertEqual(len(self.sent), 1)
        text = self.sent[0][1]
        self.assertIn("تبلیغات تلگرام", text)
        self.assertIn("دکمه‌ی آبی «open godstar»", text)

    def test_shop_entry_button_sends_inline_webapp_button(self):
        msg = {"chat": {"id": 111},
               "from": {"id": 111, "username": "tester_x",
                        "first_name": "Test"},
               "text": "🛍 ورود به فروشگاه"}
        godstar.handle_message(self.store, msg)
        self.assertEqual(len(self.sent), 1)
        _, _, markup = self.sent[0]
        rows = markup["inline_keyboard"]
        self.assertEqual(len(rows), 1)
        button = rows[0][0]
        self.assertEqual(button["text"], "🛍 باز کردن فروشگاه")
        self.assertEqual(button["web_app"]["url"], godstar.WEBAPP_URL)


if __name__ == "__main__":
    unittest.main()
