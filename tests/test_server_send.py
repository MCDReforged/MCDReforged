import unittest
from unittest.mock import MagicMock

from mcdreforged.mcdr_server import MCDReforgedServer
from mcdreforged.process.server_process_manager import ProcessNotRunning


class ServerSendClosedPipeTestCase(unittest.TestCase):
	def _make_server(self, write_side_effect):
		server = object.__new__(MCDReforgedServer)
		server._MCDReforgedServer__encoding_method = 'utf8'
		server.is_server_running = MagicMock(return_value=True)
		server.process_manager = MagicMock()
		server.process_manager.write.side_effect = write_side_effect
		server.logger = MagicMock()
		server._MCDReforgedServer__tr = lambda key, *args: (key, args)
		return server

	def test_closed_stdin_errors_log_warning_instead_of_raising(self):
		for exc in (ConnectionResetError('reset'), BrokenPipeError('broken'), ProcessNotRunning('stopped')):
			with self.subTest(exc=type(exc).__name__):
				server = self._make_server(exc)
				server.send('tellraw @a "hello"')
				self.assertEqual(server.logger.warning.call_count, 2)
				self.assertEqual(server.logger.warning.call_args_list[0].args[0][0], 'send.send_when_stopped')
				self.assertEqual(server.logger.warning.call_args_list[1].args[0][0], 'send.send_when_stopped.text')


if __name__ == '__main__':
	unittest.main()
