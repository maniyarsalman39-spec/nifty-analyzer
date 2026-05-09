# NIFTY Options Analyzer — WhatsApp Bot 🚀
## Har 30 min mein NIFTY analysis seedha WhatsApp pe!

---

## Step 1 — GitHub Repository Banao

1. github.com pe login karo
2. "New Repository" click karo
3. Name: `nifty-analyzer` (private rakho)
4. Yeh 3 files upload karo:
   - `analyzer.py`
   - `requirements.txt`
   - `.github/workflows/scheduler.yml`

---

## Step 2 — Twilio WhatsApp Setup (Free)

1. twilio.com pe free account banao
2. Console mein jao → "Messaging" → "Try it out" → "Send a WhatsApp message"
3. Twilio sandbox number milega: `+1 415 523 8886`
4. **Apne WhatsApp se yeh message bhejo:**
   ```
   join <your-sandbox-keyword>
   ```
   (Twilio console mein keyword dikhega)
5. Done! Ab Twilio tera number pe message bhej sakta hai.

**Twilio se milne wali details note karo:**
- Account SID (Dashboard pe milega)
- Auth Token (Dashboard pe milega)
- From number: `whatsapp:+14155238886`
- To number: `whatsapp:+91XXXXXXXXXX` (tera number)

---

## Step 3 — Anthropic API Key Lo

1. console.anthropic.com pe account banao
2. "API Keys" → "Create Key"
3. Key copy karke safe jagah rakh do

---

## Step 4 — GitHub Secrets Set Karo

GitHub repo mein jao → Settings → Secrets and variables → Actions → "New repository secret"

Yeh 5 secrets add karo:

| Secret Name | Value |
|---|---|
| `ANTHROPIC_API_KEY` | sk-ant-... |
| `TWILIO_ACCOUNT_SID` | ACxxx... |
| `TWILIO_AUTH_TOKEN` | xxxxxxx |
| `TWILIO_FROM` | whatsapp:+14155238886 |
| `TWILIO_TO` | whatsapp:+91XXXXXXXXXX |

---

## Step 5 — Test Karo

1. GitHub repo mein jao → Actions tab
2. "NIFTY Options Analyzer" workflow click karo
3. "Run workflow" button dabao
4. 2-3 min mein WhatsApp pe message aana chahiye! ✅

---

## Schedule (Automatic)

Bot automatically chalega:
- ✅ Monday to Friday only
- ✅ 9:15 AM se 3:30 PM IST tak
- ✅ Har 30 minute mein analysis
- ❌ Weekend pe band
- ❌ Market hours ke baad band

---

## Troubleshooting

**WhatsApp message nahi aaya?**
- Twilio console mein "Logs" check karo
- GitHub Actions mein "Run" ka log check karo
- Twilio sandbox 24 hrs mein expire hota hai — dubara join karo

**NSE data fetch nahi ho raha?**
- NSE kabhi kabhi IP block karta hai
- GitHub Actions ka IP different hota hai — usually kaam karta hai

**API error?**
- Anthropic API key sahi hai check karo
- Free tier mein limited calls hain

---

## Cost Breakdown

| Service | Cost |
|---|---|
| GitHub Actions | FREE (2000 min/month) |
| Twilio WhatsApp Sandbox | FREE |
| Anthropic API | ~$0.5-1/month (bohot kam) |
| Hosting | FREE |

**Total: Almost FREE! 🎉**

---

⚠️ **Disclaimer:** Yeh ek educational tool hai. Trading mein risk hota hai.
Apni research karo aur financial advisor se consult karo.
