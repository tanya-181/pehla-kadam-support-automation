# Pehla Kadam support inbox: first-pass automation

## What it does
`tag_messages.py` reads `support_messages_200.csv` and tags every message with exactly one of the 8 policy intents. It writes `intents.csv` with the columns `message_id, intent, draft_reply`. Draft replies are filled in for 10 messages only.

Rerun with: `python3 tag_messages.py support_messages_200.csv intents.csv` (Python 3, standard library only).

## Approach
I used Claude to read the 200 messages first. They are about 40 underlying templates with noise added: prefixes ("Urgent!!", "Bhai", "Pls reply") and suffixes ("asap", "thanks", "!!"). So I chose ordered keyword rules over an LLM call for every message. The first rule that matches wins, in this order:

1. stop_messages: stop, unsubscribe, remove my number, mat bhejo. Opting out overrides everything else.
2. job_guarantee_question: job, placement, internship, companies call. This comes before certificate so "after certificate will companies call me" is tagged correctly.
3. refund_request: refund, return my money, cancel my order
4. payment_failed: payment failed, transaction failed, amount gone, debited, deducted, paisa kat, payment pending
5. certificate_not_received: certificate
6. login_issue: login, OTP, password, user not found, logout
7. price_question: price, discount, EMI, mehenga
8. course_access: locked, course khul, not loading, audio, find my purchased course, video, access

Validation: I reduced all 200 messages to their core text and reviewed each of the 40 templates by hand. All 200 matched a rule, with no UNMATCHED rows.

Counts: price 34, stop 33, refund 26, login 25, certificate 24, job 23, payment_failed 19, course_access 16.

## Cost per 1,000 messages
**Rs 0 in API cost.** The script makes no API calls. It tagged 200 messages in about 0.03 seconds on a normal CPU, so 1,000 messages take well under a second on any laptop or a free n8n/Colab runtime.

Drafting the 10 replies was a one-time job done with Claude and then checked by hand against the policy. In production, replies would be fixed templates per intent, which also costs Rs 0.

If the rules were replaced by an LLM (the prompt below), here is the working:
- About 350 input tokens per message (prompt about 330 plus message about 20) and about 5 output tokens.
- 1,000 messages = about 350k input + 5k output tokens.
- Cost = 0.35 × (input price per 1M tokens) + 0.005 × (output price per 1M tokens).
- On a small model such as Gemini Flash-Lite, GPT-4o-mini or Claude Haiku, that is a few rupees at most. Sending 50 messages per call cuts the repeated prompt tokens by about 90%.

## Prompts used
**Classification (LLM fallback, for messages that match no rule):**
```
You tag WhatsApp support messages for Pehla Kadam, an online course company.
Reply with exactly one label from this list and nothing else:
payment_failed, refund_request, certificate_not_received, login_issue,
course_access, price_question, job_guarantee_question, stop_messages

Guidance:
- Any request to stop / unsubscribe / remove number -> stop_messages (overrides all)
- Asking about jobs, placement, internship, companies calling -> job_guarantee_question
- Wants money back or order cancelled -> refund_request
- Money debited / payment failed or pending, even if they also mention no access -> payment_failed
- Certificate not received or download link broken -> certificate_not_received
- OTP, password, login loop, user not found -> login_issue
- Price, discount, EMI, "too expensive" -> price_question
- Paid and logged in but content locked / not loading / can't find course -> course_access

Message: {message}
Label:
```

**Reply drafting:**
```
You are a support agent for Pehla Kadam. Draft a reply to the message below
following this policy exactly: {paste reply_policy.txt}
Rules: under 60 words, Hinglish if the customer wrote Hinglish, polite,
no emojis. Never promise a job, an instant refund, or anything not in the
policy. If the policy has no rule for the issue, ask for the details
needed to check (registered number, order ID) and promise nothing else.
Intent: {intent}
Message: {message}
Reply:
```

## What broke / honest limits
- **Ambiguous cases, where your labels might differ from mine:**
  - "paisa kat gaya but course nahi khula" and "UPI se pay kiya, amount deducted, access nahi mila" could be payment_failed or course_access. I chose payment_failed (6 messages) because the money being debited is the root cause.
  - "module 3 locked even after payment" I tagged course_access, since the payment went through.
  - "certificate download link not working" I tagged certificate_not_received.
  - "videos not loading" and "audio missing in lesson 4" are tech issues with no matching intent, so I put them under course_access.
- **The rules fit this dataset.** They will miss new phrasings, typos and Hindi script, which is why the LLM prompt exists as a fallback for anything UNMATCHED. The keyword `stop` would also wrongly catch something like "video stops playing". A production version should send any message that matches 2 or more intents to the LLM.
- **Gaps in the policy:** there is no rule for login or course-access problems, so those drafts only ask for details and promise no fix time. Refund eligibility depends on how much of the course was watched, which I can't see. So the refund drafts state the rule and ask for the order ID instead of confirming a refund.
- **What I threw away:** I first planned to call an LLM for all 200 messages. I dropped that because the data is templated, so the rules are free, instant, deterministic and easy to change live.
