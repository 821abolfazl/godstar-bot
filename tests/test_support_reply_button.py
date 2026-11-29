# تست‌های v1.0.15: دکمه‌ی «💬 پاسخ» زیر جواب پشتیبانی برای مشتری —
# با زدن آن حالت پشتیبانی روشن می‌شود و پیام بعدی مشتری به ادمین می‌رسد.
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db import Store
import bot as godstar


def _reply_button_row(markup):
    rows = markup["inline_keyboard"]
    for row in rows:
        for button in row:
            if button.get("callback_data") == "customer_support_reply":
                return row, button
    return None, None


class SupportReplyButtonTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(state_file=os.path.join(self.tmp.name, "state.json"))
        self.store.load()
        godstar.ensure_defaults(self.store)
        self.sent = []
        self.api_calls = []
        self._orig_send = godstar.send_message
        self._orig_api = godstar.api
        self._orig_admin = godstar.ADMIN_CHAT_ID
        godstar.send_message = lambda chat_id, text, reply_markup=None: self.sent.append(
            (chat_id, text, reply_markup)) or {"message_id": 1}
        godstar.api = lambda method, **data: self.api_calls.append(
            (method, data)) or {"message_id": 99}
        godstar.ADMIN_CHAT_ID = "278899906"

    def tearDown(self):
        godstar.send_message = self._orig_send
        godstar.api = self._orig_api
        godstar.ADMIN_CHAT_ID = self._orig_admin
        self.tmp.cleanup()

    def test_text_reply_carries_reply_button_below_shop_row(self):
        godstar._send_support_reply(self.store, None, 111, "جواب پشتیبانی")
        self.assertEqual(len(self.sent), 1)
        chat_id, text, markup = self.sent[0]
        self.assertEqual(chat_id, 111)
        self.assertIn("جواب پشتیبانی", text)
        rows = markup["inline_keyboard"]
        self.assertEqual(rows[0][0]["text"], "🛍 باز کردن فروشگاه")
        row, button = _reply_button_row(markup)
        self.assertIsNotNone(button)
        self.assertEqual(button["text"], "💬 پاسخ")
        self.assertEqual(rows.index(row), 1)

    def test_photo_reply_carries_reply_button(self):
        godstar._send_support_reply(self.store, None, 111, "کپشن جواب",
                                    reply_photo_file_id="PHOTO123")
        photos = [d for m, d in self.api_calls if m == "sendPhoto"]
        self.assertEqual(len(photos), 1)
        self.assertEqual(photos[0]["photo"], "PHOTO123")
        markup = json.loads(photos[0]["reply_markup"])
        row, button = _reply_button_row(markup)
        self.assertIsNotNone(button)
        self.assertEqual(button["text"], "💬 پاسخ")
        self.assertEqual(markup["inline_keyboard"][0][0]["text"],
                         "🛍 باز کردن فروشگاه")

    def test_reply_to_original_photo_carries_reply_button(self):
        self.store.map_support_message(77, 111, orig_text="",
                                       orig_photo_file_id="ORIGPHOTO")
        godstar._send_support_reply(self.store, 77, 111, "جواب پشتیبانی")
        photos = [d for m, d in self.api_calls if m == "sendPhoto"]
        self.assertEqual(len(photos), 1)
        self.assertEqual(photos[0]["photo"], "ORIGPHOTO")
        markup = json.loads(photos[0]["reply_markup"])
        _, button = _reply_button_row(markup)
        self.assertIsNotNone(button)
        self.assertEqual(button["text"], "💬 پاسخ")

    def test_callback_arms_support_mode_and_prompts(self):
        query = {"id": "q1", "data": "customer_support_reply",
                 "message": {"chat": {"id": 111}, "message_id": 5}}
        godstar.handle_callback(self.store, query)
        self.assertTrue(self.store.in_support_mode(111))
        self.assertEqual(self.store.state["support_label"]["111"],
                         "💬 پشتیبانی")
        prompts = [t for _, t, _ in self.sent if "پیامت (متن یا عکس) را بفرست" in t]
        self.assertEqual(len(prompts), 1)
        answered = [d for m, d in self.api_calls if m == "answerCallbackQuery"]
        self.assertEqual(len(answered), 1)
        self.assertEqual(answered[0]["callback_query_id"], "q1")

    def test_callback_twice_is_harmless(self):
        query = {"id": "q1", "data": "customer_support_reply",
                 "message": {"chat": {"id": 111}, "message_id": 5}}
        godstar.handle_callback(self.store, query)
        godstar.handle_callback(self.store, query)
        self.assertTrue(self.store.in_support_mode(111))
        prompts = [t for _, t, _ in self.sent if "پیامت (متن یا عکس) را بفرست" in t]
        self.assertEqual(len(prompts), 2)

    def test_next_message_after_callback_reaches_admin(self):
        query = {"id": "q1", "data": "customer_support_reply",
                 "message": {"chat": {"id": 111}, "message_id": 5}}
        godstar.handle_callback(self.store, query)
        self.sent.clear()
        msg = {"chat": {"id": 111},
               "from": {"id": 111, "username": "tester_x",
                        "first_name": "Test"},
               "text": "پیام تستی برای پشتیبانی ۱۲۳۴۵"}
        godstar.handle_message(self.store, msg)
        admin_msgs = [t for c, t, _ in self.sent if str(c) == "278899906"]
        self.assertTrue(any("پیام تستی برای پشتیبانی ۱۲۳۴۵" in t
                            for t in admin_msgs))
        self.assertTrue(any("پیامت رسید" in t for _, t, _ in self.sent))


if __name__ == "__main__":
    unittest.main()
