import unittest
from unittest import mock

from mcdreforged.mcdr_server import MCDReforgedServer
from mcdreforged.mcdr_state import ServerState
from mcdreforged.process.server_process_manager import ProcessNotRunning


class SendWhenStoppedTestCase(unittest.TestCase):
	def __make_server(self, state: ServerState) -> MCDReforgedServer:
		server = MCDReforgedServer.__new__(MCDReforgedServer)
		server.server_state = state
		server._MCDReforgedServer__encoding_method = 'utf8'
		server.logger = mock.Mock()
		server.process_manager = mock.Mock()
		server._MCDReforgedServer__tr = lambda key, *args: key if not args else (key, args)
		return server

	def test_0_send_running(self):
		server = self.__make_server(ServerState.RUNNING)
		server.send('tellraw @a "hello"')
		server.process_manager.write.assert_called_once_with(b'tellraw @a "hello"\n')
		server.logger.warning.assert_not_called()

	def test_1_send_when_stopped(self):
		server = self.__make_server(ServerState.STOPPED)
		server.send('tellraw @a "hello"')
		server.process_manager.write.assert_not_called()
		self.assertEqual(2, server.logger.warning.call_count)
		self.assertEqual('send.send_when_stopped', server.logger.warning.call_args_list[0].args[0])

	def test_2_send_when_stdin_closed(self):
		for exc in (ConnectionResetError(), BrokenPipeError(), ProcessNotRunning('process not running')):
			with self.subTest(exc=type(exc).__name__):
				server = self.__make_server(ServerState.STOPPING)
				server.process_manager.write.side_effect = exc
				server.send('tellraw @a "hello"')
				server.process_manager.write.assert_called_once()
				self.assertEqual(2, server.logger.warning.call_count)
				self.assertEqual('send.send_when_stopped', server.logger.warning.call_args_list[0].args[0])
				self.assertEqual(
					("send.send_when_stopped.text", (repr('tellraw @a "hello"'),)),
					server.logger.warning.call_args_list[1].args[0],
				)


if __name__ == '__main__':
	unittest.main()
