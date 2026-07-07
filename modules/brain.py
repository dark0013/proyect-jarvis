from modules.agent import Agent
from modules.commands import handle_command
from modules.hud_state import hud_state
from modules.logger import setup_logger
from modules.memory import Memory


logger = setup_logger("jarvis.brain")


class Brain:
    def __init__(self):
        self.memory = Memory()
        self.agent = Agent(self.memory)

    def process(self, user_input):
        user_input = user_input.strip()
        if not user_input:
            return "Indiqueme como puedo ayudarle."

        hud_state.set_mode("processing")
        hud_state.set_transcript(user_input)

        command_result = handle_command(user_input, self.memory)
        if command_result:
            self.memory.save_interaction(user_input, command_result)
            self.memory.log_action("local_command", user_input)
            logger.info("Comando local: %s", user_input)
            hud_state.set_exchange(user_input, command_result)
            return command_result

        response = self.agent.run(user_input)
        self.memory.save_interaction(user_input, response)
        logger.info("Respuesta agente generada")
        hud_state.set_exchange(user_input, response)
        return response