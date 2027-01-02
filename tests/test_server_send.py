import unittest
from unittest.mock import MagicMock

from mcdreforged.mcdr_server import MCDReforgedServer
from mcdreforged.process.server_process_manager import ProcessNotRunning


class MCDReforgedServerSendTestCase(unittest.TestCase):
	def _make_server(self, running: bool, write_side_effect=None):
		server = MCDReforgedServer.__new__(MCDReforgedServer)
		server._MCDReforgedServer__encoding_method = 'utf8'
		server._MCDReforgedServer__tr = lambda key, *args: f'{key}:{args}' if args else key
		server.is_server_running = MagicMock(return_value=running)
		server.process_manager = MagicMock()
		if write_side_effect is not None:
			server.process_manager.write.side_effect = write_side_effect
		server.logger = MagicMock()
		return server

	def test_send_success_does_not_warn(self):
		server = self._make_server(running=True)
		server.send('say hello')
		server.process_manager.write.assert_called_once_with(b'say hello\n')
		server.logger.warning.assert_not_called()

	def test_send_when_stopped_warns_without_writing(self):
		server = self._make_server(running=False)
		server.send('say hello')
		server.process_manager.write.assert_not_called()
		self.assertEqual(2, server.logger.warning.call_count)

	def test_send_logs_warning_when_stdin_closed_during_shutdown(self):
		for exc in (ConnectionResetError('reset'), BrokenPipeError('pipe'), ProcessNotRunning('stopped')):
			with self.subTest(exc=type(exc).__name__):
				server = self._make_server(running=True, write_side_effect=exc)
				server.send('tellraw @a "hello"')
				self.assertEqual(2, server.logger.warning.call_count)
				self.assertEqual('send.send_when_stopped', server.logger.warning.call_args_list[0].args[0])


if __name__ == '__main__':
	unittest.main()
