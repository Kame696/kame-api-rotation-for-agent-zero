"""KAME 1.9.1.6: the first request of each message carries one short line about KAME (keys free, models overloaded, where
the last reply's time went), so the agent knows it without searching. It goes with Agent Zero's temporary extras, at the
end of the prompt, and is not kept in the chat. The rest is the ``kame_state`` tool's."""

from helpers.extension import Extension


class KameAwareness(Extension):
    async def execute(self, loop_data=None, **kwargs):
        try:
            agent = getattr(self, "agent", None)
            if agent is None or loop_data is None or agent.number != 0 or loop_data.iteration != 0:
                return
            from usr.plugins.api_rotation_by_kame import kame_engine

            line = kame_engine.agent_line(agent.context.id)
            if line:
                loop_data.extras_temporary["kame_api_rotation"] = line
        except Exception:
            pass
