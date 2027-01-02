import logging
import os
import unittest
from unittest.mock import patch

from colorama import Fore, Style

from mcdreforged.logging.formatter import MCColorFormatControl
from mcdreforged.logging.logger import MCDReforgedLogger
from mcdreforged.minecraft.rtext.style import RColor


class ConsoleColorResetTestCase(unittest.TestCase):
	def test_modify_message_text_appends_reset_after_ansi_conversion(self):
		self.assertEqual(
			MCColorFormatControl.modify_message_text('§7gray'),
			Style.RESET_ALL + Fore.WHITE + Style.DIM + 'gray' + Style.RESET_ALL,
		)
		self.assertEqual(
			MCColorFormatControl.modify_message_text('§7gray§r'),
			Style.RESET_ALL + Fore.WHITE + Style.DIM + 'gray' + Style.RESET_ALL,
		)
		self.assertEqual(
			MCColorFormatControl.modify_message_text('plain text'),
			'plain text',
		)
		self.assertEqual(
			MCColorFormatControl.modify_message_text('§oitalic'),
			'italic',
		)

	def test_color_code_resets_prior_dim_attribute(self):
		self.assertEqual(RColor.yellow.console_code, Fore.LIGHTYELLOW_EX)
		formatted = MCColorFormatControl.modify_message_text('§7tip §ewarn')
		self.assertIn(Style.RESET_ALL + Fore.LIGHTYELLOW_EX + 'warn', formatted)

	def test_console_formatter_strips_mc_ansi_under_no_color(self):
		record = logging.LogRecord('MCDR', logging.INFO, '', 0, 'path: §7/srv/world', None, None)
		with patch.dict(os.environ, {'NO_COLOR': '1'}):
			formatted = MCDReforgedLogger.CONSOLE_FORMATTER.format(record)
		self.assertNotIn('\x1b[', formatted)
		self.assertIn('path: /srv/world', formatted)


if __name__ == '__main__':
	unittest.main()
