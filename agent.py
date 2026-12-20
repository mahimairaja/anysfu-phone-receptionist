"""A phone receptionist for a small clinic, on Daily, with livekit-any-sfu.

It answers calls to your Twilio number, answers questions from business.py, takes a message
for a callback, and transfers the caller to a person when they ask or when it can't help.

    uv run agent.py phone-setup    # once: sets DAILY_PHONE_TOKEN and your Twilio voice URL
    uv run agent.py start          # answer calls
"""

import asyncio
import logging
import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    JobProcess,
    RunContext,
    function_tool,
    get_job_context,
)
from livekit.plugins import openai, silero
from livekit_any_sfu.transports import daily

import business

load_dotenv()
log = logging.getLogger("receptionist")


def _append(path: str, line: str) -> None:
    with open(path, "a", encoding="utf-8") as f:
        f.write(line)


class Receptionist(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions=(
                f"You are the receptionist at {business.NAME}, answering the phone. "
                "Be warm and brief: one or two short sentences at a time. "
                "Answer only from these facts and never make up prices, times or advice:\n"
                f"{business.INFO}\n"
                "If you don't know, or the caller wants to book, change or cancel a visit, "
                "or asks for a person, transfer them. If no one can take the call, take a "
                "message with their name, number and reason. "
                "When the caller says goodbye, end the call."
            ),
        )

    @function_tool()
    async def transfer_to_front_desk(self, context: RunContext) -> str:
        """Transfer the caller to a person at the front desk."""
        to = os.environ.get("TRANSFER_TO", "")
        if not to:
            return "No one can take calls right now. Offer to take a message instead."
        job = get_job_context()
        caller = next(iter(job.room.remote_participants.values()))
        await context.session.say(
            "One moment, I'll put you through.", allow_interruptions=False
        )
        await job.transfer_sip_participant(caller, to)
        return "The call was transferred."

    @function_tool()
    async def take_message(
        self, context: RunContext, name: str, phone: str, reason: str
    ) -> str:
        """Take a message for a callback.

        Args:
            name: The caller's name.
            phone: The number to call back, as the caller said it.
            reason: Why they called, in a few words.
        """
        line = f"{datetime.now(timezone.utc).isoformat()}\t{name}\t{phone}\t{reason}\n"
        await asyncio.to_thread(_append, "messages.log", line)
        log.info("message taken for %s", name)
        return "Saved. Tell them someone will call back the same day."

    @function_tool()
    async def end_call(self, context: RunContext) -> None:
        """End the call after saying goodbye."""
        await context.session.say(
            "Thanks for calling. Goodbye!", allow_interruptions=False
        )
        await get_job_context().delete_room()


def prewarm(proc: JobProcess) -> None:
    proc.userdata["vad"] = silero.VAD.load()


server = AgentServer()
server.setup_fnc = prewarm


@server.rtc_session(agent_name="receptionist")
async def receptionist(ctx: JobContext) -> None:
    session = AgentSession(
        stt=openai.STT(model="gpt-4o-mini-transcribe"),
        llm=openai.LLM(model="gpt-4.1-mini"),
        tts=openai.TTS(model="gpt-4o-mini-tts", voice="coral"),
        vad=ctx.proc.userdata["vad"],
    )
    await session.start(agent=Receptionist(), room=ctx.room)
    await ctx.connect()
    await session.generate_reply(
        instructions=f"Answer the phone: thank them for calling {business.NAME} and ask how you can help."
    )


if __name__ == "__main__":
    daily.run_app(server)
