#!/bin/bash
# Watch 1-800-581-2274 — Twilio call test. Prints the live status.
# "busy" = still held by Bandwidth (unavailable). Anything else = worth flagging.
source /root/.openclaw/workspace/aocros/secrets/twilio.env
SID="$TWILIO_ACCOUNT_SID"; TOK="$TWILIO_AUTH_TOKEN"; FROM="$TWILIO_FROM_NUMBER"
TO="+18005812274"

CALL=$(curl -s -X POST "https://api.twilio.com/2010-04-01/Accounts/$SID/Calls.json" \
  --data-urlencode "To=$TO" \
  --data-urlencode "From=$FROM" \
  --data-urlencode "Twiml=<Response><Pause length='3'/></Response>" \
  -u "$SID:$TOK")

CSID=$(echo "$CALL" | python3 -c "import sys,json; print(json.load(sys.stdin).get('sid',''))" 2>/dev/null)
[ -z "$CSID" ] && { echo "1-800-581-2274: ERROR placing call"; exit 1; }

sleep 12
STATUS=$(curl -s "https://api.twilio.com/2010-04-01/Accounts/$SID/Calls/$CSID.json" -u "$SID:$TOK" \
  | python3 -c "import sys,json; print(json.load(sys.stdin).get('status',''))" 2>/dev/null)

echo "1-800-581-2274: $STATUS"
