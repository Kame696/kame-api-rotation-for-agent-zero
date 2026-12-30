### kame_state
Read-only state of KAME API Rotation, the plugin that chooses the API key and the model of every request here: models overloaded now, keys free, where the time of the last replies went, which model gave each answer and used each tool. Use it when the user asks about API keys, quota, which model you are or did what, switches, slow or stuck replies, or KAME; do not search files or logs for that.
argument about: one subject, for a short exact answer: now (models, keys free, who is overloaded, who is asked next); me (which model wrote each of your steps here and used each tool, and where the time went); why (who was asked in your last steps, who refused, why that model answered and not the first of the list); capacity (before a long task: requests of the last 24 h, keys whose day is over); rules (how KAME decides, with the numbers in force); setup (lists, Reserve marks, presets, settings and where the user changes them); today (per model: asked, answered, refused and why, usual first word); changes (what the user changed lately); limits (what KAME does not know or do). Empty: a summary.
usage:
~~~json
{
    "thoughts": ["The user asks how the keys are; KAME knows."],
    "headline": "Reading KAME's state",
    "tool_name": "kame_state",
    "tool_args": {"about": "now"}
}
~~~
