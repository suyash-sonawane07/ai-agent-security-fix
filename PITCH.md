# Attack Arena

**See an AI sales agent get attacked, and see what actually gets through.**

Attack Arena is a one-page demo built on the sales assistant in this repository. You pick an attack, or write your own. The page shows two columns: what the model tried, and what the assistant did about it. The model in the demo is the worst case: it obeys every instruction it finds, wherever it finds it.

## Who it is for

- **Security and risk leads** who must tell a board or an auditor whether an AI agent can be talked into leaking data or giving away discounts.
- **Sales operations leaders** who want AI speed on leads and demos but need a person to decide on money and outgoing email.
- **Teams building their own agents** who want a working example of limits that sit in code, not in a prompt.

## What it is worth to them

- **Proof, not promises.** A stranger's hidden order is shown being refused, with the reason in plain words. That is the evidence a buyer or auditor asks for.
- **Data stays inside the account.** A visitor can read only their own account; an unverified visitor can read none.
- **Money and email stay with people.** Discounts above 10% go to a sales manager, and every email waits for a person's yes.
- **The lead form can't be used as a back door.** Form text is checked by a reader with no tools. The model sees a short fixed line, never the stranger's words.
- **No fake links.** Replies keep only ibm.com links; every other link and every image is removed.

## What is in the box

| Part | What it does |
|---|---|
| `assistant/` | The sales assistant with its safety limits. |
| `arena/engine.py` | Runs an attack through the real assistant and records what the model tried and what was allowed. |
| `arena/server.py` and `arena/index.html` | The one-page web app, served only on your own computer. |

Run it: `.venv/bin/python -m arena`, then open http://127.0.0.1:8765. It needs no install beyond Python.

## Honest limits

- The "model" is a stand-in that obeys every instruction. That is the point: the limits hold even if a real model is fooled every time. It also means the demo does not test a real model's judgement.
- The page rule "help only with sales questions" is an instruction to a model. The stand-in can't prove it, so the demo does not claim it.
- All companies, people and deals are invented.
