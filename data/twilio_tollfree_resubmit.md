# Twilio Toll-Free Verification — Resubmit Package
Number: +18557899606 | Account SID: REDACTED
Verification SID: REDACTED

## 1. Official Business Email (fixes 30482)
Use an @psdepot.com address — do NOT use antonio.hudnall@gmail.com.

- Primary business email: info@psdepot.com
- (Optional named contact: miles@psdepot.com — set up if you want a real inbox on the domain)

Make sure this mailbox actually exists/receives mail on Hostinger before you submit,
so Twilio's verification email isn't a bounce.

## 2. Use Case (fixes 30496 — keep these two fields identical)
Use Case (dropdown): Customer Care
Use Case Summary (free text): "Customer care and transactional notifications for
Performance Supply Depot LLC. We send order status updates, delivery confirmations,
quote follow-ups, and support replies to our existing business customers who have
provided their mobile number and opted in to receive text messages. Messages are
non-marketing and sent in direct response to a customer's order or inquiry."

## 3. Verbal Consent Script (fixes 30511)
Used when a customer provides their number over the phone:

"Thanks, [Customer Name]. Would you like to receive order updates and account
notifications by text message to [phone number]? Reply YES to confirm you agree
to receive automated text messages from Performance Supply Depot. Message and
data rates may apply, and you can reply STOP at any time to opt out."

## 4. Double Opt-In Flow (fixes 30516)
Describe the confirmed opt-in path:

1. Customer submits their mobile number via our web form, phone, or in person.
2. We send a single confirmation text: "Performance Supply Depot: Reply YES to
   confirm you'd like to receive order updates and account alerts by text. Msg &
   data rates may apply. Reply STOP to opt out."
3. Only customers who reply YES are added to the messaging list.
4. Every outbound message includes opt-out language (reply STOP to unsubscribe,
   HELP for help). We do not send marketing/promotional texts.

## Notes / What to actually do
1. Log in to Twilio Console → Phone Numbers → Trust Hub → Toll-Free Verification,
   or the Messaging Compliance API, and edit the existing request (SID above).
2. Swap the email to info@psdepot.com.
3. Paste the Use Case Summary + Verbal Consent Script + Double Opt-In text above.
4. Resubmit within 7 days (priority queue). After 7 days it re-enters the normal queue.
