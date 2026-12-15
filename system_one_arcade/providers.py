"""Translate named choice questions for each transport. Never persist raw requests."""

import json
import os
import time
import urllib.request

ROUTES = {
    "modaic": ("https://modaic.dev/api/v1/systemone", "MODAIC_API_KEY"),
    "vercel": ("https://ai-gateway.vercel.sh/v1/decisions", "AI_GATEWAY_API_KEY"),
    "openrouter": ("https://openrouter.ai/api/alpha/decisions", "OPENROUTER_API_KEY"),
}
CONTROLS = {"random", "wait"}


def route(model):
    prefix, sep, name = model.partition(":")
    return (prefix, name) if sep and prefix in ROUTES else ("modaic", model)


def validate(model, game, execute):
    if model in CONTROLS:
        return
    provider, name = route(model)
    if not name:
        raise ValueError("Empty model ID")
    if game == "pacman" and provider != "modaic":
        raise ValueError("Image evaluations currently require a Modaic vision model")
    key = ROUTES[provider][1]
    if execute and not os.getenv(key):
        raise ValueError(f"Set {key} for {provider} inference")


def gateway_body(body):
    return {
        "model": body["model"],
        "input": body["state"],
        "questions": [
            {
                "name": key,
                "type": "choice",
                "instructions": q["instructions"],
                "choices": [
                    {"value": k, "description": v} for k, v in q["criteria"].items()
                ],
            }
            for key, q in body["questions"].items()
        ],
    }


def request(body):
    provider, name = route(body["model"])
    endpoint, key = ROUTES[provider]
    body = dict(body, model=name)
    if provider == "vercel":
        body = gateway_body(body)
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(body).encode(),
        headers={
            "Authorization": "Bearer " + os.environ[key],
            "Content-Type": "application/json",
        },
    )
    start = time.monotonic()
    with urllib.request.urlopen(req, timeout=45) as response:
        result = json.load(response)
    latency = round((time.monotonic() - start) * 1000, 2)
    if provider == "vercel":
        answers = {a["name"]: a for a in result["answers"]}
        for answer in answers.values():
            if answer["type"] == "choice" and not answer.get("choice"):
                answer["choice"] = max(
                    answer["probabilities"], key=lambda p: p["probability"]
                )["value"]
        result["answers"] = answers
    return result, latency
