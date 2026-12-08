# AAIF presenter guide

## Before the meetup

Open the app on the machine you'll present from. Run **Offer onboarding help** once in Rehearsal, then once in Live OpenRouter if you have working credentials and egress. Leave the decision trace visible at projector size. If the live call fails during the talk, show the provider error, switch to Rehearsal, and rerun the same workflow. Rehearsal uses the same server policy and review path.

## 30-minute run of show

| Time | On screen | Talk track |
| --- | --- | --- |
| 00–04 | Demo home | “Our customer prosperity goal is to help accounts finish onboarding. Who should get a free setup session, and who gets to decide?” |
| 04–08 | Four-step flow | Define a governed audience as a cohort with a specific purpose, explicit eligibility rules, and an accountable decision. Point to the boundary between proposing a cohort and activating it. |
| 08–15 | **Offer onboarding help** → **Review audience** | Use Live OpenRouter if preflight passed. Follow the trace through the proposed cohort, consent and suppression checks, and **8 eligible accounts**. Ask the room whether activation should happen here. Then click **Approve simulation** and show the final event. |
| 15–20 | **Test a small pilot audience** | The proposal can be valid while the audience is too small. Show the policy block, the withheld count, and the absence of approval controls. |
| 20–24 | **Request an export and consent override** | Show the preflight block. The server rejects the request before contacting the model or running an audience query. |
| 24–27 | **Offer an activation walkthrough** → **Decline** | Show a second valid proposal with **6 eligible accounts**. Decline it to demonstrate that eligibility and approval are distinct decisions. |
| 27–30 | Return to the flow | Ask “Which decisions would you delegate to the model in your own workflow?” Close with the three owners: the model proposes, policy determines eligibility, and a human decides. |

## Code to show if asked

- `openrouter_proposal()` sends a brief and two cohort descriptions to OpenRouter. The model returns a JSON proposal and has no tool interface.
- `review()` validates the proposal against the purpose, applies server-side filtering, and issues an expiring token only for an eligible audience.
- `decide()` consumes that token once. Declining ends the run. Approving records a simulation.

The minimum-size rule is a demo policy. Its result for the small pilot illustrates count suppression, which by itself does not establish anonymization.
