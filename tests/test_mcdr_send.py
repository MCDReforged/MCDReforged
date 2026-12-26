import unittest
from unittest.mock import MagicMock

from mcdreforged.mcdr_server import MCDReforgedServer
from mcdreforged.process.server_process_manager import ProcessNotRunning, ServerProcessManager


class SendErrorHandlingTestCase(unittest.TestCase):
	def _make_server(self, write_side_effect: Exception) -> MCDReforgedServer:
		server = object.__new__(MCDReforgedServer)
		server._MCDReforgedServer__encoding_method = 'utf8'  # type: ignore[attr-defined]
		server._MCDReforgedServer__tr = lambda key, *args: (key, args)  # type: ignore[attr-defined]
		server.logger = MagicMock()
		server.is_server_running = MagicMock(return_value=True)  # type: ignore[method-assign]
		server.process_manager = MagicMock()
		server.process_manager.write.side_effect = write_side_effect
		return server

	def test_send_logs_warning_on_connection_reset_or_broken_pipe(self):
		for exc in (ConnectionResetError('pipe closed'), BrokenPipeError('broken pipe')):
			with self.subTest(exc=type(exc).__name__):
				server = self._make_server(exc)
				server.send('tellraw @a "hello"')
				self.assertEqual(server.logger.warning.call_count, 2)
				first_call_key = server.logger.warning.call_args_list[0].args[0][0]
				second_call_key = server.logger.warning.call_args_list[1].args[0][0]
				self.assertEqual(first_call_key, 'send.send_fail')
				self.assertEqual(second_call_key, 'send.send_when_stopped.text')

	def test_send_logs_stopped_warning_on_process_not_running_race(self):
		server = self._make_server(ProcessNotRunning('process not running'))
		server.send('tellraw @a "hello"')
		self.assertEqual(server.logger.warning.call_count, 2)
		self.assertEqual(server.logger.warning.call_args_list[0].args[0][0], 'send.send_when_stopped')
		self.assertEqual(server.logger.warning.call_args_list[1].args[0][0], 'send.send_when_stopped.text')

	def test_process_manager_write_raises_when_process_not_alive(self):
		mgr = object.__new__(ServerProcessManager)
		fake_proc = MagicMock()
		fake_proc.is_proc_alive_and_loop_available.return_value = False
		mgr._ServerProcessManager__current_process = fake_proc  # type: ignore[attr-defined]
		with self.assertRaises(ProcessNotRunning):
			mgr.write(b'stop\n')


if __name__ == '__main__':
	unittest.main()
