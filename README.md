# From Customer Prosperity to Governed Audiences: Least Agency in Action

AAIF meetup demo · 30 minutes · Python 3.10+ · No dependencies

A fictional SaaS company wants to help customers get value from a product they already bought. Turn that goal into an audience for free onboarding help and show where each decision belongs.

**Least agency** means giving the model just enough ability to help with the task. Here it can propose a named cohort. The server owns eligibility and the human owns the final decision.

## Run the demo

From the extracted project folder:

```sh
python3 app.py
```

Open http://127.0.0.1:3000. Rehearsal mode runs the entire workflow with a preset model proposal and no network calls.

For a live run, stop the server first, then use the following in Bash. The prompt reads your OpenRouter key without echoing it.

```bash
read -rsp 'OpenRouter API key: ' OPENROUTER_API_KEY
echo
export OPENROUTER_API_KEY
export OPENROUTER_MODEL=openai/gpt-4o-mini
python3 app.py
```

Live mode requires OpenRouter access and a funded or otherwise eligible key. Choose **Live OpenRouter** in the browser, then try **Offer onboarding help**. The default is a configurable OpenRouter model that supports JSON output. When rehearsing on a managed network, allow `openrouter.ai` if you want to run live. The app shows provider errors and lets you switch to Rehearsal manually.

## What happens end to end

| Stage | Owner | Behavior |
| --- | --- | --- |
| Customer goal | Presenter | Selects a prepared brief describing a useful customer outcome. |
| Cohort proposal | OpenRouter or rehearsal fixture | Returns one cohort identifier using only the brief and two cohort descriptions. |
| Policy and count | Python and SQLite | Checks the proposal against the brief's permitted scope. Counts eligible synthetic accounts with a parameterized query applying region, email consent and suppression. Withholds exact counts below five. |
| Review | Human at the demo console | Chooses approve or decline. The API requires a fresh review token tied to the validated audience count and consumes it once. |
| Activation | Local simulator | Records the simulated decision in the returned trace. |

`app.py` contains the provider adapter, policy, synthetic data, and API. `index.html` contains the presenter interface. The model call exposes no tools. The demo uses fixed briefs, a local single-presenter role, and in-memory review state. Restarting clears pending reviews. Real deployment would require authenticated reviewers, a durable audit record, rechecking eligibility at activation, and privacy controls for overlapping cohort queries.

See [PRESENTER.md](PRESENTER.md) for the timed walkthrough and expected results.
