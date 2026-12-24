"""KAME 1.9.1.6: the agent's read-only look at KAME (``prompts/agent.system.tool.kame_state.md``). The only file of this folder
that Agent Zero runs; the others are development tools and are not installed."""

from helpers.tool import Response, Tool


class KameState(Tool):
    async def execute(self, **kwargs):
        from usr.plugins.api_rotation_by_kame import kame_engine

        return Response(message=kame_engine.agent_detail(self.agent.context.id), break_loop=False)
