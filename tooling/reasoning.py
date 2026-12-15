"""Model-agnostic reasoning boundary. Adapters return content, never workflow decisions."""

from copy import deepcopy
from pathlib import Path
from typing import Protocol

from validate_records import (RecordError, check_request, digest, immutable, load, pin,
                              read, render, validate, validate_reasoning)


class ReasoningAdapter(Protocol):
    def respond(self, model_input: dict, executor: dict, exchange: Path) -> dict | None:
        """Return status/message/payload, or None while waiting for external reasoning.

        Send only model_input to the model. Executor configuration and the exchange
        directory belong to the adapter. Do not append conversation history. A
        provider adapter must account for its full overhead in the executor budget.
        """
        ...


class FileReasoning:
    """Replace only reasoning during simulation; agents still execute normally."""

    def respond(self, model_input, executor, exchange):
        path = exchange / 'model-output.json'
        return read(path) if path.exists() else None


def reason(project, request_path, request, adapter: ReasoningAdapter):
    """One measured call; persist its result and construct the transport envelope."""
    check_request(project, request)
    exchange = request_path.parent
    input_path, output_path = exchange / 'model-input.json', exchange / 'model-output.json'
    response_path = exchange / 'response.yaml'
    immutable(input_path, render(request['model_input']))
    # A crash after the model replied must not cause another call on resume.
    if response_path.exists():
        return load('response', response_path)
    result = read(output_path) if output_path.exists() else adapter.respond(
        deepcopy(request['model_input']), deepcopy(request['executor']), exchange)
    if result is None:
        return None
    validate_reasoning(request, result)
    # A synchronous provider may have run while source/configuration files changed.
    check_request(project, request)
    if not output_path.exists():
        immutable(output_path, render(result))
    elif read(output_path) != result:
        raise RecordError('Reasoning output changed during execution.')
    response = {'request_id': request['id'], 'request_digest': digest(request_path.read_bytes()),
                'executor': request['executor']['id'], **result,
                'reasoning_ref': pin(project, output_path)}
    validate('response', response)
    # The agent publishes response.yaml only after its content/scope checks.
    return response
