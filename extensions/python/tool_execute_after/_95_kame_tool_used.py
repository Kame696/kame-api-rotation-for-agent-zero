"""KAME 1.9.1.6: which model used which tool, for the agent's ``kame_state`` tool. Only the tool's name is read, never its
arguments or its answer, and it is kept in memory."""

from helpers.extension import Extension


class KameToolUsed(Extension):
    async def execute(self, tool_name="", **kwargs):
        try:
            from usr.plugins.api_rotation_by_kame import kame_engine

            kame_engine.agent_used_tool(self.agent.context.id, tool_name)
        except Exception:
            pass
