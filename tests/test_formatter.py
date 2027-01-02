import logging
import os
import unittest
from unittest.mock import patch

from mcdreforged.logging.formatter import MCColorFormatControl
from mcdreforged.logging.logger import MCDReforgedLogger
from mcdreforged.minecraft.rtext.style import RColor, RStyle


class FormatterColorResetTestCase(unittest.TestCase):
	def setUp(self):
		self._prev_disabled = MCColorFormatControl.console_color_disabled
		MCColorFormatControl.console_color_disabled = False

	def tearDown(self):
		MCColorFormatControl.console_color_disabled = self._prev_disabled

	def test_appends_reset_for_direct_transform(self):
		reset = RColor.reset.console_code
		out = MCColorFormatControl.modify_message_text('§7gray')
		self.assertIn(RColor.gray.console_code, out)
		self.assertTrue(out.endswith(reset), repr(out))

	def test_resets_dim_attribute_on_following_color(self):
		reset = RColor.reset.console_code
		out = MCColorFormatControl.modify_message_text('§7hint §ewarn')
		yellow_idx = out.index(RColor.yellow.console_code)
		self.assertTrue(out[:yellow_idx].endswith(reset), repr(out))
		self.assertTrue(out.endswith(reset), repr(out))

	def test_preserves_style_after_color_code(self):
		reset = RColor.reset.console_code
		out = MCColorFormatControl.modify_message_text('§7§lbold gray')
		bold_idx = out.index(RStyle.bold.console_code)
		self.assertTrue(out[:bold_idx].endswith(RColor.gray.console_code), repr(out))
		self.assertTrue(out.endswith(reset), repr(out))

	def test_console_formatter_ends_with_reset_under_no_color(self):
		reset = RColor.reset.console_code
		record = logging.LogRecord('MCDR', logging.INFO, '', 0, 'path: §7/srv/world', None, None)
		with patch.dict(os.environ, {'NO_COLOR': '1'}):
			out = MCDReforgedLogger.CONSOLE_FORMATTER.format(record)
		self.assertTrue(out.endswith(reset), repr(out))

	def test_no_extra_reset_for_plain_or_invalid_code_or_already_reset(self):
		reset = RColor.reset.console_code
		self.assertEqual('plain', MCColorFormatControl.modify_message_text('plain'))
		self.assertEqual('plain', MCColorFormatControl.modify_message_text('§zplain'))
		out = MCColorFormatControl.modify_message_text('§7gray§r')
		self.assertFalse(out.endswith(reset + reset), repr(out))
		self.assertTrue(out.endswith(reset), repr(out))

	def test_disable_console_color_strips_all_ansi(self):
		MCColorFormatControl.console_color_disabled = True
		self.assertEqual('hint warn', MCColorFormatControl.modify_message_text('§7hint §ewarn'))


if __name__ == '__main__':
	unittest.main()
