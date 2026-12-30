# 🐢⚡ KAME Version Evolution — Complete History

## 1.9.1.9 - The model you pick leads, and the Reserve waits for its turn (2026-12-30)

Released with Hermes 1.9.1.9.

- **Reserve, corrected.** A model marked **R** is asked only when every other model of your list has a problem now. In 1.9.1.8 (withdrawn the day it came out) an overload from hours before still counted, so the marked model could answer everything. And while all the others stay silent, the marked one starts each reply at once and one of the others is tested beside it, so nothing waits and they lead again as soon as they answer.
- **The others are asked first, in the same reply.** When the first model stays silent, the rest of the list is asked before the marked one. If all refuse, the marked model is asked at once. If most refuse, it waits the time those still open usually take, from 1.5 to 5 seconds. If all stay silent, 5 seconds, or the time the first one usually takes (10 seconds at most); no wait at all when most of them refused or stayed silent in a reply of moments before. A marked model that is silent or refuses too is asked once more, on another key.
- **What a mark buys, and what it costs.** On real keys, beside 1.9.1.7 in the same minutes, Google overloaded, 21 steps against 19: with the small model marked, a step waited 2.7 seconds on average instead of 3.9 (with it unmarked in 1.9.1.7), with 3.8 requests instead of 2.5; the better models answered 5 steps instead of 8. A small sample, taken in one evening. With nothing marked, every decision is the same as in 1.9.1.7.
- **The model you pick in a chat comes first, and your main model is right behind it.** Pick another one, an account you are logged in to included (Codex, Copilot...), and the small menu names it as the main, with the main model of your settings as its first fallback; the reply follows the same order. Each model appears once. With another model in the chat no preset is marked as in use: each one offers "Use".
- **An answer that stops after its first words no longer waits for the same model.** It had to be finished by the model that began it, even when that one was overloaded and the others were free: up to 4 minutes in real use. After 5 seconds another model of your list now goes on from where it stopped. (Agent Zero's usual replies were already written again by another model; this is for plain text.)
- **A "per minute" limit that lasts hours is read as the end of that key's day**: another model is asked at once.
- **Voice: slow models no longer hold the places of the quick one.** A sentence could be lost for half a minute behind three silent requests (voice on your Gemini keys). And it says your reply and nothing else: 1.9.1.8 sometimes read its own English instruction aloud first.
- **A preset renamed in the same instant it was saved shows its new name.**
- **The first line of the small menu speaks of a busy model only when your reply has to pass over it.** It could say "slow, your next model answers meanwhile" about the last of your list while your main model was answering. And after you pick another model in a chat, it no longer announces the next reply of the model before it.
- **An Anthropic account's wait is the one of the limit that refused.** With its week used up, the end of its 5-hour window could be read instead.
- **Small texts.** The count above a fresh list of events read "in the last just now". Asked how it works, the agent said that a key refused for its day waits for the day to turn; it is asked again after an hour.
- Everything 1.9.1.8 brought is here too.

## 1.9.1.8 - An account or a model on your computer no longer ends the task (2026-12-29, withdrawn the same day)

Released with Hermes 1.9.1.8. Use 1.9.1.9.

- **Your main model is an account (Codex, Copilot...) or a model on your own computer? KAME now helps there too.** Until 1.9.1.7 KAME had no key to change, so it stepped aside: at the plan's limit, or with the local server closed,
  the task ended with an error. Now your list goes on with the task, and the wait your account states is respected.
- **An account or a local model is never left for being slow.** It answers alone, and nothing else is asked beside it.
- **Reserve.** A small **R** beside each model of your list. A marked model answers only when the models without the mark fail or take more than 5 seconds. Nothing is marked at first: the quickest model that is free
  still goes first. A saved preset keeps its marks.
- **Your agent can ask KAME anything, and changes nothing.** Its tool `kame_state` now answers by subject: what is free now, which model wrote each step and why, how much was used today before a long task, how KAME chooses, what
  is set, what changed lately, and what KAME does not know. It reads the record, so it still knows after a restart.
- **Only one model and many keys?** When that model goes silent, KAME asks it on another free key within 21 seconds and keeps the first answer. Seen on real keys with 1.9.1.7's rules (in Hermes, the same decision core): up to 76 seconds on one silent request with 13 keys free.
- **Limits of the whole account are read as such**: OpenRouter's budget and capacity policy, NagaAI's paid requests at the same moment, Anthropic's schema compilation.
- **New: voice on your Gemini keys.** Turn on "Voice on my Gemini keys" (Settings, off at first) and Agent Zero's own microphone button and spoken replies use your Google keys instead of a model on your computer. Measured on an
  8 GB computer: the same recordings took 18 to 23 seconds with the local Whisper and 2 to 8 seconds with this, and English was understood too. What you say is sent to Google. A key that is spent, busy or silent is followed by the next.
  Agent Zero's Whisper STT and Local TTS plugins stay on: their buttons are the ones used.
- **The agent's question about its own chat** is answered about that chat also when Agent Zero asks several things at once.

## 1.9.1.7 - It keeps asking when every model is busy and spent (2026-12-24)

Released with Hermes 1.9.1.7.

- **A reply no longer goes silent when every model is busy and every key's day is over.** Google often serves a free key a few times more after calling its day over, so KAME asks such keys again, one at a time, 20 seconds after the refusal and then
  less and less often. But when every model of your list had also answered "overloaded" in the same reply, none was asked again until the first key ended its hour of rest. Seen in real use: 19 minutes without a request, while a new message got its answer
  from the third key. A reply that waits now goes on asking as a new one would.
- **With one key, that silence could last the whole hour.** One "overloaded" after the day was called over was enough. The key is now asked again when its short rest ends (30 seconds by default).
- **The same after Google refuses a request as "identical".** The reply waits the 40 seconds that refusal needs, and goes on.
- Nothing else changed. The pauses after an "overloaded" are the ones of 1.9.1.6, one used-up key is asked at a time, and it only concerns keys your provider called free.

## 1.9.1.6 - The agent knows its keys; more finished answers are read (2026-12-22)

Released with Hermes 1.9.1.6.

- **On free keys, a reply no longer waits alone on a model that is sometimes very late.** When about one reply in ten of your model comes far later than usual, and your keys still have at least twice the requests a busy
  day needs, one or two more requests leave together with the reply: to another model of your list first, then to another key. The first to answer is shown and the others are cut. It never happens on paid keys or a subscription
  login, or with "Save requests" on, and a small set of keys keeps its day.
- **Any provider: KAME knows how far a limit reaches.** A refusal may close one model on a key, or the whole key. KAME now reads it in the
  provider's own words: of 193 documented limits, 164 are read as the provider means them (107 before), 26 say nothing at all, and the other 3 come by
  a route Agent Zero does not use. When a provider says nothing, a key refused on two models is asked last, never set aside. A key with no money left rests for every
  model, not for one, and what KAME knows of a provider's address now holds on the errors real clients raise.
- **One key or one model is enough again.** Refusals that ended a reply another model or another try could still answer, and that a longer list hid. "This key
  may not use this model" now closes that model only: your other models of the same key are asked. When a model writes an answer the provider cannot
  read (Google's "malformed response", Groq's `failed_generation`), the next model answers, or the same one is asked once more. And a request a gateway such
  as OpenRouter passes back as wrong ends with that error instead of being asked for ever.
- **A key's free models and its paid ones are no longer rested together.** OpenRouter and NagaAI give the models whose name ends in `:free` a daily limit
  of their own. When that day was over, KAME also rested the paid models of the key, up to an hour; when the credit was over, also the free ones.
- **More providers read today:** Z.AI (all its plan codes, and its Chinese address), Kimi, Alibaba (every address, its plans' too), MiniMax, Azure, Perplexity,
  GigaChat, Command Code, Aion, NagaAI and the gateways that run new-api. Among them, errors that look like "no money" and are a wait of a minute, and the reverse.
- **Two settings do what they say again.** "Ceiling on any hold" is really the longest a key rests, whatever the provider asked for. "Rest after an unsized throttle" at 0 tries a key again at once: Gemini's
  bare `RESOURCE_EXHAUSTED` after 1, 2, 4, 8 seconds. By default it rests 30 (measured: a key asked again sooner answered 0 times in 73). Both had stopped working in 1.9.0.7.
- **The agent knows how KAME is doing.** With each message it gets one short line (keys free, models overloaded, where the last reply's time went), and a
  read-only tool, `kame_state`, has the detail. Ask it "how are my keys?" and it answers from KAME itself instead of searching files. It never sees a key.
  It can also tell which model gave each answer, which model used each tool and which one did the background jobs, from KAME's record and not from the
  model's own idea of its name. That detail is read only when the agent asks for it, so it adds nothing to a message.
  The line adds about 100 tokens to a message; `KAME_NO_AGENT_LINE=1` in the environment turns it off and leaves the tool.
- **Each provider has its colour.** On the Overview and in the mini menu a model's ring is drawn in its provider's colour, with the names beside "Your
  models"; your order stays. A ring in slices has one slice a key; a ring in one piece, marked "shared limit", means the provider said the limit is the
  key's and its models share it. Point at one and the others that share it light up. KAME marks it only after the provider's own words said so, and learns it again after a
  restart. A local model (Ollama, llama.cpp and others) has a colour too, and says "local model" instead of "not used yet".
- **Fewer requests wasted in a burst.** Three requests of one model that said nothing yet are enough: the next copy waits three seconds, the time
  a refusal takes to arrive, so an overloaded model no longer takes a request from every key at once.
- **More answers that were thrown away are read.** Some models write a tool call with no quotes and no marks around its text. Google ends that answer with
  no text, and Agent Zero saw an empty one. KAME reads it now, splitting it only at the arguments Agent Zero itself showed the model for
  that tool; at any doubt it asks again, as before.
- **In a busy hour, your model that answers is asked again sooner.** When every model had refused and the reply was held by one silent request to a model that almost never answered, KAME left the
  one that usually does alone for 30 to 120 seconds. Now it is asked again 10 seconds after its last refusal. Nothing changes in a calm hour.
- **A key whose day is over no longer leaves the reply alone on the next one.** When the model you wait for had just refused one key for the day, KAME went on with its next key but
  sent no other request beside it, however many keys were free: a reply once waited 45 seconds so. Now that request has company as any other.
- **A reply no longer waits on silent requests while other models rest.** When every other model of your list was marked busy from an earlier storm, a reply could stay half a minute on one or two
  requests. Now, while everything it asked stays silent, one model more is asked: after 7 seconds with one model out, 14 with two, 21 with three, as long as your free keys have room for the day.
- **Your keys stay out of every text.** Some providers repeat the key in their error. KAME removed the shapes it knew; now it removes the exact keys it uses, whatever they look like, from its logs and its page. The console names a
  short key by its last four characters only, a key pasted in the wrong place of `/kame-keys` or of a setting is not repeated, and the check of a new key never follows a redirect to another address.
- **`/model` and Enter no longer opens KAME's quota.** Agent Zero's menu also searches the descriptions, and a word in the one of `/kame-quota` took that Enter; `/per` (permissions) too. KAME is out of the way now.
  Agent Zero itself still wants a command's whole name: with Enter on `/model` it answers "Unknown command", with or without KAME; type `/models`, or click it in the menu.
- **Fallback presets.** Save your main model and its fallbacks under a name (Fallback models tab). Each preset shows its models in order, and says whether it is in use. One click uses all of it, another only its
  fallbacks and leaves your main model; update, rename and delete are on the same row. In the mini menu they are one line that opens with a click, with "+ Create a preset" at its end. The Agent Zero presets that this tab used to list are gone from it: Agent Zero has them in its
  chat, and none was changed. A list you tied to one of them still works and is still edited there.
- **The screens in the order you need them, and on a phone.** Every tab now fits a phone: the Overview takes about half the scrolling it did, Settings a quarter, and nothing runs off the side; the mini menu shows the models' whole names there.
  Fallback models: your list first, with one switch that says the truth (it stayed green with "Fallback" set to Never, and now turning it on also undoes that), then the presets, then the fine settings. Settings: one short line each and the
  rest behind the "i"; the buttons that clear or reset moved to the end, under Maintenance. "All settings" and "All events" open the other tab from its top. Keys of two models are no longer added up in one number.
- **Fallback is on or off.** "Automatic / Set time / Never" and "Fallback after (seconds)" are gone from every screen: a set time had worked as Automatic since 1.9.0.7, and how long to wait is "Wait for the first token". One switch, on the
  list, the same on the Overview and in the mini menu. A configuration that says "never", or a set time of 0, still loads and shows as off.
- "Reserve keys", hidden since 1.8.4.0, no longer shows among the advanced settings.
- **Computer use: a screenshot no longer counts as a book.** KAME measured a picture by its bytes, about fifty times what it takes of a model's memory. After one refusal "too long", every step
  with screenshots looked too long for that model; when it looked so for every model, the reply ended with nothing asked. Now a picture counts as a picture, and a size alone never ends a reply.
- **A model that cannot see pictures is not an overloaded one.** Local servers (llama.cpp, Ollama) say so with an error 500, and KAME asked again for ever. Now the next model answers, or their own
  error comes back at once.
- **A list of its own for an Agent Zero preset (issue #6, thanks to dark-penguin).** The page opens on the list the current chat uses, not on the one you looked at last. "Give it its own list" has a Cancel before you
  save, and a preset without a list of its own shows the default list it uses, where it said "no list yet".
- **A reply no longer waits with nothing left to ask.** When your last free key gave an empty answer while another model had refused the request, or when some keys were bad and the others were not allowed the
  model, KAME waited for ever. Now it asks what can still answer, and when no key can, it ends with the provider's own error.
- **A key of Agent Zero's own that is refused is asked once in a reply.** With a fallback model that used it, a wrong key was asked again and again, without a pause.
- **An overloaded model is not promised the next reply.** After a restart in a busy hour, the page could name as the next one a model KAME still held as
  overloaded, because it had not been called since the start. Now it says every model is busy, as it is.

## 1.9.1.5 - A reply no longer waits on one slow key; answers that were thrown away are read (2026-12-20)

Released with Hermes 1.9.1.5. 1.9.1.4 was never published on its own: everything under it ships here.

- **A reply no longer waits on one request.** The wait for the first word on a free key is the provider's queue, and it is
  drawn anew for each model and key. When the provider itself said that your keys have a free daily limit, a silent reply
  now also asks other models of your list, or other keys of the same one: whichever request is expected to bring the
  answer sooner than the reply would wait, and worth what it takes from the day. The first to speak is the answer and
  the others are cut. A model that always answers quickly is left alone.
- **The day is made to last.** The less a model's day has left for your next replies, the less KAME sends beside
  this one; with few keys or few models KAME keeps them for the replies to come. Models that share one daily limit at the
  provider are counted as one. A model the provider calls overloaded gets one request, never copies on other keys: in a
  storm they are refused together. Never more than sixteen requests beside a reply, not counting one refused for its quota; paid keys are never used for this. "Save
  requests", or fewer than 3 in "Most parallel requests per call", turns it all off; the panel counts each one as an
  extra request, and each one counts in its key's daily limit, also when it is cut.
- **A key called used up for the day is tried again.** A provider's daily limit does not always close at once. When no key
  is left, or a faster model has none, its keys are asked again one at a time, less and less often, instead of resting an
  hour in silence.
- **Every model of your list gets its speed measured.** One nobody has timed, or one marked busy, is heard to its first
  word when another answers first, so it takes its place or comes back. The reply never waits for it.
- **The day is counted from when it begins.** When a provider says when a key comes back, KAME takes that as the end
  of the day, so a new morning no longer pays for the evening before.
- **The list is asked in a better order.** Your main model first, as always; then the quick models in your own order,
  then the others by how soon they usually answer, then the ones never measured, then the ones that keep failing.
- **An answer cut by an overload goes on at once.** Its model was asked again only after ten seconds, with half an
  answer on the screen.
- **Agent Zero: tool calls that arrived as "empty answers" are read.** Gemini may call a tool its own way instead of
  writing the JSON Agent Zero asks for. Google ends that answer with no text and the whole call in a message Agent
  Zero's library drops, so the step looked empty, was asked again, and the model was set aside for ten minutes or more.
  API Rotation now hands that call to Agent Zero in the form it expects: no new request, no wait.
- **Agent Zero: a reply cut in the middle is written again in its place**, by the first model that answers. It was
  continued by the model that had just failed, and its new text could land inside the cut one and spoil the message.
- **Agent Zero: an answer that starts and then breaks or freezes no longer holds the reply.** The first word used to
  close every other request, so a frozen answer cost 45 seconds and the wait began again from zero. On free keys the
  others now stay open until the answer is complete: one that spoke meanwhile takes over after about three seconds of
  silence, or at once when the first one breaks. With none ready, the reply asks again after six seconds.
- **Agent Zero: good answers are no longer thrown away after a cut** (since 1.9.0.7, while a request of the cut attempt
  was still running).

## 1.9.1.4 - Events lists only real errors as errors; the fallback field keeps its focus (2026-12-17)

Not published on its own; it ships in 1.9.1.5.

- **A row in Events opens only when there is something to read.** Since 1.9.0.3 every yellow row of the Events tab
  could be clicked, also a hand-over to the next model, a wait for a key or a burst of 503s, which carry no words of
  the provider's: the row looked like an error and opened on nothing. A red row still always opens, a green one
  never; a yellow one opens only when the provider said something (its text, a code or an error type).
- **The "Fallback models" field keeps its focus (issue #1).** The page refreshes every second and drew the saved
  list again each time, so the field you typed in lost the cursor and its suggestions closed after a click. The list
  is drawn again only when it really changed.
- **On the chip menu's Utility switch, "Last replies" lists the background jobs' own answers**: the model, the one
  it stood in for, compression when it was one, and its time (or why there was no answer). On Main it lists the
  chat's replies, as before. The chat's reply line, counters and speed figures are unchanged.

## 1.9.1.3 - The main model leads again only when it is as fast (2026-12-15)

Released with Hermes 1.9.1.3.

- **A main model that comes back slow does not take the lead back.** Since 1.9.1.0 the main model, once it answered
  again beside a reply after a busy spell, led the next reply at once, even when it now took several times longer
  than the model that had been answering. Now the answer it gives beside
  the reply is timed: within twice the other model's first word, it leads again at once, as before; slower, the next
  replies start on the faster model for a while (30 s, then 1, 2, 4 and at most 5 minutes) and the main is tried
  first again after that. Nothing waits for this: the times are the ones the request already gave.
  When that window is over and the main leads again, its own first word is timed the same way against the faster
  model's usual one: still twice as slow or more, the window starts again, one step longer, instead of ending (until
  now any answer of the main ended it, so a main back slow led reply after reply at its slow pace).
- **The chip's menu is shorter.** The "Agent Zero preset" list and the model search are gone from the menu (the
  Fallback models tab keeps them; the chat's model is changed in Agent Zero's own model field). Each row says its
  state in a word or two ("14 ready", "8 of 14", "busy earlier") and the whole sentence in its tooltip, so a long
  state no longer cuts the model's name.
- **"Overloaded" says "overloaded".** A model the provider called overloaded (503, 529) read "busy earlier" in grey
  here even while its wait ran, because the page read only the window a lost race opens; Hermes read the decision
  core's own wait and said "overloaded · asked again in ..." in yellow. Agent Zero now reads the same wait, and once it
  is over both ports say "overloaded earlier" in yellow, on the menu's row and on the Overview (the page's line still
  says "Nothing wrong.": a list model may stay so for days). A 429 is a key's limit in both, never "overloaded".
- **"Events ›" beside "Last replies"** opens the API Rotation window on its Events tab.
- **The ring that pulses is the model being asked.** While another model answered because the main was busy, the
  halo stayed on the main; it now marks every model asked at that moment, and only the one answering once a reply
  started.

## 1.9.1.2 - The mini menu says what the Overview says (2026-12-14)

Released with Hermes 1.9.1.2.

- **A model held busy says so in the chip's menu.** After a Google "overloaded" storm the Overview said "busy
  earlier — asked again before it is used" under the main model while the menu's row for the same model said
  "14 ready". The menu now reads the same state as the Overview, as Hermes' menu does.

## 1.9.1.1 - An empty answer moves on, speed remembered, a clearer menu (2026-12-13)

Released with Hermes 1.9.1.1.

- **An empty answer goes to the next model at once.** In a computer-use chat of 12-13 one model answered with nothing
  46 times, key after key, and four messages never got a reply. Now the first empty answer moves the call to the next
  model of your list, and that model waits behind in that chat for 10 minutes (doubling while it repeats, up to an
  hour); an answer of it there ends the wait. Alone, it is still asked on its next key: never a stop.
- **Speed is remembered for a week**, so a fast model is not put behind a slow one after a quiet night.
- **Each request's row says what the provider counted** (prompt, cached, thinking and output tokens, why it ended).
- **The chip's menu:** every model with the Overview's ring, live, and "Last replies" again.
- **Presets on the Fallback models tab:** "Save as new preset" stores the models in use and the lists on screen as an
  Agent Zero preset; Update, Rename and Delete keep Agent Zero's preset and its lists together; each preset says
  "main model → N fallbacks".
- **Dark theme (issue #1, thanks to dark-penguin's screenshots):** the chip menu's "Agent Zero preset" list opened
  white with unreadable text; it now follows Agent Zero's theme. The model search under a new fallback row showed the
  page through it; it is solid again.
- **Utility list with no chat open:** opened from the home page, the API Rotation window's Utility list left out its
  own model (model 0, Agent Zero's utility model) and counted 1 instead of 2. It now reads Agent Zero's setting.
- **Events fit a phone:** each event is two lines, the totals two by two; a click on an error still opens it.
- **Speed is one switch:** "Save requests (one at a time)", off by default. A saved "Faster" loads as the switch off.

## 1.9.1.0 - The main model comes back, a menu that stays open, true counts (2026-12-13)

Released with Hermes 1.9.1.0. Defects of 1.9.0.9, found in the owner's own Hermes and checked in Agent Zero.

- **The main model comes back after a busy spell.** After a night of "model overloaded" answers KAME could keep the
  main model off for hours (asking it again beside a reply needed a spare request in a day's budget learned too low).
  It is asked again beside the reply on its normal clock; the reply never waits for it.
- **The chip's menu stays open on a narrow screen.** When Agent Zero moves the chip into "More controls", the way to
  KAME's menu crossed "Context window", which opened its own panel and closed KAME's. A move toward KAME's menu no
  longer does; a resting hover still opens Context window. The entry reads "API Rotation" there, not "14/14".
- **"Next reply" names the model the reply really goes to**, and a model KAME holds busy says so. "Nothing has been
  asked yet" is said only when nothing was.
- **Every model counts every key of its provider**, also keys it has not used yet.

## 1.9.0.9 - One list per role, lists per preset, the chip's menu, help and the star (2026-12-12)

Released with Hermes 1.9.0.9. The decision core is 1.9.0.7's, unchanged.

- **One lane per role.** The utility model (chat names, memory, summaries, documents) never moves to your chat's
  fallback list any more: it has its own list (Fallback models → Utility model) and its own switch. The embedding
  model rotates its own keys only. When you put the same model in both lists, the two roles share what is known
  about its keys and take different free keys.
- **Lists per Agent Zero preset.** Each of Agent Zero's model presets can keep its own lists (Fallback models → List
  for); a preset without its own uses the default list. Choosing a preset in Agent Zero chooses its lists.
- **Fallback off per model.** A model with fallback off stays on its own keys (it rotates them and waits for one)
  and never moves to a list.
- **The chip's menu is a small control panel**: each role with its chain and the model being called marked, the
  main and utility fallback switches, Agent Zero's presets, and a model search that sets the chat's model through
  Agent Zero's own per-chat override. It fits a phone.
- **A model not called yet says its keys are not known yet** (#1): before, it showed every key of every provider
  ("2 of 2": one Gemini key plus one local key).
- **The overview shows which model is being called and which answered**: a thick halo that pulses while a model is
  called, a still halo with "answered just now" for 20 s after its reply, and a Lanes card with each role's chain
  (long chains folded to "+N"). A leg with no answer in time (the stall leg) is listed as "Next key", not by its raw
  name.
- **How to install:** one key per Google project (keys of one project share one quota), the lists per role, and the
  common questions from the issues. A small "⭐ Like it? Star it on GitHub" in this panel's header (never on Agent
  Zero's own screens).
- **Your model is number 0.** In the Fallback models tab the role's own model (the chat model, or the utility model)
  is row 0 above its fallbacks 1, 2, 3, with its Fallback on/off switch, and you can change it there: "Save model"
  writes it in Agent Zero's own model settings, every other field kept. The rings and lists count the same way.
- **The line after each reply that names the model is off by default** (`reply_notice: never`): Agent Zero shows
  progress in its own bar, and the chip's menu lists the last replies. A setting you saved yourself is kept.
- **Rows count your keys.** A model of your list not called yet showed "not used yet" with 14 keys known; the
  chip's menu and the Fallback models tab now show them ("14 ready", "14 keys ready").
- **"Advanced" and "Show all" look like links** (they were drawn as plain white boxes).
- **A small gear in the chip's menu** opens this page on its first tab, Overview, and the page's heading spells
  the name out: Key-Aware Management Engine - API Rotation.
- Tests: `tests/test_v1_9_0_9_lanes.py`, `test_v1_9_0_9_lane_api.py`, `test_v1_9_0_9_issue1.py`,
  `test_v1_9_0_9_overview_lanes.py`, `test_v1_9_0_9_help_star.py`, `test_v1_9_0_9_panel_css.py`,
  `test_v1_9_0_9_title_gear.py`.

## 1.9.0.8 - Tooltips stay in Agent Zero's own boxes; the next reply is your chat's model (2026-12-07)

From the reporter's test of 1.9.0.7.1 (#1, #2) and the same checks in a real Agent Zero v2.16. Released with Hermes
1.9.0.8, so both versions carry one number again. The decision core and the walk are 1.9.0.7's.

- **The next reply is your chat's own model, before its first reply too** (#1). Right after a restart the list put
  the reporter's local model first but said "next reply: gemini-3.1-flash-lite": KAME learns a local model's key on
  its first call, and only a row with keys could be "next". The chat's own model is now the next reply whether its
  keys are known yet or not (every reply starts on it); a list model whose keys are not known is still never named.
- **One name for a local model** (#1). After one reply the same model read "hosted_vllm/qwen3.8-flash-next":
  LiteLLM's route for Agent Zero's `vllm`, `llama_cpp` and `omlx` providers. Every chat route of Agent Zero v2.16
  (`conf/model_providers.yaml`) is now left out of the name, as `gemini/` already was; the matching of models is
  unchanged. Tests: `test_v1_9_0_8_chat_model_row.py` (12).
- **Tooltips stay in Agent Zero's own tooltip boxes** (#2), below.

1.9.0.7.1's tooltip fix (#2) was measured with the browser's own tooltips. Agent Zero v2.16 shows its own instead
(`webui/components/tooltips/tooltip-store.js`): it moves every `title` into `data-bs-original-title` and redraws its
tooltip box each time a `title` is set, even with the same text. 1.9.0.7.1 read only `title`, found it gone and set it
again on every tick: in the owner's Agent Zero v2.16 the chip's title was set 12 times in 5 s under a resting pointer
and its tooltip stayed invisible. `steadyTitle` now reads the text in use from either attribute, sets it only when it
changes and never while the pointer rests on it, and clears one with an empty `title` (what that store removes). The
same Agent Zero after the fix: the chip's tooltip and a model ring's name tooltip stayed shown for 6 s, nothing
rewritten. Test: `test_agent_zeros_own_tooltips_are_not_redrawn_every_second` (an element that does what that store does).

## 1.9.0.7.1 - Tooltips stay; the list shows the open chat's model (2026-12-06)

Two fixes from a user's test of 1.9.0.7 (issues #1 and #2 reopened). The decision core and the walk are 1.9.0.7's.

- **Tooltips stay while you read them** (#2). Both pages move a clock every second. Alpine's `x-html` wrote the
  ring's drawing again on every tick even when it was the same, so the element under the pointer was a new one each
  second (measured in Chromium: the published page replaced the hovered ring 10 times in 5 s), and a tooltip with a
  countdown changed its text every second. Either closes a browser's tooltip. A drawing is now written only when it
  changes (`steadyHtml`), every tooltip of the chip and the page keeps its text while the pointer rests on it
  (`steadyTitle`), and the pointer rests on the button, never on the drawing (`pointer-events: none`). 1.9.0.7's fix
  held the page's reading, not its clock, and was checked in a test harness only; this one was measured in a browser.
- **The list shows the model of the chat you have open** (#1). Before the chat's first reply, the first row (and
  "next reply") was Agent Zero's Settings model, a local model in the reporter's case, while his chat ran its own
  Gemini preset; and the API Rotation page did not say which chat it was open on. On Agent Zero v2.16 the rows now
  follow that chat's walk: its own model (`get_chat_model_config`, the resolver Agent Zero builds the chat's model
  with), Agent Zero's main model when the walk would go there (1.8.3.1 D1; never a local one, 1.9.0.6), then your
  list. No chat named, or an older Agent Zero: as before.
- Tests: `test_v1_9_0_7_1_issues.py` (10); two structure tests read the new bindings
  (`test_v1_8_2_9_page_structure`, `test_v1_9_0_3_words`).

## 1.9.0.7 - One decision core decides every request; the cache refusal no longer ends a reply (2026-12-06)

Kept in step with Hermes 1.9.0.7: both ports now ask the same decision core (`kame_decide.py`, byte-identical to the
Hermes `core/decide.py`) what to do with every request. The old carousel, its race and the rules only it used are gone.

- **A model that cannot use the prompt cache is answered anyway** (the owner's Agent Zero, 15 of 15 replies on a
  thinking model ended with "Explicit caching is not supported"). That refusal is now read as a cache refusal: the
  same key is asked again at once without the cache, and the model is remembered. Thoughts already on the page no
  longer stop it.
- **A model-specific error on your main model hands the reply to your list and never ends it.** The request goes to
  every model of your list before anything is shown; a list model that is only busy, resting or throttled is waited
  for; only when every model refused the request itself is the first model's error shown, once.
- **When every model is busy and the one asked stays silent, the next model due for its re-test is asked beside
  it.** A model's overloaded mark also ends for good when it answers, when a re-test hears it or when you press
  Clear pool, even across a restart (the same decision core as Hermes). A mark past its re-test no longer keeps a
  model of your list out of the reply either: when the reply needs another request, that model is asked in its
  place in your list (after a storm, while the main model answered again, the rest of the list stayed marked, and a
  main model that then said nothing held the reply up to 10 minutes).
- **A reply that says nothing is asked again, one key included.** When every request of a reply is still silent at
  twice its model's late point (24 s for a model not measured yet), one more request goes out as a new reply's would:
  your next model, on a free key, or the next model due for its re-test (a busy model is due 10 s after its last
  try here, not on its long re-test step). While every request stays silent, up to
  three such requests, each once the newest is silent that long too (with one, a reply on 2026-12-06 sent nothing for
  79 s). On your only key the first goes out at the late point itself (12 s), since nothing else can help, and one
  refused at once there passes its turn to the model after it. Never into Google's refusal of repeated copies; the
  silent requests are not cut, and the first to answer is shown. Before, a reply on one key that said nothing at all
  waited up to 10 minutes.
- **One decision core for every request.** Each refusal is read as one kind - the day's quota, the minute's quota, a
  busy model, Google's refusal of repeated copies, a dead connection, a cache refusal, a request too big, a missing
  model, a request fault, a credential - and each kind has one answer: the next key at once for a key's quota (that
  key is not asked again on that model until its quota is back), the next model at once for a busy model (on its
  first 503 one other key of it is asked once, beside the next model: a lone 503 is often not a storm, and on
  2026-12-06 that key answered in seconds while the next models hung; after a second 503 no other key of it is asked
  until it is asked again on its own clock), and nothing sent to Google for 40 s after it refused a
  repeated copy of this conversation (another provider answers meanwhile). Copies of one conversation leave at least
  2 s apart.
- **A refusal belongs to the model and key that got it.** A backup's or a probe's refusal is recorded, and rests a
  key, on that backup's own model and key - never on the reply's own model (1.9.0.6 filed a probe's daily refusal on
  3.6-flash under the reply's 3.5-flash and rested a 3.5 key for an hour).
- **Backups follow the same rules everywhere:** a silent paid request is never cut while no other answered; a backup
  leaves only when the first is late for its model, on another model first, and backups stay within a tenth of the
  model's requests. The winner is noted before the others are closed. Your own settings still rule them: Speed boost
  off opens no backup, "most requests at once" caps them, "Never switch" and the per-chat flag keep every request on
  your model, and on Agent Zero's Responses transport with native tools no other model is asked beside a reply.
- **Kept from before, on the new walk:** an answer that showed text and then went silent is cut after
  `answer_quiet_s` and continued (1.9.0.1); a reply that thought and went quiet is a dropped connection after its
  learned quiet bound, and that bound is learned again after a restart; once text is on the screen a busy answer is
  retried on the same model at 15 s, then 30 s.
- **Every request is in calls.jsonl** - the lead, each backup and probe - with its role, model, conversation and quota
  bucket. Never a key, never a word of the text.
- **Background jobs keep off your chat's quota.** A chat title runs on its own model and on models outside your
  chat's quota buckets; a summary of the conversation never changes model. A memory or document job asks your chat's
  models only while their day has half its quota left.
- **The page:** tooltips on the settings tab stay up (issue #2); when a reply waits, the page says what holds it and
  whether Clear pool can help. Clear pool clears KAME's own rests and busy marks, never Google's lock or the day's
  quota.
- Settings that no longer decide anything: the first-token wait and the stream silence timeout (a silent paid request
  is never cut while no other answered), the number of seconds in "after my time" (0 still means never; any other time
  lets the list in, and the ranked list decides when), the backup budget and the burst (backups are the core's). They
  stay on the page so a saved config still loads.
- **Speed says what it does and what it spent.** Balanced races a late reply on your next model (another key of the
  same model when no other model can answer); Faster does the same since 1.9.0.7, one decision sets when for both, and
  a daily refusal no longer pauses it. So the buttons read Saver · 1x, Balanced and Faster = Balanced, without the
  old "up to 1.1x / 1.3x", which promised a cap nothing enforces. The line under them counts the requests sent beside
  a reply (a retry of a refused request is not one), this hour and since Agent Zero started, and says how many asked
  another model of your list. The settings page, `default_config.yaml` and every setting's help say what the code
  reads: the backup percentile and the two cold times only when Agent Zero names a chat; the first-token wait's Set
  time and Off work as Automatic; the stream silence timeout and the quota-run burst are not read. The Fallback
  models tab says background jobs such as memory or vision may move down your list too, while compression stays on
  its own model.

## 1.9.0.6 - A reply is never stopped, many sessions never block each other (2026-11-23)

Kept in step with the Hermes 1.9.0.6 changes that apply here. Agent Zero's KAME walks the whole model list itself, so the
Hermes hand-over limit does not exist here; this version proves the same promise and closes what the proof found.

- **A busy model is remembered again** (parity with Hermes C28). A model that answered 503 while racing beside the
  reply was not remembered busy when another model won, so in a storm each reply walked the list from the top
  again. Now it is (a 429 is still not "busy"), and a main model that said busy is never treated as merely
  "beaten inside its usual time".
- **The provider is never flooded with one request** (the owner's Hermes test, 2026-11-24). Google now refuses a
  request sent again too soon ("the QPS limit for identical or near-identical request payloads") on every key and
  model at once; rotating into it kept the limit on. That refusal now pauses the reply (2 s, then 4, 8, 16, at most
  30 s) and rests no key, a raced leg refused that way gets no replacement, and after eight 429s in a row the
  same request is asked at most once a second (2 s after sixteen, 4 s after thirty-two). The first lap over your keys
  still goes at once; a background job keeps its own request budget.
- **A local main model is never a switch target (issue #1).** With a local model as the preset's main model (llama.cpp) and two Gemini models in the
  fallback list, a chat on Gemini that found it busy was moved to the local main model, and llama.cpp reloaded its
  model for minutes. A main model that runs on your machine or network (a local server provider such as Ollama,
  llama.cpp, LM Studio, vLLM, or an `api_base` on a loopback, private or `.local` address) is now a switch target only
  when it is written in the fallback list. A reply that starts on it still walks the list. Same rule as Hermes. The
  page's Fallback models card says so.
- **The list is always walked, fast** (the owner's live test on Hermes, the same shapes here). A model that refuses
  most of its keys in one reply (429 or 503; half of a pool of four keys or more) hands the reply to the next model
  at once: a 429 rests a key 30 s, the keys came back one by one and the reply rotated on that model until the
  switch time. When a raced model fails on its leg and its replacement, the next model of the list joins the race
  while the home model thinks; a model asked beside the reply for another look no longer holds a reply whose own
  model failed. A model that only throttled (429) is moved off but never written busy: when another model of the
  race answers, a raced leg that FAILED is not counted as a silent loser (1.8.4.2: a 429 is not busy).
- **Locks audited.** No KAME lock is held across an await, a sleep or a network call. The two places that wrote to
  disk with the shared lock held (the pool-health file after a refusal or an answer, and the first read of the
  prompt-cache table) now do it after the lock is released; a slow disk can no longer stop other conversations.
- **A list model that said busy is asked again.** Once both models of your list had answered busy in one reply, the reply
  never asked them again, so a model that came back could not answer it while the best model stayed busy. They are asked
  again after one probe clock (20 s).
- **A refused best model waits for a busy list.** When every key of the best model refuses it (plan, country) and the list is
  only busy or throttled, the reply waits and walks the list again instead of ending the turn.
- **A refused request walks the list once.** A request a model refuses (404 not found, 410 gone, 413 too large, a 400
  the provider calls the request's fault, a blocked prompt) is asked of each model of your list once before anything is
  shown; when every one refuses, the first model's error is shown. A model the provider does not know is remembered for
  six hours and named on the page with the provider's "did you mean".
- **The live line looks alive.** Every in-flight state ends with the reply's running time (`· 23s`), the chip's dot
  pulses while a reply runs (still under reduced motion), and a reply that ends without an answer says
  `✕ no answer - <reason>` for ten seconds; the words are the shared table of both ports.
- **ⓘ How to install or configure.** A round "i" at the end of the page's tabs opens a five-step guide.
- **Tests.** Twelve conversations at once (eight chats and four subordinate agents) answer without waiting for each other,
  with and without the host rate limiter and with every model busy twice; every storm (busy, throttled with and without a
  return time, silent, dropped connections) on a one-provider and a mixed list answers when a model comes back; a 2 h wait with
  every key resting keeps the chat line; `max_total_wait_seconds` still ends a wait with the provider's words.


## 1.9.0.5 - While every key rests, one is asked again (2026-11-22)

Kept in step with the Hermes 1.9.0.5 changes that apply here. Verified on Agent Zero v2.16.

- **A wait is no longer silent.** When every key rests on a label with no time from the provider (Google's "PerDay"
  on keys that are not out of quota), the waiting request itself goes to one of them after 20 s, then 40, 80, 160,
  and every 300 s after that. A healthy provider answers at once; a refused request costs nothing. The chat says
  "every key resting - asking key ...abcd again (re-test 2)". A time the provider stated, a refused credential and
  money are never asked early, and one request at a time per model.
- **An account-wide hold needs a second model.** A label like `PerProject` now rests the key on the model that got it;
  it rests the key on every model of the provider only when a second model says the same within 10 minutes, or the
  provider stated a deadline, or the account is out of credit.
- **Reset says what it cleared.** "pool reset: 9 keys resting (daily 7, per minute 2), longest 52 min, 3 account
  holds, 1 busy window" - in the events, in `/kame clear-pool`, in `/kame-keys reset` and on the page. Counts only.
- **Keys are checked when you add them.** `/kame-keys add` and `import` drop empty items and repeats, name a Google key
  of the wrong shape (and still add it: you decide), and ask Google once per new key (the key in a header, 10 s). A key Google
  refuses is named and still added; no answer is said, not guessed. Never at start.
- **Leave Agent Zero clean.** `/kame-keys undo [provider]`, and "Remove API Rotation's keys" on the page, keep only the
  first key of each key line in `usr/.env` (a backup first). Run it before you remove the plugin.
- **Verified on Agent Zero v2.16.** Agent Zero now refreshes its secrets after it saves a key, so a key you add with
  `/kame-keys add` is seen without a restart.

## 1.9.0.4 - The race asks the model that answers, when it usually answers (2026-11-19)

Kept in step with the Hermes 1.9.0.4 changes. Which models race a slow reply, and when, now follow what each model
has actually done. Nothing here changes how a reply starts.

- **A faster model that answers first does not make your model "slow".** When the raced model answers inside your model's own usual time (three times its usual first word, at most half the slow bound), your model gets no slow window and no failure in its record, so the next reply still starts on it; the reply row says "faster".

- **Models that keep failing are not raced.** A model remembered as failing (its retest not yet due) is left out of
  the race, and the whole list is looked at, not only the next two entries: a fast model of your list that sat
  fourth is reached.
- **The fastest known model goes first.** Models with a learned first-word time faster than the main model's come
  first, fastest first; models with nothing learned keep your list order; models learned slower come last.
- **The next model joins when it usually answers**, not when the main model is usually slow: Balanced at its own
  median first word (2 s at least), Faster at half of it (1 s at least), never later than before. The cost is
  said plainly: with a thinking main model most replies send one more request, to a faster model of your list,
  and its answer is the reply when it comes first.
- **A raced model that fails is replaced at once** by another key of the same model (once per model per reply,
  not for a refused request, and only when another key of that model is ready).
- **First-word times are remembered on disk** (seven days, 20 per model and class), so a restart does not forget
  how fast a model is and a model that rarely answers still has a number. Clear pool forgets them too.
- `KAME_NO_REMEMBERED_TROUBLE=1` keeps 1.9.0.3's choice and timing of the raced models.
- The Windows timer fix of 1.9.0.3 stays: a wait shorter than the system clock tick no longer wakes early and
  asks for the same wait again.

## 1.9.0.3 — The screen says what happened; a silent reply keeps saying so (2026-11-18)

Kept in step with the Hermes 1.9.0.3 changes that apply to Agent Zero.

- **A failure row can always be opened.** Every error that is handed back now carries the provider's own text
  (with anything key-shaped removed) and the kind of error. A request the provider refused itself says so ("the
  provider refused the request itself, not a key - often a model name or address it does not know"), and a failure
  row opens even when the provider sent no text: it then says so and shows the error type and status.
- **A silent reply keeps saying so.** While a chat reply has had no first word, the line of "Calling LLM..." is
  redrawn every 5 seconds: "Waiting on <model> · N of M keys ready, no first word yet (Ns)", with "a backup key is
  asking too" or "<model> is asking too" when they are.
- **The Speed line says what it measures.** Only backup requests use the Speed budget, so only they are compared
  with what Speed allows. Keys asked together while the keys were running dry, and other models of your list asked
  beside a late reply, are named apart as not limited by Speed; a re-ask of a reply that stopped mid-thought has its
  own sentence.
- **The screens say "API Rotation".** Every sentence you read in the panel, the chip and the settings page names the
  product "API Rotation". Log lines, commands and setting names are unchanged.
- **"Slow" and "busy" say what they mean.** "slow to start (no first word in time)" and "overloaded (the provider
  said so)", each with a hover that explains it.
- **A background job stopped before it was sent no longer claims a timeout.**
- **The help of the automatic first-word wait states the real numbers** (30 s at least, 120 s for thinking models,
  one more second per 2,000 prompt tokens, never above 120 s).
- **A raced reply never spins on a timer that fires early.** Before Python 3.13, Windows runs a timer up to one
  clock tick (15.6 ms) early. A wait shorter than a tick could wake before its moment, find nothing due and ask for
  the same wait again, over and over; such a wait is now one tick longer. Found by the public CI before release
  (Windows, Python 3.11 and 3.12).

Do not apply here, checked in the code: the voice and listening changes (there is no voice path), and keeping a
background job on your model under "Never" (a background job here has no host fallback; its only hop is the
fallback list, which "Never" already refuses).

## 1.9.0.2 — A reply starts on a model that is not failing; the wait is said (2026-11-16)

Kept in step with the Hermes 1.9.0.2 fixes. Of the six, three apply to Agent Zero:

- **A reply no longer starts on a model that is only due a second look.** When your best model kept failing
  and the next one had failed too, that next model started the reply as soon as its second look was due (10
  minutes to 2 hours after its last failure), and a healthy model further down your list only joined at the
  race's slow bound - about 14 seconds to a first word the healthy model gives in two (seen on Hermes, the same
  rule lived here). Now the reply starts on the first model of your list that is not failing, and the model due
  its second look is asked beside it from the first instant, next to your best model's own check: if it answers
  first, the reply is its own; heard later, it is trusted again; silent or failing, that counts and its next look
  waits longer. Nobody waits for it.
- **The wait is said in the provider's words.** When every key is resting on a spent day and the provider
  named when it comes back (Google names the next midnight, US Pacific), the waiting line says that time
  beside KAME's next try. When every key has refused for a minute without naming any time, the line says so
  ("the provider gave no time") instead of only "trying another key". Nothing waits or stops differently.
- **One closing row per call without an answer.** `calls.jsonl` held one row per attempt, so a call that
  was stopped, moved to the next model of your list or failed ended on its last refusal and read like one
  still running. It now closes with one row (`cancelled`, `handed_over` or `raised`) that names no key
  and no failure, so it never counts against a key or a model.

Three do not apply here, checked in the code: a stop in Agent Zero is a task cancellation that already
ends the rotation at once (the Hermes stop needed a `cancel()` its host looks for); Agent Zero's pool reset
already names what failed; there is no voice or transcription path.

## 1.9.0.1 — A reply is never left waiting when something else could answer (2026-11-14)

**In short:** 1.9.0.0 had been tried on one provider with a pool of many keys. For other users a reply could
still wait for the provider's own timeout although something else could have answered: a user with one key had
no extra request at all, a stalled reply whose two extra requests were also silent had nowhere to go, and a
reply that began to show text and then went silent was not cut by anything. Nothing is released under this number
yet.

**What you see**

- **A stalled reply moves on.** A reply that stopped mid-thought gets its two extra requests as before (another
  key of the same model, then the next model of your list). When both have had their turn - one never opened, one
  ended, one is past its own late point with no sign of work, or one worked and is itself quiet past the limit -
  and the reply is still quiet, the reply is handed to the next free model of your list that is not already in the
  race, as a silent reply is at its slow bound. The model that stalled and a model that never showed work are left
  alone for a while, as after a slow reply. The events tab says `<model> stopped mid-thought <time> ago and
  nothing beside it answered`. With no such model (a list of one, "Never switch", no list) the reply keeps
  waiting, as before; a request that is still working is never cut.
- **One key, or no list, still gets its extra request.** The first extra request is the same key asked again when
  the model has only one key (a fresh request is not the stalled one). The second is another key of the same model
  - or that key again - when no other model may be asked: no list, "Never switch", "Ignore my fallback list", or
  no model of the list is free. A reply on one key now goes through the same watch as a larger pool (it used to
  be asked once, with nothing beside it). Never a reserve key; at most two extra requests per reply, counted in
  "Extra requests".
- **The only key busy is the model busy.** A busy refusal (503, "overloaded") now proves the model busy when it
  came from every key the pool has, at most two. A user with one key whose model answers 503 is handed to the next
  model of the list at once and the model is left alone for the busy window, as a larger pool is after two busy
  keys. A 429 on the only key is still not "busy".
- **An answer that began and went silent is cut and continued.** After the first words, a reply that sends nothing
  at all (no text, no thought, no empty chunk) for the quiet limit is cut by KAME and carried on through the same
  path as an answer cut by the connection: what you read stays, the next request carries on from it, on another
  key or on the same key when it is the only one. New setting `answer_quiet_s` (`KAME_ANSWER_QUIET_S`): 45
  seconds by default, `0` turns it off, a model running on your own machine is never cut, and neither is a
  background job. The cut counts as a timeout, not as a fault of the key. Any item the host hands to KAME - a
  word, a thought, an empty delta - proves the stream alive; the history of the owner showed replies silent 300 s
  and 600 s after their first text, because a provider that sends keep-alive comments never lets the read time out.

**What it costs**

- One extra request for a one-key reply that stalls mid-thought (it was waiting before), and the second extra
  request in the cases above; a 45 s silence after visible text costs one continuation request. A healthy reply
  asks nothing more.

**Differences from the Hermes version**

- A tool the provider runs inside the same stream (a web search, code execution) is never cut on Hermes while it
  runs. Agent Zero's model call hands KAME only text and reasoning deltas, never the events of a provider-side
  tool, so there is no such event to wait on here: a stream that is silent for the limit is cut, tool or not. Set
  `answer_quiet_s` higher, or `0`, for a model that runs long provider-side tools.
- Rescue 2 is the next free model of the list of any provider (it already was); the hand-over goes to the model
  after it. On Hermes the second extra request is a model of the same provider and the hand-over goes to another
  provider.

## 1.9.0.0 — Thoughts stay live, a stalled reply is asked again, a busy model is raced at once (2026-11-13)

Developed as 1.8.4.3: the test file names and the code comments keep that working number, and no 1.8.4.3 was
published.

**In short:** a model that started to think and then went silent could keep the reply waiting for the
provider's whole timeout, because the race ended at the first sign of work and nothing watched the winner after
it. And a model that had just said "busy" still made the retry wait for a timer before the next model of your
list was asked.

**What you see**

- **A thinking reply is watched until it shows something, and its thoughts keep showing live.** The first sign
  of work (a thought included) still cuts the requests that are silent, but the request that showed it is only
  the provisional winner: its thoughts go to Agent Zero as they arrive, exactly as in 1.8.4.2, and it wins at its
  first sentence. If it goes quiet for longer than the limit with nothing shown, a reply that stopped
  mid-thought is asked again on another key of the same model and, if that one is silent too, on the next model
  of your list. The first sentence wins; at most two extra requests per reply. A reply that does not stall is
  the 1.8.4.2 reply, thought for thought. The thoughts of an extra request never reach the screen; only its
  sentence does, and the quiet request is cut when that happens. Agent Zero stores only the answering request's
  own result, so nothing of the quiet one is ever kept.
- **The limit is learned for each model.** Three times the 95th percentile of the model's own quiet gaps, 8 to
  20 seconds; 20 seconds before it has learned; and never shorter than 1.25 times a quiet the model has shown in
  at least two replies and at least one reply in ten (a model that is quiet by nature is not asked twice on every
  long reply), never above 90 seconds. A healthy thinking model shows gaps of about 2 seconds. The history is
  read back from `calls.jsonl` after a restart. The new setting `thought_quiet_s` (`KAME_THOUGHT_QUIET_S`) sets
  one number for every model; `0` turns the watch off (the 1.8.4.2 behaviour); empty is learned.
- **The cost is one extra request when a healthy model is quiet past its limit.** That happens when it writes a
  very large tool call in one piece (Gemini). On the Hermes version, where this was measured, it is at most about
  3.5 % of tool replies with the limit at 20 seconds. The request is counted in "Extra requests", and the page
  says how many of them re-asked a reply that stopped mid-thought and how many answered first. The second
  extra request does not wait twice the limit for a first one that is silent: it opens at that one's own late
  point. A request that worked and lost teaches the speed tracker its real first word, not a censored one.
- **A model that says it is busy is raced at once.** When the model in use answers 503 ("high demand",
  "overloaded") or a timeout the provider itself answered on a key, the retry on the next key no longer runs
  alone until the race timer (three times the usual first word, 8 seconds at least): the next model of your list
  is asked beside it from the first instant, and the first to answer is shown. The events tab says
  `<model> said it is busy (503) - <next> (your next model) is asked beside the retry; the first to answer is
  shown`. If the next model answers, the busy one is left alone for 30 seconds (doubling while it repeats), as
  after two busy keys; if the retry answers first, nothing is noted against either model. Measured on the Hermes
  version: 16 % of replies in two weeks met a 503 before their answer. Cost: one request on the next model for
  such a reply, counted in "Extra requests"; before, the same model was asked about as often 8 to 12 seconds
  later.
- **A model that was left out is looked at again.** 1.8.4.2 put a model remembered as failing last among the
  models of your list (the start target, the stand-in, the circle, a moved title) and nothing ever asked it again,
  so a fast model that failed once during an outage stayed behind for a week. Now it stays behind only until its
  retest is due: its latest failure plus 10 minutes, doubled for every failure in a row, at most 2 hours. Then it
  is a candidate in the order of your list again; an answer clears it, another failure makes the next look wait
  twice as long. The model your reply was asked for keeps the 1.8.4.2 rule: asked beside the reply, never made to
  lead it. A model that is still failing costs one request per look.
- **A dead best model is asked less often.** The ask beside a reply of a main model remembered as failing, when it
  is not inside a busy window or its tail, is due every 20 seconds times two for every failure in a row beyond the
  first: 20, 40, 80, 160 seconds, then every 5 minutes. Inside a busy window (a storm of 503) or its tail it stays
  every 20 seconds. Its first answer clears it at once.
- **What no rotation can do.** When a provider refuses every model of your list at once (2026-11-13: three
  minutes of 503 on four models of one provider), nothing in a one-provider list can answer. KAME keeps asking
  and shows the first that answers; a model of another provider at the end of your list is what answers in that
  minute.
- **Not for background jobs, nor with hedging off.** They keep the 1.8.4.2 behaviour. Nor inside a model that is
  itself raced beside a reply: the outer reply owns the watch. Under "Never switch" (or "Ignore my fallback
  list", or with no list) no other model is ever asked, neither for a stalled reply nor for a busy one; the
  other key of the same model still is.
- **One difference from the Hermes version.** There, a raced-in model that goes quiet is asked again on another
  of its own keys. Here its keys belong to its own call, so a quiet raced-in model is asked again on the next
  model of your list instead.
- **Two more differences from the Hermes version.** (1) The second extra request (the next model of your list)
  is not asked for a burst, a reply that asked several keys together: there it is lost here and kept there.
  (2) With `thought_quiet_s` empty, the limit is the learned one once a model has 10 quiet samples; the Hermes
  table shows 20 as its empty default, which this page cannot write without turning every reset into a fixed 20 s.
- **Events are longer.** The line of an event keeps 200 characters instead of 120, so a sentence that names two
  models is not cut in the middle.
- **Recorded.** Replies watched while they thought carry `ms_longest_quiet` and `rescued` in `calls.jsonl`, and
  `rescues_asked` (1 or 2) when an extra request was asked. A reply that was re-asked is left out of the
  first-word history, because its first sign was the quiet request's.

**Under the hood**

- `kame_hedging.py`: `record_quiet`, `seed_quiet`, `quiet_bound`; the speed ledger counts `rescue` (an extra
  request, inside the share) and `rescue_won` (a count).
- `kame_engine.py`: the race has a provisional claim and a real claim (`_KameRace`); the quiet watch and its two
  extra requests live in the raced attempt; `_kame_busy_cross` moves the first entry of the cross list to time 0.
- `kame_model_health.py`: `trailing_failures`, `retest_due` and `risky_entry(..., retest=True)`; the engine reads
  them in `_kame_prefer_not_risky` and in `_kame_probe_every`. A circle round forgets the models raced at once
  after a 503 in this reply, so a list model that recovered can answer it.
- Checked offline against the new suites `test_v1_8_4_3_quiet_guard`, `test_v1_8_4_3_busy_cross` and
  `test_v1_8_4_3_retest`, and
  `tools/race_chaos.py`, whose stand-in model now thinks and then hangs, or thinks and stays quiet before it
  answers, with three more invariants (after the winner's first sentence nothing of another request reaches the
  page; no sentence of a loser; the thoughts shown come from one request). No real Agent Zero session was run
  for this version.

---

## 1.8.4.2 — A model that keeps failing stops making you wait (2026-11-11)

**In short:** the first reply after a pause used to wait on the best model of your list even when it had been
failing all week, because KAME forgot every failure on a restart or after a quiet hour.

**What you see**

- **KAME remembers which models keep failing.** It keeps each model's last outcomes on your machine
  (`model-health.json`, beside the call timings). A model whose latest outcome is a failure, with at least two
  failures among its last ten within seven days, no longer leads a reply: the reply starts on the next model of
  your list and the failing one is still asked beside it, so it leads again the moment it answers. Only the
  provider saying busy, or making you wait past the race trigger, counts. A 429, a quota, a bad request, a stop
  does not. Nothing new is sent while your best model is healthy. The events tab says it once per reply:
  `<model> failed 3 of its last 4 tries - this reply starts on <next> and asks it beside`.
  `KAME_NO_REMEMBERED_TROUBLE=1` turns it off. It never applies to background jobs, under "Never switch" or
  under "Ignore my fallback list", and it can never stop a reply: with no model after it, the reply goes on the
  model itself.
- **A model that is not remembered as failing is tried first.** When a reply moves down your list, the models
  that are not remembered as failing come first, each group in your own order. Nothing is ever left out.
- **"Try this model now" forgets the trouble too.** The next reply starts on that model.
- **A probe that lost is heard to its end.** The ask beside the reply used to be cut the moment the reply's own
  model spoke, so a recovered best model could never be noticed. It is now heard (off the reply, nothing of it
  reaches the screen) until its first word, its end, its error or 30 seconds. A word clears its busy window and
  the next reply starts on it: `<model> answered again beside the last reply - the next reply starts on it`.
  Silence for 30 seconds opens the window; an error is judged like any other.
- **A model refused busy beside your reply is not handed the same reply again.** If the next model raced beside
  your reply was refused busy and the reply then moved down your list, it no longer goes straight back to that
  model. This holds for that one reply only.

- **The start probe says what it is again.** Since 1.8.2.9 the ask beside a reply that starts on your next model
  was announced as `no first word after ...` and claimed a second time; it now reads `your best model was busy:
  asked again beside <next>, the first to answer is shown`, as intended.

**Under the hood**

- New `kame_model_health.py` (optional like the other modules); the settings and events are unchanged. It is read
  when the plugin loads and every write runs on a timer thread, so neither the event loop nor a reply ever waits
  for the disk.
- An outcome noted in the same millisecond as Clear pool is no longer dropped with the cleared ones (found by
  CI on Linux, where the two land in one millisecond).
- Checked offline against the new suites `test_v1_8_4_2_model_health`, `test_v1_8_4_2_remembered_trouble`,
  `test_v1_8_4_2_judged_probe` and `test_v1_8_4_2_leg_busy_avoid`.

---

## 1.8.4.1 — Your prompt cache is back, a blocked prompt stops at once (2026-11-10)

**In short:** a full audit of 1.8.3.1. 4,200 fault-injected calls found no crash. The cracks were in what the
screen says, in refusals no key can fix, and in one old rule that cost paying users their prompt cache.
1.8.4.0 was the build that came out of that audit. It was reviewed once more before release and never
shipped on its own: everything it held is here, with what the second review corrected.

**What you see**

- **Your prompt cache is back.** Since 1.0.4 KAME switched Agent Zero's prompt cache off for every provider,
  because free Gemini keys refuse it. Anthropic, OpenRouter and the others lost their cache for nothing. Now
  the request goes through. A model that refuses it pays one extra request, is remembered for 30 days and is
  sent without the cache. It is remembered only when leaving the cache out was what cured the refusal.
  The rule reads the refusal's text, never the provider's name. A new setting,
  `prompt_caching`, turns it off.
- **A prompt no key can answer stops at once.** A provider's safety refusal on a 403 used to be read as a
  refused key: every key was tried and rested, and two wordings never stopped at all. KAME now knows every
  wording Hermes lists, so the refusal goes straight back and no key is punished. The same goes for
  Anthropic's "extra usage is required for long context" 429, which only a shorter request can cure.
- **One number on the screen.** The header, the chip and the sentence now give the same count: the keys of
  the model your next reply goes to. It used to be possible to read "14 of 14" above "8 of 14", or "0 of 56"
  with 14 keys.
- **The empty line tells the truth.** "What KAME did" no longer says "every reply went straight out" before
  any reply, or under a red banner. It says `No replies yet.`, or `Waiting for your keys. Nothing went wrong
  on your side.`, or `Nothing to report: every reply went straight out.`
- **What KAME did for you, over time.** The panel keeps a quiet line: `Since 12 Oct: 1,240 replies, 96 saved
  from a provider error.` The counters stay on your machine and survive a restart and Clear pool.
- **Sent in the last 24 hours.** Each model's detail shows how many requests went out and, when the provider
  stated it, its own daily limit: `Sent in the last 24 hours: 143. The provider's own limit: 20 a day per
  project.` Display only: nothing reads these numbers to pick a key, and there is no "left today" figure,
  because the moment a provider's day ends has not been measured.
- **Quick controls fit on a screen.** One line each, with the rest behind a `Why?` toggle.
- **A very short cut answer is no longer repeated.** "Hello" cut and answered again as "Hello world" showed
  "Hello Hello world". Longer answers were already clean.
- **`1. 1.` is gone.** The numbered lists in Settings count once.
- **A reply soon after your model was busy does not wait for it to refuse again.** It starts on the next model of
  your list and asks yours beside it; whichever starts answering first is shown, yours included.
- **Checked against Agent Zero v2.15.**

---

## 1.8.3.1 — Any model has a way down, one live line, a popover on the chip (2026-10-30)

**In short:** the owner tried 1.8.3.0 and said the rule was too narrow: pick another model for a chat and
KAME stopped helping. The better rule is that every model has a way down, and that what the screen
says is the same in the Agent Zero version and the Hermes version. Same version number, same logic,
same defaults, same timings, same words.

**What you see**

- **Any model has a ladder.** For a reply that starts on model X, KAME's order is X, then your main
  model, then the rest of your fallback list (without X). A model you chose for the chat, or one that is
  itself in the list, now falls back down your list exactly as the main model does: a busy or resting
  model hands over, a slow start gets a backup, a model that stays silent is raced. A background job
  is never raced and never switches on its own account (a stopped important job goes down your list once,
  as before), an empty list never switches, and nothing moves once part of the reply is on screen.
- **One live line, the same words in both versions.** The chat's own "Calling LLM..." heading carries
  one line in seven states: asking, trying another key, a backup key is asking too, another model is
  answering instead, every key is resting (with the time to the next one), the answer is being
  continued, and "back after 2m 10s". It is written at most once a second, a change of state at once, and
  never more than 120 characters.
- **A popover on the chip.** Click the chip beside the message box: one sentence with the state colour
  and the key count, "Your models" (a ring and one word each, up to six, "+N more"), "Last replies"
  (the last five, one sentence each: "answered for X (busy) in 3.0s", "waited 40s for a key", "no answer:
  the provider answered 503"), the sentence about a retired key and a button to the full page. The
  per-key blocks stay on the page.
- **The same clocks.** The API Rotation page reads the status every second (it was every 3 seconds). The
  chip reads it every second while its popover is open or a chat is running, and every 5 seconds
  otherwise; the push Agent Zero sends with every snapshot is still there.
- **"Wait for the first token: Off" is 120 seconds**, the wait Hermes means by it, not "no limit": a key that
  accepts and then says nothing for 120 seconds is dropped, the next one answers. A local model and a
  background stream are still left alone. The words of the setting say so.
- **The reply rows know why.** Each of the last replies now carries what the popover needs to say: which
  model answered for which, why it was busy or resting, how long the reply waited for a key and how
  many keys were tried.
- **A busy model is noticed at the first knock** (as it already was here; the Hermes version now
  matches it).

- **Review fixes.** "Wait for the first token: Off" is now 120 seconds in both automatic modes, as on Hermes
  (it was 30 s for chat, 120 s for the rest). A walk down the list never comes back to a model it already
  left. A failed reply that is retried writes one "no answer" row, and the Events tab shows it in words
  (the model, the reason, how long ago). The "Wait for the first token: Off" line, the busy-model line and
  the stand-in line say the same as the Hermes version, the "back after" time is counted from the start of
  the call and said when the answer arrives, a line held back for a second is written when the second is
  over, and the stand-in line is said again after a rest. The chip popover names a model as the list does
  (`google` is `gemini`). The status words use Hermes' amber and red.

**Tested, not yet seen on a real server.** Offline suites 69 / 69 green (179 new 1.8.3.1 tests), including
`tools/parity_check.py`, which reads the settings and the timing constants of both ports and fails on any
difference that is not written down with its reason. Not run on a real Agent Zero; remote native
acceptance, the reply-path cost and the idle CPU have not been measured for this version.

**Known limits (both ports, written on purpose).**

- For another provider the Hermes host owns the move, so in the Hermes version the circle back and the start
  probe walk your whole list only inside one provider; in Agent Zero they walk the whole list. Hermes keeps
  its own 60-second doubling backoff before it returns to the main model by itself.
- Agent Zero's Responses transport with native tools keeps the cross-model races off (a second request
  on another model would repeat a tool call); the ladder still hands over there.
- Agent Zero reads the words of an error on a 500; Hermes reads its own. One parameter differs on purpose
  and is on the parity check's allowlist with its reason: the age at which a reading is called old
  (30 s here, 75 s there). The automatic first-token ceilings are now 120 s in both ports.
- Hermes sets the model selector back after a fallback answered; Agent Zero has no per-reply selector that a
  fallback moves.
- The chip says "Ready - next reply: <main model>" even in a chat on another model: the page cannot read the
  model of the conversation in view reliably. Hermes' own spinner keeps its old words (the Desktop erases a
  line it does not recognise); Agent Zero's heading has no such limit.

---

## 1.8.3.0 — The page says what the Hermes page says, your fallback list belongs to your main model (2026-10-29)

**In short:** this version includes everything that was planned for 1.8.2.9 (that version was never
released for Agent Zero; its notes are kept below) and adds 1.8.3.0 on top. The owner opened the
1.8.2.9 candidate on a real Agent Zero server and said what was wrong: the fallback tab still counted
seconds, the Events and Background jobs tabs read differently, the setting sentences were not the
Hermes ones and there was no model search. His order: the Agent Zero page and the Hermes page are the
same, in settings, words, options, defaults and order. This is that version.

**What you see**

- **The same page as the Hermes port.** Settings: the same rows in the same order, each with its power
  tag, a "changed" tag, "When to change it", where the value comes from, Save buttons, and a question
  before you turn on a switch that stops KAME doing its job. Fallback is a choice of Automatic, Set
  time or Never (the seconds only appear under Set time), above the list of your fallback models, with
  the sentence that says what happens next and how each model's keys are doing.
- **Events and Background jobs** read as on Hermes: each kind of event has its word and what it means,
  the tallies are filters, a click on a failure shows what the provider really said (with anything
  key-shaped removed), a line says the plugin is alive when the list is empty, calls that wait for a
  while are listed, and the background jobs can be filtered by job.
- **Overview.** The header carries the build fingerprint beside the version and says "live" or
  "reading 2m 05s old". Notes above the page say, in Hermes' words, that an install is incomplete, that
  KAME is loaded but not rotating, that a reading is old, that keys left rotation or were just refused.
  "Quick controls" are the same rows as Settings, "Right now" always shows, "This Agent Zero process"
  lists the counters of the running process, and a footer says which process you are looking at. A
  "Made by KAME" card at the end of Settings links to the project.
- **Model search in the list rows.** Type in the model field of a fallback row and Agent Zero's own
  model search answers (the provider list too); where Agent Zero has no search the fields stay typed.

**What KAME does differently**

- **Your fallback list belongs to your main model.** The list is used only for a reply that started on
  your main model (the chat model of your Agent Zero preset). A chat you pointed at another model, or at
  a model that is itself in your list, uses that model's keys and nothing else.
- **A request error is not blamed on your keys.** A "400 unsupported parameter" is the request's fault:
  it is given back after the first key and nothing is rested. An NVIDIA "402 payment required / credits
  exhausted" is read as a spent account and rests the key for the long window.
- **A 503 is a busy server,** one second, never escalated, whatever its body says.
- **Your keys are counted before the first call.** The header and the rings are no longer empty on a
  fresh start.

**Not in this version, and why:** Hermes moves the model selector back to your main model after a
fallback answered; Agent Zero has no per-reply selector that a fallback moves (KAME switches inside the
call and never writes your chat model). The Hermes-only parts of its page (the snapshot file, the
Neighbours card, the auxiliary task names, the Gemini tool-call repair) have no Agent Zero twin; each
is listed with its reason in `decisions/0016-hermes-only-items-left-out.md`.

**Evidence:** offline suites 62 / 62 green (232 new 1.8.3.0 tests in 10 files). Not yet run on a real
Agent Zero server and not yet measured there: the cost of the reply path, the idle CPU, and how the
new tabs look on a live screen.

**Upgrading from 1.8.2.8 or 1.8.2.9:** nothing to change; restart Agent Zero once. What differs: the
fallback is a three-way choice (Automatic, Set time, Never) on the page and in Settings, the page is
organised as on Hermes, and the toast and the 90-second chat line are gone (1.8.2.9).

---

## 1.8.2.9 — (never released on its own; everything below is part of 1.8.3.0) A page you can read, the wait said on the chat line, back to your best model, speed in plain words, side jobs on a budget (2026-10-28)

**In short:** the owner used 1.8.2.8 on a real Agent Zero and said what he saw: a pop-up per error
whose numbers disagreed ("120.3h" in the title, "~45m" in the text; "1 of 1 keys" while the chip
said "4 of 6 resting"), a menu entry called "KAME", and a page that was hard to read. 1.8.2.9 fixes
those first, then brings over what the Hermes port learned in its 1.8.2.9: going back to your
best model, speed in plain words, a budget for background jobs, no reply stuck behind two silent
models.

**What you see first**

- **No pop-up any more.** When KAME waits for a key, the chat's own status line ("Calling
  LLM...") says what it waits for and how long is left, and the chip above the message box says
  the same. The wait is told as the time left, in words (never "120.3h"), and the count is of
  physical keys, the same number on the status line, the chip and the page. The chat line KAME
  added after 90 seconds of waiting is gone as well; how long a wait has lasted is on the page,
  under Details, as "waiting since 14:02".
- **The menu entry and the page are called "API Rotation".** The page opens on three plain
  sentences (what is happening, is anything wrong, what happens next), then one ring per model
  in the order of your fallback list with one segment per key (shape as well as colour), "What
  KAME did" (repeats are grouped: "6 times, every hour"), and the three settings you reach for.
  Every older card is folded under "Details"; only the thin bar is gone, because the ring says
  the same. Click a ring to see that model's keys, with **Wake this model** (its keys start
  again as if never tried; nothing is deleted) and **Try this model now**.
- **Four models on one dead key are one row,** not four: the page and the chip list the key once
  with the models that use it.
- **The settings are on the shelves of the Hermes port** (If your model cannot answer, Speed,
  Your API keys, Rest times, then one shelf only Agent Zero has, then Troubleshooting), with the
  same names and sentences; the page, the chip and the native Settings screen agree.
- **Your fallback models are edited in rows** on their own tab: a provider, a model name with
  Agent Zero's own model search, an X to remove, "+ Add fallback model". A row that is not
  complete is not saved; a line you wrote by hand (with its `@ api_base`) is kept as it is.

**What KAME does differently**

- **Back to your best model.** When your model is busy and everything after it is busy too, KAME
  no longer asks the busy model again and again with each key: it asks the first model of
  `[your model] + your list` that is due, one request at a time, a busy model at most every 20
  seconds across all conversations. Unlike the Hermes port (where the host owns the move
  between providers) any model of your list may be used, as in 1.8.2.8. When a reply starts and
  your best model is known busy and due another look, the reply still starts on the next model
  at once, and the best model is asked beside it; if it answers first it is shown. At most 3
  extra requests a minute per busy model, and only while replies are flowing.
- **No reply behind two silent models.** Each raced model keeps the reply waiting only to its own
  late point, never longer than 1.8.2.8 waited; at the slow bound one more model of your list
  joins instead of everything starting over; and when every model that could answer is already
  racing, nothing is cut.
- **Speed in plain words.** Saver · 1x, Balanced · up to 1.1x, Faster · up to 1.3x, with a
  sentence under the buttons (the numbers follow `hedge_budget_pct`). The stored values (`off`,
  `adaptive`, `max`) are unchanged.
- **Faster replaces Fastest.** A reply that goes well sends one request (Fastest sent a second one
  at the first instant of every reply). The first backup goes out at 1.5 times the model's usual
  first word, from a budget three times Balanced's, and a rate-limit or quota refusal on that
  model puts it back to Balanced for 10 minutes. A configuration that said `max` now gets
  Faster, which spends less.
- **Extra requests this hour,** as a percentage of replies, next to what your setting allows.
- **Background jobs get a budget.** Agent Zero's utility model names the chat, recalls and stores
  memories, compresses history and answers questions about documents. Until now each of those
  inherited the chat's endless wait and its backup races, so one chat title could ask a busy
  model dozens of times. Now naming a chat sends at most 3 requests in 30 seconds and never waits
  for a resting key; every other named job is bounded by time, not by a count of requests: it
  stops after 5 minutes (or sooner when every key rests longer than that). While your keys are
  limited it starts a new pass over them at most every 10 seconds, so a one-minute limit window
  still ends with the real result (as in 1.8.2.8) with no more requests than 1.8.2.8, a few seconds later at worst; for its first 20 seconds
  against a busy ("overloaded", 503) model it keeps the 1.8.2.8 pace, after that it asks twice per
  20 seconds. A job that cannot start well sends none. A job KAME does not recognise (an agent
  tool, a mail handler, another plugin) keeps the 1.8.2.8 wait. No background job sends backup or race requests. A job
  that stops with a timeout-shaped error is carried on by Agent Zero as for any failed job; an
  important one (not naming) goes down your fallback list when your best model is busy, and again
  before it gives up. Your conversation keeps
  its wait, `max_total_wait_seconds` included. Setting `KAME_AUX_UNBOUNDED=1` in the environment
  brings the 1.8.2.8 behaviour back.
- **Where your quota went.** The journal says which job sent each request; the first page shows a
  line under a ring when background jobs are 10% or more of a model's requests, Details has a
  card with the split and the jobs stopped early, and when they take 15% or more of your best
  model the page says in words which model of YOUR list Agent Zero's Utility model could use.
  KAME never changes Agent Zero's settings. `tools/speed.py` prints the same split.
- **The two instrument logs rotate instead of stopping.** `calls.jsonl` and `refusals.jsonl` used to
  stop recording, silently, at 4 MB and 8 MB. Now the current file and one previous generation
  (`calls.1.jsonl`, `refusals.1.jsonl`) are kept, at 2 MB and 4 MB each, and one line in the
  console says when a log rotates or cannot be written.

**Extra requests your provider may bill.** Some of what makes KAME fast sends a request beyond
the one you asked for: a backup key for a slow first word, the next model racing a slow reply,
one more model joining at the slow bound, and the occasional ask of a busy best model (at most 3
a minute). Saver sends no backup key, no race and no start-time ask of the best model; the "Extra
requests this hour" line on the page shows what was really spent. Background jobs never send
them; an important one also goes down your list when your best model is busy, and again before it gives
up, to another model that may be billed.

**Not in this version, and why:** three Hermes items have no Agent Zero twin — the warning that
the host's retry count cuts the fallback list (Agent Zero has no retry cap in front of KAME's
list), reading the fallback list without PyYAML (KAME never reads YAML here), and the Google
signature check for race (tools travel as text on the default path; cross-model legs are switched
off where native function tools are on). No change to the error reader or the key choice.

**Evidence:** offline suites 52 / 52 green (341 new 1.8.2.9 tests in 23 files). Not yet run on a real Agent Zero and not yet measured on a server: the
cost of the reply path and the idle CPU are tools in `tools/` (`bench_reply_path.py`,
`bench_status.py`) whose numbers have not been taken, so this release claims neither a speed-up
nor a saving there.

**Upgrading from 1.8.2.8:** nothing to change; restart Agent Zero once. Defaults that differ:
background jobs have a budget (`KAME_AUX_UNBOUNDED=1` turns it off), a configuration that said
`max` is now Faster, and the toast and the 90-second chat line are gone.

---

## 1.8.2.8 — Your next model when the provider is busy, everything automatic, the model of each reply on screen (2026-10-17)

**In short:** the owner ran four fallback models with 14 keys each, the first model kept
answering "the model is overloaded", and his agent waited instead of moving on. 1.8.2.8
moves on, sizes its own numbers, and says which model answered.

- **A busy provider moves to your next model at once.** Two keys in a row that get
  "overloaded" (503) or time out means the model is busy, not the keys: the next model
  of your list answers, and the busy model is left alone for 30 s (doubling while it
  stays busy, at most 5 minutes). Until now a 503 rested its key one second, so "every
  key resting longer than 60 s" never came and the list was never used.
- **One big pool, best model first, every reply.** Each reply starts on your chat model
  and uses all of its keys; it goes down the list only when that model is busy, every key
  rests, or nothing comes back in time. A model KAME knows is still busy is passed down
  without spending a request.
- **Speed first: the next model races a late reply.** A reply still silent at about 3 × its
  model's usual first word (8 s at least; 12 s before anything is learned) — after a backup
  key of the same model has had its chance at 2 × — gets a second request on the next model
  of your list — and if that one is silent too, the model after it joins a few seconds later
  — and whichever starts answering first is shown; the others are cut. No waiting
  for a slow model to fail, no starting over. A model that loses this race sits out only
  30 s, so your best model is tried first again almost at once. Not in Saver mode; the
  next model runs through Agent Zero's own model, so any provider of your list can race.
- **A slow model is passed on too.** Live on the owner's keys (on Hermes, the same engine), gemini-3.8-flash took about
  two minutes to a one-word answer — on every key, with no error — while gemini-3.7-flash
  answered in three seconds. Nothing failed, so nothing switched. Now a reply with no sign
  of work (no word, no tool call, no reasoning) by the model's slow bound falls back to the
  next model of your list, and the slow model is left alone for 2 minutes (doubling while
  it stays slow, at most 10), so the next replies go straight to a model that is fast now
  and only one reply now and then pays to check the slow one again.
  *Automatic* learns the bound from that model's own first words on your computer
  (3 × median, 20–45 s; thinking models 25–60 s; 30 / 45 s before
  anything is learned); *Set time* uses your number. Only when a later model can take it
  (not resting, not itself known slow or busy); never for background work; the last model
  of the list is always waited for.
- **The switch counts your wait.** The time you have waited with nothing on screen,
  every failed attempt included — not only the seconds every key was resting.
- **Three choices instead of numbers to guess** (Settings and the KAME panel):
  - *Fallback*: **Automatic** (the busy rule, at once when every key rests, otherwise
    about three times your model's usual first-word time, 6–20 s, learned) / Set time /
    Never.
  - *Wait for the first token*: **Automatic** (learned per model, far past its usual
    first word: 20–120 s, 60–300 s for thinking models; never for a model on your own
    machine) / Set time / Off.
  - *Show which model answered*: **Every reply** / Only another model / Never.
  A number you set before 1.8.2.8 keeps working: a time you changed is "Set time", 0 is
  never / off. Each number is shown only under "Set time".
- **Which model answered, on every reply.** When a reply ends, one line in the chat log:
  its time, its first word, and the model that answered each step — "gemini-3.7-flash
  for gemini-3.8-flash" when a fallback model stood in. The KAME panel keeps the last
  replies. The line is for you; it never enters what the model reads.
- **Speed is Saver / Balanced / Fastest** (the stored values `off` / `adaptive` / `max`
  are unchanged). "Stop waiting and show an error after" is *Give up after*, now an
  advanced setting (0, never give up, stays the default); the panel says *Fallback*.

**Not done, on purpose:** asking several keys at once when the provider is busy (tried
and removed: an "overloaded" model is overloaded for every key, and parallel requests
during recovery break a rule this plugin has kept since 1.7.0.7). The fast exit from a
busy model is the switch above.

**Evidence:** offline suites 29 / 29 green on Linux, Windows and macOS, Python 3.11–3.14 (68 new tests: 48 for 1.8.2.8, 20 for the Hermes parity); remote native acceptance on real Agent Zero v2.12 / v2.13 / v2.14 through the real LiteLLM / OpenAI SDK over local TCP ([CI 39127288740](https://github.com/Kame696/kame-api-rotation-for-agent-zero/actions/runs/39127288740)): 23 + 41 checks per host, among them a model answering 503 "overloaded" handed to the next model after two requests, a silent key dropped, a cut answer continued and shown once, and the reply line; an adversarial review of the whole change, every finding fixed or answered in the decision record. No Agent Zero installation on the author's computer; no real-provider 1.8.2.8 session yet.

**Upgrading from 1.8.2.7:** nothing to change; restart Agent Zero once. Defaults that
differ: *Fallback* and *Wait for the first token* are Automatic, and a
line naming the model ends each reply (Settings → *Show which model answered* → Never
turns it off).

---

## 1.8.2.7 — Every provider learned, your own fallback models, faster when quota runs dry (2026-10-17)

**In short:** everything the Hermes port learned in 1.8.2.3 – 1.8.2.7 that applies to
Agent Zero, plus what Agent Zero lacks and KAME now brings itself: a fallback model list,
a panel in the central menu with an Events view, and settings a new user can read.

- **Every provider learned.** The 82 providers of the Hermes 1.8.2.7 registry (every
  provider native to Agent Zero, 29, and to Hermes, 42, plus the free and
  free-after-top-up ones), graded against the same independent answer keys: **774
  documented error shapes**, now in `tests/provider_keys/`. On those keys this port
  agrees with them at least as often as Hermes does on every field (family 674 vs 670,
  action 675 vs 670), in both shapes it can receive an error: the SDK's and LiteLLM's.
  Decisions read the response, never the provider's name.
- **Your fallback models, used by themselves.** Agent Zero has no fallback chain, so
  KAME keeps one (`fallback_models`, one `provider/model` per line). When your chat
  model cannot answer — every key resting longer than `failover_after_seconds` (60),
  the provider has no server for it, two timeouts in a row, every key refused it — and
  nothing has been shown yet, the first model on your list that can answer does, built
  by Agent Zero's own model factory with its own keys. The next reply starts on your
  model again. Background jobs never switch model. Empty list: nothing ever switches.
- **Faster when quota runs dry.** After two long refusals in a row, a chat reply asks
  4, then 8, then 16 ready keys at once instead of one by one; first answer wins, the
  rest are cut.
- **Faster on a slow day.** A chat reply still silent after twice its model's usual
  first-word time races a backup key, then a third; the first key that shows any work
  wins and only its words reach the chat. Budgeted (~10% extra requests), never under
  429 pressure, never for a prompt over ~32k tokens (`hedge_mode`: adaptive / max / off).
- **A panel in Agent Zero's central menu** (menu → **KAME**): Overview with each pool,
  counters and a "still waiting" line; **Events** for your conversation; **Background
  jobs** apart (memory, titles, summaries, compression); **Fallback models**; and
  **Settings**, editable in place. The chip beside the composer says when another
  model answered and opens the panel.
- **Settings rethought:** six on show (fallback models, switch after, stop waiting,
  speed boost, the wait notice, log level), the rest under "Show advanced settings",
  the off-switches folded under Troubleshooting. "Keys that share one quota" is not
  here: one key = one account. New: `max_total_wait_seconds` (0 = wait for ever).

**The same as Hermes, inside the call (parity):**

- **Wait for the first token** (`stream_silence_timeout_seconds`, off by default). A
  provider that accepts a request and then sends nothing: after that long the key is
  dropped and the next one tried, a quarter of it from the third attempt on. Never for
  a model running on this machine.
- **A cut answer is continued, not restarted.** When text was already on screen and
  the stream broke, the next key is sent what was shown and asked to go on; only the
  new words reach the chat, and the final answer is exactly what you saw. A provider
  that refuses that ("ending with a model turn") is learned once and gets a user turn
  instead. Two continuations that add nothing start the answer clean.
  `stream_resume_limit` (-1 = while it progresses, 0 = never) and
  `stream_stitch_disabled`. A Responses-API call starts again, as before.
- **The agent is told whether retrying helps.** An error KAME hands back to Agent Zero
  ends with one line — a temporary API issue ("retrying the same tool call will very
  likely succeed"), a spent daily quota ("do NOT keep retrying this model now"), or a
  cause only you can fix ("retrying will not help"). Agent Zero's `_error_retry` shows
  that text to the agent, so it neither abandons a good plan over an outage nor loops
  on a dead key.
- **Learned pacing** from real per-minute refusals (`pacing_rpm_overrides` to set
  one), **the faster key first** between equally free keys (Peak-EWMA first-word
  time), **region in the pool identity** for Vertex / Bedrock style endpoints
  (`key_region_overrides`), **backups seeded after a restart** from `calls.jsonl`, the
  hedge numbers editable, `hedging_disabled`, and a panel card showing what KAME found
  in Agent Zero when it bound (each entry point's parameters, the model factory).

**Refusals, rule by rule (1.8.2.7):** a 403 whose words say the key is bad is a
credential, one that does not is a refused model; money in words is billing; a
per-minute "quota" is a throttle; a bare 429 saying "overloaded" rests the key one
second; 408/499/504/524 are timeouts (rest 0 s; a stated wait still wins); request
faults dressed as other errors are handed back (context overflow, safety refusal,
`invalid_request` on a 5xx, 416, a `promptFeedback.blockReason`); AWS Bedrock error
names are read. A LiteLLM `APIConnectionError` that carries a provider's body (a 402,
a mid-stream throttle) is read by that body instead of as a dropped socket — it used
to rest a key 3 s as a "timeout".

**Agent Zero, not Hermes:** on this host an error a model call raises ends the task
(after Agent Zero's one `_error_retry`). So where Hermes hands a call back to its own
recovery, this port uses your fallback list, or waits as 1.8.1.8 did: two timeouts
keep rotating, a closed door (maintenance, no instance, model not loaded) rests the
whole pool for 30 s instead of every key knocking once a second. Only what no wait
can fix is handed back: every key refused the model, or no plan/country allows it.

**Not ported, each for a reason:** quota groups (one key = one account, the owner's
rule; hidden in Hermes too); `quota_id_disabled` (it works around Hermes' Gemini
adapter dropping `quotaId`; LiteLLM keeps it); `resolver_disabled` and the Hermes
bridge / seams (Hermes-only machinery; the Agent Zero equivalent is the bind check
above); `pacing_interval_seconds` (dead code in Hermes); the 300 s default wait for
scheduled jobs (Agent Zero has no cron timeout to beat, so a scheduled job keeps
waiting); the "pool agrees it is the request" rule (its allow-list is empty in
Hermes, so it never fires).

**Evidence:** offline suites 27 / 27 suites green (88 new 1.8.2.7 tests) (88 new 1.8.2.7 tests, every prior
suite kept), the 774-row answer-key gate with floors, upgrade check on Agent Zero
v2.12 / v2.13 / v2.14 (15/15 patch points; 16/16 host facts, four new), remote native
acceptance on v2.12 / v2.13 / v2.14 (16 / 16 CI jobs green, 23 + 27 native checks per host), and three adversarial reviews of the whole
change (4 high and 8 medium findings, all fixed, each pinned by a test). No Agent Zero installation on the author's computer; no real-provider 1.8.2.7
session yet. See [VALIDATION.md](VALIDATION.md).

**Upgrading from 1.8.1.8:** nothing to change; restart Agent Zero once. Two defaults
differ: the speed boost is on (`hedge_mode: adaptive`; `off` restores one key at a
time) and a timeout no longer rests the key.

---

## 1.8.1.8 — Clean lifecycle and native stops (2026-10-03)

**In short:** better coexistence with host updates and other extensions, without
replacing Agent Zero's request/stream/result engine or changing its API choices.

- Owned callable bindings restore only KAME's own layer. A foreign outer wrapper
  survives uninstall, and its captured KAME layer becomes native passthrough.
- Repeated load/unload does not stack limiter constructors; original limiter
  methods and owned instance locks are restored. Weak references avoid retaining
  discarded instances. Inherited methods and updated host methods remain intact.
- Compression propagates native intervention/repair/handled exceptions instead
  of turning them into fallback summaries. Cancellation/context cleanup remains.
- Remote native v2.12/v2.13 tests cover real SDK/TCP 429 and mid-stream failure,
  original-request replay, incomplete unexecuted tools, early-stop and cancellation.
- Every prior offline suite is retained. Historical compatibility fingerprints
  stay strict through an explicit per-host baseline; version assertions follow
  the release rather than a stale 1.8.1.6 literal.

**Evidence:** 18 targeted regressions, all 24 offline suites, 14 CI jobs, and
23 extended native checks per host after the full historical host harness.
Fourteen initial regression witnesses failed on 1.8.1.6 before the repair.
See [VALIDATION.md](VALIDATION.md) for scope, exclusions and measured overhead.
Restart the host once after upgrading from an older plugin.

**Preserved:** classifier, selector, quota policy, global settings, history,
model/provider choice, reasoning, auxiliary calls and native delegated execution.
No optional request racing. No new provider-speed or universal uptime guarantee.
1.8.1.7 was not a separate Agent Zero release; the prior public baseline is 1.8.1.6.

---

Every release, newest first. Each one opens with **In short** — the whole
release as a handful of lines — and folds the reasoning, the logs it came from
and the verification underneath, so this page reads as a list of releases
rather than as a wall of prose.

---

## 📌 At a glance

> **v1.8.1.0's error reader, by the numbers:** built from **13,561 real
> refusals** (311 distinct messages) and graded against an independent answer
> key of **68 error shapes, sorted into 11 kinds of error, across 12 providers
> and gateways** — Google Gemini, OpenAI, OpenAI Codex, Anthropic, NVIDIA,
> OpenRouter, Groq, DeepSeek, AIHubMix, TokenRouter, ZenMux and GLM. Every
> verdict comes from the payload itself, never from a list of known provider
> names, so a provider outside these 12 is read the same way on its first
> refusal. Detail: [the section below](#v1810).

| Version | Headline | What changed for you |
|---|---|---|
| **1.8.2.7** | Every provider learned, your own fallback models, faster when quota runs dry | 82 providers (774 documented error shapes); a fallback model list KAME uses by itself; 4 → 8 → 16 keys asked together when a pool runs dry; backup keys for a slow first word; a panel in the central menu with Events and Background jobs; six settings on show. |
| **1.8.1.6** | Keys land where Agent Zero reads them | A stray first word is no longer taken for a provider; every Unicode key file imports. |
| **1.8.1.5** | Only keys go in; the ceiling holds | `/kame-keys add`/`import` write only what looks like a key (the Hermes filter, ported); a rest can no longer outlast `max_hold_seconds` after a clock step back or a lowered ceiling. |
| **1.8.1.4** | Same brain as Hermes, closer | Nine decisions aligned with Hermes after a cross-port replay of 877 refusal shapes: busy server vs spent key, a stated server wait, a token count containing 429, a flagged prompt, Codex's `usage_not_included`, Gemini's bare `RESOURCE_EXHAUSTED` in a parsed body. Key backups owner-only from birth; the debug error dump redacts keys. |
| **1.8.1.3** | Checked against Agent Zero v2.13 | No runtime change. v2.13 audited with `tools/a0_upgrade_check.py`: 14/15 symbols unchanged (the one change is `adaptive` and does not reach KAME), 12/12 host facts, live harness green; baseline re-pinned. The checker no longer reports a module its Python cannot parse as a missing optional symbol (it used to, and `--update-baseline` then dropped that fingerprint). `tests/run_all.py` runs script and pytest suites alike; CI workflows added. |
| **1.8.1.2** | Ran on a real Agent Zero; settings are one set per process | The first build of this line verified in a real Agent Zero v2.12 session with real keys (12/12 answered, two 503s rotated). `/kame set` and `/kame reset` write the global settings again: the engine is one per process, and 1.8.1.1's per-profile file let a subordinate flip the dials mid-conversation. `/kame-keys import` of a `GEMINI_API_KEY` or `NVIDIA_API_KEY` file now lands in `API_KEY_GOOGLE` / `API_KEY_NVIDIA_NIM` (1.8.1.1 wrote variables Agent Zero never reads). The all-keys-resting wait wakes early only when a key recovered early, keeping its padding. A billing refusal no wait fixes (plan lacks the service, country needs billing) goes back to Agent Zero once every key said so. Same decision as Hermes on all 1,984 recorded refusals. |
| **1.8.1.1** | Reliability patch: reset, account holds, scoped settings and safe imports | Account-wide holds are stored independently from per-model holds and reach models first seen after the refusal; server-outage thaw can no longer shorten an account limit. Pool reset reports persistence failure instead of claiming success, and a sleeping exhausted pool re-checks after every slice so reset/recovery wakes it promptly. `/kame set/reset` writes only the active project/profile scope. `/kame-keys import` parses dotenv quotes/comments, requires a collision-resistant backup before changing an existing `.env`, recorder redaction is hardened, and call IDs are collision-resistant. Verified against a fresh Agent Zero v2.12 checkout. |
| **1.8.1.0** | Every refusal sized from its own evidence | A new error reader since 1.2.0, built from **13,561 real refusals** and graded against **68 error shapes** (11 kinds) across **12 providers and gateways** — Gemini, OpenAI, Codex, Anthropic, NVIDIA, OpenRouter, Groq, DeepSeek, AIHubMix, TokenRouter, ZenMux, GLM — evidence-based, so an untested provider reads by the same rules. The provider's own number is obeyed and never inflated, per-minute told from per-day, a daily label costs a 5-minute re-probe instead of an hour, 5xx never escalates, a refused model no longer benches the key. Gemini's bare 429 `RESOURCE_EXHAUSTED` climbs a 1-2-4-8…64s ladder instead of a flat rest; no key is ever held longer than an hour; a throttle that names no wait rests 30s; a real timeout rotates without benching; out of credit rests the key on every model. **Same features as the Hermes 1.8.1.0:** its error reader, an events timeline (`/kame events`), a refusal recorder and call timings on disk, key health that survives a restart, off switches, `/kame get|set|reset`, `/kame-quota`, `/kame-keys` — same setting names and environment variables. Verified in real sessions on Agent Zero v2.12 |
| **1.7.0.5** | Three numbers, measured on real keys | A daily quota label stops buying an hour by itself: measured on fourteen real keys, a key Google had refused *for the day* answered again **6 to 36 minutes later, 21 times out of 21**, so the label now costs a five-minute re-probe and the hour is bought only after the whole pool has gone twenty minutes without a single answer. A retry hint written in **milliseconds** stopped being read as minutes — `683.050353ms` was becoming 40,983 seconds, and on the sister port that cost five keys between four and twelve hours each in one session. And a **5xx no longer escalates at all**: a 503 is not metered, so a longer rest buys nothing, and the old ladder was measured climbing on a *healthy* pool 7 times out of 16 — once holding a working key for forty seconds while its neighbour was serving. |
| **1.2.0** | The wait, said out loud | An all-keys-cooling wait now says so in the chat, and the settings screen admits its settings are not equally interesting |
| **1.0.9** | Agent Zero makes the call | KAME only *chooses* the key — the request, stream and parsing go back to the host, so an A0 release stops breaking rotation |
| **1.0.8** | Stop when asked, quarantine when denied | Honors A0's early-stop contract; a permanently denied key is benched instead of retried |
| **1.0.7** | Response Shield | Heals empty `response`-tool arguments that crashed the host with `KeyError: 'message'` |
| **1.0.6** | Faster failover, honest numbers | Quicker recovery, verifiable quota logging, gentler empty-stream handling, invalid keys made visible |
| **1.0.5** | Daily quota, correctly | Daily-quota logic fixed, and the chat pauses instead of burning requests |
| **1.0.4** | Alive on Agent Zero V2 | A0 went 1.2 → V2.0 → V2.1 and moved the model entry point; one engine now serves both majors |
| **1.0.3** | Observability | Full raw errors on request, precise durations, storm-log collapse, invalid-key rotation. Selection path untouched |
| **1.0.2** | A 5xx is not a daily quota | A transient server error could cool the entire pool for an hour. It cannot any more |
| **1.0.1** | Quotas across providers | Daily-quota and account-limit awareness, plus a full log overhaul |
| **1.0.0** | First stable release | Production-validated, with zero engine changes from v0.5.8.0 |

Everything below **v1.0.0** is the pre-stable history, kept in full for anyone
tracing why a decision was made.

```mermaid
graph LR
    A["v0.4.1<br/>The Seed"] --> B["v0.4.4<br/>The Shield"]
    B --> C["v0.4.5<br/>The Surgeon"]
    C --> D["v0.4.6<br/>The Sentinel"]
    D --> E["v0.4.7<br/>The Orchestrator"]
    E --> F["v0.4.9<br/>The Strategist"]
    F --> G["v0.5.0<br/>The Commander"]
    G --> H["v0.5.1<br/>Log Honesty"]
    H --> I["v0.5.2<br/>Full Speed"]
    I --> J["v0.5.3<br/>The Speedster"]
    J --> K["v0.5.4<br/>The Zenith"]
    K --> L["v0.5.6<br/>The Trust"]
    L --> M["v0.5.7"]
    M --> N["v1.0.0<br/>First stable"]
    N --> O["v1.0.9<br/>Delegation"]
    O --> P["v1.2.0<br/>Current"]
    style P fill:#2ecc71,color:#fff
```

> Note: from v0.5.7 onward, releases are plain semver without codenames.

---

## v1.8.1.6 — current

**One release, four steps.** v1.8.1.6 is the only GitHub release for
v1.8.1.3–v1.8.1.6; the entries below it are the steps inside it.

**In a quick list:**

- **`/kame-keys add` and `import` store only real keys**, under a provider
  Agent Zero reads — not the words around a paste, not a stray first word.
- **Every key file imports**, whatever its Unicode encoding (BOM, UTF-16, UTF-32).
- **A busy server ("overloaded") is treated as a busy server**, not a spent
  key, and a wait it states is obeyed.
- **A prompt blocked by a moderation filter is handed back once**, not resent
  on every key.
- **A too-long request no longer loops over every key** because its error
  text happened to contain "429" (as in "142935 tokens").
- **A computer clock that jumps back** (sleep, time sync) can't keep a key out
  past the ceiling.
- **Key backups are private** (owner-only) from the first byte.
- **Checked against Agent Zero v2.13.**

**In one line:** `/kame-keys` writes keys only under a provider Agent Zero
reads, from any Unicode file.

- **A word of the sentence is not a provider.** `/kame-keys add minhas chaves
  sk-…` took `minhas` for the provider and wrote the key into
  `API_KEY_MINHAS`, a variable nothing reads. The first word now counts as a
  provider only if Agent Zero lists it (its own list, plugins included) or your
  `.env` already holds keys for it; otherwise KAME asks which provider, as it
  already did for a key whose prefix does not say.
- **Every Unicode key file imports.** UTF-16 big-endian and UTF-32 files (either
  byte order) arrived with a NUL inside every key; they now read like any other
  file, as in the Hermes port.
- **Unchanged here:** the ceiling. This port already bounded every hold by
  `max_hold_seconds`, the provider's own wait included; the Hermes port does
  so too from 1.8.1.6.
- **Verified:** all 23 offline suites; live harness green on Agent Zero v2.13.
  Real session on Agent Zero v2.12 code with 14 real Gemini keys: 12 of 12
  calls answered (6 at the same time), 48 provider 503s rotated at 1s each.

## v1.8.1.5

*Shipped inside the v1.8.1.6 release; not released on its own.*

**In one line:** the agent still never stops on a quota; only keys reach the
`.env`, and the ceiling bounds every rest whatever the computer's clock does.

- **Only keys go in.** `/kame-keys add` and `import` wrote every token they
  were given: the words around a paste (`my keys: K1, K2` put `my` and `keys:`
  into `API_KEY_…`), a whole `OPENAI_API_KEY=sk-…` line as one "key", a key
  carrying a zero-width space, smart quotes or a `\ufffd` from a mis-decoded
  file — each then sat in the pool failing at the provider. The Hermes port's
  filter is ported: a `NAME=value`, quotes and a byte-order mark are peeled
  off, and a token is kept only if it is 16–512 printable ASCII characters and
  not a URL or a comment. Long tokens that were refused are listed, masked.
  What is already in the `.env` is never touched.
- **A dotenv import reads as Agent Zero does.** A byte-order mark (Notepad,
  PowerShell's `utf8BOM`) glued to the first name hid that line, so the first
  key of such a file was skipped; a value whose opening quote never closes was
  imported with the quote glued to the key. Checked against python-dotenv,
  which Agent Zero reads its `.env` with, over 22 shapes.
- **The ceiling holds when the clock steps back.** Rests are wall-clock
  deadlines. After the computer's clock stepped back two hours (NTP, a resume,
  a hand-set clock) a 30-second rest had become two hours, on every key resting
  at that moment; a lowered `max_hold_seconds` waited for each key's next
  refusal. Every selection now trims a rest to the ceiling from now.
- **Verified:** all 22 offline suites; live harness green on Agent Zero v2.13;
  the cross-port replay unchanged (122/133 of this port's own refusal shapes);
  the failure-path fuzz with huge numbers added raises nothing. No real-key
  session on 1.8.1.5.

## v1.8.1.4

*Shipped inside the v1.8.1.6 release; not released on its own.*

**In one line:** the agent still never stops on a quota; this port now reads
nine more refusals the way Hermes does, and never prints a key while debugging.

- **A busy server is a server.** A 429 that says "overloaded" rested each key
  30s as if it were spent (and escalated); it now rotates at once like any busy
  server. A server error that names its own wait (`Retry-After`) is obeyed —
  quota-reset headers on a 5xx are not a wait.
- **A context-too-long error is handed back.** "you requested 34290 tokens"
  contains the digits 429 and was read as a rate limit: every key rested, the
  oversized request sent again. `429` now counts only as a number on its own,
  and under a request-fault status only a throttle phrase rotates.
- **A flagged prompt is handed back** ("blocked by the safety filter"); a key
  denial that merely says "blocked by" still rotates.
- **Codex `usage_not_included` is billing by its field**, whatever the sentence,
  so the 1.8.1.2 hand-back applies to it.
- **Gemini's bare `RESOURCE_EXHAUSTED`** takes the 1-2-4s ladder when the body
  arrives parsed, and a `quota_limit` naming a window is not bare.
- **Keys:** the `.env` backup is owner-only from its first byte; a key in a URL
  query or an `x-api-key` field is redacted from `refusals.jsonl`; the
  `kame_log_full_errors` dump prints the whole message minus credentials.
- **Verified:** all 21 offline suites; live harness green on Agent Zero v2.13;
  a fuzz of 26,164 odd payloads raises nothing. No real-key session on 1.8.1.4.

## v1.8.1.3

*Shipped inside the v1.8.1.6 release; not released on its own.*

**In one line:** nothing the agent does changes; KAME was re-checked against
Agent Zero v2.13, and the checker and test runner were fixed where they could
report green without having looked.

- **Agent Zero v2.13 verified.** 14 of 15 patch points unchanged; the one that
  moved, `LiteLLMChatWrapper.unified_turn`, now hands `response_callback` a
  `response_preview` as its second argument, which KAME's callback shim passes
  through without reading. 12/12 host facts, live harness 78/78 green, baseline
  re-pinned to v2.13 (15/15 against it). No real-key session on v2.13 yet.
- **The checker says when it cannot read.** Agent Zero v2.12+ uses Python 3.12
  syntax in `helpers/plugins.py`. On an older Python the checker swallowed the
  parse error and reported `save_plugin_config` as "not present (optional) … this
  Agent Zero predates it" — and `--update-baseline` would then have written a
  baseline without it. It now names the unreadable module and exits 2.
- **Every suite runs, the right way.** The 1.8.1.1 and 1.8.1.2 suites are pytest
  modules; run as scripts they exit 0 having run nothing. `tests/run_all.py`
  runs each suite in its own process and hands pytest modules to pytest.
- **CI.** `tests.yml` (3 OSes × Python 3.11–3.14) and a weekly `a0-compat.yml`
  that audits the newest Agent Zero tag.

## v1.8.1.2

**In one line:** the first 1.8.1.x build proven on a real Agent Zero, with
four fixes; the agent still never stops on a quota.

- **Ran for real.** Real Agent Zero v2.12, real Gemini keys: 12 of 12 calls
  answered, including 6 at the same time; two provider hiccups (503) were
  handled by switching keys.
- **Key import works.** Importing a `.env` with `GEMINI_API_KEY` or
  `NVIDIA_API_KEY` now saves the keys where Agent Zero actually reads them.
  1.8.1.1 said "added" and the keys were never used.
- **Settings stay put.** `/kame set` changes one setting for the whole
  Agent Zero again. In 1.8.1.1 a helper agent on another profile could
  silently switch them back mid-conversation.
- **Smoother waiting.** When every key is resting, KAME keeps its small safety
  margin before trying again, so several chats do not all hit the same key at
  the same instant.
- **Better judgment.** If *every* key says "your plan does not include this"
  or "your country needs billing", Agent Zero gets that message instead of
  waiting forever. Quota and rate limits still wait and come back on their own.
- **Same brain as Hermes.** Both ports give the same answer on all 1,984 real
  errors recorded by the author.

## v1.8.1.1

**In short:** a narrow reliability patch over 1.8.1.0. It changes no provider
selection policy and adds no new routing feature; it closes failure modes found
while auditing restart/reset behavior, shared account limits and command writes.

- **Account and model holds are independent.** A provider-wide account hold is
  persisted once per provider/key, applies to newly seen models after restart,
  and cannot overwrite or be shortened with a model's server-outage thaw.
- **Reset is honest and complete.** Persisted holds are cleared even when health
  sharing is switched off, and a failed disk clear is reported as an incomplete
  reset instead of success.
- **Cold-pool waits wake on facts.** Every sleep slice re-checks readiness, so a
  reset or genuine concurrent recovery stops a stale wait promptly.
- **Commands respect scope.** `/kame set` and `/kame reset` read and write the
  active Agent Zero project/profile config rather than materialising fallback
  values into a broader scope.
- **Key import is safer.** Dotenv comments and quoted values are parsed as
  assignments, backup names are collision-resistant, and an existing `.env` is
  not modified unless its backup succeeded.
- **Evidence files are safer.** Credential redaction covers structured/textual
  secret fields and Authorization values while retaining quota evidence; call
  IDs use random 64-bit identifiers rather than wall-clock milliseconds.

Compatibility gate: Agent Zero v2.12 — **15/15 patch points unchanged, 12/12
host facts hold, live compatibility harness green**. The real provider-session
baseline remains the 1.8.1.0 sessions; 1.8.1.1 was not installed into Agent Zero.

---

## v1.8.1.0

**In short:** the Hermes port's 1.8.x rules, brought across and checked the way
the rule from 2026-09-04 demands — in a real session, not only in a test suite.

**Coming from v1.2.0 — a new error reader.** v1.2.0 was the last public
release. Everything since changes how each refusal is judged, and every rule
was measured on real refusals first:

> **What it was measured on:** **13,561 real refusals** (311 distinct messages)
> recorded from Gemini, NVIDIA, OpenRouter, Anthropic and OpenAI-compatible
> endpoints, and an independent answer key of **68 error shapes from 12
> providers and gateways** — Google Gemini, OpenAI, OpenAI Codex, Anthropic,
> NVIDIA, OpenRouter, Groq, DeepSeek, AIHubMix, TokenRouter, ZenMux and GLM —
> sorted into **11 kinds of error**. This port now runs the Hermes port's own
> error reader (`kame_evidence.py`), and the same answer key grades both: on
> 1,897 real recorded refusals the two ports agree on every field.

- **The provider's own number is obeyed, never inflated.** A stated
  `retryDelay`, `Retry-After` or "retry in N s" is used to the second — never
  multiplied, no floor raised over it beyond a 1-second minimum — and
  `Retry-After` is read from every place LiteLLM puts it.
- **Per-minute and per-day limits are told apart** by Gemini's `quotaId`, the
  one field that separates them.
- **A daily label buys a 5-minute re-probe, not an hour.** Keys Google refused
  "for the day" answered again 6 to 36 minutes later, 21 times out of 21; the
  hour applies once the whole pool has gone 20 minutes without an answer.
- **A millisecond is no longer read as a minute** (`683ms` had become 683
  minutes).
- **A 5xx never escalates:** 1s, because an outage is not the key's fault.
- **A refused model is not a refused key:** a 403 for one model skips only that
  model; a bare 401 rests 20s and leaves the rotation after 3 in a row; a key
  reported invalid is retired at once and never picked again while it looks
  "ready".
- **A model that only thought and answered nothing** is retried on another key
  instead of ending the turn.

**New in 1.8.1.0 itself:**

- **Gemini's bare `429 RESOURCE_EXHAUSTED`** (no `retryDelay`, no `quotaId`, no
  `Retry-After`) rests the refused key **1s, then 2, 4, 8, 16, 32, 64s** on each
  repeat, reset the moment it answers — instead of a flat rest. A number the
  provider states is always obeyed and never multiplied; every other error
  keeps its own rest. In real use on the Hermes side it made fewer calls per
  minute than the flat rest (24 against 29) without answering less.
  Settings: `unsized_throttle_backoff`, `unsized_backoff_max_seconds`.
- **No key is ever held longer than an hour** (`max_hold_seconds`), whatever set
  the hold — a provider's stated wait, the daily cooldown or the engine's own
  escalation. Five real refusals had been measured holding a key 3h+.
- **A throttle that names no wait rests 30s** (was 20s). Measured: retried
  within 30s, a refused key answered 0 of 73 times. Setting:
  `unsized_throttle_rest_seconds`.
- **A timeout rotates without benching the key** — when the attempt really
  waited. A failure that took no time keeps its three seconds: the first real
  session caught an instant connection error whose text said "Timeout" spinning
  the pool twice a second, and that is now a test.
- **Out of credit belongs to the account:** the key rests on every model of
  that provider, not only the one that asked.
- The environment variables `KAME_MAX_HOLD`, `KAME_UNSIZED_REST`,
  `KAME_UNSIZED_BACKOFF` and `KAME_UNSIZED_BACKOFF_MAX` override the settings
  page, with the same names as on Hermes.
- `/kame doctor`'s rest table is now checked against the classifier itself, not
  against its own numbers.
- **An adversarial review** (a second pass whose only job was to break the port) found eight
  defects; all fixed, each now a test. The ones that mattered: a number the
  provider stated earlier for a key now outranks the ladder, learned per key
  and forgotten on an answer, as Hermes keeps it; a 503 between two bare
  refusals no longer resets the ladder; an outage thaw can no longer cut an
  out-of-credit hour; a stated sub-second wait is floored at 1s; only the
  structured `RESOURCE_EXHAUSTED` status (not the word in prose) is the
  ladder's shape; `Retry-After` is read from every place LiteLLM puts it; a
  retry hint no longer swallows the next digits after its full stop.

**Same features as the Hermes 1.8.1.0.** Checked item by item against the
Hermes port before this release was republished:

- **The same error reader.** `kame_evidence.py` is the Hermes catalogue of
  error codes, statuses and exception classes, its prose tables, its window
  and scope detection and its delay cascade (exception, headers, body, a dated
  moment, a duration in the text). An account-wide throttle (Codex
  `usage_limit_reached`, OpenRouter's free-models bucket, a `PerProject` quota)
  rests that key on every model of the provider and is cleared by its next
  answer. A relayed content-policy block is handed back instead of rotated.
  Gateway free-tier advice appended to an error is removed before anything
  reads it.
- **Measured refutation.** Two refusals in a row that land right after the
  deadline KAME set widen the next hold ×2, ×4, ×8 — capped at 5 minutes for a
  per-minute window, an hour for per-hour, then the ceiling. Only for waits
  that were measured; never for the bare-`RESOURCE_EXHAUSTED` ladder or the
  daily re-probe. Any answer resets it.
- **An events timeline.** The last 150 decisions in memory: a refusal (why,
  status, rest, where the number came from), the key that took over, the
  answer that ended it, a pool that had to wait, an error handed back to Agent
  Zero, a setting that changed. `/kame events`.
- **A refusal recorder and call timings**, in
  `usr/plugin-data/api_rotation_by_kame/`: `refusals.jsonl` (the Hermes row
  shape, keys removed before writing, allowlisted headers, 8 MB cap) and
  `calls.jsonl` (time to first sign, to first text, total, time already
  waited; no key, prompt or answer; 4 MB cap). Neither decides anything.
  Switches: `refusal_recorder_disabled`, `call_timings_disabled`.
- **Key health that survives a restart** (`share_pool_health`, on): holds are
  kept in `pool-health.json` as hashes of the keys, read back bounded by the
  ceiling in force, released on disk by an answer; a missing or damaged file
  is ignored.
- **Off switches, as on Hermes:** `rotation_disabled` (KAME does nothing),
  `spread_disabled` (first ready key in list order), `carousel_disabled` (one
  attempt per call; the refused key is still rested).
- **Commands:** `/kame events`, `/kame get`, `/kame set <name> <value>`,
  `/kame reset <name|all>`, `/kame clear-pool`, `/kame help`; `/kame-quota`
  (per key: resting or ready, how long, why) and `/kame-quota reset` (counts
  only); `/kame-keys` (`status`, `add`, `import`, `reset`) — keys merge into
  the provider's `.env` line after a backup of the previous file
  (`.env.kame-<timestamp>.bak`, last 5 kept), and are only ever shown masked.
- **Every setting in one table** (`kame_settings.py`) that the commands, the
  settings page and `default_config.yaml` are tested against, with the Hermes
  environment names: also `KAME_DAILY_COOLDOWN`, `KAME_ROTATION_DISABLED`,
  `KAME_SPREAD_DISABLED`, `KAME_CAROUSEL_DISABLED`, `KAME_RECORDER_DISABLED`,
  `KAME_CALL_TIMINGS_DISABLED`, `KAME_SHARE_POOL_HEALTH`,
  `KAME_STORM_COLLAPSE_DISABLED`, `KAME_LIVE_STATUS_DISABLED`.
- **Clear pool starts every key from zero** — memory *and* the holds on disk.
  The Hermes port had that bug on its own button (the file put every bench
  back); this port was built with the fix.
- The README's `.env` example now says `API_KEY_GOOGLE`, which is the variable
  Agent Zero v2.x reads for Gemini.

Deliberately not ported, because Agent Zero has no counterpart: stream
stitching and the first-token timeout (Agent Zero owns the stream since
1.0.9), Hermes' Gemini tool-slot repair, field probe, key resolver, quotaId
adapter switch, host footer text, the no-model-fallback switch (Agent Zero
never falls back) and the Desktop panel (here: the chip, the settings page and
the commands).

**Verified:**

| Check | Result |
|---|---|
| Two real sessions — Agent Zero v2.12 code, real LiteLLM, 14 real Gemini keys | 26 / 26 answered, 16 of them concurrent; 13 real `503`s absorbed at 1s each; all 14 keys carried traffic |
| A third real session, after the parity work — Agent Zero v2.12, real LiteLLM, NVIDIA NIM, 2 real keys | **12 / 12 answered**, 6 of them concurrent, the two keys sharing the load evenly; every refusal, hold and timing written to disk with **no key fragment** in any file. The same day's Gemini pool (14 keys) was out of its daily quota: every key got a `PerDay` refusal, a 5-minute re-probe, and the holds survived a restart of the process; a retired model (`410 Gone`) was handed back to Agent Zero instead of rotated |
| Live harness on a real Agent Zero checkout | all green on v2.11 and v2.12 |
| `tools/a0_upgrade_check.py` against v2.12 | 15 / 15 symbols (three added for the new commands) and 12 / 12 host facts; baseline re-pinned to v2.12 after reading the three changed symbols |
| Offline suites | 17 / 17 |
| Answer-key gate — 1,897 real recorded refusals, judged by each port's own engine | A0 and Hermes agree on **every field** (family 100, window 99.69, scope 99.88, action 98.89) |

Versions 1.6.0.x and 1.7.0.x were built but never published on their own;
everything they did is part of this release.

---

## v1.7.0.5 — folded into 1.8.1.0

Built on 2026-09-07 and never published on its own: the rule from 2026-09-04
was that nothing ships until it has answered a real turn, and 1.8.1.0 is the
release that did. Everything below is part of it.

### Why the number jumps from v1.2.0 — and why it is .5

Two things are happening in this heading and they are worth separating.

**The jump** is that everything between v1.2.0 and here was withdrawn on
2026-09-04, for the reason recorded below: none of it had ever been installed
into a real Agent Zero or answered a single turn. That rule has not been
relaxed. What changed is that the work in **this** release was measured against
real provider payloads — thousands of them, recorded off the wire — rather than
against a test suite that agrees with its author.

**The .5** is that the two ports now share a number on purpose. Their numbers
had drifted apart, and a version that means a different thing on each side is
exactly how a question like *"which one has the daily fix?"* stops having an
answer. From here the number is the same on both, and a release on one side
bumps the other even when its own code did not change. This release is the
first of those: its last step on the other port fixed a panel that does not
exist here.


The measurements were taken on the Hermes port, which is the one running in
production. This release brings the three findings across after running both
engines over the same recorded refusals and diffing the verdicts.

### 1. A daily quota label is evidence, not proof

Fourteen real keys, probed every two minutes across four models. A key that
Google had refused with `GenerateRequestsPerDayPerProjectPerModel-FreeTier`
answered again:

```
samples                    21
min / median / max         6 / 16 / 36 minutes
that reached a full hour    0
```

Nothing in the payload separates those from a genuine exhaustion: same
`quotaId`, same `quotaValue: 20`, same prose, same retry hint. So the decision
moves off the label and onto the pool. **While any key on that
`provider:model` is still answering, a daily label costs a five-minute
re-probe.** The hour is bought only once the whole pool has gone twenty minutes
without a single answer — the longest silence ever measured on a model that
still had capacity was fifteen.

Until now `_classify_error` floored every daily refusal at the full cooldown
and `_mark_key_health` kept it, so the first label cost the hour outright and
the doubling ladder behind it could never fire. That ladder is gone; it was
measuring the wrong thing.

`insufficient_quota` is split out and keeps the hour unconditionally. No amount
of pool liveness makes a key with no credit work.

### 2. A millisecond is not a minute

Google writes `Please retry in 683.050353ms` whenever the wait is under a
second. `_parse_duration_to_seconds` listed its units with `m` ahead of any
`ms` branch, and Python takes the leftmost alternative that matches — so the
`m` matched, the trailing `s` was left behind, and the hint was read as 683
**minutes**.

```
683.050353ms  ->  40,983 s  (11.4 hours)
900ms         ->  54,000 s  (15 hours)
```

On the sister port, which reaches this reader on the daily path, that cost five
keys between four and twelve hours each inside a single ninety-minute session,
and only a manual pool reset brought them back. The millisecond spellings now
lead the alternation.

### 3. A 5xx never escalates

A 503 is not metered. It costs no quota, so a longer rest buys nothing at all
and only holds back a credential that was never at fault.

The ladder added in v1.0.1 — 5s, 10s, 20s, 40s, 80s, capped at 90 — was written
for a real 83-minute Gemini outage, and for that case it worked. What ended it
is the case it was never asked about: `consecutive_server` is per key and only
that key's own success clears it, so a key that caught two blips while the rest
of the pool answered normally still climbed. Measured, every 503 that cost more
than the base:

```
escalated while another key had answered in the last 120s    7
escalated with nothing answering (the case the ladder is for) 9
```

The worst of the seven held a healthy key for forty seconds while its
neighbour was serving.

The base fell with it, from 5s to **1s**. Measured across 59 real episodes, the
gap before that same key was offered again was never below 7.2 seconds — on a
pool of fourteen the five had never bound at all. It only binds on a pool of
one or two keys, and there it was four dead seconds on the only credential
available.

**The trade, stated rather than discovered later:** during a genuinely
sustained outage the pool no longer goes fully cold, so the ETA sleep does not
engage and the carousel keeps turning. That is
`decisions/0002-eternal-carousel-no-timeout` working as specified, it spends no
quota, and the storm-collapse keeps the log readable.

### Verified

| | |
|---|---|
| suite | every script under `tests/` passes |
| both engines over the same real refusals | the remaining differences are vocabulary, not verdict |
| what did not move | `insufficient_quota`, a stated wait on a 5xx, dead-key retirement, the 403 per-model scope |

---

## v1.2.0

**The wait is said where the user is looking, and the settings screen admits
that its settings are not equally interesting.**

The rotation engine is untouched. Every line of key selection, cooldown maths,
storm collapsing and carousel logic is byte-for-byte what 1.0.9 shipped. What
changed is the two places a person actually meets this plugin: the chat while it
is working, and the settings screen before it ever runs.

*(There is no 1.1.x here. The 1.1 series was three Hermes-only stream fixes with
no Agent Zero counterpart — Agent Zero does not own the stream since 1.0.9, so
there was nothing to fix. The version line is shared by MAJOR.MINOR, so Agent
Zero rejoins it at 1.2.0. See `PARITY.md`.)*

**In short**

- A long wait no longer looks like a hung agent.
- The settings screen is Agent Zero's screen now.
- Verified against Agent Zero v2.10.
- Also in this release.

<details>
<summary><b>Everything in this release, in detail</b></summary>

### A long wait no longer looks like a hung agent

When every key in a pool is cooling, KAME sleeps until the exact moment one
recovers, and says so — on the console. That is the right place for an operator
reading a Docker log and the wrong place for the person watching the chat. To
them, a pool waiting out a daily quota and a crashed turn are indistinguishable,
and the only move that looks available is restarting Agent Zero, which throws
away the wait *and* the context. ADR 0002 named this exact scenario when it
removed the rotation ceiling and left it open.

A wait longer than ~90 seconds now puts **one** log item in the chat and keeps it
updated every ~10 seconds:

```
KAME — waiting for an API key (4m12s)
15 of 15 keys are resting on gemini:gemini-3.5-flash. Earliest key expected
back in ~41m (around 14:32:07).
Waited 4m12s so far. No API calls are being made while they cool.
This resumes by itself the instant a key answers. Press stop to cancel.
```

- **One item, edited in place.** Not one message per rotation — a 40-minute
  quota is a single line with a moving countdown.
- **Counts and a pool name only.** Never a key, in any field, on any path. The
  screen stays safe in a screenshot.
- **UI-only.** It goes through `context.log`, which never enters the model's
  history, so nothing here can change what the agent thinks it was told.
- **Closed on every exit.** "A key came back after 4m12s" on success; "stopped
  waiting" when you press stop, when a terminal error surfaces, or when a nudge
  breaks the sleep. The chat never keeps a "waiting" line that is no longer true.
- **Never able to break rotation.** No agent, no context, no log, or a log that
  raises: each one disables the notice for that call and rotation carries on. A
  wait that is not narrated is a worse experience; a wait that is not survived
  would be a bug.

Controlled by `kame_wait_notice` (on by default). Turning it off restores 1.0.9's
console-only behaviour exactly.

### The settings screen is Agent Zero's screen now

- **It uses Agent Zero's own settings markup** (`section-title` / `field` /
  `field-title` / `field-control`, and A0's toggle widget), so KAME's screen
  looks like every other plugin's instead of like a page from somewhere else.
- **Two labelled shelves, each with a sentence saying what it is for.** *What
  KAME tells you* is pure observability — nothing on that shelf changes which
  key is picked, how long anything rests, or when a turn gives up. *Tuning* is
  two numbers already set to what this plugin was built and tested against. The
  screen opens by saying **KAME works with none of these touched**.
- **`kame_collapse_storm_logs` is on the screen at last.** It has shipped since
  1.0.3 and existed only in `default_config.yaml`, which means the only way to
  change it was to hand-edit a file most users never open.
- **Every control now carries an `x-init` default.** `get_plugin_config` returns
  the *saved* `config.json` when one exists — it is not merged with
  `default_config.yaml` — so any setting added after a user last pressed Save
  arrived at the screen as `undefined`. An on-by-default toggle would have
  rendered unchecked and then saved that lie back over a working default. Every
  x-init value is asserted against `default_config.yaml` by the test suite.

### Verified against Agent Zero v2.10

Full audit re-run: **12/12 fingerprints unchanged**, the live patch harness green
across **71 checks**, and every offline suite passing. No compatibility work was
needed — the 1.0.9 delegation architecture absorbed the release. The baseline in
`a0_compat.json` is re-pinned to v2.10, and `COMPATIBILITY.md` records the audit.

### Also in this release

- **`tests/test_v1_2_0.py`** — 45 checks covering the threshold, the
  one-item-updated-in-place contract, the absence of key material on every path,
  all four close paths, four ways the chat can be missing or hostile, and the
  agreement between the engine, the extension, the YAML defaults and the screen.
- **The plugin's display title is now `KAME API Rotation`**, matching the Hermes
  build and the repository name. The settings key (`name: api_rotation_by_kame`)
  is deliberately unchanged — renaming it would orphan every existing install's
  settings.

---

</details>

## v1.0.9

**Agent Zero now makes the call; KAME only chooses the key.**
The rotation engine is unchanged. What changed is architecture: KAME stopped
being a parallel copy of Agent Zero's most-refactored file.

**In short**

- The problem this release exists to solve.
- The change.
- Shape-based binding — a rename no longer disables rotation.
- Activation has three independent doors.
- Also in this release.
- Not changed, on purpose.
- Verification.

<details>
<summary><b>Everything in this release, in detail</b></summary>

### The problem this release exists to solve

Every KAME release since 1.0.0 re-implemented Agent Zero's entire model call. It
built the litellm request itself, opened the stream itself, parsed every chunk
itself and re-assembled the result itself. That worked — and it meant that every
time Agent Zero refactored `models.py` or its transport layer, KAME could break.
1.0.4 exists *only* because A0 V2 removed `models._parse_chunk`. That is not a
sustainable contract, and keeping it green was manual work on every A0 release.

### The change

KAME now does exactly one thing on each attempt: pick the healthiest key, then
call **Agent Zero's own model method** with `api_key=<the chosen key>`. Agent Zero
owns the request, the stream, the parsing and the result object. KAME hands that
result straight back to the caller, untouched — same object, not a rebuild.

**Symbols that left KAME's compatibility surface entirely:**
`models._parse_chunk` · `models.ChatGenerationResult` ·
`helpers.litellm_transport.ChatCompletionsTransport.parse` ·
`helpers.llm_result.LLMResult.from_chat` · `litellm.acompletion` · the whole
A0-version chunk-mode detection. The engine no longer imports `litellm`, `openai`
or `logging` at all. Watched patch points went from **14 to 11**, and 2 of the
remaining 11 are marked `adaptive` — KAME absorbs a change there by itself.

**Why this does not reintroduce the 30-40s hang that made 1.0.4 bypass A0's
transport:** that hang was A0's *own* retry loop (2 attempts × 1.5s per key, on a
key KAME already knew was rate-limited). KAME now switches it off per call by
passing `a0_retry_attempts=0` / `a0_retry_delay_seconds=0`. Those knob names are
read out of Agent Zero's source at runtime, so if upstream renames them, KAME
picks up the new names automatically. Rotation after a 429 is instant, as before.

### Shape-based binding — a rename no longer disables rotation

KAME used to look for the methods named `unified_call` and `unified_turn`. It now
finds them **by signature**: a coroutine on the model class whose parameters
include `messages`, `response_callback`, `reasoning_callback` and
`tokens_callback`. If Agent Zero renames them tomorrow, KAME still binds.

The scan walks the class's whole MRO, so a rename that *also* moves the method
into a base class is caught too — the wrapper is installed on the model class
itself, which correctly shadows the inherited one.

Three layers, and the last one is deliberately safe:

| Layer | What happened | Rotation |
|---|---|---|
| **1** | Entry points found by shape | full |
| **2** | Shape missed; found by legacy name | full, with a console note |
| **3** | Neither worked | **KAME wraps nothing at all** |

Layer 3 is the important one. KAME never leaves Agent Zero half-patched: it either
installs completely or steps aside completely, prints one honest line explaining
that Agent Zero is running natively without rotation, and links the issue tracker.
The accessory shields (compression guard, rate-limiter fix) are each isolated in
their own `try` — one of them failing can no longer take down the rotation core.

### Activation has three independent doors

KAME's activation extension used to live at exactly one path,
`_functions/agent/Agent/monologue/start/`, which Agent Zero *derives* from
`agent.py`'s module and qualname. The day upstream renamed or moved
`Agent.monologue`, that folder would stop matching, the extension would silently
never fire, and KAME would never install — no error, no banner, just no rotation.
It was the last real single point of failure in the plugin.

v1.0.9 keeps that door and adds two more at Agent Zero's **named** extension
points, `agent_init` and `monologue_start` — hardcoded strings in `agent.py`,
byte-identical since at least v1.14. Activation is idempotent, so firing from
three doors costs nothing. All three delegate to one new shared module,
`kame_activation.py`.

### Also in this release

- **One version string.** `KAME_VERSION` is now the single source of truth; the
  banner and the patch-failure line read it instead of a hand-typed literal that
  drifted between releases.
- **Startup banner tells you how KAME attached itself** — which layer, which entry
  points, and (only when they differ) the installed Agent Zero version next to the
  one this KAME build was verified on. Console only. **No email, no webhook, no
  telemetry, no background check, nothing that phones home.** If you can see the
  banner, you have the whole compatibility report.
- **Blank early stops are still respected.** Agent Zero can legitimately return an
  empty answer when the model early-stops on a completed tool call. KAME rotates
  on an empty answer only when *nothing* streamed at all, and never more than
  twice per call — so a genuine blank answer is returned exactly like native A0.
- **Message lists are never mutated.** Agent Zero's `unified_call` inserts the
  system prompt into the list it is handed; each carousel attempt now gets a fresh
  copy, so a rotation can never duplicate the prompt.
- **The upgrade checker reports severity.** `tools/a0_upgrade_check.py` now labels
  each flagged symbol `critical` / `degraded` / `adaptive`, so an expected change
  in an adaptive symbol no longer reads like a red flag.
- **Subscription providers are left alone, and it is now proven every run.**
  Agent Zero's `plugins/_oauth` providers — OpenAI Codex, GitHub Copilot, Gemini
  API, xAI Grok — authenticate by subscription, not by API key. KAME never touches
  them: it reads keys from the `.env` and never calls `models.get_api_key`, which
  is where that plugin hooks in, so a subscription model takes KAME's passthrough
  branch and reaches Agent Zero unchanged. That was already true; what is new is
  that `tests/test_a0_compat.py` now *proves* it, differentially — the same call
  runs with KAME uninstalled and installed and the two must agree. Providers are
  auto-discovered from the checkout, so ones added upstream later are covered
  automatically. See COMPATIBILITY.md §4.1.
- **New shield: an unusable-response floor.** Agent Zero v2.4 added a guard that
  aborts the turn after N consecutive model outputs it cannot parse into a tool
  request — *"to prevent further API charges"*, in its own words. With a rotated
  key pool that reasoning is much weaker, and the number has moved: the default
  was **2** in v2.4–v2.7 and **5** in v2.8. A `settings.json` written by an older
  Agent Zero keeps the tight 2 forever, so a single JSON-escaping slip from the
  model ends the turn — which is exactly what users hit in the wild. KAME now
  applies a **floor, never a ceiling**: `effective = max(A0's setting, 5)`, tunable
  via `kame_unusable_response_limit` (`0` = never interfere). It is not a bypass:
  past KAME's own limit, Agent Zero's abort is left untouched, so a model stuck in
  a formatting loop still cannot drain the pool. Ships as an extension file at
  `hist_add_warning/end/_95_kame_unusable_floor.py` — no new monkey-patch, inert on
  A0 < v2.4, and a genuine exception from `hist_add_warning` is never swallowed.
  See COMPATIBILITY.md §4.2.
- **The upgrade checker understands version-gated symbols.** A watch entry can now
  be marked `optional: true`; a symbol absent because the checkout predates it is
  reported as expected rather than counted as a break. Used for the v2.4 guard
  above, which is watched on new A0 and correctly missing on old.

### Not changed, on purpose

Memory notifications arriving *after* the answer is upstream by design, not a KAME
side effect: `agent.py` runs the `monologue_end` extension point inside a
`finally`, after the response tool has already returned, and Agent Zero's `_memory`
plugin hooks memorization there. Moving it earlier would mean holding every answer
back until memorization finished. Agent Zero already neutralises both visible side
effects — `set_initial_progress()` pins `progress_no` past those log items so the
status line stays parked, and the WebUI classifier refuses to reopen a
"Processing…" group under a finished response. KAME therefore adds nothing here;
`tests/test_a0_compat.py` asserts both upstream guarantees so a future regression
surfaces in the upgrade runbook instead of in someone's chat.

### Verification

Live harness (real Agent Zero checkout, real `LiteLLMChatWrapper`, real transport,
only the outermost network call faked) is **green on six Agent Zero versions
spanning both majors**: **v1.14, v1.20, v2.1, v2.4, v2.7, v2.8**. Each run includes
a genuine end-to-end rotation: the first key gets a 429, KAME rotates, the second
key answers, and the answer streams through to the caller's callback — plus the
OAuth non-interference block described above.

Measured, not assumed: on a real A0 v2.8 stack a rotation off a 429 costs
**0.77s and 2 network calls**. With KAME's retry-knob suppression removed — i.e.
letting A0 retry the dead key first, as `a0_retry_attempts=2` /
`a0_retry_delay_seconds=1.5` would — the same rotation costs **3.77s and 4 calls**.
Both new blocks are mutation-tested. Disabling KAME's empty-pool passthrough guard
makes every OAuth assertion fail. For the unusable-response floor, removing the
`count >= floor` check makes the anti-bypass assertions fail, and removing the
`HandledException` type check makes the "a real error is never cleared" assertion
fail — and the block opens with a *control* that proves Agent Zero alone really
does abort on the build under test, so nothing can pass vacuously.

Tests: `tests/test_v1_0_9.py` (67 checks — delegation contract, shape binding,
retry-knob extraction, empty-answer bounds, callback transparency, layer safety)
+ `tests/test_a0_compat.py` (71 live checks on v2.8) + every prior
suite green — **230 offline checks and 374 live ones across the six versions**
(48 / 54 / 61 / 70 / 70 / 71; older Agent Zeros ship fewer OAuth providers to
check, have no v2.4 unusable-response guard to drive, and v1.14 has no
`unified_turn` to bind). `test_v1_0_4.py`,
`test_v1_0_4_v21.py` and groups A-E of `test_v1_0_8.py` were retargeted at the new
seam: they assert the same *behaviors*, against the code that now implements them.

---

</details>

## v1.0.8

**Honors Agent Zero's early-stop contract, quarantines permanently-denied keys,
and is verified against Agent Zero v2.8.**

> **Agent Zero v2.8 re-verification (2026-08-01) — no KAME code changes.**
> All 14 fingerprinted patch points came back unchanged and the live harness is
> green against the v2.8 tag. v2.8 is a big release, but it moves things KAME does
> not stand on: `helpers/extension.py` only *gained* a WebUI manifest helper (the
> `_functions/<module>/<Class>/<method>/` derivation is byte-identical), the new
> `helpers/ui_bundler.py` picks up plugin `webui/` assets through the generic
> enabled-plugin path, and the 17 extra `a0_api_mode: chat` provider entries are
> moot because KAME bypasses A0's transport and strips every `a0_*` kwarg anyway.
> Two upstream changes are worth knowing about as a *user*:
> `max_consecutive_unusable_responses` went from **2 to 5**, and v2.8 adds a real
> `/stop` endpoint (`api/stop.py`) next to nudge. Full audit table in
> [COMPATIBILITY.md](COMPATIBILITY.md) §2.1. Shipped alongside:
> `tests/requirements.txt`, pinning the live harness's dependency closure so
> running it never means chasing `ModuleNotFoundError` one `pip install` at a time.

Three real behavioral fixes, one documentation correction, and a new
live-compatibility harness. The rotation / selection / cooldown carousel and all
13 shields are otherwise untouched. No new dependencies.

**1. The streamed response callback's return value is now honored (the fix).**
Since Agent Zero V2, `Agent.monologue`'s stream callback *returns* the accumulated
text the moment a complete, valid tool request has been streamed, and A0's native
`unified_call` / `unified_turn` break the stream and use that text (`stop_response`).
KAME owns the stream, and up to v1.0.7 it awaited the callback and **threw the
return value away** — so on every single turn the model kept generating past the
finished tool call. Cost: wasted output tokens and latency on each turn, plus
trailing junk accumulating after the tool JSON in `result.response`. v1.0.8 breaks
the stream exactly like native A0 does. A blank early stop is not mistaken for an
empty stream, so the key is never wrongly penalized. On Agent Zero v1.x the
callback returns `None` and behavior is unchanged.

**2. A permanently-denied key (403) is now quarantined instead of re-probed every
20 seconds.** A `403 PERMISSION_DENIED` — *"Your project has been denied access"*,
the API never enabled for that project, or the model not authorized for that key's
tier — is the provider refusing the key on purpose. It does not clear in 20s. Up to
v1.0.7 it fell into the generic `other` bucket with a 20s cooldown, so the dead key
kept returning to the front of the carousel three times a minute and burned a full
round trip on nearly every user turn. Confirmed in a 15-key production pool: one
denied key was selected first on eight consecutive calls, each costing ~0.5-1.5s of
added latency plus a warning line. v1.0.8 classifies it as a new `denied` kind and
quarantines the key for the daily cooldown (default 1h), so it is re-probed about
once an hour — still self-healing the moment the project is fixed. The health map is
per `provider:model`, so a model-specific 403 never takes the key out of the pool for
other models. A `429` is still classified before this branch and is never mistaken for
a denial; a `403` is still **not** terminal, so KAME rotates and never aborts the run.
The log line names the real cause and, like an invalid key, is never storm-collapsed
and is shown even at `silent`.

**3. The cosmetic startup banner can no longer fail the patch.** On a non-UTF-8
console (a native Windows run with a cp1252 code page) the emoji in the shield banner
raises `UnicodeEncodeError`. That exception escaped into `apply_kame_patch`'s outer
handler, which printed **"Patch Failed"** and returned `False` — even though every
patch had already been applied a few lines earlier. The banner now prints inside its
own `try/except`. Docker installs (UTF-8) were never affected.

**4. The v1.0.7 response-tool claim is corrected.** Agent Zero v2.6+ fixed the
crash upstream: `tools/response.py` now raises a `RepairableException` instead of
`KeyError: 'message'`, so the framework asks the model to retry rather than dying.
KAME's empty-args injection is therefore a crash guard for **older A0 only**
(harmless on new A0 — blank text still routes to the repair path). What still earns
its keep on every version is the **wrong-key salvage**: a reply stranded under
`content` / `answer` / `response` / `answer_text` is moved into `text`, turning a
wasted repair round-trip into the answer the model actually wrote.

**5. New `tests/test_a0_compat.py` — a live harness against a real A0 checkout.**
The other suites stub Agent Zero so they run anywhere; this one imports the genuine
`models`, `helpers.history`, `helpers.extension`, `agent` and `tools.response`,
then applies and reverts KAME's patches against those real classes. Run it when a
new Agent Zero ships:

```
python tests/test_a0_compat.py /path/to/agent-zero
```

It skips cleanly (exit 0) when no path is given.

**Agent Zero v2.7 compatibility: verified, all green.** Every patch point audited
against the v2.7 tag — `unified_call` / `unified_turn`, `ChatCompletionsTransport.parse`,
`Topic.summarize_messages`, `Bulk.summarize`, `RateLimiter`, the two `@extensible`
extension folders KAME ships into, `LLMResult.from_chat`, plugin manifest schema and
the `fw.topic_summary` prompts. Two notes for the record:

- v2.7 added `@extensible` to `unified_call` and `unified_turn`. KAME's monkey-patch
  replaces those decorated wrappers, so the new `_functions/models/LiteLLMChatWrapper/
  unified_{call,turn}/{start,end}` extension points do not fire while KAME is active.
  Nothing in A0 v2.7 ships an extension there, so there is no live breakage — but a
  future third-party extension at those points would be silently skipped. Migrating
  KAME off the monkey-patch onto those extension points is tracked for a later release.
- KAME forces chat-completions and strips `a0_*` kwargs (including
  `a0_responses_function_tools`), so provider-native function calling is not used on
  KAME's path. A0 drops the `tools` kwarg on the chat path anyway, so nothing breaks;
  A0's JSON-in-text tool protocol is what runs, exactly as before.

**Not a KAME issue, for the record** (both traced from a production Docker log while
diagnosing this release, both upstream Agent Zero behavior by design):

- *"Sending a new message does not stop the current run."* Since A0 V2 the WebUI
  **queues** a message when the context is running (`webui/index.js` → `message_queue`)
  and sends the batch only after the monologue ends
  (`extensions/python/process_chain_end/_50_process_queue.py`). The **nudge** button is
  the explicit interrupt. KAME already honors `InterventionException` between rotations
  and during every cooling slice — it cannot interrupt what the UI never sent.
- *"Agent stopped after 2 consecutive unusable model responses to prevent further API
  charges."* That is A0's own cost circuit-breaker
  (`_functions/agent/Agent/hist_add_warning/end/_90_stop_unusable_response_loop.py`),
  tripped when the model returns a misformatted or repeated reply twice in a row. The
  API call **succeeded** — there is no error for KAME to rotate on. Raise
  `max_consecutive_unusable_responses` in settings, or use a model that keeps to A0's
  JSON contract.

**6. Upgrade protocol — KAME now tells you when Agent Zero breaks it, and where.**
Three new artifacts ship with the plugin so the next A0 release is a one-command
check instead of an archaeology session:

- `tools/a0_upgrade_check.py` — asks GitHub for A0's newest tag, **fingerprints the
  source of all 14 A0 symbols KAME patches or depends on** (whitespace- and
  comment-insensitive hashes, parsed with `ast` so A0 does not need to be
  importable) and diffs them against the pinned baseline, then runs the live
  harness. Exit `0` = compatible; exit `1` names the exact changed function *and
  why KAME cares about it*. `--update-baseline vX.Y` re-pins after an audit.
- `a0_compat.json` — the pinned baseline: the watch list with a per-symbol `why`,
  plus the v2.7 fingerprints.
- `COMPATIBILITY.md` — the compatibility matrix, the full patch-point map
  (including the two `@extensible` folder paths that fail *silently* if A0 renames
  `Agent.monologue` or `Agent.validate_tool_request`), a "where to look in the A0
  tree" cheat-sheet, and the step-by-step upgrade runbook.

`plugin.yaml`'s description now starts with **`[UPDATED TO A0 V2.7]`**, so the A0
plugin list shows at a glance which Agent Zero the installed KAME was verified
against — no need to open the README.

Tests: `tests/test_v1_0_8.py` (22) + `tests/test_a0_compat.py` (24, against A0 v2.7)
+ all prior suites green.

## v1.0.7

**Response Shield — heals empty response-tool args (upstream `KeyError: 'message'` crash).**

One focused fix in the KAME Shield extension (`_10_kame_heal_tool_args.py`). The rotation /
selection / cooldown engine is untouched. No new dependencies.

Upstream Agent Zero's `tools/response.py` reads
`self.args["text"] if "text" in self.args else self.args["message"]` — when a model (seen with
Codex-style models) emits the `response` tool with empty, null, or wrongly-keyed arguments, the
framework crashes with `KeyError: 'message'` and the turn dies. Verified still unfixed on
`agent0ai/agent-zero` `main` as of 2026-07-19.

KAME Shield now guarantees the response tool always receives a usable argument:

1. **Empty/null args** → `{"text": ""}` injected (turn ends gracefully instead of crashing).
2. **Wrong-key salvage** — a string value under `content`, `answer`, `response`, or
   `answer_text` is moved into `text`, so the model's actual reply is preserved, not dropped.
3. **Null values** — `{"text": null}` / `{"message": null}` coerced to `""`.
4. **Non-dict `tool_args`** (e.g. the string `"[]"`) forced to a dict before healing.

Normal calls (any `text` or `message` present) and all other tools are untouched.
Tests: `tests/test_v1_0_7.py` (19) + all prior suites green.

## v1.0.6

**Faster failover + verifiable quota logging + gentler empty-stream handling + visible invalid keys.**

Five focused improvements on top of v1.0.5. The selection/rotation/cooldown carousel and all
13 shields are unchanged in spirit — these tune timing and observability. No new dependencies.
Daily-quota cooldowns remain exactly the configured interval (no jitter).

**1. Near-instant key failover.** The failure path previously slept a fixed `50ms` after every
rotation; during a 15-key 503 storm that added ~750ms of dead wait before the pool went cold and
the ETA-sleep took over. Replaced with `asyncio.sleep(0)` — a pure event-loop yield (no CPU spin,
no starvation) with zero wall-clock delay. The failed key is already marked sick, so the next
iteration picks a different key immediately; once all are sick the ETA-driven sleep handles the
wait exactly as before.

**2. Inline quota tag in the log (verifiable classification).** Every quota failure line now
appends the provider's own quota id, shortened — e.g. `429 daily-quota → cooled 1h [quota: PerDay]`
or `429 per-minute → wait 37s [quota: PerMinute]`. If a "daily-quota" line ever showed
`[quota: PerMinute]`, that would be a misclassification you can now spot at `normal` level without
enabling `verbose+errors`. Pure logging; classification logic itself is unchanged.

**3. One transient empty stream no longer penalizes a good key.** An empty stream (no content, no
error) is usually a transient provider hiccup — the key is healthy. v1.0.5 rested the key 3s and
rotated on the FIRST empty. v1.0.6 gives the key one un-penalized pass on the first empty and only
rests it 3s if the SAME key returns empty AGAIN in the same call (bounded to 2, with an event-loop
yield so a whole pool of empties can't spin).

**4. An invalid/expired key is now always visible, even at `silent` log level.** Previously the
auth-error warning was gated behind `if _lvl_normal():`, so a permanently dead key was completely
silenced in `silent` mode — contradicting the documented promise that `silent` still shows "hard,
unrecoverable errors." A dead key is exactly that: it never self-recovers. Fixed: the warning now
always fires, matching how a compression failure already behaved.

**5. Invalid-key events now show enough of the key to actually find it.** The routine log display
(`key_log_style`, default `fingerprint`) shows an anonymized hash like `k3f9a1` — great for privacy
on rotation/cooldown lines, useless for a dead key you need to locate and replace in your provider
console. For THIS event only, `fingerprint` is upgraded to a partial reveal (first 10 + last 4
characters, e.g. `AIzaSyABCD...WXYZ`) — enough to recognize the real key, not the whole secret. An
explicit `prefix8` or `full` choice is respected unchanged. No other log line is affected.

Daily-quota handling is unchanged from v1.0.5: the cooldown is exactly your configured
`daily_quota_cooldown_seconds` (default 1h), applied per key, and it still never shortens (the
v1.0.5 `max()` guarantee holds). KAME re-probes each daily-dead key once per interval — no jitter,
no escalation, no added recovery delay.

Also: the buggy key-status panel that briefly shipped in a 1.0.5 build (color-coded per-key status +
reset endpoints) is fully removed — it displayed incorrect data. No orphaned API routes or dead code
remain. The `verbose+errors` log level is in the settings dropdown.

## v1.0.5

**Daily-quota logic fix + chat pause.**

Driven by an 18-hour real-world overnight run (`log6.txt`, 2026-06-27) that exposed two bugs
and one missing feature. The selection/rotation/cooldown carousel is unchanged; the 13 shields
still fire exactly as in 1.0.4. Rotation engine and A0 V2.1 compatibility are untouched.

**1. Daily-quota cooldown is now always the configured interval (log6 bug #1).**
KAME previously used `max(parsed_retryDelay, daily_quota_cooldown_seconds)` — if Google sent a
9.1h retryDelay, the key was locked out for 9.1h instead of the configured 1h. This is wrong:
the configured `daily_quota_cooldown_seconds` is the user's deliberate "probe this key every Nh"
setting, and Google's retryDelay for daily quotas is often wrong or misleading. Fixed: daily-quota
cooldowns always use exactly `daily_quota_cooldown_seconds`. (v1.0.1–v1.0.4 used `max()`.)

**2. Existing cooldowns can never be shortened (log6 bug #2 — `sick_until` overwrite).**
`_mark_key_health` always overwrote `sick_until = now + applied` regardless of whether the new
cooldown was shorter than the existing one. A 503 server-busy (10s cooldown) on a key that was
already on a 1h daily-quota would replace the 1h protection with 10s — the key would be
re-probed 50 minutes early, hit daily-quota again, and get another 1h. This caused the pool to
degrade faster than expected during heavy overnight sessions. Fixed: `sick_until = max(existing,
now + applied)` — existing protections can only grow, never shrink. Bug present since v1.0.0.

**3. Chat pause now stops the carousel (log6 overnight observation).**
When the user clicked *Pause* in the chat menu at 00:28, KAME kept running its eternal sleep
loop until morning (~10h later). The loop was mid-call and never saw the pause flag. Fixed:
`_kame_honor_intervention` now checks `agent.context.paused` in short async slices before
processing intervention. When paused it waits; when unpaused it resumes — carousel, cooldowns,
and selections are completely unaffected. Uses the same interruptible-slice machinery as the
v1.0.2 nudge fix.

**4. `verbose+errors` log level exposed in the settings dropdown.**

> Note: an early 1.0.5 build also shipped a live key-status panel (color-coded per-key health +
> reset endpoints). It displayed incorrect data and was removed in v1.0.6 — see the v1.0.6 entry.

## v1.0.4

**One job: make KAME 1.0.3 work again on Agent Zero, after A0 went 1.2 → V2.0 → V2.1.**
KAME's rotation engine (`_get_best_key`, cooldowns, ETA-sleep, the 13 shields) is the
proven 1.0.3 logic, UNCHANGED. v1.0.4 only re-adapts the thin layer that broke as A0
refactored its model layer — and keeps KAME calling the model **directly**, the 1.0.3 way.

What A0 changed, and what KAME does about it:

1. **A0 V2 removed `models._parse_chunk`** (the raw-chunk parser KAME used). KAME now
   detects the right parser once — `models._parse_chunk` on A0 v1.x, or
   `helpers.litellm_transport.ChatCompletionsTransport.parse` (a pure static method) on
   A0 V2/V2.1 — and uses it. Same `acompletion` call, just the matching parser.
2. **A0 V2.1 split the model entry point**: the agent monologue now calls `unified_turn`
   (returns an `LLMResult`), not `unified_call` (returns a tuple). KAME 1.0.3 patched only
   `unified_call`, so on V2.1 the whole loop ran un-patched and rotation never engaged.
   KAME now patches `unified_turn` too — running the SAME direct-acompletion carousel and
   wrapping its (response, reasoning) in the `LLMResult` V2.1 callers read.
3. **KAME calls the model DIRECTLY — it does NOT delegate to A0's `unified_turn`/transport.**
   This is the big fix behind the "it gets an error and takes ~40s to try the next key"
   report. A0 V2.1 defaults to its new "Responses" API mode; for Gemini that runs through
   A0's `LiteLLMTransport`, whose `TransportPolicy.recover` does an **internal retry/fallback
   loop on failure** (`RETRY_RESPONSES` / `FALLBACK_TO_CHAT`) that hangs a *failing* call for
   ~30-40s before it raises — so KAME couldn't rotate for ~40s per key. By calling
   `litellm.acompletion` directly (exactly like 1.0.3) and parsing chunks itself, KAME
   removes that loop entirely: a 503 returns in ~1s and the carousel rotates instantly.
   (A0-internal `a0_*` / `responses_*` kwargs are stripped before the plain chat call.)
   *Correction to earlier 1.0.4 notes:* there is NO separate, slower `vertex_ai_beta`
   endpoint — both modes hit the same Google server; `"vertex"` is only litellm's shared
   error-class name. The 503 "high demand" storms are Google throttling the **model**
   (newest free-tier preview models like `gemini-3.5-flash`), independent of KAME — use a
   stable model (`gemini-2.5-flash`, `gemini-3.1-flash-lite`) for fast, reliable chat.
4. **Free-tier cache-safe**: V2.1 turns on prompt caching for big prompts, which free-tier
   keys 429 on. KAME sends the prompt fresh (`explicit_caching=False`), as the pre-V2 path did.
5. **No error ever surfaces (the eternal-carousel promise).** A transient mid-stream drop
   (a 503 after a few streamed tokens) is now cooled + rotated + retried like any failure —
   KAME returns the complete answer from the key that finally works, instead of letting a
   traceback reach the chat. Only a genuinely terminal error (4xx / content policy) or an
   intervention/nudge surfaces (so it never spins forever).
6. **New log level `verbose+errors`**: `kame_log_level` now accepts a 4th value —
   `silent | normal | verbose | verbose+errors` — the last being full `verbose` plus the
   complete raw exception per failure in the Docker log (it flips `kame_log_full_errors` on).

Removed: the short-lived `kame_force_chat_completions` setting (KAME now always calls
chat-completions directly — it is intrinsic to how it stays fast, not a toggle).

Tests: `tests/test_v1_0_4.py` (parser detection + direct-acompletion chunk iterator + kwarg
stripping) and `tests/test_v1_0_4_v21.py` (unified_turn → LLMResult, fast rotation on a
connect 503 via direct acompletion, mid-stream drop ridden out, terminal still surfaces) +
the v1.0.2/1.0.3 suites — all green. Root cause (`TransportPolicy.recover` retry loop)
verified against the cloned A0 **v2.1 tag** source and the owner's live container.

## v1.0.3

**Observability + faster outage recovery. The selection/rotation path
(`_get_best_key`) is UNCHANGED — the happy path is identical to v1.0.2.**
Driven by analysis of two real Gemini-503 outages (`docker log 15/16-06-26.txt`),
including an 83-minute stretch where `gemini-3.5-flash` returned 503 to every
chat call. Confirmed KAME handled it correctly; these additions make it
clearer to read and quicker to come back.

- **Full raw-error log toggle** (`kame_log_full_errors`, off by default). Every
  failed call can now ALSO print the raw exception — type, status code, retry
  attributes, and the FULL untruncated message — right beside the classification
  KAME assigned (kind + applied cooldown). This lets the operator VERIFY there is
  no misclassification (e.g. a "503 server-busy" that is really a quota/network
  error). Orthogonal to `kame_log_level` (prints even in `silent`). Pure
  observability — zero behavior change. Wired: engine `set_log_full_errors` /
  `_raw_error_detail`; `default_config.yaml`; the activation extension.
- **Precise durations.** `_fmt_duration` now shows the seconds component under an
  hour (`90s` / `1m30s`) instead of rounding to the nearest minute. The old
  rounding displayed the 90s server-backoff cap as a misleading "2m" (and 80s as
  "1m") — which read like a deliberate "2-minute cooldown" in the logs. Failure
  and outage lines are also clearer ("key cooled 1m30s · rotating to next key";
  "Provider outage — … will resume the instant a key answers").
- **Fast pool recovery (`_thaw_server_cooled_keys`).** When a call succeeds right
  after KAME had to sleep on a fully-cold pool (an outage just ended), the other
  5xx-cooled keys are thawed forward to a few seconds from now — so the pool
  snaps back to healthy at once instead of trickling back one ~90s cooldown at a
  time ("rotate for hours, but resume as soon as possible"). Strictly scoped to
  `server` cooldowns: daily / per-minute / quota / auth cooldowns are NEVER
  cleared by another key's success; it only ever SHORTENS a cooldown, never
  extends one or makes a key sick.
- **503-storm log collapse (`kame_collapse_storm_logs`, on by default).** During
  a sustained outage the per-rotation failure lines are near-identical and can
  number in the hundreds (the 83-min outage logged **1,063** of them). At
  `normal` level KAME now prints the FIRST failure of a storm verbatim, then
  collapses the repeats into ONE throttled aggregate line every ~20s
  (`🌀 503 server-busy storm ×47 in 32s · pool 0/15 · earliest recovery ~1m30s …`)
  and a single "storm over" recap when a key answers again. `verbose` still
  prints every line; `kame_log_full_errors` overrides the collapse; `auth` lines
  are never collapsed. Pure logging — implemented as a `_log_failure` funnel over
  the existing error sites (`_storm_tick` / `_storm_summary_line` / `_storm_end`),
  lock-safe, with the rotation/cooldown/selection path UNCHANGED.
- **Invalid / expired KEY is no longer fatal to the run.** A bad key is terminal
  for the KEY, not the run — KAME should quarantine it and rotate. The catch:
  Google/Gemini does NOT use 401 for this; it returns a **400** (reason
  `API_KEY_INVALID`, message "API key not valid" / "API key expired. Please renew
  the API key."). The previous `_is_terminal_error` treated every 400 as terminal,
  so one expired/typo'd key in the pool could `raise` and **abort the whole run**
  the moment rotation landed on it. Now invalid-key text (provider-agnostic
  markers) routes to the auth path (quarantine + rotate to the next key); a
  genuine malformed-request 400 still aborts as before (rotating wouldn't help).
  Never triggered in the 15/16-06 logs (all keys were valid) — a latent gap found
  while auditing KAME's coverage against the official Gemini error taxonomy.
  (`_INVALID_KEY_INDICATORS`, `_is_auth_error`, `_is_terminal_error`.)
- **Tests:** `tests/test_v1_0_3.py` (49 checks) — toggle/raw-detail, duration
  precision, the thaw scoping (server-only, never extend, exclude the succeeding
  key), the invalid-key routing (Gemini 400 → auth/rotate; malformed 400 → still
  terminal), and the storm collapse (first/summary/suppress decisions, gap
  restart, recovery recap threshold, auth never collapsed). v1.0.2 regression
  suite (26 checks) still green.

## v1.0.2

**Critical fix: a transient 5xx could be misclassified as a daily quota and cool
the whole pool for an hour — plus a deeper "nudge" fix and honest waiting.**
Triggered by a real ~6-hour Gemini run (02-06-2026) where the chat froze for
~38 minutes. Cooldown / classification / logging / interruption only — the proven
selection/rotation engine is UNCHANGED, so with >=1 healthy key behavior is
identical to v1.0.0/1.0.1. Hence a patch (1.0.2).

**In short**

- Why (the bug, from the log).
- Fixed.
- Explicitly NOT changed.
- Files changed.
- Verified.

<details>
<summary><b>Everything in this release, in detail</b></summary>

### Why (the bug, from the log)

`gemini-3.5-flash` threw a wave of **503** errors whose verbose bodies carried
quota / `resource_exhausted` / daily-ish tokens. v1.0.1's classifier checked that
**text** before the status code, so each 503 was labeled
`503 daily-quota → cooling 1h` and the whole 15-key chat pool was rested for an
hour (and re-cooled by each new wave). Proof it was NOT a real daily quota: the
same 503 was elsewhere classified `503 server-busy → retry 5s`; keys *succeeded*
in the middle of the "daily" wave; and the **same keys** were `15/15 healthy` on
the utility model at the same moment. Meanwhile the all-keys-cooling sleep slept
through the user's messages and "nudge", and the `retry around HH:MM:SS` line
advertised the next 60s re-check (not the real recovery) then went silent — so
the operator waited past it and saw nothing happen.

### Fixed

- **5xx is always `server`, never `daily` (the critical fix).** `_classify_error`
  now checks the status code (500/502/503/504/529 + the unambiguous server text
  phrases) **before** the rate-limit/quota text branch. A real daily quota is a
  429, never a 5xx, so a transient server blip can no longer be cooled for an
  hour. Real 429 daily/account detection is unchanged.
- **Interruptible cooling — the deeper "nudge" fix.** While the WHOLE pool is
  cooling there is no active stream to carry A0's `handle_intervention()` check,
  so v1.0.1's passthrough re-raise (streaming-only) couldn't help — a queued
  message / nudge was slept through. The activation extension now stashes the
  live agent (`set_current_agent`, task-local contextvar) and the all-keys-sick
  sleep is **sliced**, honoring an intervention between slices. KAME yields
  immediately instead of sleeping through it.
- **Honest waiting (no more phantom retry time).** The long-outage line now shows
  the **real** earliest-recovery wall-clock (`now + soonest_eta`), not the next
  60s re-check, and emits a **periodic heartbeat** (~every 5 min) instead of one
  line then full silence — so a healthy cooldown is never mistaken for a hang.
- **Gentler per-minute backoff (less over-cooling).** Per-minute escalation now
  has its **own** lower ceiling (`_KAME_RL_BACKOFF_CAP_S`, 5 min) and trusts the
  provider's honest delay on the first strike (no 20s floor). Only *daily /
  account* limits floor at the 1h `daily_quota_cooldown_seconds`. A healthy-but-
  busy RPM key is never escalated toward an hour.
- **Empty-stream guard.** An empty stream now rests the key 3s before rotating,
  so an all-empty pool can't tight-spin with no cooldown.

### Explicitly NOT changed

- Key **selection** (RPM-aware predictive + anti-dogpile + anti-thundering-herd),
  the eternal carousel, the ETA-driven-sleep *trigger*, identity-aware health,
  the rate-limiter lock fix, clean uninstall, key fingerprinting — all identical.
- The v1.0.1 streaming intervention passthrough and `got_any_chunk` guard are
  kept as-is; v1.0.2 only adds the cooling-path intervention check on top.

### Files changed

| File | Change |
| ---- | ------ |
| `kame_engine.py` | `_classify_error` server-first; `_mark_key_health` split per-minute vs daily escalation + new `_KAME_RL_BACKOFF_CAP_S`; `set_current_agent` + `_kame_honor_intervention` + `_KAME_CURRENT_AGENT` contextvar; sliced interruptible cooling sleep + real-recovery clock + `_KAME_LONG_HEARTBEAT_S` heartbeat; empty-stream rest; version strings. |
| `extensions/.../monologue/start/_10_kame_api_rotation.py` | stashes the live agent via `set_current_agent(self.agent)` each monologue start. |
| `plugin.yaml` | version → 1.0.2. |
| `README.md` | version badge / active banner / Evolution row; corrected the nudge claim, the daily-quota FAQ, and the ETA example to match real behavior. |
| `CHANGELOG.md` | this entry. |
| `tests/test_v1_0_2_fixes.py` | NEW — regression cases (5xx→server, per-minute escalation cap, empty-stream guard, recovery-clock messaging). |

### Verified

- `_classify_error`: 503/500/502/504/529 → `server` (5s) even with
  quota / daily / `resource_exhausted` / `PerDay` text in the body; real 429
  daily/account still → `daily` / `insufficient_quota` (1h floor); 429 per-minute
  still → honest parsed delay.
- `_mark_key_health`: per-minute escalation trusts the first delay and caps at
  5 min; daily/account caps at the 1h daily ceiling; server caps at 90s; success
  resets both counters.
- Engine compiles; selection path unchanged.

---

</details>

## v1.0.1

**Multi-provider daily-quota & account-limit awareness + a full log overhaul.**
A focused, additive release that fixes a real-world failure mode *and* makes the
log self-explanatory — without touching the proven selection/rotation engine.
When at least one key is healthy, KAME's selection behavior is identical to
v1.0.0 — these changes only affect cooldown *duration* on failures, the
all-keys-sick sleep cadence, and what gets written to the log.

**In short**

- Why (the bug).
- Fixed / Added.
- Reliability fixes (intervention, mid-stream, server outages).
- Logging overhaul.
- New settings (all optional, safe defaults).
- Engine API additions (backwards compatible).
- Verified.

<details>
<summary><b>Everything in this release, in detail</b></summary>

### Why (the bug)

Some providers return a **misleading** short `retryDelay` on a *daily*-quota
429. Real example from Google Gemini free tier: the daily limit (e.g. 250
requests/day) is exhausted, the body carries
`quotaId: ...PerDayPerProjectPerModel...`, yet it *also* says
`retryDelay: "1s"`. v1.0.0 trusted that value and re-probed the dead key roughly
**once per second** until the daily window reset — wasted requests against a key
that could not recover for hours.

### Fixed / Added

- **Daily-quota & account-limit detection (multi-provider).** A strict marker
  set (`PerDay`, `per day`, `/day`, `RPD`, `daily`, `insufficient_quota`, …)
  distinguishes a *daily/account* limit from a *per-minute* one. On a daily or
  out-of-credit error, KAME **ignores the misleading delay** and rests the key
  for a real cooldown (`daily_quota_cooldown_seconds`, default **3600s / 1h**).
  Per-minute limits are untouched: they still trust the provider's honest
  `retryDelay` and recover in seconds.
- **Adaptive backoff (provider-agnostic safety net).** When the provider strips
  the error details (no marker, no parseable delay) and the *same* key keeps
  failing with a rate-limit error, its cooldown escalates
  (20s → 40s → 80s → … capped at `daily_quota_cooldown_seconds`) and **resets on
  the first success**. This kills the re-probe burst on *any* provider, even one
  we have no specific rule for. A key that recovers after its honest per-minute
  delay never escalates.
- **Hardened retry parser.**
  - Reads the structured `exc.retry_delay` (Google `RetryInfo` Duration with
    `.seconds`/`.nanos`).
  - Parses **compound** durations: "6m 11.52s" (Groq), "2h 30m", "45s",
    "2970.93s", and bare numbers.
  - Accepted ceiling raised **3600s → 86400s (24h)** so honest long waits
    (OpenAI/Groq daily) are respected instead of discarded to the 20s fallback.
- **Honest per-call error reporting.** Failure lines now show the REAL error —
  status + kind + action — e.g. `429 per-minute → wait 37s`,
  `429 daily-quota → cooling 1h`, `insufficient_quota → cooling 24h`,
  `invalid key → quarantined 1h`.
- **Configurable key display (`key_log_style`).** Default `fingerprint` shows an
  anonymized stable id (e.g. `k3f9a1`) that **never leaks the secret**; the
  activation banner explains it. Options: `fingerprint` / `prefix8` / `full`.
- **Quieter long outages.** When the whole pool is cooling for a long time
  (e.g. a daily quota), KAME announces it **once** ("All keys cooling — next
  recovery in ~1h. Waiting quietly…") instead of logging every cycle. The
  all-keys-sick sleep cap was raised 30s → 60s (it re-checks after each nap).
- **Optional session summary** in verbose mode (`ok / limited / server /
  timeout / auth / other` counts), printed every ~100 calls and on uninstall.

### Reliability fixes (intervention, mid-stream, server outages)

Three additive fixes that harden the cascade's error handling. The
selection/rotation path and the daily-quota classification are unchanged.

- **Intervention passthrough — the "nudge" fix.** A0 raises
  `InterventionException` from the streaming callbacks when you send a message
  mid-generation, so the agent can stop and read it. KAME's broad
  `except Exception` was swallowing it and rotating to the next key — which is
  exactly why a mid-run message did nothing until you pressed the **nudge
  agent** button. KAME now re-raises A0 control-flow exceptions
  (`InterventionException` / `RepairableException` / `HandledException`), so a
  message sent while KAME is working is received the way vanilla A0 receives it
  — **no nudge needed**.
- **`got_any_chunk` guard — no re-stream from zero.** If a stream fails *after*
  it has already emitted content, KAME no longer rotates and re-generates the
  whole response from scratch on another key; it re-raises so A0 restarts the
  turn cleanly with intact history — mirroring vanilla A0's own contract.
  Rate-limit and 503 storms fail at *connect* time (before any chunk), so the
  eternal carousel is fully intact for them; only the rare
  mid-stream-after-content case changes.
- **Server-error (503/500) escalation.** A flat 5s cooldown on a *large* pool
  let every key recover before it was re-tried, so a sustained `503
  server-busy` outage could rotate forever without ever going quiet. A 503/500
  now escalates gently per key (5 → 10 → 20 → 40 → 80s, capped 90s, **reset on
  success**) via a dedicated `consecutive_server` counter, so a sustained
  outage eventually takes the pool cold and the ETA-driven sleep takes over. A
  transient blip still recovers in ~5s.

### Logging overhaul

The point of v1.0.1's log work: **you should be able to read one KAME line and
know exactly what happened.** A user reading "3 attempts" reasonably understood
it as KAME retrying the *same* key three times — it actually meant three
*different* keys were tried. That ambiguity is gone.

- **Tri-state log level (`kame_log_level`: `silent` / `normal` / `verbose`).**
  Replaces the old `verbose_trace` checkbox, which still works as an alias
  (`true` → `verbose`). The selection/rotation algorithm is identical at every
  level; the level only changes what is printed.
  - **`silent`** — KAME stays out of the Docker log entirely: no banner, no
    per-call line, no rotation/sleep notices. Only a hard, unrecoverable error
    surfaces. Internal stats and key health are still tracked — only the *output*
    is suppressed. The documented exception for fully unattended runs.
  - **`normal`** (default) — one compact line per **successful** call (success
    is never silent), plus rotations, limit hits, sleeps and errors. The
    pool-health count is shown **only when the pool is degraded**, so a healthy
    pool stays quiet. No `Calling...` heartbeat, no raw attempt counter.
  - **`verbose`** — everything in `normal`, plus the `Calling...` heartbeat, the
    picked-key line, per-call wall time, the full pool snapshot on every success,
    a cascade breakdown, and the periodic session summary.
- **Clearer cascade wording.** The success line now reads, in plain words,
  `· 2 rotations · pool 13/15 healthy` instead of the ambiguous `(N attempts)`.
  The rotation count is computed as `attempt_no - 1 - sleep_count`, so an
  all-keys-sick sleep cycle is no longer miscounted as a key rotation.
- **Pool health visible by default when it matters.** The pool snapshot used to
  be verbose-only. `normal` now shows `pool H/T healthy` whenever the pool is
  degraded, so you can see how many keys are cooling without enabling verbose —
  and a fully healthy pool still stays quiet.
- **Hide-all option.** `silent` is the long-requested switch to keep KAME out of
  the Docker log completely, for the rare case where any plugin output is
  unwanted. It suppresses output only — never the rotation logic or stats.

### New settings (all optional, safe defaults)

| Setting | Default | Purpose |
|---|---|---|
| `kame_log_level` | `normal` | `silent` (nothing but hard errors) / `normal` (one line per success + events; pool count only when degraded) / `verbose` (full diagnostics). Legacy `verbose_trace: true` → `verbose`. |
| `daily_quota_cooldown_seconds` | `3600` | Cooldown for a detected daily/account limit (any provider). Also the adaptive-backoff ceiling. Clamped 1–86400. |
| `key_log_style` | `fingerprint` | `fingerprint` (anonymized id) / `prefix8` / `full`. |

### Engine API additions (backwards compatible)

- New setters `set_log_level(level)`, `set_daily_cooldown(seconds)` and
  `set_key_log_style(style)`. `set_verbose_trace(bool)` is kept as a
  back-compat shim (`True` → `verbose`). The frozen public surface from v1.0.0
  (`apply_kame_patch`, `remove_kame_patch`, the monkey-patched methods) is
  unchanged.

### Verified

- Logic suite passes: daily floor (Google `1s` → 1h), per-minute trust
  preserved, multi-provider classification (Google/OpenAI/Groq/Anthropic),
  adaptive escalate/reset/cap, compound-duration parsing, key fingerprinting,
  the log-level gating (silent/normal/verbose), cascade-rotation math
  (`rotations = attempt_no - 1 - sleep_count`), and — new in this build — the
  control-flow passthrough re-raise (intervention/nudge), the gentle 503/500
  server-escalation curve (5→10→20→40→80, cap 90s, reset on success), and the
  `got_any_chunk` re-raise gating.
- Compatible with Agent Zero v1.14+ (verified through **v1.18** — all four
  monkey-patch points and their internal dependencies unchanged upstream).

---

</details>

## v1.0.0 (FIRST STABLE RELEASE)

**Production-validated.** Zero engine changes from v0.5.8.0. This release
consolidates the journey, renames the plugin to its proper full name
**"Key-Aware Management Engine (API Rotation)"** for public discoverability,
ships a GitHub-ready README aimed at attracting users, and bumps to a
1.x line to communicate API stability.

**In short**

- What "v1.0.0" means.
- Production validation evidence.
- Changed (cosmetic / branding).
- What did NOT change from v0.5.8.0.
- Pending (user-side).

<details>
<summary><b>Everything in this release, in detail</b></summary>

### What "v1.0.0" means

- **Engine API is frozen.** The public surface (`apply_kame_patch`,
  `remove_kame_patch`, `set_verbose_trace`) and the monkey-patched
  methods (`unified_call`, `Topic.summarize_messages`, `Bulk.summarize`,
  rate limiter) will not change in compatible ways in the 1.x line.
- **Algorithm is final** for 1.x. Selection logic, anti-dogpile,
  anti-thundering-herd, ETA-driven sleep, retry-delay parsing, quarantine
  rules — all stable, all battle-tested.
- **Behavior is predictable**: with the same input (provider,
  comma-separated keys, A0 settings), KAME produces the same selection
  decisions and the same recovery behavior across all 1.x releases.
- **Backwards compatible** with all v0.5.7.x and v0.5.8.x callers.

### Production validation evidence

The single test that gave KAME its 1.0.0 sticker was a real-world day of
intensive Agent Zero usage on May 25, 2026. From the log:

| Metric | Result |
|---|---|
| KAME operations | 1,163 |
| Rate limit (429) events | 117 |
| Resolved by rotation alone | 116 (99.1%) |
| Pool-fully-sick events | 1 |
| Sleep duration | 7.7s predicted → 7.991s actual (jitter) |
| False pulses (v0.5.7.x bug) | 0 |
| Engine crashes | 0 |
| Pool "healthy" status | ~99% of operations |

### Changed (cosmetic / branding)

- **Plugin title** rewritten: `KAME - API Rotation` → `Key-Aware Management Engine (API Rotation)`.
- **plugin.yaml description** rewritten as a marketing pitch ("the
  learning carousel for Agent Zero. Round-robin is dumb; KAME learns.").
- **README.md fully rewritten** for GitHub:
  - Support section at the top, before the banner (removed since)
  - Banner image
  - Hook tagline + "what KAME is" punch paragraph
  - Round-robin vs KAME comparison table
  - 12-shield table (consolidates v0.5.7.4 + v0.5.8.0 additions)
  - ASCII diagram of how it works
  - Worked example of identity-aware health, RPM-aware selection, ETA-driven sleep
  - Verbose mode preview
  - Real-world impact section with production stats
  - FAQ / troubleshooting
  - Compatibility
  - Contributing
  - Evolution / version history at the bottom
  - License placeholder

- **Banner / shield list in `_print_shield_status()`** updated:
  - "Hybrid Learning Jitter (Smart 42s Box + 2.0s Pulse)" → "Hybrid Learning (Parsed retry-delay + ETA-driven sleep)"
  - NEW row: "Long-Delay Warning (>60s flagged for operator)"
  - "KAME-Aware Compression Guard (UI integrated)" → "KAME-Aware Compression Guard" (simplified)

- Version strings bumped to `1.0.0` in: `kame_engine.py` docstring,
  `_print_shield_status` banner, `apply_kame_patch` error message,
  `plugin.yaml`, README header, STATE.md.

### What did NOT change from v0.5.8.0

- Engine code: byte-for-byte identical algorithm
- Selection logic, anti-dogpile, anti-thundering-herd
- ETA-driven sleep (introduced in v0.5.8.0)
- `continue` after sleep (introduced in v0.5.8.0)
- Long-delay warning (introduced in v0.5.8.0)
- Compression-aware filter (introduced in v0.5.7.4)
- Verbose trace mode (introduced in v0.5.7.4)
- Retry-delay parsing + 3600s cap
- Trust the Connection
- Clean uninstall

### Pending (user-side)

- LICENSE file — user is selecting (MIT recommended for A0 community).
- Public GitHub repository — user will create.
- Plugin Index PR (https://github.com/frdel/agent-zero) — user will submit
  after license + public repo are in place.

---

</details>

## v0.5.8.0 — superseded by v1.0.0 (BEHAVIORAL FIX — ETA-driven sleep on exhausted pool)

**Significant fix discovered from real production logs.** When all keys
in the pool are simultaneously sick, prior versions burned wasted API
requests against still-sick keys every 2-3 seconds. v0.5.8.0 sleeps
until the soonest recovery instead, eliminating the waste and the
self-inflicted cooldown re-arm spiral.

**In short**

- The bug.
- The fix.
- Plus: long-delay warning.
- What did NOT change (still v0.5.7.x identical).
- Expected difference on the v0.5.7.4 test log scenario.
- Files changed.
- Compatibility.
- Credit.

<details>
<summary><b>Everything in this release, in detail</b></summary>

### The bug

In v0.5.7.x, the `EXHAUSTED_RETRY` branch did:
```
wait = 2.0 + random.uniform(0.1, 1.5)
await asyncio.sleep(wait)
# Falls through to acompletion(api_key=key, ...) with the SAME sick key
```

After the 2-3s pulse, the code fell through and called `acompletion()`
with a key whose `sick_until` was still in the future. Provider rejected
with 429, code caught the exception, re-armed `sick_until` (often
LONGER than the original delay because every fresh 429 was a fresh
event), looped, slept 2-3s again, and repeated.

Real-world impact (observed in user's v0.5.7.4 log): ~45 wasted real
requests in 26 seconds across a fully-sick 15-key Gemini pool, with
keys' effective cooldowns extended from ~28s (provider's original
guidance) to 56-59s (re-armed by repeated rejection).

### The fix

When all keys are exhausted:

```
soonest_eta = _next_recovery_seconds(identity, all_keys)
if soonest_eta is not None and soonest_eta > 3.0:
    wait = min(soonest_eta + 0.5, 30.0) + random.uniform(0.1, 1.5)
else:
    wait = 2.0 + random.uniform(0.1, 1.5)  # fallback: unknown ETA
PrintStyle.warning(f"... Sleeping {wait:.1f}s ... wake at {HH:MM:SS}")
await asyncio.sleep(wait)
continue   # NEVER fall through to API call with sick key
```

Three changes packed into the fix:

1. **ETA-driven duration**: when we have a parsed retry-delay (we do
   in ~99% of 429 cases since v0.5.6's `_extract_retry_delay`), sleep
   exactly that long (+0.5s clock-skew buffer, +jitter) instead of
   fixed 2s. Capped at 30s so very long daily-quota delays still wake
   up to re-check periodically.

2. **`continue` after sleep**: the loop re-runs `_get_best_key` after
   sleeping. We never call the API with a key whose `sick_until` is
   still in the future. This eliminates the cooldown re-arm spiral.

3. **Always-visible sleep notification**: a single log line per sleep
   cycle, INDEPENDENT of `verbose_trace`. Operators see "Sleeping 28.4s
   (wake at 00:33:01)" instead of silent waiting OR pulse spam. Solves
   the "is it stuck?" perception without adding general log noise.

### Plus: long-delay warning

When `_extract_retry_delay` returns a value >60s, `_classify_error_delay`
now emits:
```
[KAME] ⚠ Long retry delay parsed: 536s (>60s). Likely a daily quota
or non-RPM limit. Respecting the provider's value.
```

Google's per-minute RPM cooldown is always under 60s; longer values
typically indicate a daily quota (RPD/TPD) or a different resource
class. The value is still respected (capped at 3600s upstream), but
the warning flags it for operator awareness.

### What did NOT change (still v0.5.7.x identical)

- Algorithm: still RPM-Aware Predictive Selection
- Anti-dogpile / Anti-thundering-herd: unchanged
- Quarantine logic: unchanged
- retry-delay cap: still 3600s (1h)
- Compression flow: still "Trust the Connection", no artificial timeouts
- Behavior when at least 1 key is healthy: IDENTICAL to v0.5.7.4 — no
  sleeps, no extra log lines, picks key + calls API directly
- Jitter: still `random.uniform(0.1, 1.5)`, just applied to the
  data-driven sleep duration
- Verbose trace mode: still opt-in via setting, same surface as v0.5.7.4
- Compression-aware filter: still active for `📦 Compress` context

### Expected difference on the v0.5.7.4 test log scenario

| Cenário (15 keys sick com waits 20-28s) | v0.5.7.4 | v0.5.8.0 |
| --------------------------------------- | -------- | -------- |
| Real requests fired in first 28s        | ~45 (all 429) | 0 (silent sleep) |
| Effective cooldown ETA respected        | No (re-armed to 56-59s) | Yes (28s respected) |
| Log lines during sleep window           | ~90 noisy warnings | 1 sleep line + 1 success line |
| Quota wasted on already-sick keys       | ~45 | 0 |

### Files changed

| File | Change |
| ---- | ------ |
| `kame_engine.py` | EXHAUSTED_RETRY branch rewritten: ETA-driven sleep + `continue` + always-visible sleep notification. `_classify_error_delay` adds >60s warning. Version strings bumped. |
| `plugin.yaml` | Version 0.5.8.0; description updated. |
| `README.md` | Header bumped; 2 new rows in shields table (ETA-Driven Sleep, Long-Delay Warning); Hybrid Learning Jitter row rewritten. |
| `CHANGELOG.md` | This entry. |
| `STATE.md` | v0.5.8.0 marked released. |

### Compatibility

- Backwards-compatible with v0.5.7.4 callers. Engine algorithm
  (selection, quarantine, anti-dogpile, anti-thundering-herd,
  Trust-the-Connection) is identical.
- A0 v1.14+ compatible.
- Settings unchanged (still just `verbose_trace`).

### Credit

Bug spotted by the maintainer from real-world v0.5.7.4 log analysis.
The fix is the maintainer's intuition translated to code: "if KAME
already knows when the next key recovers, why is it pulsing blindly?"

---

</details>

## v0.5.7.4 — superseded (UX refinements; engine algorithm UNCHANGED)

Pure-quality-of-life release on top of v0.5.7.3. Three additions, all
either opt-in or never-blocking. The selection algorithm, the pulse,
the quarantine logic, and the retry-delay cap (3600s) are **identical**
to v0.5.7.3.

**In short**

- Added.
- Wiring.
- Explicitly NOT changed.
- Files changed.
- Compatibility.

<details>
<summary><b>Everything in this release, in detail</b></summary>

### Added

1. **Verbose trace mode (opt-in via `verbose_trace: true` setting).**
   When ON, every call line additionally shows a short SHA256-derived
   key id (never echoes the secret), the microsecond-level selection
   latency from `_get_best_key`, a pool snapshot string
   (`pool 14/15 healthy, 1 cooling (next in 38s)`), and a cascade
   summary line after rotations
   (`✅ k7f3c2 in 47.2s | pool 15/15 healthy | 3 rotations, 1 pulse, 2.4s local wait`).
   Default OFF. Toggleable in the Plugin Settings UI.

2. **Explicit "local wait" framing on pulse.** When `verbose_trace` is
   ON and the pulse fires (all keys in penalty box), the warning now
   reads: `Local wait 2.4s (no API calls) - next key recovers in ~38s`.
   The `next` ETA is the minimum `sick_until - now` across the pool.
   Communicates clearly that the pause is in-process — no external
   calls are being burned during the wait.

3. **Compression-aware light filter in `_get_best_key`.** When the
   call context is a compression call (`📦 Compress`) AND at least one
   fully-rested key is available, keys that transitioned out of
   sickness within the last 5 seconds are de-prioritized. **Never
   empties the pool** — if all healthy keys are recently recovered,
   the original RPM-aware logic runs unchanged. Chat/Utility paths
   are unaffected. Rationale: a marginal key might pass for normal
   chat but 429 on a 90k+ token compression, triggering a cascade.

### Wiring

- `helpers/extension.Extension` boot hook (`_10_kame_api_rotation.py`)
  now reads the `verbose_trace` setting via `get_plugin_config` and
  threads it to the engine via `set_verbose_trace(bool)` before
  applying patches.
- `default_config.yaml`: new `verbose_trace: false` field with explanation.
- `webui/config.html`: new file exposing the toggle in the Settings UI.
- `plugin.yaml`: bumped to 0.5.7.4. `settings_sections: [agent]` (was
  `[]`) so the new config page renders.

### Explicitly NOT changed

- Selection algorithm: still RPM-Aware Predictive with anti-dogpile /
  anti-thundering-herd. **Same code path.**
- Pulse: still `2.0 + random.uniform(0.1, 1.5)` seconds.
- Quarantine: still smart `_classify_error_delay` with provider
  `retryDelay` parsing and `_extract_retry_delay` cap at 3600s.
- "Trust the Connection": no artificial timeouts on any path.
- Compression flow: identical engine path, same eternal carousel.
- `_mark_key_health`: same. (Added one new field `last_sick_at` to the
  per-key dict for the compression-aware filter; backfilled defensively
  for keys created on older versions.)

### Files changed

| File | Change |
| ---- | ------ |
| `kame_engine.py` | + module-level `_KAME_VERBOSE_TRACE` flag, `set_verbose_trace()`, `_key_short_id()`, `_pool_snapshot()`, `_next_recovery_seconds()`. + selection-latency timing + cascade tracker inside `_kame_unified_call`. + verbose success/pulse log paths gated by the flag. + compression-aware filter inside `_get_best_key`. + `last_sick_at` field. Version strings bumped. |
| `extensions/python/_functions/agent/Agent/monologue/start/_10_kame_api_rotation.py` | Reads plugin setting, calls `set_verbose_trace()` before patch. |
| `default_config.yaml` | NEW — `verbose_trace: false` with explanation. |
| `webui/config.html` | NEW — toggle UI. |
| `plugin.yaml` | Version 0.5.7.4, `settings_sections: [agent]`, updated description. |
| `README.md` | Header bumped; 2 new rows in shields table. |
| `CHANGELOG.md` | This entry. |

### Compatibility

- Backwards-compatible with v0.5.7.3 — keep `verbose_trace: false` (the
  default) and behavior is identical.
- A0 v1.14+ compatible.

---

</details>

## v0.5.7.3 — superseded

**Rollback of the `request_log` "double-count fix" that was wrongly attributed as a bug in v0.5.7.**

**In short**

- Restored.
- Kept from the v0.5.7 line.
- Net behavior vs v0.5.6.
- Versions withdrawn.

<details>
<summary><b>Everything in this release, in detail</b></summary>

### Restored

The line `state["keys"][key]["request_log"].append(now)` inside
`_mark_key_health(success=True)` is restored, matching the
production-tested v0.5.6 behavior. The accompanying comment
`# Record successful completion in RPM counter` made the design
intent explicit: successful keys carry slightly heavier weight in
the 60s sliding window, which acts as an anti-overuse brake on
champion keys and biases `_get_best_key` toward more even
dispersion across the key pool.

v0.5.7 / .7.1 / .7.2 had removed this line under the (wrong) belief
that it was an unintentional double-count. Effect of the removal:
selection concentrated more on the best-performing keys, which
could trigger avoidable 429s on tight quotas. v0.5.7.3 reverts.

### Kept from the v0.5.7 line

- `_extract_retry_delay` cap raised 300s → 3600s (lets KAME honor
  legitimate longer waits; reduces 429 spam on long quotas).
- `plugin.yaml` rewritten per A0 v1.15 schema (valid for marketplace).
- `_91_recall_wait.py` import fixed (`plugins._memory` with
  backwards-compat fallback).
- `hooks.py` added (`uninstall()` calls `remove_kame_patch()`).
- `default_config.yaml` removed (had invalid `enabled: true` field).
- Documentation polish: README header / shield row rewording,
  CHANGELOG history, stale "v0.5.3" version strings cleaned out.

### Net behavior vs v0.5.6

- **Engine: matches v0.5.6 exactly** (dispersion brake restored, all
  monkey-patches identical).
- **Quarantines: same as v0.5.6** except the `retryDelay` cap is now
  1 hour instead of 5 minutes — only affects the rare case where a
  provider sends a legitimate long wait; otherwise identical.
- **Packaging: compliant with A0 v1.15** so the plugin can ship to
  the Plugin Index.
- **Uninstall: clean** (monkey-patches reverted on plugin removal).

### Versions withdrawn

- **v0.5.7** — compression regression (extension filename collision).
- **v0.5.7.1** — partial fix, still risky on overlay-upgrades.
- **v0.5.7.2** — compression behavior restored, but kept the wrong
  `request_log` removal. Withdrawn in favor of v0.5.7.3.

---

</details>

## v0.5.7.2 — withdrawn

**Stable release after the v0.5.7 / v0.5.7.1 line of compression-related regressions. Adopts the v0.5.6 compression design verbatim (zero KAME extensions in `message_loop_prompts_before`) and layers in only the safe engine refinements + packaging fixes from the v0.5.7 effort.**

**In short**

- Compression behavior (back to what worked).
- Engine refinements (carried over from the v0.5.7 effort).
- Packaging fixes (carried over from the v0.5.7 effort).
- Versions withdrawn from the public timeline.
- Compatibility.
- Pending (out of scope).

<details>
<summary><b>Everything in this release, in detail</b></summary>

### Compression behavior (back to what worked)

- KAME ships **no** extension under `extensions/python/message_loop_prompts_before/`. The folder is removed entirely.
- Agent Zero's native `_10_organize_history.py` (background scheduler at end of each turn) and `_90_organize_history_wait.py` (sync waiter at start of next turn) handle 100% of compression orchestration — same as the user's working v0.5.6 setup and same as a stock A0 install with no plugin.
- The native progress message **"Compressing history..."** appears on the UI progress bar as A0 always intended — provided by `context.log.set_progress(...)` calls inside the native extension.
- KAME's value-add for compression remains entirely in the monkey-patches on `Topic.summarize_messages` and `Bulk.summarize` (in `kame_engine.py`). When A0's native compression flow calls those methods, KAME intercepts and the eternal carousel rotates among configured keys — exactly as v0.5.6.

### Engine refinements (carried over from the v0.5.7 effort)

| # | Change | Detail |
|---|---|---|
| 1 | `request_log` no longer double-counted on success | Previously the timestamp was appended both at selection (anti-thundering-herd) AND on completion. Successful keys appeared "busier" than they were, biasing future selection. Fix: keep the append only at selection time. See `decisions/0001` and `learnings/0001`. |
| 2 | `_extract_retry_delay` cap raised 300s → 3600s | Lets KAME honor legitimate longer waits (e.g. a daily quota near reset) while still rejecting absurd / parsing-error values. See `decisions/0001-retry-delay-cap-3600s.md`. |

### Packaging fixes (carried over from the v0.5.7 effort)

| # | Change | Detail |
|---|---|---|
| 3 | `plugin.yaml` rewritten | Now valid per Agent Zero v1.15 schema: `name: api_rotation_by_kame` (matches install folder), proper `title`, `description`, `settings_sections`, `per_project_config`, `per_agent_config`, `always_enabled`. Removed invalid fields (`author`, `type`, `dependencies`). Required before Plugin Index submission. |
| 4 | `_91_recall_wait.py` import fixed | Was `from plugins.memory.extensions...` which always fell through to the fallback constants. Corrected to `from plugins._memory.extensions...` (core memory plugin in v1.10+ is `_memory` with underscore prefix), with a backwards-compat try/except for legacy A0. |
| 5 | `hooks.py` added | Implements `install()`, `pre_update()`, `uninstall()`. Uninstall calls the existing `remove_kame_patch()` so monkey-patches are reverted before the plugin directory is deleted — no dangling state in the running A0 process. |
| 6 | `default_config.yaml` removed | Only contained the invalid `enabled: true` field. Plugin activation uses `.toggle-*` files / `always_enabled` in manifest — the file did nothing. |
| 7 | Documentation polish | README header bumped to 0.5.7.2; the "KAME-Aware Compression Guard" shield rephrased as "KAME-Powered Compression" (accurately describing the carousel-during-compression behavior, not a UI feature that no longer exists); engine docstrings reflect actual no-timeout behavior; stale "v0.5.3" version strings cleaned out of error logs and shield-status banner. |

### Versions withdrawn from the public timeline

- **v0.5.7** — shipped a valid Extension class at `extensions/python/message_loop_prompts_before/_90_organize_history_wait.py`. Because A0's extension loader deduplicates by filename with **plugin-overrides-framework** precedence, KAME's class replaced the native A0 one. KAME's version only ran a single compression pass and had no stall/max-pass guards. Large chats appeared to "stop trying" to compress.
- **v0.5.7.1** — attempted hotfix by renaming KAME's file to `_80_kame_history_announce.py`. While this fixed the collision (no longer replaces native), running KAME at `_80_` alongside the native at `_90_` still introduced edge cases in real installs (especially when users upgraded by overlaying the new zip on top of v0.5.7 without first deleting the old folder — the leftover `_90_organize_history_wait.py` from v0.5.7 was still loaded and continued to break compression).

v0.5.7.2 sidesteps the entire problem class by adopting v0.5.6's deliberate design: **KAME does not put any extension in `message_loop_prompts_before`**.

### Compatibility

- Requires Agent Zero **v1.14+** (same as v0.5.3+ for native compression flow).
- Built and verified against Agent Zero v1.15 (latest at release date).

### Pending (out of scope)

- LICENSE file at repo root — required before submitting to the Plugin Index, but is the maintainer's choice (MIT recommended).
- Smoke tests in a running A0 environment.

---

</details>

## v0.5.7.1 — withdrawn (post-fix regression risk)

Renamed KAME's `_90_` extension to `_80_kame_history_announce.py`. Did not fully solve compression issues in practice; superseded by v0.5.7.2's removal of the extension entirely.

---

## v0.5.7 — withdrawn (had compression regression)

**Marketplace-ready release.** Engine refined; packaging brought into full Agent Zero v1.15 compliance.

**In short**

- Engine refinements.
- Packaging fixes.
- Compatibility.
- Pending (out of scope for v0.5.7).

<details>
<summary><b>Everything in this release, in detail</b></summary>

### Engine refinements

| # | Change | Detail |
|---|---|---|
| 1 | `request_log` no longer double-counted on success | Previously the timestamp was appended both at selection (anti-thundering-herd) AND on completion. Successful keys appeared "busier" than they were, biasing future selection. Fix: keep the append only at selection time. See `decisions/0001` and `learnings/0001`. |
| 2 | `_extract_retry_delay` cap raised 300s → 3600s | Lets KAME honor legitimate longer waits (e.g. a daily quota near reset) while still rejecting absurd / parsing-error values. See `decisions/0001-retry-delay-cap-3600s.md`. |

### Packaging fixes

| # | Change | Detail |
|---|---|---|
| 3 | `plugin.yaml` rewritten | Now valid per Agent Zero v1.15 schema: `name: api_rotation_by_kame` (matches install folder), proper `title`, `description`, `settings_sections`, `per_project_config`, `per_agent_config`, `always_enabled`. Removed invalid fields (`author`, `type`, `dependencies`). Required before Plugin Index submission. |
| 4 | `_90_organize_history_wait.py` rewritten as `Extension` subclass | Was a module-level `async def run(agent, data)` function which the Agent Zero v1.10+ extension loader silently ignores. Now a proper `class KameHistoryWait(Extension)` with `async def execute(self, loop_data=None, **kwargs)`. The KAME-Aware Compression Guard actually fires now. |
| 5 | `_91_recall_wait.py` import fixed | Was `from plugins.memory.extensions...` which always fell through to the fallback constants. Corrected to `from plugins._memory.extensions...` (core memory plugin in v1.10+ is `_memory` with underscore prefix), with a backwards-compat try/except for legacy A0. |
| 6 | `hooks.py` added | Implements `install()`, `pre_update()`, `uninstall()`. Uninstall calls the existing `remove_kame_patch()` so monkey-patches are reverted before the plugin directory is deleted — no dangling state in the running A0 process. |
| 7 | `default_config.yaml` removed | The file only contained `enabled: true`, which is not a recognized Agent Zero plugin field (plugin activation uses `.toggle-*` files / `always_enabled` in manifest). Cleaner to omit entirely. |
| 8 | Documentation polish | README updated (removed retired "Twin Guards", added "Anti-Thundering-Herd", "Trust the Connection", "Clean Uninstall"); engine docstrings reflect actual no-timeout behavior; stale "v0.5.3" version strings cleaned out of error logs and shield-status banner. |

### Compatibility

- Requires Agent Zero **v1.14+** (same as v0.5.3+ for the outer-loop stall guard).
- Built and verified against Agent Zero v1.15 (latest at release date).

### Pending (out of scope for v0.5.7)

- LICENSE file at repo root — required before submitting to the Plugin Index, but is the maintainer's choice (MIT recommended).
- Smoke tests in a running A0 environment.

---

</details>

## v0.5.6 — "The Trust"

**Philosophy: Trust the Connection.** If Google accepts and doesn't error, let it finish.

| Change | Detail |
|---|---|
| **Trust the Connection** | Removed ALL artificial timeouts (12s/6s Zombie Guard, 20s Mid-Stream Guard). If the API accepts the request without error, KAME now patiently waits for completion — no matter how complex the prompt. Eliminates death loops where models that need time to "think" got repeatedly cut off and rotated. |
| **Anti-Thundering-Herd** | Key selection now marks the chosen key as "pending" in `request_log` at the moment of selection. Concurrent threads see the key as "busier" and spread across different keys, preventing multiple threads from dogpiling the same key and triggering avoidable 429 errors. |
| **Verified: Direct Key Passing** | Confirmed that v0.5.5 already passes `api_key` directly to LiteLLM (no `os.environ` injection). Thread-safe key isolation is already in place. |
| **Verified: RateLimiter** | Inspected framework source — `RateLimiter.wait()` already sleeps outside the lock. Existing KAME patches (threading.Lock for cleanup/get_total) are correct and sufficient. |

> [!IMPORTANT]
> **Breaking change from v0.5.5:** The "Twin Guards" (Zombie Guard + Mid-Stream Guard) are completely removed. KAME no longer artificially kills connections. All real errors (429, 503, auth failures) are still caught instantly by the error handler and rotated with smart quarantine.

---

## v0.4.1 — "The Seed"

**The beginning.** First working multi-key rotation.

| Feature | Detail |
|---|---|
| Multi-key rotation | Comma-separated keys in `.env`, round-robin selection |
| Basic health tracking | Mark keys as sick/healthy |
| Monkey-patch | Replaces `LiteLLMChatWrapper.unified_call` |

**Limitations:** No identity awareness, no compression guards, no zombie protection.

---

## v0.4.4 — "The Shield"

**Added safety layers.**

| Added | Detail |
|---|---|
| Identity-aware health | Tracks health by `provider:model` (isolates Chat vs Utility) |
| LRU key selection | Picks least recently used key (coldest first) |
| History compression guard | Timeout + iteration limit + drop-oldest fallback |
| Rate limiter deadlock fix | `threading.Lock` replaces `asyncio.Lock` |
| Sequential compression | `merge_bulks_by` changed from parallel to sequential |

> [!WARNING]
> **Regression introduced:** Sequential compression. Changed from A0's `asyncio.gather` (parallel) to one-by-one to prevent RPM cascades. This made long chats significantly slower. **Fixed in v0.5.2.**

---

## v0.4.5 — "The Surgeon"

**Precision fixes.**

| Added | Detail |
|---|---|
| Terminal error classification | 400/404/422 + content policy = raise (don't retry) |
| Auth error handling | 401 = quarantine key for 1 hour |
| Stop response support | Respects A0's mid-stream interruption |
| Token callback support | Framework token counters work correctly |

---

## v0.4.6 — "The Sentinel"

**Stability pass.**

| Added | Detail |
|---|---|
| Async generator cleanup | Properly closes streaming connections on stop |
| Improved error propagation | Terminal errors bubble up to A0 correctly |

---

## v0.4.7 — "The Orchestrator"

**Architecture matured.**

| Feature | Value |
|---|---|
| Quarantine (all errors) | **20s flat** |
| Exhausted wait | Fixed **2.0s** sleep |
| Between-retry sleep | **0.1s** |
| Soft-Governor | 1.0s rest preference (prefer keys rested >1s) |
| Zombie Guard | 12s first / 6s retry / 25s utility |
| Compression | Sequential (from v0.4.4) |

**This was the last "simple" version.** Key selection was pure LRU with Soft-Governor.

---

## v0.4.9 — "The Strategist"

**Major engine upgrade.** Introduced smart, targeted quarantine.

| Changed | v0.4.7 → v0.4.9 |
|---|---|
| Key selection | LRU → **RPM-aware predictive** (fewest requests in 60s window) |
| Rate-limit quarantine | 20s → **10s** (or API retry-after) |
| Timeout quarantine | 20s → **3s** |
| 503 quarantine | 20s → **5s** |
| Exhausted wait | Fixed 2.0s → **Dynamic** (calculates exact recovery) |
| Between-retry sleep | 0.1s → **0.05s** |
| Soft-Governor | **Removed** (RPM-aware selection handles spacing) |

| Added | Detail |
|---|---|
| `_classify_error_delay()` | Smart quarantine by error type |
| `_extract_retry_delay()` | Parses retry-after headers from API |
| Anti-dogpile guard | `last_used = now` at selection time → concurrent calls get different keys |
| RPM sliding window | Tracks request timestamps per key in 60s window |
| `contextvars` tagging | Labels compression calls as `📦 Compress` in logs |

> [!IMPORTANT]
> v0.4.9 was the biggest single upgrade. It changed the engine from "simple LRU" to "intelligent RPM-aware selection with targeted quarantine."

---

## v0.5.0 — "The Commander"

**Polish and UX.**

| Changed | v0.4.9 → v0.5.0 |
|---|---|
| 503 quarantine | 20s → **5s** (confirmed from v0.4.9) |

| Added | Detail |
|---|---|
| Friendly error messages | `⏳ Rate limited, cooling 10s...` instead of raw exceptions |
| Recovery notification | `✅ Keys recovered, resuming...` |
| Context labels | `Chat\|model` and `Util\|model` prefixes in logs |

> [!WARNING]
> **Bug introduced:** `(SUCCESS)` printed BEFORE the API call, misleading users. **Fixed in v0.5.1.**
> 
> **Bug introduced:** `✅ Keys recovered` printed when quarantine expired, not when API actually responded. **Fixed in v0.5.2.**

---

## v0.5.1 — "Log Honesty"

**Log-only fixes. Zero engine changes.**

| Fixed | Detail |
|---|---|
| `(SUCCESS)` tag | Moved from BEFORE API call to AFTER real success |
| Success format | `✅ AIzaSy... (N attempts)` — only on real API response |
| Failure format | Now includes which key failed: `AIzaSyBL... ⏳ Rate limited` |

---

## v0.5.2 — "Full Speed"

**Three changes targeting speed and honesty.**

| # | Change | Before → After | Impact |
|---|---|---|---|
| 1 | Remove false "Keys recovered" | Lied after quarantine expired → **Removed** | Honest logs |
| 2 | Full parallel compression | Sequential (~90s for 6 bulks) → **asyncio.gather (~15s)** | Long chats 6× faster |
| 3 | Zero rate-limit quarantine | 10s "cooling" → **0s, instant rotation** | Fastest recovery possible |

> [!NOTE]
> Change 2 restores the original A0 behavior that was broken in v0.4.4. It's now safe because anti-dogpile (added in v0.4.9) ensures concurrent compression calls get different keys.
>
> Change 3 removes rate-limit quarantine entirely. Anti-dogpile naturally rotates through keys. 429 errors are free and don't cost RPM.

---

## v0.5.3 — "The Speedster"

**Compression stability + Rate-Limit Intelligence.**

Diagnosed via live 90K token test: Quick Mode (v0.5.2) bailed after 2 key attempts during compression, injecting useless fallback text that didn't reduce tokens, causing infinite stall loops.

| # | Change | Before (v0.5.2) → After | Impact |
|---|---|---|---|
| 1 | Remove Quick Mode | 2-attempt bail + fallback → **Eternal carousel for ALL call types** | Compression actually completes |
| 2 | Remove `_kame_compress()` | Custom 8-iter/120s guard → **A0 v1.14 native compress + stall guard** | Less code, more reliable |
| 3 | Remove `_kame_merge_bulks_by()` | Duplicate of A0 native → **Removed** | Cleaner codebase |
| 4 | Rate-Limit Intelligence | Blind 3s quarantine → **Parsed retryDelay from 429 errors** | Exact quarantine per provider |
| 5 | Compression Timeout Guard | 15s/25s dynamic → **60s flat timeout** | Carousel has time to find key |
| 6 | Stall guard upgrade | 5-iteration wait → **8-pass + compress return check + token comparison** | Matches v1.14 quality |

| Added | Detail |
|---|---|
| `retryDelay` parsing | Regex matches Google's "retry in 42s", standard "Retry-After: 42", and JSON `"retryDelay": "42s"` |
| Learned-limit logging | `⏳ Rate limited (learned: wait 42s), trying next key...` — shows user what was discovered |
| v1.14 stall detection | `_90_organize_history_wait` checks compress return value + before/after tokens |

> [!IMPORTANT]
> **Requires Agent Zero v1.14+** for the outer loop stall guard compatibility.
>
> With 15 API keys: 15 × 250K tokens/min = 3.75M tokens/min budget. Rate limiting during compression is nearly impossible. The 90K chat that took 59s with 1 key (42s rate-limit wait) should complete in 10-30s with 15 keys.

---

## v0.5.5 — "The Natural Separation"

**The Final Fix.** Surgically separated the Compression logic from the aggressive rotation Engine, allowing Compression to run with Agent Zero's natural infinite patience, while fixing a major bug that caused empty-string responses to leak.

| Feature | Detail |
|---|---|
| **Separated Compression Timeout** | Removed the artificial 25s/180s limits for Compression. It now runs naturally, but still rotates on 503/429 errors. |
| **Empty-String Leak Fixed** | Fixed a bug where a 12s Chat timeout would accidentally leak an empty string to Agent Zero, causing the "You have sent the same message again" spam. |
| **First-Prompt Hook Fixed** | The History Guard now correctly fetches the history object and properly triggers native compression even if a massive token file is pasted on the very first prompt. |

---

## Feature Matrix — All Versions

| Feature | v0.4.7 | v0.4.9 | v0.5.0 | v0.5.1 | v0.5.2 | v0.5.3 | v0.5.4 | v0.5.5 |
|---|---|---|---|---|---|---|---|---|
| Multi-key rotation | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Identity-aware health | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| LRU/RPM selection | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Anti-dogpile | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Smart quarantine | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Rate-limit quarantine | 20s | 10s | 10s | 10s | **0s** | **Parsed** | **Parsed** | **Parsed** |
| Rate-Limit Intelligence | ❌ | ❌ | ❌ | ❌ | ❌ | **✅** | **✅** | **✅** |
| Zombie Guard | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Compression guard | ✅ | ✅ | ✅ | ✅ | ✅ | **v1.14 native** | **v1.14 native** | **v1.14 native** |
| Parallel compression | ❌ | ❌ | ❌ | ❌ | **✅** | **✅ (native)** | **✅ (native)** | **✅ (native)** |
| Rate limiter fix | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Friendly errors | ❌ | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Honest logs | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Tool validation heal | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Clean uninstall | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |

---

## Speed Evolution

| Metric | v0.4.7 | v0.4.9 | v0.5.2 | v0.5.3 | v0.5.4 | v0.5.5 |
|---|---|---|---|---|---|---|
| Rate-limit quarantine | 20s | 10s | **0s** | **Parsed (exact)** | **Parsed (exact)** | **Parsed (exact)** |
| Timeout quarantine | 20s | 3s | **3s** | **3s** | **3s** | **3s** |
| Between-retry sleep | 0.1s | 0.05s | **0.05s** | **0.05s** | **0.05s** | **0.05s** |
| Exhausted wait | Fixed 2s | Dynamic | **Never (for 429)** | **Dynamic** | **Dynamic** | **Dynamic** |
| Compression | ~90s | ~90s | **~15s** | **~15s** | **Killed (25s limit)** | **Natural (No limit)** |
| 90K chat (15 keys) | N/A | N/A | **Infinite loop** | **~10-30s** | **Timeout Spam** | **~10-30s (Smooth)** |
