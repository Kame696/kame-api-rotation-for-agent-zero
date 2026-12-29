"""KAME 1.9.1.6: the agent's read-only look at KAME (``prompts/agent.system.tool.kame_state.md``). The only file of this folder
that Agent Zero runs; the others are development tools and are not installed."""

from helpers.tool import Response, Tool


class KameState(Tool):
    async def execute(self, **kwargs):
        from usr.plugins.api_rotation_by_kame import kame_engine

        # 1.9.1.8: asked through Agent Zero's ``parallel``, the tool runs in a chat of its own; the question is about the
        # chat the person is in (live, 2026-12-29: "No reply measured" cost one more step).
        context, asked_in = self.agent.context, ""
        if callable(getattr(context, "get_data", None)):
            asked_in = str(context.get_data("_parallel_parent_context_id") or "")
        return Response(message=kame_engine.agent_detail(asked_in or context.id, kwargs.get("about") or ""), break_loop=False)
