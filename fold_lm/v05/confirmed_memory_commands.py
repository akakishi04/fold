"""Review untrusted command suggestions before an explicit typed memory operation.

The trusted host keeps one controller per live session and calls it serially.
Only the host decides whether to confirm the displayed message and operation.
Tickets are process-local and do not survive a session restore. This adapter
does not authenticate callers, isolate model code, or roll back a backend call.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass

from . import factored_command_selector as selector
from . import text_memory_commands as commands
from .text_memory_commands import Message, require
from .text_memory_session import TextMemorySession, blob


@dataclass(frozen=True, slots=True, eq=False)
class ReviewTicket:
    """Displayable proposal. Reconstructing an equal value confers no authority."""

    message: Message
    operation: str
    generation: int


@dataclass(frozen=True, slots=True)
class _Pending:
    # Keep independent values even for frozen fields. A Python caller can
    # override dataclass immutability, including on a nested observation.
    ticket: ReviewTicket
    session: TextMemorySession
    message: Message
    payload: bytes
    operation: str
    generation: int


def _payload(session, message):
    try:
        commands._validate(session, message)
        return blob(commands.message_record(message))
    except AttributeError as exc:
        raise ValueError("incomplete command message") from exc


class CommandReview:
    """One outstanding proposal. Each new attempt consumes the previous ticket."""

    __slots__ = ("_session", "_publisher", "_owner", "_pending", "_busy")

    def __init__(self, session: TextMemorySession):
        require(type(session) is TextMemorySession, "typed memory session required")
        self._session = session
        self._publisher = session.session
        self._owner = self._publisher._owner
        self._pending: _Pending | None = None
        self._busy = False

    def __reduce_ex__(self, protocol):
        # Also blocks the default copy.copy and copy.deepcopy protocols.
        raise ValueError("a live review controller cannot be copied or serialized")

    @contextmanager
    def _attempt(self):
        require(not self._busy, "reentrant command review")
        self._busy = True
        pending, self._pending = self._pending, None
        try:
            yield pending
        finally:
            self._busy = False

    def _generation(self):
        require(self._session.session is self._publisher
                and self._publisher._owner is self._owner, "changed session owner")
        require("project" not in self._session.state.ended_scopes, "ended project scope")
        generation = self._publisher.generation
        require(type(generation) is int and generation >= 0, "invalid session generation")
        return generation

    def _issue(self, message, payload, generation, prediction):
        require(type(prediction) is str and prediction in commands.LABELS, "unknown operation")
        if prediction == "NOOP":
            return None
        ticket = ReviewTicket(message, prediction, generation)
        self._pending = _Pending(ticket, self._session, message, payload, prediction, generation)
        return ticket

    def propose(self, message: Message, prediction: str) -> ReviewTicket | None:
        """Register an untrusted operation label without running any model."""
        with self._attempt():
            generation = self._generation()
            payload = _payload(self._session, message)
            return self._issue(message, payload, generation, prediction)

    def suggest(self, message: Message, model) -> ReviewTicket | None:
        """Run only the command selector. Its answer has no mutation authority."""
        with self._attempt():
            generation = self._generation()
            payload = _payload(self._session, message)
            result = selector.predict(model, message.command_text)
            require(type(result) is dict and "prediction" in result, "missing selector prediction")
            require(self._generation() == generation, "session changed during suggestion")
            require(_payload(self._session, message) == payload, "message changed during suggestion")
            return self._issue(message, payload, generation, result["prediction"])

    def _check(self, pending, ticket):
        require(pending is not None and ticket is pending.ticket, "unknown or expired ticket")
        require(self._session is pending.session and self._generation() == pending.generation,
                "stale command ticket")
        try:
            require(type(ticket.operation) is str and ticket.operation == pending.operation
                    and type(ticket.generation) is int and ticket.generation == pending.generation
                    and ticket.message is pending.message, "altered command ticket")
        except AttributeError as exc:
            raise ValueError("incomplete command ticket") from exc
        require(_payload(self._session, pending.message) == pending.payload, "altered command payload")

    def deny(self, ticket: ReviewTicket) -> None:
        """Discard the current ticket without dispatching any operation."""
        with self._attempt() as pending:
            self._check(pending, ticket)

    def confirm(self, ticket: ReviewTicket, *, operation: str) -> dict:
        """Consume before dispatch, including when validation or the backend fails."""
        with self._attempt() as pending:
            self._check(pending, ticket)
            require(type(operation) is str and operation == pending.operation,
                    "confirmation must match the proposed operation")
            return commands._apply(self._session, pending.message, pending.operation,
                                   origin="confirmed", selection=None)
