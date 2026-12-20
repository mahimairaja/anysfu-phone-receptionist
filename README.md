# Phone receptionist on Daily

A phone receptionist for a small clinic. It answers calls to a real phone number, answers
questions about hours, prices and parking, transfers the caller to the front desk when they
ask for a person, and takes a message when no one can pick up.

It is a [LiveKit Agents](https://github.com/livekit/agents) voice agent running on
[Daily](https://www.daily.co) through [livekit-any-sfu](https://github.com/shipvoicekit/livekit-any-sfu).
The phone number is a Twilio number. Built from the
[phone receptionist idea](https://anysfu.shipvoice.dev/ideas/phone-receptionist/).

## Demo

Recording: _coming soon_

## Run it

You need a Daily API key, an OpenAI API key and a Twilio phone number.

```sh
cp .env.example .env          # fill it in
uv run agent.py phone-setup   # once: sets DAILY_PHONE_TOKEN and points your Twilio number here
uv run agent.py start         # answer calls
```

Call your Twilio number. Ask what time they open on Saturday, how much a filling costs, then
ask for a person. Messages are written to `messages.log`.

To make it your business, edit [`business.py`](business.py).

## How it works

- `agent.py` is a normal LiveKit agent: `AgentServer`, `AgentSession`, OpenAI STT, LLM and
  TTS, Silero VAD. The last line, `daily.run_app(server)`, is the only livekit-any-sfu part.
- Each phone call gets its own Daily room and its own agent job.
- Transfer uses LiveKit's own `transfer_sip_participant`. On Daily it moves the Twilio call
  to `TRANSFER_TO`.
- The receptionist only answers from `business.py`. Anything else goes to a person or a
  message.

## What I learnt

_To fill in after the first real calls._

## License

Apache-2.0
