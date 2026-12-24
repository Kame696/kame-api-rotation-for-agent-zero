### kame_state
Read-only state of KAME API Rotation, the plugin that chooses the API key and the model of every request here: models overloaded now, keys free, where the time of the last replies went, which model gave each answer and used each tool. Use it when the user asks about API keys, quota, which model you are or did what, switches, slow or stuck replies, or KAME; do not search files or logs for that.
usage:
~~~json
{
    "thoughts": ["The user asks how the keys are; KAME knows."],
    "headline": "Reading KAME's state",
    "tool_name": "kame_state",
    "tool_args": {}
}
~~~
