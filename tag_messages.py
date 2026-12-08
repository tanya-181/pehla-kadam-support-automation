"""
Pehla Kadam support inbox - first-pass intent tagger.

Usage:
    python3 tag_messages.py support_messages_200.csv output.csv

Tags every message with exactly one of the 8 intents in reply_policy.txt
using ordered keyword rules (first match wins). No API calls, so it is
free and deterministic. Messages that match no rule are tagged
"UNMATCHED" so a human (or the LLM fallback prompt in PROMPTS.md) can
handle them - none of the 200 sample messages hit this.

Draft replies for the 10 chosen messages come from DRAFTS below.
"""
import csv
import re
import sys

# Order matters: the first rule that matches decides the intent.
# Stop/unsubscribe goes first because it overrides everything else.
RULES = [
    ("stop_messages", [
        r"\bstop\b", r"unsubscribe", r"remove my number", r"mat bhejo",
    ]),
    # Placement/job questions before certificate, because
    # "after certificate will companies call me" mentions certificates.
    ("job_guarantee_question", [
        r"\bjob\b", r"placement", r"internship", r"companies call",
    ]),
    ("refund_request", [
        r"refund", r"return my money", r"cancel my order",
    ]),
    # Money went out but no purchase/access went through.
    ("payment_failed", [
        r"payment failed", r"transaction failed", r"amount gone",
        r"money debited", r"amount deducted", r"paisa kat",
        r"payment pending",
    ]),
    ("certificate_not_received", [
        r"certificate",
    ]),
    ("login_issue", [
        r"login", r"\botp\b", r"password", r"user not found", r"logout",
    ]),
    ("price_question", [
        r"price", r"discount", r"\bemi\b", r"mehenga", r"cost", r"fees?\b",
    ]),
    # Paid and logged in, but content won't open/play.
    ("course_access", [
        r"locked", r"course khul", r"not loading", r"audio",
        r"find my purchased course", r"video", r"access",
    ]),
]

COMPILED = [(intent, [re.compile(p, re.I) for p in pats]) for intent, pats in RULES]


def classify(text: str) -> str:
    for intent, patterns in COMPILED:
        if any(p.search(text) for p in patterns):
            return intent
    return "UNMATCHED"


# Hand-reviewed drafts for 10 messages (all 8 intents covered).
DRAFTS = {
    "M018": "Sorry for the trouble. If the payment failed but money was debited, it is reversed automatically to your account within 5-7 working days. Please share your UPI transaction ID so we can track it for you.",
    "M012": "Ji, aapne 3 din pehle course liya hai, toh 7 din ke andar full refund mil sakta hai agar aapne course ka 30% se kam dekha hai. Kripya apna registered number ya order ID bhejiye, hum refund process shuru kar denge.",
    "M114": "Sorry the course did not meet your needs. We give a full refund within 7 days of purchase if less than 30% of the course is watched. If not eligible, we can switch you to another course instead. Please share your order ID so we can check.",
    "M005": "Congratulations on passing! Certificate final test pass karne ke 24 ghante ke andar issue hota hai. Agar 24 ghante ho gaye hain, toh apna registered number ya email bhejiye, hum check karenge.",
    "M006": "Sorry for the trouble. Kripya apna registered mobile number bhejiye, hum check karke aapka login theek karenge. Tab tak network check karke 'Resend OTP' ek baar try kariye.",
    "M061": "Sorry for the trouble. Please share your registered number and payment details (order ID or UPI transaction ID) so we can check and unlock module 3 for you.",
    "M001": "Spoken English course ka price Rs 249 hai. Abhi koi discount code available nahi hai.",
    "M046": "Ji nahi, hum job ki guarantee nahi dete. Course se aapko skills, certificate aur practice milti hai, jo job dhoondhne me madad karti hai.",
    "M033": "Ji nahi, hum internship ya placement nahi dilwate. Course se aapko practical skills, certificate aur practice milti hai, jisse aap khud apply kar sakte hain.",
    "M009": "You have been unsubscribed and will not receive further messages.",
}


def main(inp: str, out: str) -> None:
    with open(inp, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["message_id", "intent", "draft_reply"])
        for r in rows:
            w.writerow([r["message_id"], classify(r["message"]), DRAFTS.get(r["message_id"], "")])
    print(f"Tagged {len(rows)} messages -> {out}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
